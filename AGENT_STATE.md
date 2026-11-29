- **Active Branch:** `feat/v1.0.1.13-refactor`
- **Active PR:** Created for `feat/v1.0.1.13-refactor` -> `main`

# Agent State & Handoff (MAX 120 LINES)

- **Current Tag:** `v1.0.1.12`
- **Target Tag:** `v1.0.1.13` (Architecture Refactoring + Ruff + Pytest + UI Refactor)
- **Active Stage:** Stage 3 — PR Review & Fixes (`@code1` / `@architectMain`)
- **Review Status (`REVIEW.md`):** All findings addressed and checked off in `REVIEW.md`.

## Architectural Decisions (Approved)
1. Delete dead legacy file `main.py` (unused PyQt6 prototype).
2. **Remove "Режим обработки" (`mode_combo`)** completely — it was a no-op/broken UI element. Keep "Вариант скачивания" (`option_combo`) and enforce `noplaylist: True` by default.
3. Keep root `downloader.py` as a thin entry point so `.github/workflows/release.yml` PyInstaller build works unchanged.
4. `resource_path()` in `app/config.py` MUST use `Path(sys._MEIPASS)` when frozen and `Path(__file__).resolve().parent.parent` in dev mode.

## Module Contracts (`@code2` exports → `@code1` consumes)
- `app/__init__.py`: `APP_VERSION: str` (`"1.0.1.13"`)
- `app/config.py`: `CONFIG_FILE`, `resource_path`, `get_ffmpeg_dir`, `load_config`, `save_config`, `parse_changelog`
- `app/core/patterns.py`: `SERVICES`, `CHANGELOG_VERSION_RE`, `SERVICE_URL_PATTERNS`, `validate_url`
- `app/core/engine.py`: `DOWNLOAD_OPTIONS`, `DownloadResult`, `MediaDownloadEngine`
- `app/core/workers.py`: `start_download_thread`
- `app/ui/hotkeys.py`: `bind_entry_shortcuts`
- `app/ui/dialogs.py`: `WhatNewDialog`, `SuccessDialog`
- `app/ui/main_window.py`: `DownloaderApp`

## Task Checklist
- [x] `[@code2]` Delete `main.py`, create `pyproject.toml` (`ruff` + `pytest`), create `WORKLOG.md` & `REVIEW.md`.
- [x] `[@code2]` Implement `app/__init__.py`, `app/config.py`, `app/core/patterns.py`, `app/core/engine.py`, `app/core/workers.py`.
- [x] `[@code2]` Add unit tests in `tests/core/` and pass `ruff` + `pytest tests/core`.
- [x] `[@code1]` Implement `app/ui/hotkeys.py`, `app/ui/dialogs.py`, `app/ui/main_window.py`.
- [x] `[@code1]` Convert root `downloader.py` to thin entry point, add UI tests in `tests/ui/` with mocked config saves.
- [x] `[@code1]` Pass full `ruff` + `pytest`, bump to `v1.0.1.13`, commit, push branch `feat/v1.0.1.13-refactor`, and open PR.
- [x] `[@architectMain]` Review PR diff, address review feedback (`REVIEW.md` items resolved: `save_config` mocked, `SuccessDialog` mocked, `version_btn` duplication removed, `SIM105` verified).

## Next Action Prompt
**Assigned Agent:** User / `@architectMain`
1. Run final quality check: `ruff check --fix . && ruff format . && ruff check . && pytest -q`.
2. Once verified, merge PR into `main`.
3. Switch to `main`, pull latest changes, create official release tag `v1.0.1.13` (`git tag v1.0.1.13`), and push tag (`git push origin v1.0.1.13`) to trigger release workflow.
