# Agent State & Handoff (MAX 120 LINES)

- **Current Tag:** `v1.0.1.13`
- **Current fix branch:** `fix/v1.0.1.14-platform-download-ui`
- **Target milestone:** `v1.0.2.1`
- **Related earlier PR:** #1 is an independent large refactor PR and remains open; this fix branch is based on `main`, not that PR.
- **Review documentation:** PR #4 merged; its previous findings remain tracked in `REVIEW.md`.
- **Current task:** fix Threads extraction, improve Twitter/X 403 diagnostics, report the actual postprocessed output path, and center the main window.
- **Validation status:** Source edits and regression tests are committed to this branch; local Ruff/pytest and frozen EXE build have not yet been executed in this environment.

## Root-cause analysis

1. **Threads share URLs:** the built-in yt-dlp extractor does not currently handle Threads. The supplied `/share/<code>` URL is accepted by app-side URL validation but fails inside yt-dlp. Add the maintained `yt-dlp-threads` extractor plugin; its upstream v0.2.0 supports `threads.com` / `threads.net`, share redirects, and public video posts. Private/login-gated and non-video posts remain unsupported.
2. **Twitter/X 403:** the current engine pins no recent yt-dlp minimum and overrides its User-Agent/Referer with Chrome 120/Google headers. Upgrade yt-dlp and remove stale browser-header overrides. If X still returns 403, report that X may require account cookies or deny guest access; do not silently extract or store browser credentials.
3. **Wrong file selected:** the postprocessor hook currently saves `info_dict['_filename']` as a fallback. That may be an intermediate source filename rather than the final merged MP4. Prefer final `info['filepath']`, then hook filepath, requested-download filepath, and finally `prepare_filename()`; prefer an existing file.
4. **Main window placement:** `DownloaderApp.__init__()` sets a fixed geometry but never calculates screen coordinates. Add screen-center placement after geometry has been applied.
5. **Save path guard:** reject regular files, not only nonexistent paths, in both UI and engine boundaries.

## Task checklist

- [x] [`@code2`] Update yt-dlp dependency floor and add the Threads extractor plugin dependency.
- [x] [`@code2`] Remove stale User-Agent/Referer overrides and preserve TLS certificate verification defaults.
- [x] [`@code2`] Prefer the final postprocessed filepath and add an actionable X HTTP 403 message.
- [x] [`@code1`] Center the main window and validate that the selected save path is a directory.
- [x] [`@code1`] Require the Explorer selection action to target an existing final file.
- [x] [`@code2`] Add regression tests for Threads URL matching, final file selection, 403 guidance, save-path validation, and UI placement.
- [x] [`@architectMain`] Bundle the Threads plugin into the PyInstaller build and add a PR quality-gate workflow.
- [ ] [`@architectMain`] Verify CI results and inspect the standalone EXE build before merge.
- [ ] [`@code1`] Live-test public Threads share links, YouTube final-file reveal, and centered startup on Windows.
- [ ] [`@code2`] Live-test X public posts; if X still returns 403, implement an explicit opt-in browser-cookie setting only after user-facing consent and tests.
- [ ] [`@code2`] Address the remaining prior review item: report configuration write failures from `app/config.py:save_config()`.
- [ ] [`@code1`] Make `tests/ui/test_dialogs.py` and `tests/ui/conftest.py` portable to non-Windows/headless runners if Linux CI is added.

## Next Action Prompt

1. Check PR CI for Ruff and pytest. Fix failures on this branch; do not merge while checks are red.
2. On Windows, install from `requirements.txt`, launch `downloader.py`, and test the supplied public Threads share link. Confirm that the plugin is loaded in the packaged EXE as well as source mode.
3. Download a YouTube video with postprocessing and verify that `downloaded_file` points to the final existing MP4, then click «Показать файл» and confirm Explorer selects that exact file.
4. Confirm main-window center placement on a 1920×1080 display and on a smaller display.
5. Retry a public X post. A remaining 403 is an upstream access/authentication limitation; do not claim it is fixed without a successful live test. Record whether browser cookies are required and propose explicit opt-in rather than silently using credentials.
6. Run `ruff check --fix . && ruff format . && ruff check . && pytest -q`; build the PyInstaller EXE using the release workflow and record actual results. Keep the change on this fix branch until the user merges its PR.
