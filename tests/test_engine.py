from pathlib import Path

import pytest

from media_downloader.binaries import Binaries
from media_downloader.commands import (
    build_download_command,
    encode_command,
    format_selector,
    output_template,
)
from media_downloader.engine import DownloadEngine
from media_downloader.models import DownloadOptions, Job, Mode
from media_downloader.process import ProcessError, ProcessRunner


def test_quality_limit_applies_to_fallback_and_original_is_not_vp9_only(tmp_path):
    selector = format_selector(DownloadOptions(tmp_path, height=720))
    assert selector == "bestvideo[height<=?720]+bestaudio/best[height<=?720]"
    assert "vp9" not in selector
    selector = format_selector(DownloadOptions(tmp_path, mode=Mode.PROGRESSIVE, height=720))
    assert "[acodec!=?none]" in selector
    assert selector.endswith("[height<=?720]")
    assert "/best" not in selector


def test_custom_filename_is_literal_and_extension_is_chosen_by_engine(tmp_path):
    options = DownloadOptions(tmp_path, custom_name="%(title)s/hello")
    template = output_template(options)
    assert "%%(title)s_hello" in template
    assert template.endswith(".%(ext)s")
    assert ".mkv" not in template


def test_aria2_is_explicit_path_for_http_only_and_url_is_not_a_shell_command(tmp_path):
    url = "https://example.org/video?v=1&x=$(test)"
    job = Job(url, DownloadOptions(tmp_path, aria2=True))
    binary = tmp_path / "folder with spaces" / "aria2c.exe"
    args = build_download_command(job, Binaries(None, binary), tmp_path)
    assert args[-2:] == ["--", url]
    assert f"http:{binary}" in args
    assert "--no-overwrites" in args
    assert "--ignore-config" in args
    assert "--no-playlist" in args


@pytest.mark.parametrize("mode,audio", [(Mode.MP4, "aac"), (Mode.MKV, "libvorbis")])
def test_h264_encodes_explicitly_even_when_source_already_has_target_extension(
    tmp_path, mode, audio
):
    source = tmp_path / f"source.{mode.value}"
    options = DownloadOptions(tmp_path, mode=mode, gpu=False)
    args = encode_command(Path("ffmpeg.exe"), source, tmp_path / source.name, options, "libx264")
    assert args[args.index("-c:v") + 1] == "libx264"
    assert args[args.index("-c:a") + 1] == audio
    assert args[args.index("-pix_fmt") + 1] == "yuv420p"
    assert "-n" in args


def test_missing_ffmpeg_fails_before_any_download(tmp_path):
    engine = DownloadEngine(Binaries(None, None), lambda _: None)
    with pytest.raises(ProcessError, match="FFmpeg"):
        engine.run(Job("https://example.org/a", DownloadOptions(tmp_path)), ProcessRunner())
