import tkinter as tk

import pytest


@pytest.fixture(scope="session")
def root():
    app = tk.Tk()
    app.withdraw()
    yield app
    app.destroy()
