"""Tests for the continuous strategy evolution service and engine additions."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

from market.candle_manager import CandleManager
from learning.evolution_service import OBSERVATION_MIN_SAMPLES, TUNABLE_KEYS, StrategyEvolutionService
from learning.strategy_evolution import (
    EVOLUTION_SPACE,
    ExperimentResult,
    ExperimentStatus,
    ExperimentType,
    StrategyEvolutionEngine,
)


def _make_orchestrator():
    strategies = [SimpleNamespace(params={}) for _ in range(3)]
    repo = MagicMock()
    repo.get_predictions_history.return_value = []
    return SimpleNamespace(
        repo=repo,
        candle_manager=CandleManager(),
        intelligence=SimpleNamespace(get_strategies=lambda: strategies),
        _running=False,
        strategies=strategies,
    )


def _make_service():
    orch = _make_orchestrator()
    service = StrategyEvolutionService(orch)
    service._persist = lambda experiment_id: None  # avoid DB in unit tests
    return orch, service


def _fake_backtest_result(trades=80, sharpe=1.5, win_rate=0.55, dd_pct=5.0, total_return=50.0, oos_sharpe=0.9):
    return SimpleNamespace(
        metrics={
            "total_trades": trades,
            "total_return": total_return,
            "win_rate": win_rate,
            "profit_factor": 1.8,
        },
        max_drawdown=dd_pct,
        max_drawdown_pct=dd_pct,
        sharpe_ratio=sharpe,
        sortino_ratio=sharpe,
        calmar_ratio=sharpe,
        by_strategy={},
        by_market={},
        by_regime={},
        out_of_sample={"sharpe": oos_sharpe},
    )


class _RecordingBacktester:
    """Minimal backtester double for the engine: returns queued results in order."""

    def __init__(self, results):
        self._results = list(results)
        self.configs = []
        self.param_snapshots = []
        self.strategies = {"momentum": SimpleNamespace(params={})}

    def set_strategy_params(self, params):
        self.param_snapshots.append(None if params is None else dict(params))
        self.strategies["momentum"].params = dict(params or {})

    def run_backtest(self, config):
        self.configs.append(config)
        return self._results.pop(0)


class TestSampling:
    def test_tunable_keys_are_scalar_evolution_space_entries(self):
        for key in TUNABLE_KEYS:
            space = EVOLUTION_SPACE[key]
            assert isinstance(space, dict)
            assert "min" in space and "max" in space and "step" in space

    def test_sample_changes_stay_within_evolution_space(self):
        _, service = _make_service()
        for _ in range(50):
            changes = service._sample_changes()
            assert changes, "sampler must produce candidates"
            for key, value in changes.items():
                assert key in TUNABLE_KEYS
                space = EVOLUTION_SPACE[key]
                assert space["min"] <= value <= space["max"]


class TestEngineWindowAndShadowOverrides:
    def test_run_backtest_lookback_window_is_recent(self):
        exp_result = _fake_backtest_result()
        base_result = _fake_backtest_result(trades=80, sharpe=1.0, win_rate=0.5, dd_pct=5.0, oos_sharpe=0.6)
        fake_bt = _RecordingBacktester([exp_result, base_result])
        engine = StrategyEvolutionEngine(MagicMock(), fake_bt)
        exp = engine.generate_experiment(
            ExperimentType.PARAMETER_TUNING, "t", "t", {"rsi_period": 10}
        )
        engine.run_backtest(exp.experiment_id, lookback_days=14)

        now = datetime.now(timezone.utc)
        for cfg in fake_bt.configs:
            assert abs((cfg.end_date - now).total_seconds()) < 600
            assert abs((cfg.start_date - (now - timedelta(days=14))).total_seconds()) < 600
            assert cfg.holdout_start is not None and cfg.holdout_start > cfg.start_date

    def test_run_backtest_default_window_unchanged(self):
        fake_bt = _RecordingBacktester([_fake_backtest_result(), _fake_backtest_result()])
        engine = StrategyEvolutionEngine(MagicMock(), fake_bt)
        exp = engine.generate_experiment(
            ExperimentType.PARAMETER_TUNING, "t", "t", {"rsi_period": 10}
        )
        engine.run_backtest(exp.experiment_id)
        assert fake_bt.configs[0].start_date == datetime(2024, 1, 1, tzinfo=timezone.utc)
        assert fake_bt.configs[0].end_date == datetime(2024, 6, 30, tzinfo=timezone.utc)

    def test_evaluate_shadow_test_accepts_provided_evidence_and_promotes(self):
        fake_bt = _RecordingBacktester([
            _fake_backtest_result(),
            _fake_backtest_result(sharpe=1.0, win_rate=0.5),
        ])
        engine = StrategyEvolutionEngine(MagicMock(), fake_bt)
        exp = engine.generate_experiment(
            ExperimentType.PARAMETER_TUNING, "t", "t", {"rsi_period": 10}
        )
        engine.run_backtest(exp.experiment_id, lookback_days=14)
        engine.start_shadow_test(exp.experiment_id)
        assert exp.status == ExperimentStatus.SHADOW_TESTING

        shadow_perf = {"total_trades": 40, "total_pnl": 60.0, "win_rate": 0.6,
                       "max_drawdown_pct": 4.0, "sharpe_ratio": 1.2}
        baseline_perf = {"total_trades": 40, "total_pnl": 50.0, "win_rate": 0.55,
                         "max_drawdown_pct": 5.0, "sharpe_ratio": 1.0}
        result = engine.evaluate_shadow_test(
            exp.experiment_id, days_completed=7,
            shadow_perf=shadow_perf, baseline_perf=baseline_perf,
        )
        assert result.accepted is True
        assert exp.status == ExperimentStatus.ACCEPTED
        # Promotion routed through _apply_changes into the nested baseline
        assert engine._baseline_configs["rsi"]["period"] == 10
        assert "rsi_period" not in engine._baseline_configs
        # Provided evidence preserved, not overwritten by simulator lookup
        assert result.shadow_result["total_trades"] == 40
        assert result.shadow_result["days"] == 7


class TestServiceStateMachine:
    def test_start_experiment_waits_when_history_insufficient(self):
        _, service = _make_service()

        def _raise(*args, **kwargs):
            raise ValueError("Backtest aborted: no symbol/market/timeframe series covers...")

        service.engine.run_backtest = _raise
        service._start_experiment()
        assert service.state == "waiting_for_history"
        assert "insufficient" in service.last_cycle_status or "Backtest aborted" in service.last_cycle_status

    def test_full_cycle_promotes_and_applies_live_params(self):
        orch, service = _make_service()
        exp = service.engine.generate_experiment(
            ExperimentType.PARAMETER_TUNING, "t", "t", {"rsi_period": 10}
        )
        exp.status = ExperimentStatus.SHADOW_TESTING
        service.engine._active_shadow_experiment = exp.experiment_id
        service.engine._results[exp.experiment_id] = ExperimentResult(
            experiment_id=exp.experiment_id, comparison={}
        )
        service.current_experiment_id = exp.experiment_id
        service.state = "shadow_testing"
        service._shadow_started_at = datetime.now(timezone.utc) - timedelta(days=8)
        good = {"total_trades": 60, "total_pnl": 80.0, "win_rate": 0.6,
                "max_drawdown_pct": 4.0, "sharpe_ratio": 1.4}
        service._window_perf = lambda changes: good

        service._advance_shadow()

        assert service.state == "observing"
        assert service.experiments_promoted == 1
        # Engine promoted nested baseline...
        assert service.engine._baseline_configs["rsi"]["period"] == 10
        # ...and the loop pushed flat overrides onto the live strategies
        for strategy in orch.strategies:
            assert strategy.params == {"rsi_period": 10}

    def test_shadow_rejection_returns_to_idle(self):
        _, service = _make_service()
        exp = service.engine.generate_experiment(
            ExperimentType.PARAMETER_TUNING, "t", "t", {"rsi_period": 10}
        )
        exp.status = ExperimentStatus.SHADOW_TESTING
        service.engine._active_shadow_experiment = exp.experiment_id
        service.engine._results[exp.experiment_id] = ExperimentResult(
            experiment_id=exp.experiment_id, comparison={}
        )
        service.current_experiment_id = exp.experiment_id
        service.state = "shadow_testing"
        service._shadow_started_at = datetime.now(timezone.utc) - timedelta(days=8)
        bad = {"total_trades": 10, "total_pnl": -20.0, "win_rate": 0.3,
               "max_drawdown_pct": 9.0, "sharpe_ratio": -0.5}
        service._window_perf = lambda changes: bad

        service._advance_shadow()

        assert service.state == "idle"
        assert service.experiments_rejected == 1
        assert exp.status == ExperimentStatus.REJECTED

    def test_observation_rollback_restores_shipped_params(self):
        orch, service = _make_service()
        exp = service.engine.generate_experiment(
            ExperimentType.PARAMETER_TUNING, "t", "t", {"rsi_period": 10}
        )
        exp.status = ExperimentStatus.ACCEPTED
        service.engine._baseline_configs = service.engine._apply_changes(exp.parameter_changes)
        service.current_experiment_id = exp.experiment_id
        service.state = "observing"
        service._promoted_at = datetime.now(timezone.utc) - timedelta(days=2)
        service._promoted_accuracy = 0.90
        service._live_params = {"rsi_period": 10}
        service._apply_live_params(service._live_params)
        assert all(s.params == {"rsi_period": 10} for s in orch.strategies)

        # 100 labeled predictions after promotion, all wrong -> accuracy 0.0
        created = datetime.now(timezone.utc) - timedelta(hours=12)
        service.orch.repo.get_predictions_history.return_value = [
            SimpleNamespace(is_correct=False, created_at=created)
            for _ in range(OBSERVATION_MIN_SAMPLES)
        ]

        service._observe_promotion()

        assert service.state == "idle"
        assert service.experiments_rolled_back == 1
        assert service.engine._baseline_configs["rsi"]["period"] == 14  # shipped default
        for strategy in orch.strategies:
            assert strategy.params == {}
