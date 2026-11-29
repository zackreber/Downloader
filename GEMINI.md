# Project Guidelines & Regulations (GEMINI.md)

## Token Efficiency & Restrictions
- **CRITICAL:** CATEGORICALLY DO NOT read or scan `build/`, `dist/`, `.idea/`, `.aiforopenide/`, nor binary files (`ffmpeg.exe`, `.ico`, `.png`, archives).
- Never load the full `WORKLOG.md` into context — only append 3–6 lines to the end.
- Always rely on `AGENT_STATE.md` (kept under 120 lines) as the single source of truth when starting a new chat session.
- Объединяй проверки в один вызов bash (ruff check --fix . && ruff format . && pytest -q), не запускай по 5 мелких bash-команд подряд и не перечитывай уже прочитанные файлы
- **File Writing:** NEVER create or edit Python/text files via bash/PowerShell commands (PowerShell breaks on angle brackets and quotes). ALWAYS use built-in file writing/editing tools (`write_file` / `replace`).
- **Creating New Files on Windows:** Before calling `write_file`/`edit` on a file that does not exist yet, first create the parent directory and empty file via PowerShell (`New-Item -ItemType Directory -Force` / `New-Item -ItemType File`), then fill its contents ONLY with the built-in file editing tool. Never write Python code via PowerShell strings.

## Architecture & Tech Stack
- **Language:** Python 3.11+
- **GUI Framework:** Native `tkinter` / `ttk` (`clam` theme)
- **Downloading Engine:** `yt-dlp` (socket timeout 30s, retries 10, `nocheckcertificate`, `noplaylist: True`)
- **Media Processing:** Bundled autonomous `ffmpeg.exe` (extracted via `imageio-ffmpeg` during CI build)
- **Quality Tools:** `ruff` (linter & formatter) and `pytest` (core & UI unit tests)
- **Packaging:** PyInstaller single-file (`--onefile --windowed`) launched from root `downloader.py` (see `.github/workflows/release.yml`)

## Project Layout & Ownership Zones
- **`@code2` (Core, Config, Tooling):**
  - `app/__init__.py` (`APP_VERSION`)
  - `app/config.py` (`~/.media_downloader_config.json`, `resource_path()`, `parse_changelog()`)
  - `app/core/patterns.py` (compiled `re.VERBOSE` URL & changelog patterns)
  - `app/core/engine.py` (`MediaDownloadEngine`, `yt-dlp` options, progress & postprocessor hooks)
  - `app/core/workers.py` (threaded download runner with callbacks)
  - `tests/core/` (core unit tests with mocked `yt-dlp`)
  - `pyproject.toml` (`ruff` and `pytest` config)
- **`@code1` (UI, Entrypoint, Releases):**
  - `app/ui/hotkeys.py` (layout-independent RU/EN hotkeys via `event.keycode`)
  - `app/ui/dialogs.py` (`WhatNewDialog`, `SuccessDialog` with `explorer /select`)
  - `app/ui/main_window.py` (`DownloaderApp`, ttk layout, log widget)
  - `tests/ui/` (headless Tkinter UI tests)
  - `downloader.py` (thin PyInstaller entry point with `AppUserModelID`)
  - `CHANGELOG.md`
- **`@architectMain` (Plan & Post-Tag Review):**
  - Plans architecture and module contracts in `AGENT_STATE.md`.
  - Runs mandatory code review after EVERY git tag (`git diff <prev_tag>..<curr_tag>`) and writes findings to `REVIEW.md` tagged with `[ ] [@code1]` / `[ ] [@code2]`.
  - Does NOT directly modify application code in `app/` or `downloader.py`.

## Mandatory Quality Gate (for @code1 and @code2)
Before ANY commit, tag, or handoff update, the coder MUST run and verify exit code `0`:
1. `ruff check --fix . && ruff format .`
2. `ruff check .` (0 issues)
3. `pytest -q` (all core and UI tests pass; all new and existing features must have unit test coverage)

## Session Memory & Handoff Protocol (CRITICAL)
To allow seamless work in fresh chat windows without re-explaining context:
1. **Start of session:** Read `GEMINI.md`, `AGENT_STATE.md`, and `REVIEW.md` (if present). Read ONLY the specific source files in your ownership zone.
2. **During work:** Make targeted edits; never rewrite unrelated modules.
3. **End of session (MANDATORY):**
   - Append a concise entry (3–6 lines: date, agent, tag/commit, changed files, `ruff`/`pytest` status) to `WORKLOG.md`.
   - Update `AGENT_STATE.md` (keep strictly under 120 lines): mark completed checkboxes `[x]`, update current status, and **rewrite & improve** the `## Next Action Prompt` section so the next fresh agent knows exact files, contracts, and steps without user intervention.
   - Print a clear summary of all performed actions and verification results directly in the chat.

## Git, Pull Requests & Release Standards
- **Protected Main Rule:** NEVER commit directly to `main`, NEVER run `git push origin main`, and NEVER push tags before the Pull Request is merged.
- **Branching per Version:** All work for a version is done in a dedicated branch: `feat/vX.Y.Z.N-short-name` (or `fix/vX.Y.Z.N-short-name`).
- **PR Workflow:**
  1. Coders commit verified changes (`ruff` + `pytest` pass) into the working branch and push it: `git push -u origin HEAD`.
  2. Open a Pull Request into `main` via `gh pr create --base main --fill` (if `gh` is installed) or print the branch name so the user opens the PR on GitHub.
  3. `@architectMain` reviews the PR diff (`git diff main..HEAD`) and writes findings to `REVIEW.md`. Coders push fixes to the SAME PR branch.
  4. **Tagging (ONLY after PR merge):** Once the user merges the PR into `main`, switch to `main`, run `git pull`, create the tag (`git tag vX.Y.Z.N` or `git tag vX.Y.Z`), and push only the tag (`git push origin vX.Y.Z.N`).
- **Two-Tier SemVer:**
  - `vX.Y.Z.N` — intermediate milestone tag after PR merge (does NOT trigger `.exe` build).
  - `vX.Y.Z` — official release tag after PR merge (triggers `.github/workflows/release.yml` to build `.exe` and publish GitHub Release).
