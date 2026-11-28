# Project Guidelines & Regulations (GEMINI.md)

## Development Standards
- **Version Control & SemVer:** Always follow Semantic Versioning (`MAJOR.MINOR.PATCH`). Update `APP_VERSION` in `downloader.py` and document all updates in `CHANGELOG.md` for every release.
- **Standalone Portability:** The application must remain fully autonomous. FFmpeg binaries and static assets (`CHANGELOG.md`) must be bundled via PyInstaller (`--add-binary`, `--add-data`) and correctly resolved using `sys._MEIPASS` when frozen or local paths when running from source.
- **UI & UX Standards:** Native Tkinter widgets should be used for reliable keyboard shortcut support (`Ctrl+V`, `Ctrl+C`, `Ctrl+A`). Dialog windows (such as SuccessDialog and WhatNewDialog) must be precisely centered relative to the main application window on the same monitor.
- **Workflow Automation:** Automated GitHub Releases are triggered via tag push (`v*`) using GitHub Actions (`.github/workflows/release.yml`).
