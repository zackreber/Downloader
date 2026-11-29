"""Real yt-dlp + FFmpeg over an isolated local HTTP server; no third-party site required."""

import functools
import shutil
import socket
import subprocess
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote

import pytest

from media_downloader.binaries import Binaries, hidden_process_options
from media_downloader.engine import DownloadEngine
from media_downloader.models import DownloadOptions, Job, Mode
from media_downloader.process import ProcessError, ProcessRunner

pytestmark = pytest.mark.integration


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


@pytest.fixture(scope="module")
def media_server(tmp_path_factory):
    binaries = Binaries.discover()
    assert binaries.ffmpeg, "Put ffmpeg in bin or PATH before running the media tests"
    root = tmp_path_factory.mktemp("media-source")
    source = root / "sample.mp4"
    subprocess.run(
        [
            str(binaries.ffmpeg),
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=192x108:rate=10",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:sample_rate=44100",
            "-t",
            "1",
            "-c:v",
            "mpeg4",
            "-q:v",
            "4",
            "-c:a",
            "aac",
            "-pix_fmt",
            "yuv420p",
            str(source),
        ],
        check=True,
        timeout=30,
        **hidden_process_options(),
    )
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(QuietHandler, directory=str(root))
    )
    shutil.copy2(source, root / "sample2.mp4")
    (root / "playlist.html").write_text(
        "<html><head><title>Local playlist</title></head><body>"
        '<video src="sample.mp4" controls></video>'
        '<video src="sample2.mp4" controls></video></body></html>',
        encoding="utf-8",
    )
    # A real generic extractor page with a locally served thumbnail.
    import base64

    (root / "cover.png").write_bytes(
        base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aB1sAAAAASUVORK5CYII="
        )
    )
    (root / "cover.html").write_text(
        '<html><head><title>Cover test</title><meta property="og:image" '
        'content="cover.png"></head><body><video src="sample.mp4" '
        'poster="cover.png" controls></video></body></html>',
        encoding="utf-8",
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}/sample.mp4", binaries
    server.shutdown()
    server.server_close()
    thread.join(5)


@pytest.mark.parametrize(
    "mode,extension,video,audio",
    [
        (Mode.PROGRESSIVE, ".mp4", "mpeg4", "aac"),
        (Mode.ORIGINAL, ".mkv", "mpeg4", "aac"),
        (Mode.MP4, ".mp4", "h264", "aac"),
        (Mode.MKV, ".mkv", "h264", "vorbis"),
        (Mode.AUDIO, ".mp3", None, "mp3"),
        (Mode.VIDEO, ".mkv", "mpeg4", None),
    ],
)
def test_real_download_and_processing(media_server, tmp_path, mode, extension, video, audio):
    url, binaries = media_server
    events = []
    # Unknown resolution in generic direct-media URLs is intentionally requested as "best".
    job = Job(url, DownloadOptions(tmp_path / "Результат", mode=mode, height=0, gpu=False))
    engine = DownloadEngine(binaries, events.append)
    outputs = engine.run(job, ProcessRunner())
    assert len(outputs) == 1
    output = Path(outputs[0])
    assert output.suffix == extension
    assert output.stat().st_size > 1000
    info = subprocess.run(
        [str(binaries.ffmpeg), "-hide_banner", "-i", str(output)],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
        **hidden_process_options(),
    )
    if audio:
        assert f"Audio: {audio}" in info.stderr
    else:
        assert "Audio:" not in info.stderr
    if video:
        assert f"Video: {video}" in info.stderr
    else:
        assert "Video:" not in info.stderr
    subprocess.run(
        [str(binaries.ffmpeg), "-v", "error", "-i", str(output), "-f", "null", "-"],
        check=True,
        capture_output=True,
        timeout=30,
        **hidden_process_options(),
    )
    assert any(event.kind == "progress" for event in events)
    downloads = [
        event.data for event in events if event.kind == "progress" and "downloaded" in event.data
    ]
    assert downloads, "Numeric download progress must be valid JSON even for missing values"
    assert any(data["downloaded"] > 0 for data in downloads)
    assert any("Выбран формат:" in event.data.get("message", "") for event in events)
    assert not (job.options.folder / ".vd-work" / job.id).exists()


def test_thumbnail_download_returns_actual_image_without_ffmpeg(media_server, tmp_path):
    url, _ = media_server
    job = Job(
        url.replace("sample.mp4", "cover.html"), DownloadOptions(tmp_path, mode=Mode.THUMBNAIL)
    )
    outputs = DownloadEngine(Binaries(None, None), lambda _: None).run(job, ProcessRunner())
    assert len(outputs) == 1
    assert Path(outputs[0]).read_bytes().startswith(b"\x89PNG")
    assert not list(tmp_path.glob("*.mp4"))


