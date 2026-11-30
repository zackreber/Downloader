import contextlib
import tkinter as tk

import pytest


@pytest.fixture(scope="session")
def root():
    try:
        app = tk.Tk()
        app.withdraw()
    except Exception as e:
        pytest.skip(f"Tkinter display not available: {e}")
        return
    yield app
    with contextlib.suppress(Exception):
        app.destroy()
