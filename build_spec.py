from cx_Freeze import setup

# Настройки сборки
build_options = {
    "packages": [
        "tkinter",
        "PIL",
        "requests",
        "yt_dlp",
        "mutagen",
        "beautifulsoup4",
        "bs4",
        "colorama",
        "platformdirs",
    ],
    "excludes": [
        "pythoncom",
        "_winapi",
        "tkinter.tcl",
        "tkinter.tk",
    ],
    "include_files": [
        ("CHANGELOG.md", "CHANGELOG.md"),
        ("README.md", "README.md"),
        ("app_icon.ico", "app_icon.ico"),
    ],
    "build_exe_path": "dist",
    "script_name": "downloader.py",
    "target_ext": ".exe",
}


setup(
    name="Downloader",
    version="1.0.2.2",
    options={"build_exe": build_options},
    executables=["Downloader.exe"],
)
