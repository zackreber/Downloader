# Architecture

The application retains Tkinter, yt-dlp, the legacy entry points and single-file
Windows releases. The previous `main.py` imported a nonexistent Qt worker;
both `python downloader.py` and `python main.py` now start the same application.

## Dependencies and responsibilities

- `models.py`, `services.py`: immutable job options, statuses, URL and service validation.
- `commands.py`: pure yt-dlp / FFmpeg argument builders. Subprocesses never use a shell.
- `process.py`: a child process tree, output streaming, pause/resume/cancel.
- `engine.py`, `recovery.py`: extraction/download, bounded transfer recovery, conversion
  and publishing actual final outputs. The engine has no Tk dependency.
- `controller.py`: one sequential worker and a separate information worker. Workers
  emit events through a thread-safe queue; only the UI thread changes the UI/models.
- `storage.py`, `settings.py`, `instance.py`: atomic JSON files, legacy directory
  migration, interrupted-job restoration and protection against concurrent app instances.
- `ui/views.py`, `layout.py`, `theme.py`: widgets and appearance.
- `ui/window.py`: user actions and application wiring.
- `ui/events.py`: presentation of worker events on the Tk thread.
- `ui/editing.py`, `dialogs.py`, `placement.py`: native editing, dialogs, OS actions and placement.

## Download lifecycle

Settings are copied into frozen `DownloadOptions` when links enter the queue.
Editing the form cannot change queued jobs. A worker runs yt-dlp in its own process;
frozen builds dispatch the same executable with `--yt-dlp-worker` before importing Tk.
Progress and final output paths use a JSON protocol instead of parsing colored percentages.

H.264 conversions and video-only extraction use a private workspace per job. Completed
playlist items are checkpointed. Final files are published without overwriting an existing
file. Failed/cancelled jobs preserve partial sources for retry. Closing the application
stops owned child trees and restores interrupted jobs as queued on the next launch;
downloads do not start automatically.

Aria2 is restricted to direct HTTP(S). It is never forced onto HLS/DASH. Recovery is
bounded and only handles transfer errors, not HTTP 401/403/404 or unsupported formats.
A final YouTube audio fallback is explicitly announced and can use stereo while keeping
the video resolution. TLS verification stays enabled. Node.js and yt-dlp-ejs support
YouTube JavaScript challenges when a supported Node runtime is available.

## Compatibility

The features from `v1.0.0` and `v1.0.1.12` remain available, including service selection,
information-only extraction, playlist opt-in, custom names, MP3, silent video,
thumbnail download, release notes and Explorer file selection. Resolution selection is
now independent of the processing mode. The old settings file is read for `save_dir`
without modifying it; the new queue and settings live in a separate application directory.

`downloader.py` exposes `APP_VERSION` for compatibility. Its value comes from
`media_downloader.__version__`; update that value and `pyproject.toml` together.
Four-part tags remain intermediate versions. Only explicit three-part version tags
trigger the existing release workflow. A PR does not publish an official release.
