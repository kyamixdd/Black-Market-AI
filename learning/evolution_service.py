"""Continuous autonomous strategy evolution service.

Runs the StrategyEvolutionEngine as an always-on background loop so strategy
parameters keep learning and evolving over time:

    generate experiment -> backtest acceptance gate -> rolling shadow A/B
    (>= min_shadow_days out-of-sample evidence) -> promote or reject ->
    post-promotion observation with automatic rollback.

Safety guarantees (inherited from the engine, non-negotiable):
- Only EVOLUTION_SPACE parameters are ever modified; SAFETY_BOUNDARIES
  (risk limits, leverage, position caps) are never touched.
- Promotion requires the engine's backtest acceptance criteria AND a full
  shadow period of out-of-sample evidence; failing either rejects the
  experiment automatically.
- Promoted parameters are applied to the live paper-trading strategies only
  after both gates pass, and are rolled back automatically if post-promotion
  prediction accuracy degrades.
"""
from __future__ import annotations

import asyncio
import logging
import random
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from config import (
    STRATEGY_EVOLUTION_INTERVAL_SECONDS,
    STRATEGY_EVOLUTION_LOOKBACK_DAYS,
)
from core.observability import log_event
from learning.backtest_engine import BacktestConfig, HistoricalBacktester
from learning.strategy_evolution import (
    EVOLUTION_SPACE,
    ExperimentRegistry,
    ExperimentStatus,
    ExperimentType,
    StrategyEvolutionEngine,
)

logger = logging.getLogger(__name__)

# Scalar tuning knobs only: the nested weight maps are not consumed by the
# strategy _p() lookups, so evolving them would produce no measurable effect.
TUNABLE_KEYS = [
    key for key, space in EVOLUTION_SPACE.items()
    if isinstance(space, dict) and "step" in space and "min" in space and "max" in space
]

# Post-promotion observation: roll back when labeled accuracy drops by more
# than this margin versus the accuracy measured at promotion time.
OBSERVATION_ACCURACY_DROP = 0.08
OBSERVATION_MIN_SAMPLES = 50


