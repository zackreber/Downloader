from cx_Freeze import Executable, setup

# Настройки сборки
packages = ["tkinter", "PIL", "requests", "yt_dlp", "mutagen", "bs4", "colorama", "platformdirs"]

excludes = [
    "pythoncom",
]

include_files = [
    ("CHANGELOG.md", "CHANGELOG.md"),
    ("README.md", "README.md"),
    ("app_icon.ico", "app_icon.ico"),
]


setup(
    name="Downloader",
    version="1.0.2.2",
    description="Медиа-загрузчик для YouTube, TikTok и других платформ",
    options={
        "build_exe": {
            "packages": packages,
            "excludes": excludes,
            "include_files": include_files,
        }
    },
    executables=[
        Executable(
            script="downloader.py",
            target_name="Downloader.exe",
            icon="app_icon.ico",
        )
    ],
)
