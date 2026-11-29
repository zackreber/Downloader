"""Real Tk event and layout regressions; run on a desktop or Windows CI runner."""

import sys
import time
import tkinter as tk
from types import SimpleNamespace

import pytest

from media_downloader.models import MODE_LABELS, Mode
from media_downloader.ui.dialogs import WhatNewDialog, parse_changelog, reveal_file
from media_downloader.ui.placement import screen_bounds
from media_downloader.ui.window import MainWindow

pytestmark = pytest.mark.gui


@pytest.fixture(scope="module")
def tk_session():
    root = tk.Tk()
    root.withdraw()
    yield root
    root.destroy()


@pytest.fixture
def app(tmp_path, request, monkeypatch, tk_session):
    if getattr(request, "param", None):
        width, height = request.param
        monkeypatch.setattr(
            "media_downloader.ui.placement.screen_bounds", lambda _: (0, 0, width, height)
        )
    root = tk.Toplevel(tk_session)
    errors = []
    tk_session.report_callback_exception = lambda *error: errors.append(error)
    view = MainWindow(root, tmp_path)
    root.update()
    try:
        yield view
    finally:
        view.close()
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            try:
                if not root.winfo_exists():
                    break
                root.update()
                time.sleep(0.01)
            except tk.TclError:
                break
        assert view.controller.stopped
        assert not errors


def test_batch_options_are_frozen_and_mode_controls_update(app, tmp_path):
    app.form.folder.set(str(tmp_path))
    app.form.urls.insert("1.0", "https://example.org/a\nhttps://example.org/b")
    jobs = app.add_jobs()
    assert len(jobs) == 2
    app.form.mode.set(MODE_LABELS[Mode.AUDIO])
    app.form.mode_changed()
    assert str(app.form.quality_combo.cget("state")) == "disabled"
    assert jobs[0].options.mode == Mode.ORIGINAL
    app.form.mode.set(MODE_LABELS[Mode.THUMBNAIL])
    app.form.mode_changed()
    assert str(app.form.bitrate_combo.cget("state")) == "disabled"
    app.root.update()
    assert app.queue.tree.winfo_height() >= 100


def test_shortcuts_use_native_text_and_entry_events_without_double_paste(app):
    widgets = [app.form.urls, app.form.mode_combo]
    # Readonly comboboxes allow selection/copy but should not accept arbitrary pasted modes.
    assert "DownloaderEdit" in widgets[0].bindtags()
    text = app.form.urls
    text.insert("1.0", "original")
    app.root.clipboard_clear()
    app.root.clipboard_append("replacement")
    text.tag_add("sel", "1.0", "end-1c")
    if sys.platform == "win32":
        event = SimpleNamespace(widget=text, keycode=86)
        assert app.editing._shortcut(event) == "break"
    else:
        text.event_generate("<<Paste>>")
    assert text.get("1.0", "end-1c") == "replacement"
    text.event_generate("<<SelectAll>>")
    assert text.tag_ranges("sel")


def test_changelog_preserves_latest_and_historical_versions(app):
    versions = parse_changelog("## v1.0.1.13\nNew\n\n## v1.0.1.12\nPrevious\n")
    assert list(versions) == ["v1.0.1.13", "v1.0.1.12"]
    dialog = WhatNewDialog(app.root)
    app.root.update()
    assert dialog.winfo_width() == 680
    assert dialog.winfo_rootx() == app.root.winfo_rootx() + (app.root.winfo_width() - 680) // 2
    dialog.destroy()


def test_main_window_opens_at_screen_center(app):
    left, top, right, bottom = screen_bounds(app.root)
    center_x = app.root.winfo_rootx() + app.root.winfo_width() / 2
    center_y = app.root.winfo_rooty() + app.root.winfo_height() / 2
    # Account for the native window frame and title bar.
    assert abs(center_x - (left + right) / 2) <= 16
    assert abs(center_y - (top + bottom) / 2) <= 40


@pytest.mark.parametrize("app", [(1024, 728)], indirect=True)
def test_small_screen_keeps_queue_and_controls_visible(app):
    assert app.root.winfo_width() <= 984
    assert app.root.winfo_height() <= 678
    assert app.queue.tree.winfo_height() >= 100
    assert app.form.mode_combo.winfo_ismapped()
    assert app.progress.pause.winfo_ismapped()
    app.form.advanced_toggle.invoke()
    assert app.form.advanced_toggle.cget("text") == "Скрыть параметры"
    app.form.advanced_toggle.invoke()


def test_reveal_file_passes_paths_as_arguments_without_a_shell(tmp_path, monkeypatch):
    filename = tmp_path / "video with spaces & symbols.mp4"
    filename.write_bytes(b"test")
    calls = []
    monkeypatch.setattr("media_downloader.ui.dialogs.sys.platform", "win32")
    monkeypatch.setattr("media_downloader.ui.dialogs.subprocess.Popen", calls.append)
    reveal_file(str(filename))
    assert calls == [["explorer.exe", "/select,", str(filename.resolve())]]
