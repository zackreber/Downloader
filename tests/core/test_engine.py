import os
from unittest.mock import MagicMock, patch

from app.core.engine import DOWNLOAD_OPTIONS, MediaDownloadEngine


def test_download_options():
    assert len(DOWNLOAD_OPTIONS) == 6


def test_build_ydl_opts():
    engine = MediaDownloadEngine()
    opts = engine.build_ydl_opts("/tmp", "1080p (Full HD)", "YouTube / Instagram")
    assert opts["outtmpl"] == os.path.join("/tmp", "%(title)s.%(ext)s")
    assert opts["noplaylist"] is True
    assert opts["format"] == "bestvideo[height<=1080]+bestaudio/best"
    assert "nocheckcertificate" not in opts
    assert "user_agent" not in opts
    assert "http_headers" not in opts


@patch("app.core.engine.yt_dlp.YoutubeDL")
def test_download_success(mock_ydl_class, tmp_path):
    mock_ydl = MagicMock()
    mock_ydl.extract_info.return_value = {
        "requested_downloads": [{"filepath": str(tmp_path / "video.mp4")}]
    }
    mock_ydl_class.return_value.__enter__.return_value = mock_ydl

    engine = MediaDownloadEngine()
    logs = []
    progresses = []

    res = engine.download(
        url="https://youtube.com/watch?v=123",
        save_path=str(tmp_path),
        option="Лучшее качество (Видео+Аудио)",
        service="YouTube / Instagram",
        on_progress=progresses.append,
        on_log=logs.append,
    )

    assert res.success is True
    assert res.downloaded_file == str(tmp_path / "video.mp4")
    assert len(logs) > 0


@patch("app.core.engine.yt_dlp.YoutubeDL")
def test_download_prefers_final_postprocessed_filepath(mock_ydl_class, tmp_path):
    final_path = tmp_path / "video.mp4"
    intermediate_path = tmp_path / "video.f248.webm"
    mock_ydl = MagicMock()
    mock_ydl.extract_info.return_value = {
        "filepath": str(final_path),
        "requested_downloads": [{"filepath": str(intermediate_path)}],
    }
    mock_ydl_class.return_value.__enter__.return_value = mock_ydl

    result = MediaDownloadEngine().download(
        "https://youtube.com/watch?v=123",
        str(tmp_path),
        DOWNLOAD_OPTIONS[0],
        "YouTube / Instagram",
    )

    assert result.success
    assert result.downloaded_file == str(final_path)


@patch("app.core.engine.yt_dlp.YoutubeDL")
def test_twitter_403_returns_actionable_authentication_hint(mock_ydl_class, tmp_path):
    mock_ydl = MagicMock()
    mock_ydl.extract_info.side_effect = Exception(
        "ERROR: unable to download video data: HTTP Error 403: Unauthorized"
    )
    mock_ydl_class.return_value.__enter__.return_value = mock_ydl

    result = MediaDownloadEngine().download(
        "https://x.com/user/status/123",
        str(tmp_path),
        DOWNLOAD_OPTIONS[0],
        "Twitter (X)",
    )

    assert not result.success
    assert "HTTP 403" in result.message
    assert "cookies" in result.message.lower()


def test_download_rejects_regular_file_as_save_directory(tmp_path):
    save_file = tmp_path / "not-a-directory"
    save_file.write_text("x", encoding="utf-8")

    result = MediaDownloadEngine().download(
        "https://youtube.com/watch?v=123",
        str(save_file),
        DOWNLOAD_OPTIONS[0],
        "YouTube / Instagram",
    )

    assert not result.success
    assert "папка" in result.message.lower()


def test_download_invalid_path():
    engine = MediaDownloadEngine()
    res = engine.download(
        url="https://youtube.com/watch?v=123",
        save_path="/nonexistent/path/xyz123",
        option="Лучшее качество (Видео+Аудио)",
        service="YouTube / Instagram",
    )
    assert res.success is False


def test_download_save_path_is_file(tmp_path):
    engine = MediaDownloadEngine()
    file_path = tmp_path / "some_file.txt"
    file_path.write_text("hello")
    res = engine.download(
        url="https://youtube.com/watch?v=123",
        save_path=str(file_path),
        option="Лучшее качество (Видео+Аудио)",
        service="YouTube / Instagram",
    )
    assert res.success is False
    assert "папка сохранения" in res.message.lower()


def test_download_save_path_unwritable(tmp_path):
    engine = MediaDownloadEngine()
    sub_path = tmp_path / "unwritable"
    sub_path.mkdir()
    with patch("os.access", return_value=False):
        res = engine.download(
            url="https://youtube.com/watch?v=123",
            save_path=str(sub_path),
            option="Лучшее качество (Видео+Аудио)",
            service="YouTube / Instagram",
        )
    assert res.success is False
    assert "недоступен для записи" in res.message
