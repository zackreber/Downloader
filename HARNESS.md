# Downloader — Project Instructions for LocalHarness

## Project

Python 3.11+, Tkinter, yt-dlp, FFmpeg, pytest, Ruff, PyInstaller.

## Before every task

Read:
1. GEMINI.md
2. AGENT_STATE.md
3. REVIEW.md
4. Recent entries in WORKLOG.md

Use these files as the source of truth for project architecture, ownership, and current tasks.

## Development rules

- Respond in Russian.
- Inspect existing code before proposing or applying changes.
- Make the smallest change that fully fixes the issue.
- Keep responsibilities separated between app/core, app/ui, and app/config.py.
- Do not introduce circular imports.
- Add regression tests for bug fixes.
- Never claim tests passed unless they were actually executed.
- Never rewrite unrelated project modules.

## Forbidden paths

Never scan or modify:
- build/
- dist/
- .idea/
- .aiforopenide/
- Binary files and archives.

## Git rules

- Never commit directly to main.
- Use a dedicated fix/ or feat/ branch.
- Never push, merge, or create tags without explicit permission.
- Review git diff before handing off changes.

## Quality gate

Run:

    ruff check --fix .
    ruff format .
    ruff check .
    pytest -q

Also check the PyInstaller release build when packaging-related files are changed.

## Handoff

After implementation:
- Update AGENT_STATE.md.
- Add 3–6 lines to WORKLOG.md.
- Keep unresolved tasks explicit.
- Report changed files, test results, and remaining risks.