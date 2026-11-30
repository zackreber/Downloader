# Code Review: `v1.0.1.13` — `CHANGES_REQUESTED`

## Scope and comparison

- Reviewed the `v1.0.1.13` tag snapshot and the merged change set from PR #3 (`feat/v1.0.1.13-refactor` -> `main`).
- A direct comparison of `v1.0.1.12...v1.0.1.13` reports divergent histories (4 commits ahead / 7 behind). Therefore, the PR #3 change set and tagged snapshot were used rather than treating the two tag refs as a linear history.
- The four-component tag is an intermediate tag under the project release policy; absence of a binary release for this tag is expected. The official three-component release trigger itself has a separate glob-pattern defect noted below.
- Review was static through the GitHub repository contents and PR metadata. The user subsequently supplied local quality-gate output; details are recorded below.

## Findings

- [ ] [@code2] **Security — TLS certificate verification is disabled.** In `app/core/engine.py`, `MediaDownloadEngine.build_ydl_opts()` sets `"nocheckcertificate": True`. This disables certificate validation for downloader network requests and permits man-in-the-middle interception or content substitution. Remove this option by default; if a narrowly scoped compatibility exception is genuinely required, make it explicit, opt-in, and documented rather than disabling verification globally.
- [ ] [@code2] **Version metadata is inconsistent.** `pyproject.toml` `[project].version` is still `1.0.1.12`, while `app/__init__.py:APP_VERSION` and the changelog identify `1.0.1.13`. Update package metadata and add a test/check that compares these version sources so packaging and displayed application versions cannot silently diverge.
- [ ] [@code1] **The save path check accepts regular files.** `app/ui/main_window.py:DownloaderApp.start_download()` and `app/core/engine.py:MediaDownloadEngine.download()` check `os.path.exists(save_path)` only. An existing file passes validation even though the downloader needs a directory, so the failure occurs later in yt-dlp. Require `os.path.isdir()` (and preferably verify writability) at the UI and core boundary; add tests for a file path and an unwritable directory.
- [ ] [@code2] **Configuration write failures are silently discarded.** `app/config.py:save_config()` catches every exception and executes `pass`. If the home directory is read-only, the disk is full, or the file cannot be opened, the UI behaves as if the selected directory was persisted although it was not. Return/report the failure (and log the cause without exposing sensitive data); add a test for an `OSError` path.
- [ ] [@code2] **The release tag filter uses regex syntax where GitHub expects glob syntax.** `.github/workflows/release.yml` uses `v[0-9]+.[0-9]+.[0-9]+`. GitHub Actions tag filters are globs, not regular expressions; `+` is literal, so ordinary tags such as `v1.2.3` do not match this pattern. Replace it with a valid glob matching the intended three-component release tags and verify the trigger with a representative tag. The current four-component intermediate tag is not expected to trigger a release, but this defect also blocks official releases.
- [ ] [@code1] **UI tests are not portable to non-Windows/headless runners.** `tests/ui/test_dialogs.py:test_success_dialog_open_folder()` unconditionally patches `os.startfile`, which is absent on POSIX, and `tests/ui/conftest.py:root` creates a real `tk.Tk()` instance that requires a display. Use a platform-neutral opener seam or platform-aware mocks, and configure a virtual display (or an explicit platform skip) for headless Linux test runs.
- [ ] [@architectMain] **There is no automated quality-gate workflow.** `.github/workflows/` contains only `release.yml`, which builds the Windows executable but does not run `ruff` or `pytest`. Add a PR/push CI workflow that runs formatting/lint checks and the test suite before merge; include the UI display/platform setup. The prior `WORKLOG.md` statement that checks passed is historical context, not a reproducible CI result for the tagged commit.

## Verified aspects / strengths

- Module responsibilities are separated cleanly across `app/config.py`, `app/core/`, and `app/ui/`; static inspection did not identify a circular import.
- The UI consumes core services through explicit imports and the worker layer, while the core engine returns a structured `DownloadResult` rather than manipulating widgets.
- Core tests use temporary paths/mocks; UI tests patch `load_config` and `save_config` in the `DownloaderApp` tests, avoiding writes to the real user configuration file.
- URL validation is centralized in `app/core/patterns.py`; downloads default to `noplaylist`, and the engine configures finite socket timeout/retry values.
- `APP_VERSION` and the changelog heading are aligned at `1.0.1.13`; the outstanding version mismatch is in package metadata.

## Quality-gate verification

The user supplied a screenshot of a local run from `A:\a\development\Downloader` on 2026-11-30:

- `ruff check --fix .` — **All checks passed!**
- `ruff format .` — **25 files left unchanged**
- `pytest -q` — **35 passed in 1.57s**

This is user-provided local verification evidence, not a GitHub Actions run. It confirms the current checkout passed the displayed commands; it does not resolve the open code-review findings above.

## Decision

**CHANGES_REQUESTED** — the local Ruff and pytest checks pass, but resolve the security, version metadata, path validation, persistence error handling, release trigger, and test/CI findings before treating the refactor as release-ready. No application source or test files were modified as part of this review.
