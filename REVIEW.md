# Code Review: `v1.0.1.13` — `CHANGES_REQUESTED`

## Scope and comparison

- Reviewed the `v1.0.1.13` tag snapshot and merged PR #3 change set.
- The direct tag comparison is divergent (4 commits ahead / 7 behind); PR #3 and the tag snapshot were reviewed as separate refs.
- User-supplied local quality-gate screenshot from 2026-11-30 confirms Ruff passed, formatter left 25 files unchanged, and pytest reported 35 passed in 1.57s.
- Follow-up fixes for the findings below are being delivered in PR #6 (`fix/v1.0.1.14-platform-download-ui`).

## Findings and follow-up status

- [x] [@code2] **TLS verification disabled** — removed `nocheckcertificate` from `app/core/engine.py`; yt-dlp now uses normal certificate validation.
- [x] [@code2] **Package version mismatch** — `pyproject.toml` and `app/__init__.py` are now both `1.0.2.1`.
- [x] [@code1] **Save path accepted regular files** — both UI and engine now require an existing directory; regression tests added.
- [ ] [@code2] **Configuration write failures silently discarded** — `app/config.py:save_config()` still catches and suppresses all exceptions; report the failure and test an `OSError`.
- [x] [@code2] **Release tag filter used regex-like syntax** — changed to GitHub glob patterns for three-component tags and excluded four-component intermediate tags.
- [ ] [@code1] **UI tests not portable to non-Windows/headless runners** — current quality workflow uses Windows; make the tests platform-neutral before adding Linux GUI runners.
- [x] [@architectMain] **No automated quality gate** — added `.github/workflows/checks.yml` to run Ruff and pytest on PRs and relevant pushes.

## New bug-report follow-up

- [x] [@code2] Add `yt-dlp-threads` 0.2.0 for public Threads video/share URLs; package namespace plugin in PyInstaller.
- [x] [@code2] Raise the yt-dlp minimum to `2026.11.23` and remove stale Chrome 120 User-Agent / Google Referer overrides.
- [x] [@code2] Resolve the final postprocessed filepath before falling back to intermediate requested-download paths.
- [x] [@code1] Center the main window on startup.
- [x] [@code1] Reveal only an existing final file using `explorer.exe /select,`.
- [x] [@code2] Add clear X/Twitter HTTP 403 guidance without silently reading browser cookies.
- [ ] [@code2] Live-test the supplied Threads share URL and X post on Windows; a remaining X 403 may require explicit opt-in browser cookies or reflect X guest-access restrictions.
- [ ] [@architectMain] Verify PR #6 CI and inspect the standalone EXE build before merge.

## Verified aspects / strengths

- Module responsibilities are separated across `app/config.py`, `app/core/`, and `app/ui/`; static inspection did not identify a circular import.
- The UI consumes core services through explicit imports and the worker layer; the core engine returns structured `DownloadResult` values.
- Tests use mocks and temporary paths; the app tests avoid writing to the real user configuration file.
- URL validation is centralized in `app/core/patterns.py`; downloads default to `noplaylist`.

## Decision

**CHANGES_REQUESTED** until the remaining configuration-error handling and Windows live-validation tasks are complete. PR #6 has automated CI running; its final results and a packaged EXE smoke test must be reviewed before merge.
