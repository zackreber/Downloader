- **Active Branch:** `main`
- **Active Release:** `v1.0.2`

# Agent State & Handoff (MAX 120 LINES)

- **Current Tag:** `v1.0.2`
- **Target Tag:** `v1.0.2` (Consolidated release with modular architecture, UI enhancements, and full unit test coverage)
- **Active Stage:** Completed release `v1.0.2` merged to `main` and pushed with tag `v1.0.2`.

## Architectural Decisions (Approved)
1. Delete dead legacy file `main.py` (unused PyQt6 prototype).
2. Remove "Режим обработки" (`mode_combo`) completely. Keep "Вариант скачивания" (`option_combo`) and enforce `noplaylist: True` by default.
3. Keep root `downloader.py` as a thin entry point so PyInstaller build works unchanged.
4. `resource_path()` in `app/config.py` uses `Path(sys._MEIPASS)` when frozen and `Path(__file__).resolve().parent.parent` in dev mode.

## Module Contracts (`@code2` exports → `@code1` consumes)
- `app/__init__.py`: `APP_VERSION: str` (`"1.0.2"`)
- `app/config.py`: `CONFIG_FILE`, `resource_path`, `get_ffmpeg_dir`, `load_config`, `save_config`, `parse_changelog`
- `app/core/patterns.py`: `SERVICES`, `CHANGELOG_VERSION_RE`, `SERVICE_URL_PATTERNS`, `validate_url`
- `app/core/engine.py`: `DOWNLOAD_OPTIONS`, `DownloadResult`, `MediaDownloadEngine`
- `app/core/workers.py`: `start_download_thread`
- `app/ui/hotkeys.py`: `bind_entry_shortcuts`
- `app/ui/dialogs.py`: `WhatNewDialog`, `SuccessDialog`
- `app/ui/main_window.py`: `DownloaderApp`

## Task Checklist
- [x] Consolidate all changes into release `v1.0.2`, update `APP_VERSION` to `1.0.2`, update `CHANGELOG.md`.
- [x] Run quality gates (`ruff` and `pytest`) successfully.
- [x] Clean up intermediate local tags, commit, tag `v1.0.2`, merge PR into `main`, and push tag `v1.0.2` to GitHub.

## Next Action Prompt
**Assigned Agent:** User / Next Agent
1. Verify GitHub Actions build for tag `v1.0.2`.
2. Confirm GitHub Release `v1.0.2` is published with `.exe` asset and consolidated changelog.
