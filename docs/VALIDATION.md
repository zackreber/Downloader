# Regression validation

The default test suite is offline: it does not require accounts, cookies or access
to YouTube, Instagram, Threads or Twitter. The media tests generate a short video,
serve it over local HTTP and invoke real yt-dlp, FFmpeg and Aria2 processes.

Checks cover:

- URL/service validation, including misleading URL substrings and foreign subdomains;
- bounded recovery, no retries for access errors, redaction of signed media URLs;
- actual downloader selection through the yt-dlp parser;
- interrupted HTTP bodies followed by successful single-connection Aria2 recovery,
  with byte-for-byte comparison against the complete source;
- all media modes, output codecs, real FFmpeg decoding, silent video and thumbnails;
- information-only extraction without downloaded files;
- playlist opt-in, retry after a partially converted playlist and GPU-to-CPU fallback;
- subprocess pause, resume and cancellation, including descendants;
- queue continuation after errors and duplicate submission prevention;
- atomic persistence, malformed entries, restored jobs, legacy directory migration;
- real Tk batch actions, immutable job settings, keyboard editing, window placement,
  changelog selection, safe Explorer arguments and orderly shutdown.

`tests_frozen/` is a separate suite run after building. It uses the actual executable
as the yt-dlp worker, including the truncated-HTTP recovery scenario. A separate
smoke check opens the packaged application's window with isolated settings and
closes only that process tree's window, verifying queue/settings persistence.

## Local result

Validated on Windows / Python 3.11 with yt-dlp 2026.11.23, Ruff 0.17.6 and
PyInstaller 6.22.3. The suite includes a compact-window regression for a 1024×768
desktop with taskbar space reserved. Ruff checks the application, tests, scripts
and PyInstaller spec.

The clean Windows CI run exposed Chocolatey's launcher being copied instead of
the portable Aria2 binary. Tool preparation now resolves the installed executable
and verifies it with `--version`; the resolver has dedicated regression tests.
GUI tests share one Tcl/Tk interpreter and create isolated application windows.

A separate live check downloaded a complete public YouTube video at a 720p limit
through Aria2: 47,973,160 bytes, 130.69 seconds, one automatic recovery. FFmpeg
successfully decoded the entire resulting file. The initial live attempt exposed
Aria2's `Got EOF from the server`, now covered by the recovery and timeout tests.
Live results depend on the network and do not replace the local regression suite.

Run `python -m ruff check .`, `python -m ruff format --check .` and `python -m pytest -q`.
On Windows, `build.ps1` also builds and checks the standalone executable.

Platform-specific live extraction is not implied by the local tests: private posts,
login requirements, geoblocking and changes in external websites can still prevent
a download. No live Instagram/Threads/Twitter account was used for this refactor.
