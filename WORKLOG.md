# Worklog

## 2026-11-29 - @code2
- Deleted obsolete prototype `main.py`, created `pyproject.toml` with `ruff` and `pytest` settings.
- Implemented core backend modules: `app/__init__.py`, `app/config.py`, `app/core/patterns.py`, `app/core/engine.py`, `app/core/workers.py`.
- Added robust unit tests in `tests/core/` (`test_patterns.py`, `test_config.py`, `test_engine.py`, `test_workers.py`) covering URL validation, config, engine, and workers.
- Verified all 25 core unit tests pass successfully (`pytest tests/core -q`).

## 2026-11-30 - @code1
- Implemented UI modules: `app/ui/hotkeys.py`, `app/ui/dialogs.py`, `app/ui/main_window.py`.
- Updated root `downloader.py` as thin entry point with AppUserModelID.
- Added headless UI tests in `tests/ui/` (`test_hotkeys.py`, `test_dialogs.py`, `test_main_window.py`) and mocked config saves.
- Bumped version to `v1.0.1.13`, passed ruff and pytest quality gate.
- Addressed PR review feedback: mocked `save_config` across all UI tests, mocked `SuccessDialog`, removed duplication in `version_btn` creation, verified SIM105 compliance.