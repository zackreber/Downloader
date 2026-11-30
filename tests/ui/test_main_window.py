import os
from unittest.mock import patch

from app.core.engine import DownloadResult
from app.ui.main_window import DownloaderApp


def test_downloader_app_init(root, tmp_path):
    with (
        patch("app.ui.main_window.load_config", return_value={"save_dir": str(tmp_path)}),
        patch("app.ui.main_window.save_config"),
        patch.object(root, "winfo_screenwidth", return_value=1920),
        patch.object(root, "winfo_screenheight", return_value=1080),
    ):
        app = DownloaderApp(root)
        root.update_idletasks()

        assert not hasattr(app, "mode_combo")
        assert hasattr(app, "url_entry")
        assert hasattr(app, "service_combo")
        assert hasattr(app, "download_btn")
        root.geometry("700x650")
        app.center_window()
        geometry = root.geometry()
        size_part, x_str, y_str = geometry.split("+")
        w, h = map(int, size_part.split("x"))
        assert (int(x_str), int(y_str)) == ((1920 - w) // 2, (1080 - h) // 2)


def test_start_download_empty_url(root, tmp_path):
    with (
        patch("app.ui.main_window.load_config", return_value={"save_dir": str(tmp_path)}),
        patch("app.ui.main_window.save_config"),
        patch("tkinter.messagebox.showwarning") as mock_warning,
    ):
        app = DownloaderApp(root)
        app.url_var.set("")
        app.start_download()
        mock_warning.assert_called_once()


def test_start_download_invalid_url(root, tmp_path):
    with (
        patch("app.ui.main_window.load_config", return_value={"save_dir": str(tmp_path)}),
        patch("app.ui.main_window.save_config"),
        patch("app.ui.main_window.validate_url", return_value=False),
        patch("tkinter.messagebox.showerror") as mock_error,
    ):
        app = DownloaderApp(root)
        app.url_var.set("invalid_url")
        app.service_var.set("YouTube / Instagram")
        app.start_download()
        mock_error.assert_called_once()


def test_start_download_success_flow(root, tmp_path):
    save_dir = str(tmp_path)
    with (
        patch("app.ui.main_window.load_config", return_value={"save_dir": save_dir}),
        patch("app.ui.main_window.save_config") as mock_save,
        patch("app.ui.main_window.validate_url", return_value=True),
        patch("app.ui.main_window.start_download_thread") as mock_thread,
        patch("app.ui.main_window.SuccessDialog") as mock_success_dialog,
    ):
        app = DownloaderApp(root)
        app.url_var.set("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        app.service_var.set("YouTube / Instagram")
        app.dir_var.set(save_dir)

        app.start_download()
        mock_thread.assert_called_once()
        mock_save.assert_called_once()

        res = DownloadResult(
            success=True,
            message="Downloaded",
            save_path=save_dir,
            downloaded_file=os.path.join(save_dir, "test.mp4"),
        )
        app.on_download_success(res)
        assert app.progress_var.get() == 100
        mock_success_dialog.assert_called_once()


def test_start_download_rejects_file_path(root, tmp_path):
    save_file = tmp_path / "not-a-directory"
    save_file.write_text("x", encoding="utf-8")
    with (
        patch("app.ui.main_window.load_config", return_value={"save_dir": str(tmp_path)}),
        patch("app.ui.main_window.save_config"),
        patch("tkinter.messagebox.showwarning") as mock_warning,
    ):
        app = DownloaderApp(root)
        app.url_var.set("https://youtube.com/watch?v=123")
        app.dir_var.set(str(save_file))
        app.start_download()
        mock_warning.assert_called_once()