class StrategyEvolutionService:
    """Always-on evolution loop wired to the orchestrator runtime."""

    def __init__(self, orchestrator):
        self.orch = orchestrator
        self.backtester = HistoricalBacktester(orchestrator.repo, orchestrator.candle_manager)
        self.engine = StrategyEvolutionEngine(orchestrator.repo, self.backtester)
        self.registry_persistor = ExperimentRegistry(orchestrator.repo)

        # Loop state machine: idle | waiting_for_history | shadow_testing |
        # observing | error
        self.state: str = "idle"
        self.last_cycle_status: str = "not started"
        self.current_experiment_id: Optional[str] = None
        self.experiments_generated: int = 0
        self.experiments_promoted: int = 0
        self.experiments_rejected: int = 0
        self.experiments_rolled_back: int = 0

        # Flat parameter overrides currently applied to live strategies
        # (only EVOLUTION_SPACE scalar keys; empty = shipped defaults).
        self._live_params: dict[str, Any] = {}
        self._shadow_started_at: Optional[datetime] = None
        self._shadow_latest: Optional[dict[str, dict]] = None
        self._promoted_at: Optional[datetime] = None
        self._promoted_accuracy: Optional[float] = None
        self._rng = random.Random()

    # ------------------------------------------------------------------ loop

    async def run(self) -> None:
        """Background entrypoint; mirrors LiveLearningService.run()."""
        log_event(
            logger, logging.INFO, "evolution_service_started",
            component="learning", operation="run",
            state=self.state, outcome="STARTED",
            details=f"interval_s={STRATEGY_EVOLUTION_INTERVAL_SECONDS}; lookback_days={STRATEGY_EVOLUTION_LOOKBACK_DAYS}",
        )
        while self.orch._running:
            await asyncio.sleep(STRATEGY_EVOLUTION_INTERVAL_SECONDS)
            if not self.orch._running:
                break
            try:
                await asyncio.to_thread(self._cycle)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.exception("Strategy evolution cycle failed")
                self.state = "error"
                self.last_cycle_status = str(exc)[:200] or type(exc).__name__
                log_event(
                    logger, logging.ERROR, "evolution_cycle_failed",
                    component="learning", operation="evolution_cycle",
                    outcome="FAILURE", state=self.state,
                    exception_type=type(exc).__name__,
                    recommendation="Inspect backtest data coverage and strategy evolution logs; no parameters were changed by the failed cycle.",
                )

    def _cycle(self) -> None:
        if self.state == "shadow_testing":
            self._advance_shadow()
        elif self.state == "observing":
            self._observe_promotion()
        else:  # idle / waiting_for_history / error -> try a fresh experiment
            self._start_experiment()

    # ------------------------------------------------------- experiment stage

    def _start_experiment(self) -> None:
        changes = self._sample_changes()
        if not changes:
            self.state = "idle"
            self.last_cycle_status = "no tunable parameters available"
            return

        exp = self.engine.generate_experiment(
            ExperimentType.PARAMETER_TUNING,
            name=f"auto-tune {', '.join(sorted(changes))}",
            description="Autonomous parameter tuning from the evolution loop",
            parameter_changes=changes,
        )
        self.experiments_generated += 1
        self.current_experiment_id = exp.experiment_id

        try:
            result = self.engine.run_backtest(exp.experiment_id, lookback_days=STRATEGY_EVOLUTION_LOOKBACK_DAYS)
        except ValueError as exc:
            # HistoricalBacktester refuses to simulate without data coverage.
            self.state = "waiting_for_history"
            self.last_cycle_status = f"backtest data insufficient: {str(exc)[:160]}"
            log_event(
                logger, logging.INFO, "evolution_backtest_waiting_for_history",
                component="learning", operation="evolution_cycle",
                outcome="SKIPPED", state=self.state,
                experiment_id=exp.experiment_id,
                recommendation="Keep the collector running; the loop retries automatically next cycle.",
            )
            return

        self.engine.start_shadow_test(exp.experiment_id)
        if exp.status == ExperimentStatus.REJECTED:
            self.experiments_rejected += 1
            self.state = "idle"
            self.last_cycle_status = f"rejected at backtest gate: {(result.rejection_reason or 'criteria not met')[:160]}"
            self._persist(exp.experiment_id)
            log_event(
                logger, logging.INFO, "evolution_experiment_rejected",
                component="learning", operation="evolution_cycle",
                outcome="REJECTED", state=self.state,
                experiment_id=exp.experiment_id,
                details=str(changes),
            )
            return

        # Backtest gate passed -> begin the shadow observation period.
        self.state = "shadow_testing"
        self._shadow_started_at = datetime.now(timezone.utc)
        self._shadow_latest = None
        self.last_cycle_status = f"backtest passed for {exp.experiment_id}; shadow testing"
        log_event(
            logger, logging.INFO, "evolution_shadow_started",
            component="learning", operation="evolution_cycle",
            outcome="STARTED", state=self.state,
            experiment_id=exp.experiment_id,
            details=str(changes),
        )

    def _sample_changes(self) -> dict[str, Any]:
        """Pick 1-2 EVOLUTION_SPACE parameters and perturb them off current values."""
        candidates = [k for k in TUNABLE_KEYS if k in EVOLUTION_SPACE]
        self._rng.shuffle(candidates)
        changes: dict[str, Any] = {}
        for key in candidates[:2]:
            space = EVOLUTION_SPACE[key]
            current = self._live_params.get(key, space.get("default", space["min"]))
            step = space["step"]
            values = []
            value = space["min"]
            while value <= space["max"] + 1e-9:
                rounded = round(value, 4)
                if abs(rounded - current) > 1e-9:
                    values.append(rounded)
                value += step
            if not values:
                continue
            changes[key] = self._rng.choice(values)
        return changes

    # ------------------------------------------------------------ shadow stage

    def _advance_shadow(self) -> None:
        exp_id = self.current_experiment_id
        config = self.engine._experiments.get(exp_id) if exp_id else None
        if config is None or config.status != ExperimentStatus.SHADOW_TESTING:
            # Shadow slot lost (restart or rollback) -> resume normal cycling.
            self.state = "idle"
            self.current_experiment_id = None
            self.last_cycle_status = "shadow slot lost; returning to idle"
            return

        exp_perf = self._window_perf(config.parameter_changes)
        base_perf = self._window_perf({})
        if exp_perf is None or base_perf is None:
            self.last_cycle_status = "shadow A/B skipped: candle coverage insufficient"
            return
        self._shadow_latest = {"experiment": exp_perf, "baseline": base_perf}

        days_elapsed = (datetime.now(timezone.utc) - self._shadow_started_at).total_seconds() / 86400.0
        if days_elapsed < config.min_shadow_days:
            self.last_cycle_status = (
                f"shadow testing {exp_id}: day {days_elapsed:.1f}/{config.min_shadow_days}"
            )
            return

        result = self.engine.evaluate_shadow_test(
            exp_id,
            days_completed=int(days_elapsed),
            shadow_perf=exp_perf,
            baseline_perf=base_perf,
        )
        self._persist(exp_id)

        if result.accepted:
            self._promote_live(config)
        else:
            self.experiments_rejected += 1
            self.state = "idle"
            self.current_experiment_id = None
            self._shadow_started_at = None
            self.last_cycle_status = f"rejected after shadow test: {(result.rejection_reason or 'criteria not met')[:160]}"
            log_event(
                logger, logging.INFO, "evolution_experiment_rejected",
                component="learning", operation="evolution_cycle",
                outcome="REJECTED", state=self.state,
                experiment_id=exp_id,
            )

    def _window_perf(self, experiment_changes: dict[str, Any]) -> Optional[dict]:
        """Serialized A/B backtest over the recent live-data window."""
        overrides = dict(self._live_params)
        overrides.update(experiment_changes or {})
        end = datetime.now(timezone.utc)
        start = end - timedelta(days=STRATEGY_EVOLUTION_LOOKBACK_DAYS)
        bt_config = BacktestConfig(
            start_date=start,
            end_date=end,
            initial_balance=500.0,
            strategies=["momentum", "breakout", "trend_following", "mean_reversion", "reversal"],
            timeframes=["15m", "1h", "4h"],
            markets=["SPOT", "FUTURES"],
        )
        try:
            self.backtester.set_strategy_params(overrides or None)
            result = self.backtester.run_backtest(bt_config)
        except ValueError:
            return None
        finally:
            self.backtester.set_strategy_params(None)
        return self.engine._serialize_backtest_result(result)

    # ------------------------------------------------------------ promotion

    def _promote_live(self, config) -> None:
        """Apply the engine-promoted parameters to the live strategies."""
        for key, value in config.parameter_changes.items():
            if key in TUNABLE_KEYS:
                self._live_params[key] = value
        self._apply_live_params(self._live_params)
        self.experiments_promoted += 1
        self.state = "observing"
        self._shadow_started_at = None
        self._promoted_at = datetime.now(timezone.utc)
        samples, accuracy = self._labeled_accuracy(since=None)
        self._promoted_accuracy = accuracy if samples >= OBSERVATION_MIN_SAMPLES else None
        self.current_experiment_id = config.experiment_id
        self.last_cycle_status = f"promoted {config.experiment_id}: {config.parameter_changes}"
        log_event(
            logger, logging.INFO, "evolution_experiment_promoted",
            component="learning", operation="evolution_cycle",
            outcome="SUCCESS", state=self.state,
            experiment_id=config.experiment_id,
            details=str(config.parameter_changes),
            recommendation="Promoted parameters are active on live paper strategies and under accuracy observation; degradation triggers automatic rollback.",
        )

    def _apply_live_params(self, params: dict[str, Any]) -> None:
        try:
            strategies = self.orch.intelligence.get_strategies()
        except Exception:
            logger.exception("Could not reach live strategies for evolution parameters")
            return
        for strategy in strategies:
            strategy.params = dict(params)

    # -------------------------------------------------------- observation

    def _observe_promotion(self) -> None:
        exp_id = self.current_experiment_id
        config = self.engine._experiments.get(exp_id) if exp_id else None
        if config is None or config.status != ExperimentStatus.ACCEPTED:
            self.state = "idle"
            self.current_experiment_id = None
            self.last_cycle_status = "observation slot lost; returning to idle"
            return

        samples, accuracy = self._labeled_accuracy(since=self._promoted_at)
        if samples < OBSERVATION_MIN_SAMPLES or self._promoted_accuracy is None:
            self.last_cycle_status = (
                f"observing {exp_id}: {samples}/{OBSERVATION_MIN_SAMPLES} labeled samples"
            )
            return

        if accuracy < self._promoted_accuracy - OBSERVATION_ACCURACY_DROP:
            promoted_accuracy = self._promoted_accuracy
            rolled_back = self.engine.rollback_experiment(exp_id)
            self._live_params = {}
            self._apply_live_params({})
            if rolled_back:
                self.experiments_rolled_back += 1
            self.state = "idle"
            self.current_experiment_id = None
            self._promoted_at = None
            self._promoted_accuracy = None
            self.last_cycle_status = (
                f"rolled back {exp_id}: post-promotion accuracy "
                f"{accuracy:.2f} vs {promoted_accuracy:.2f} at promotion"
                if rolled_back
                else f"rollback requested for {exp_id} but engine declined (not accepted)"
            )
            log_event(
                logger, logging.WARNING, "evolution_experiment_rolled_back",
                component="learning", operation="evolution_cycle",
                outcome="ROLLED_BACK", state=self.state,
                experiment_id=exp_id,
                details=f"accuracy_now={accuracy:.3f}; samples={samples}",
                recommendation="Live parameters restored to shipped defaults automatically.",
            )
        else:
            self.last_cycle_status = f"observing {exp_id}: accuracy {accuracy:.2f} stable"

    def _labeled_accuracy(self, since: Optional[datetime]) -> tuple[int, float]:
        """Accuracy over labeled predictions, optionally only after `since`."""
        try:
            preds = self.orch.repo.get_predictions_history(limit=2000)
        except Exception:
            logger.exception("Could not read prediction history for evolution observation")
            return 0, 0.0
        total = correct = 0
        for p in preds:
            if p.is_correct is None or p.created_at is None:
                continue
            created = p.created_at
            if created.tzinfo is None:
                created = created.replace(tzinfo=timezone.utc)
            if since is not None and created < since:
                continue
            total += 1
            if p.is_correct:
                correct += 1
        return total, (correct / total if total else 0.0)

    # ----------------------------------------------------------- persistence

    def _persist(self, experiment_id: str) -> None:
        config = self.engine._experiments.get(experiment_id)
        result = self.engine._results.get(experiment_id)
        if config is None:
            return
        try:
            self.registry_persistor.save_experiment(config, result)
        except Exception:
            logger.exception("Could not persist evolution experiment %s", experiment_id)

    # ---------------------------------------------------------------- status

    def status_summary(self) -> dict[str, Any]:
        return {
            "state": self.state,
            "last_cycle_status": self.last_cycle_status,
            "current_experiment_id": self.current_experiment_id,
            "live_parameters": dict(self._live_params),
            "generated": self.experiments_generated,
            "promoted": self.experiments_promoted,
            "rejected": self.experiments_rejected,
            "rolled_back": self.experiments_rolled_back,
        }
