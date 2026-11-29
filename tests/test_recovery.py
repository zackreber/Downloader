from pathlib import Path

import pytest
import yt_dlp

from media_downloader.binaries import Binaries
from media_downloader.commands import (
    build_download_command,
    format_selector,
    worker_command,
)
from media_downloader.engine import DownloadEngine
from media_downloader.models import DownloadOptions, Job, Mode
from media_downloader.process import Cancelled, ProcessError, ProcessRunner
from media_downloader.recovery import (
    TransferProfile,
    is_youtube_url,
    recoverable_transfer_error,
    redact_media_urls,
    transfer_profiles,
)

TRUNCATED = "ERROR: [download] Got error: 1008 bytes read, 4040883 more expected"


@pytest.mark.parametrize(
    "message",
    [
        TRUNCATED,
        "Read timed out",
        "HTTP Error 503: Unavailable",
        "aria2c: errorCode=1 Got EOF from the server.",
        "Unexpected EOF",
    ],
)
def test_interrupted_transfers_are_recoverable(message):
    assert recoverable_transfer_error(ProcessError(message))


@pytest.mark.parametrize(
    "message",
    [
        "HTTP Error 403: Forbidden",
        "HTTP Error 401: Unauthorized",
        "HTTP Error 404: Missing",
        "Requested format is not available",
        "ffmpeg conversion failed",
        "Sign in to confirm your age",
    ],
)
def test_access_and_format_errors_are_not_retried(message):
    assert not recoverable_transfer_error(ProcessError(message))


def test_recovery_is_bounded_and_only_youtube_can_change_audio():
    assert transfer_profiles("https://youtu.be/example", Mode.ORIGINAL, True) == [
        TransferProfile.DEFAULT,
        TransferProfile.SINGLE_CONNECTION,
        TransferProfile.STEREO,
    ]
    assert transfer_profiles("https://example.org/video", Mode.ORIGINAL, False) == [
        TransferProfile.DEFAULT,
        TransferProfile.SMALL_CHUNKS,
    ]
    assert TransferProfile.STEREO not in transfer_profiles(
        "https://www.youtube.com/watch?v=test", Mode.PROGRESSIVE, True
    )
    assert not is_youtube_url("https://youtube.com.example.org/video")


def test_single_connection_keeps_formats_and_uses_real_binary_without_resuming_partial(tmp_path):
    job = Job("https://youtu.be/example", DownloadOptions(tmp_path, height=2160))
    binaries = Binaries(None, Path("tools/aria2c.exe"))
    primary = build_download_command(job, binaries, tmp_path)
    fallback = build_download_command(job, binaries, tmp_path, TransferProfile.SINGLE_CONNECTION)
    assert primary[primary.index("--format") + 1] == fallback[fallback.index("--format") + 1]
    assert f"http:{binaries.aria2}" in fallback
    parsed = yt_dlp.parse_options(fallback[len(worker_command()) :]).ydl_opts
    assert parsed["external_downloader"] == {"http": str(binaries.aria2)}
    assert "--no-overwrites" in fallback
    assert "--no-continue" in fallback
    options = fallback[fallback.index("--downloader-args") + 1]
    assert "-x 1 -s 1" in options
    assert "--continue=false" in options


def test_primary_aria2_has_bounded_timeouts_and_retries(tmp_path):
    job = Job("https://youtu.be/example", DownloadOptions(tmp_path, aria2=True))
    args = build_download_command(job, Binaries(None, Path("aria2c.exe")), tmp_path)
    options = args[args.index("--downloader-args") + 1]
    assert "--max-tries=3" in options
    assert "--timeout=15" in options
    assert "--connect-timeout=15" in options


def test_stereo_fallback_selects_same_video_at_requested_resolution(tmp_path):
    options = DownloadOptions(tmp_path, height=720)
    formats = [
        {
            "format_id": "251",
            "ext": "webm",
            "vcodec": "none",
            "acodec": "opus",
            "audio_channels": 2,
        },
        {
            "format_id": "258",
            "ext": "m4a",
            "vcodec": "none",
            "acodec": "mp4a.40.2",
            "audio_channels": 6,
        },
        {"format_id": "247", "ext": "webm", "vcodec": "vp9", "acodec": "none", "height": 720},
        {"format_id": "701", "ext": "mp4", "vcodec": "av01", "acodec": "none", "height": 2160},
    ]
    for item in formats:
        item["protocol"] = "https"
    with yt_dlp.YoutubeDL({"quiet": True}) as ydl:
        chosen = list(
            ydl.build_format_selector(format_selector(options, stereo=True))(
                {
                    "formats": formats,
                    "has_merged_format": False,
                    "incomplete_formats": False,
                }
            )
        )
    assert len(chosen) == 1
    assert chosen[0]["format_id"] == "247+251"


def test_recovery_uses_same_job_and_stops_as_soon_as_transfer_succeeds(tmp_path):
    engine = DownloadEngine(Binaries(None, Path("aria2c.exe")), lambda _: None)
    job = Job("https://youtu.be/example", DownloadOptions(tmp_path))
    commands = []

    class InterruptOnce(ProcessRunner):
        def run(self, command, on_line):
            commands.append(command)
            if len(commands) == 1:
                raise ProcessError(TRUNCATED)

    engine._download(job, tmp_path, InterruptOnce(), lambda _: None)
    assert len(commands) == 2
    assert all(command[-1] == job.url for command in commands)
    assert (
        commands[0][commands[0].index("--format") + 1]
        == (commands[1][commands[1].index("--format") + 1])
    )


def test_permanent_failure_does_not_start_another_transfer(tmp_path):
    engine = DownloadEngine(Binaries(None, None), lambda _: None)
    job = Job("https://youtu.be/example", DownloadOptions(tmp_path))
    commands = []

    class Forbidden(ProcessRunner):
        def run(self, command, on_line):
            commands.append(command)
            raise ProcessError("HTTP Error 403: Forbidden")

    with pytest.raises(ProcessError, match="403"):
        engine._download(job, tmp_path, Forbidden(), lambda _: None)
    assert len(commands) == 1


def test_cancel_during_failed_attempt_prevents_recovery(tmp_path):
    engine = DownloadEngine(Binaries(None, None), lambda _: None)
    job = Job("https://youtu.be/example", DownloadOptions(tmp_path))
    commands = []

    class CancelOnFailure(ProcessRunner):
        def run(self, command, on_line):
            commands.append(command)
            self.cancelled.set()
            raise ProcessError(TRUNCATED)

    with pytest.raises(Cancelled):
        engine._download(job, tmp_path, CancelOnFailure(), lambda _: None)
    assert len(commands) == 1


def test_repeated_transport_failure_exhausts_only_the_three_planned_profiles(tmp_path):
    engine = DownloadEngine(Binaries(None, None), lambda _: None)
    job = Job("https://youtu.be/example", DownloadOptions(tmp_path))
    commands = []

    class AlwaysInterrupted(ProcessRunner):
        def run(self, command, on_line):
            commands.append(command)
            raise ProcessError(TRUNCATED)

    with pytest.raises(ProcessError, match="more expected"):
        engine._download(job, tmp_path, AlwaysInterrupted(), lambda _: None)
    assert len(commands) == 3


def test_signed_media_urls_are_removed_from_logs():
    text = "ERROR https://rr1.googlevideo.com/videoplayback?ip=PRIVATE&sig=SECRET end"
    cleaned = redact_media_urls(text)
    assert "SECRET" not in cleaned and "PRIVATE" not in cleaned
    assert "ERROR" in cleaned and "end" in cleaned
