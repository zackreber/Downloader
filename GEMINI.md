# Project Guidelines & Regulations (GEMINI.md)

## Token Efficiency & Restrictions
- **CRITICAL:** CATEGORICALLY DO NOT read or scan `build/`, `dist/`, `.idea/`, `.aiforopenide/`, nor binary files (`ffmpeg.exe`, `.ico`, archives).

## Architecture & Tech Stack
- **Language:** Python 3.11+
- **GUI Framework:** Native `tkinter` / `ttk` (`clam` theme)
- **Downloading Engine:** `yt-dlp` with socket timeout (30s) and SSL verification bypass (`nocheckcertificate`)
- **Media Processing:** Bundled autonomous `ffmpeg.exe` (extracted via `imageio-ffmpeg` during build)
- **Packaging:** PyInstaller single-file (`--onefile --windowed`)

## Key Modules & Functions (`downloader.py`)
- `DownloaderApp`: Main application class managing UI layout, state, configuration persistence (`~/.media_downloader_config.json`), and worker threads.
- **Input Fields & Shortcuts:** Dedicated URL inputs for YouTube/Instagram, Threads, and Twitter (X). `bind_entry_shortcuts()` explicitly implements clipboard and selection hotkeys (`Ctrl+A`, `Ctrl+C`, `Ctrl+V`, `Ctrl+X`).
- **Modals:**
  - `WhatNewDialog`: Changelog viewer with dropdown version selector parsed from `CHANGELOG.md`.
  - `SuccessDialog`: Post-download completion dialog with "📁 Открыть папку" (`os.startfile`) action.
- **Path Resolution:** `resource_path()` handles assets correctly in both development mode and PyInstaller frozen execution (`sys._MEIPASS`).

## Build & Release Standards
- **Version Control & SemVer (Two-Tier Scheme):**
  - **Intermediate Fixes (`vX.Y.Z.N`):** Increment fourth digit in `APP_VERSION` (`downloader.py`) and `CHANGELOG.md`, commit, tag `vX.Y.Z.N`, push (`git push --follow-tags`). Does NOT trigger GitHub release build.
  - **Official Releases (`vX.Y.Z`):** Update 3-digit `APP_VERSION`, document in `CHANGELOG.md`, commit, tag `vX.Y.Z`, push. Triggers GitHub Actions workflow (`.github/workflows/release.yml`) to build `.exe` and publish release with notes extracted from `CHANGELOG.md`.
- **Mandatory Assets:** `app_icon.ico`, `taskbar_icon.ico`, `info_icon.ico`, `info_icon.png`, `CHANGELOG.md`. `AppUserModelID` configured for taskbar grouping.
