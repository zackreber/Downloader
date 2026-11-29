"""Pure command builders; arguments never pass through a shell."""

from __future__ import annotations

import sys
from pathlib import Path

from media_downloader.binaries import Binaries
from media_downloader.models import DownloadOptions, Job, Mode, safe_filename
from media_downloader.recovery import TransferProfile, is_youtube_url
from media_downloader.services import extractor_args

PROGRESS_PREFIX = "VD_PROGRESS:"


FILE_PREFIX = "VD_FILE:"


SELECTION_PREFIX = "VD_SELECTION:"


SELECTION_TEMPLATE = (
    'before_dl:VD_SELECTION:{"format":%(format_id)j,"height":%(height)j,'
    '"audio_codec":%(acodec)j,"channels":%(audio_channels)j}'
)


PROGRESS_TEMPLATE = (
    'download:VD_PROGRESS:{"downloaded":%(progress.downloaded_bytes)j,'
    '"total":%(progress.total_bytes)j,"estimate":%(progress.total_bytes_estimate)j,'
    '"speed":%(progress.speed)j,"eta":%(progress.eta)j,"status":%(progress.status)j}'
)


def worker_command() -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable, "--yt-dlp-worker"]
    return [sys.executable, "-m", "yt_dlp"]


def common_args(binaries: Binaries, *, retries: int = 5) -> list[str]:
    args = [
        "--ignore-config",
        "--no-plugin-dirs",
        "--encoding",
        "utf-8",
        "--output-na-placeholder",
        "null",
        "--color",
        "never",
        "--socket-timeout",
        "20",
        "--retries",
        str(retries),
        "--fragment-retries",
        "5",
        "--extractor-retries",
        "3",
        "--windows-filenames",
        "--trim-filenames",
        "180",
    ]
    if binaries.ffmpeg:
        args += ["--ffmpeg-location", str(binaries.ffmpeg)]
    if binaries.js_runtime:
        args += ["--js-runtimes", f"node:{binaries.js_runtime}"]
    return args


def format_selector(options: DownloadOptions, *, stereo: bool = False) -> str:
    # Direct media URLs often have no resolution/codec metadata. Keep them usable;
    # known resolutions still obey the cap, and transcoding enforces it with scale.
    height = f"[height<=?{options.height}]" if options.height else ""
    audio = (
        (
            "bestaudio[acodec=opus][audio_channels<=?2]/"
            "bestaudio[acodec^=mp4a][audio_channels<=?2]/bestaudio[audio_channels<=?2]"
        )
        if stereo
        else "bestaudio"
    )
    if options.mode == Mode.AUDIO:
        return f"{audio}/best"
    if options.mode == Mode.VIDEO:
        return f"bestvideo{height}/best{height}"
    if options.mode == Mode.PROGRESSIVE:
        return f"best[ext=mp4][vcodec!=?none][acodec!=?none]{height}"
    audio = f"({audio})" if stereo else audio
    return f"bestvideo{height}+{audio}/best{height}"


def output_template(options: DownloadOptions) -> str:
    custom = safe_filename(options.custom_name)
    name = custom.replace("%", "%%") if custom else "%(title).100s"
    quality = f"{options.height}p" if options.height else "best"
    suffix = f"{options.bitrate}k" if options.mode == Mode.AUDIO else quality
    return f"{name} [%(id)s] {options.mode.value}-{suffix}.%(ext)s"


