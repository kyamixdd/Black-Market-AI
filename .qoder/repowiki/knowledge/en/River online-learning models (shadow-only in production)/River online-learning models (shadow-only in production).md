---
kind: external_dependency
name: River online-learning models (shadow-only in production)
slug: river
category: external_dependency
category_hints:
    - framework_behavior
scope:
    - '**'
source_files:
    - learning/model_lifecycle.py
    - learning/predictor.py
    - learning/live_service.py
    - config.py
---

### River
- Role: Online/streaming ML library used for the live predictor and model lifecycle under `learning/model_lifecycle.py`, `learning/predictor.py`, `learning/live_service.py`, etc. Models are persisted as `.pkl` files under `models/` (e.g. `river_live.pkl`).
- Framework behavior: River models are trained incrementally via `learn_one`/`predict_one`; they are NOT promoted into the live decision path until they pass walk-forward validation and the promotion gate. In production the River model remains shadow-only — unvalidated models cannot drive paper-trading decisions.
- Constraint: `MODEL_VALIDATION_REQUIRED=True` is the default in `config.py`; the live predictor checks `active_trained_model_unavailable` before accepting any trade entry.
- Verify exact River estimator classes and `learn_one`/`predict_one` signatures against the River documentation.