def test_information_only_does_not_download_any_media(media_server, tmp_path, monkeypatch):
    url, binaries = media_server
    monkeypatch.chdir(tmp_path)
    result = DownloadEngine(binaries, lambda _: None).inspect(url, ProcessRunner())
    assert result["title"]
    assert not list(tmp_path.iterdir())


def test_real_aria2_download_uses_full_path(media_server, tmp_path):
    url, binaries = media_server
    assert binaries.aria2, "Put aria2c in bin or PATH"
    options = DownloadOptions(tmp_path, mode=Mode.PROGRESSIVE, height=0, aria2=True)
    outputs = DownloadEngine(binaries, lambda _: None).run(Job(url, options), ProcessRunner())
    assert Path(outputs[0]).stat().st_size > 1000


def test_truncated_http_response_recovers_through_single_connection(media_server, tmp_path):
    _, binaries = media_server
    # Generate a complete media file using the already tested normal server.
    url, _ = media_server
    input_dir = tmp_path / "input"
    (original,) = DownloadEngine(binaries, lambda _: None).run(
        Job(url, DownloadOptions(input_dir, mode=Mode.PROGRESSIVE, height=0)), ProcessRunner()
    )
    contents = Path(original).read_bytes()
    truncated = []

    class TruncatingHandler(QuietHandler):
        def do_GET(self):
            # Native bounded Range requests fail mid-body. A complete single-connection
            # request succeeds, reproducing the transport distinction without an external site.
            bounded = self.headers.get("Range", "").partition("-")[2]
            if bounded:
                truncated.append(True)
                self.send_response(200)
                self.send_header("Content-Type", "video/mp4")
                self.send_header("Content-Length", str(len(contents)))
                self.end_headers()
                self.wfile.write(contents[:512])
                self.wfile.flush()
                self.connection.shutdown(socket.SHUT_RDWR)
                self.connection.close()
                return
            super().do_GET()

    server = ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(TruncatingHandler, directory=str(input_dir))
    )
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    events = []
    try:
        options = DownloadOptions(tmp_path / "output", mode=Mode.PROGRESSIVE, height=0)
        target_url = f"http://127.0.0.1:{server.server_port}/{quote(Path(original).name)}"
        outputs = DownloadEngine(binaries, events.append).run(
            Job(target_url, options), ProcessRunner()
        )
        assert truncated, "The first HTTP download must actually be interrupted"
        assert Path(outputs[0]).read_bytes() == contents
        assert sum(event.data.get("stage") == "recovering" for event in events) == 1
    finally:
        server.shutdown()
        server.server_close()
        worker.join(5)


def test_gpu_failure_retries_actual_encoding_on_cpu(media_server, tmp_path):
    url, binaries = media_server
    events = []
    engine = DownloadEngine(binaries, events.append)
    engine._encoder = "h264_deliberately_missing"
    options = DownloadOptions(tmp_path, mode=Mode.MP4, height=0, gpu=True)
    outputs = engine.run(Job(url, options), ProcessRunner())
    assert Path(outputs[0]).is_file()
    assert engine._encoder == "libx264"
    assert any("GPU не справился" in event.data.get("message", "") for event in events)


@pytest.mark.parametrize("playlist,count", [(False, 1), (True, 2)])
def test_playlist_requires_explicit_opt_in(media_server, tmp_path, playlist, count):
    url, binaries = media_server
    options = DownloadOptions(tmp_path, mode=Mode.MP4, height=0, gpu=False, playlist=playlist)
    outputs = DownloadEngine(binaries, lambda _: None).run(
        Job(url.replace("sample.mp4", "playlist.html"), options), ProcessRunner()
    )
    assert len(outputs) == count
    assert len(set(outputs)) == count


def test_retry_after_partial_playlist_keeps_already_encoded_output(media_server, tmp_path):
    url, binaries = media_server
    options = DownloadOptions(tmp_path, mode=Mode.MP4, height=0, gpu=False, playlist=True)
    job = Job(url.replace("sample.mp4", "playlist.html"), options)
    engine = DownloadEngine(binaries, lambda _: None)

    class FailSecondEncode(ProcessRunner):
        def run(self, command, on_line):
            if command[-1].endswith("encoded-2.mp4"):
                raise ProcessError("Interrupted second encode")
            return super().run(command, on_line)

    with pytest.raises(ProcessError, match="Interrupted second encode"):
        engine.run(job, FailSecondEncode())
    (first,) = tmp_path.glob("*.mp4")
    before = first.read_bytes()
    outputs = engine.run(job, ProcessRunner())
    assert len(outputs) == 2
    assert len(list(tmp_path.glob("*.mp4"))) == 2
    assert first.read_bytes() == before
