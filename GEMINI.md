# Project Guidelines & Regulations (GEMINI.md)

## Development Standards
- **Version Control & SemVer (Two-Tier Scheme):**
  - **Intermediate Fixes (`vX.Y.Z.N`):** For every bugfix or minor change, update `__version__` in `src/media_downloader/__init__.py` and the version in `pyproject.toml` (`downloader.APP_VERSION` re-exports it) by incrementing the fourth digit (e.g. `1.0.1.1` -> `1.0.1.2`), document changes in `CHANGELOG.md`, commit, create local tag `vX.Y.Z.N`, and push (`git push --follow-tags`). These tags do NOT trigger a GitHub release build.
  - **Official Releases (`vX.Y.Z`):** When explicitly instructed ("Сделай релиз" / "Выпусти релиз"), update `APP_VERSION` to the next 3-digit version (e.g. `1.0.2`), document in `CHANGELOG.md`, commit, tag `vX.Y.Z`, and push (`git push --follow-tags`). This automatically triggers the GitHub Actions workflow to build and publish the `.exe` release.
- **Standalone Portability & Assets:** The application must remain fully autonomous.
  - Mandatory build assets: `app_icon.ico` (executable file icon), `taskbar_icon.ico` (window and taskbar icon), `CHANGELOG.md` (release notes / What's New modal).
  - All binaries (`ffmpeg.exe`) and static assets (`taskbar_icon.ico`, `CHANGELOG.md`) must be bundled via PyInstaller (`--icon`, `--add-binary`, `--add-data`) and correctly resolved using `sys._MEIPASS` when frozen or local paths when running from source.
- **UI & UX Standards:** Native Tkinter widgets should be used for reliable keyboard shortcut support (`Ctrl+V`, `Ctrl+C`, `Ctrl+A`). Dialog windows (SuccessDialog, WhatNewDialog) must be precisely centered relative to the main application window on the same monitor. AppUserModelID (`ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID`) must be set for proper taskbar icon grouping.
- **Workflow Automation:** Automated GitHub Releases are triggered via strictly 3-digit tag push (`vX.Y.Z`) using GitHub Actions (`.github/workflows/release.yml`), incorporating auto-extracted Release Notes from `CHANGELOG.md`.


## Modular application
- Keep UI widgets, event presentation and editing support in `src/media_downloader/ui/`.
- Keep command builders, process management, persistence and queue control independent from Tk.
- Preserve service selection, silent-video/thumbnail/info modes and legacy launcher commands.
- Validate changes with `python -m ruff check .`, `python -m ruff format --check .` and `python -m pytest -q`.
- `build.ps1` uses `Downloader.spec`, bundles runtime tools/assets/notices and checks the actual EXE.
- `tests_frozen/` is opt-in after a build; default tests must run without an existing executable.
- A refactoring PR does not authorize merging or publishing an official release.
