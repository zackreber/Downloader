import os
import tkinter as tk
from unittest.mock import patch

from app.ui.dialogs import SuccessDialog, WhatNewDialog


def test_what_new_dialog(root, tmp_path):
    with patch(
        "app.ui.dialogs.parse_changelog", return_value={"v1.0.0": "Release notes for v1.0.0"}
    ):
        dialog = WhatNewDialog(root)
        root.update_idletasks()

        assert dialog.title() == "Что нового (Changelog)"
        assert len(dialog.version_list) == 1
        assert dialog.selected_version.get() == "v1.0.0"

        dialog.selected_version.set("v1.0.0")
        dialog.update_text_for_version("v1.0.0")
        content = dialog.text_area.get("1.0", tk.END)
        assert "Release notes for v1.0.0" in content

        dialog.destroy()


def test_success_dialog_open_folder(root, tmp_path):
    d_path = str(tmp_path / "downloads")
    os.makedirs(d_path, exist_ok=True)
    file_path = os.path.join(d_path, "video.mp4")
    with open(file_path, "w") as f:
        f.write("test")

    with patch("app.ui.dialogs.open_folder_path") as mock_open:
        dialog = SuccessDialog(root, "Скачано успешно", d_path, file_path)
        root.update_idletasks()

        dialog.open_folder()
        mock_open.assert_called_once_with(d_path)


def test_success_dialog_focus_file(root, tmp_path):
    d_path = str(tmp_path / "downloads")
    os.makedirs(d_path, exist_ok=True)
    file_path = os.path.join(d_path, "video.mp4")
    with open(file_path, "w") as f:
        f.write("test")

    with (
        patch("subprocess.run") as mock_subprocess,
        patch("platform.system", return_value="Windows"),
    ):
        dialog = SuccessDialog(root, "Скачано успешно", d_path, file_path)
        root.update_idletasks()

        dialog.focus_file()
        mock_subprocess.assert_called_once_with(
            ["explorer.exe", "/select,", os.path.normpath(os.path.abspath(file_path))],
            check=False,
        )