def build_download_command(
    job: Job,
    binaries: Binaries,
    destination: Path,
    profile: TransferProfile = TransferProfile.DEFAULT,
) -> list[str]:
    options = job.options
    args = worker_command() + common_args(binaries, retries=2 if is_youtube_url(job.url) else 5)
    args += extractor_args(job.url)
    args += [
        "--newline",
        "--progress",
        "--progress-delta",
        "0.25",
        "--no-simulate",
        "--no-overwrites",
        "--continue" if profile == TransferProfile.DEFAULT else "--no-continue",
        "--http-chunk-size",
        "5M" if profile in {TransferProfile.DEFAULT, TransferProfile.SINGLE_CONNECTION} else "1M",
        "--concurrent-fragments",
        "4",
        "--abort-on-unavailable-fragments",
        "--progress-template",
        PROGRESS_TEMPLATE,
        "--progress-template",
        'postprocess:VD_PROGRESS:{"stage":"processing"}',
        "--print",
        f"after_move:{FILE_PREFIX}%(filepath)j",
        "--print",
        SELECTION_TEMPLATE,
        "--yes-playlist" if options.playlist else "--no-playlist",
        "--paths",
        str(destination),
        "--output",
        output_template(options),
    ]
    if options.mode == Mode.THUMBNAIL:
        args += [
            "--skip-download",
            "--write-thumbnail",
            "--ignore-no-formats-error",
            "--print",
            "after_video:VD_THUMB:%(thumbnails)j",
        ]
    else:
        args += ["--format", format_selector(options, stereo=profile == TransferProfile.STEREO)]
    if options.mode == Mode.AUDIO:
        args += [
            "--extract-audio",
            "--audio-format",
            "mp3",
            "--audio-quality",
            f"{options.bitrate}K",
        ]
    elif options.mode in {Mode.ORIGINAL, Mode.MP4, Mode.MKV}:
        args += ["--merge-output-format", "mkv", "--remux-video", "mkv"]
    use_aria2 = (
        options.aria2
        and profile == TransferProfile.DEFAULT
        or profile == TransferProfile.SINGLE_CONNECTION
    )
    if use_aria2 and binaries.aria2:
        # Only direct HTTP(S), never force an external downloader on HLS/DASH.
        args += [
            "--downloader",
            # yt-dlp groups HTTPS under the "http" key. "http,https:" is not
            # accepted and silently becomes an unusable default downloader name.
            f"http:{binaries.aria2}",
            "--downloader-args",
            (
                "aria2c:-x 1 -s 1 -k 1M --file-allocation=none --continue=false "
                "--max-tries=3 --retry-wait=1 --timeout=15 --connect-timeout=15"
            )
            if profile == TransferProfile.SINGLE_CONNECTION
            else (
                "aria2c:-x 8 -s 8 -k 1M --file-allocation=none "
                "--max-tries=3 --retry-wait=1 --timeout=15 --connect-timeout=15"
            ),
        ]
    if profile != TransferProfile.DEFAULT:
        args += ["--retry-sleep", "http:exp=1:5", "--retry-sleep", "fragment:exp=1:5"]
    if not options.playlist:
        args += ["--playlist-items", "1"]
    return args + ["--", job.url]


def encode_command(
    ffmpeg: Path, source: Path, target: Path, options: DownloadOptions, encoder: str
) -> list[str]:
    args = [str(ffmpeg), "-hide_banner", "-nostdin", "-n", "-i", str(source)]
    if options.mode == Mode.VIDEO:
        return args + [
            "-map",
            "0:v:0",
            "-c:v",
            "copy",
            "-an",
            "-progress",
            "pipe:1",
            "-nostats",
            str(target),
        ]
    args += ["-map", "0:v:0", "-map", "0:a:0?", "-c:v", encoder]
    crf = "18" if options.mode == Mode.MKV else "22"
    if encoder == "h264_nvenc":
        args += ["-preset", "p4", "-rc", "vbr", "-cq", crf, "-b:v", "0"]
    elif encoder == "h264_qsv":
        args += ["-preset", "fast", "-global_quality", crf]
    elif encoder == "h264_amf":
        args += ["-quality", "quality"]
    else:
        args += ["-preset", "slow" if options.mode == Mode.MKV else "medium", "-crf", crf]
    args += ["-pix_fmt", "yuv420p"]
    if options.height:
        args += ["-vf", f"scale=-2:trunc(min(ih\\,{options.height})/2)*2"]
    else:
        args += ["-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2"]
    args += ["-c:a", "libvorbis" if options.mode == Mode.MKV else "aac"]
    args += ["-b:a", f"{options.bitrate}k"]
    if options.mode == Mode.MP4:
        args += ["-movflags", "+faststart"]
    return args + ["-progress", "pipe:1", "-nostats", str(target)]
