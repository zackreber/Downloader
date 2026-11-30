import contextlib
import os
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import yt_dlp

from app.config import get_ffmpeg_dir

DOWNLOAD_OPTIONS: tuple[str, ...] = (
    "Лучшее качество (Видео+Аудио)",
    "1080p (Full HD)",
    "720p (HD)",
    "Только видео (без звука)",
    "Только аудио (MP3)",
    "Фото / Обложка",
)

ANSI_ESCAPE_RE = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")


def clean_ansi(text: str) -> str:
    return ANSI_ESCAPE_RE.sub("", text)


@dataclass
class DownloadResult:
    success: bool
    message: str
    save_path: str
    downloaded_file: str | None = None


class MediaDownloadEngine:
    def build_ydl_opts(
        self,
        save_path: str,
        option: str,
        service: str,
        progress_hook: Callable[[dict[str, Any]], None] | None = None,
        postprocessor_hook: Callable[[dict[str, Any]], None] | None = None,
    ) -> dict[str, Any]:
        ydl_opts: dict[str, Any] = {
            "outtmpl": os.path.join(save_path, "%(title)s.%(ext)s"),
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "socket_timeout": 30,
            "retries": 10,
            "user_agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            "http_headers": {
                "Accept-Language": "en-US,en;q=0.9",
                "Referer": "https://www.google.com/",
            },
        }

        ffmpeg_dir = get_ffmpeg_dir()
        if ffmpeg_dir:
            ydl_opts["ffmpeg_location"] = ffmpeg_dir

        hooks = []
        if progress_hook:
            hooks.append(progress_hook)
        if hooks:
            ydl_opts["progress_hooks"] = hooks

        if postprocessor_hook:
            ydl_opts["postprocessor_hooks"] = [postprocessor_hook]

        if service == "Twitter (X)":
            ydl_opts["extractor_args"] = {"twitter": {"api": ["graphql"]}}

        if "1080p" in option:
            ydl_opts["format"] = "bestvideo[height<=1080]+bestaudio/best"
        elif "720p" in option:
            ydl_opts["format"] = "bestvideo[height<=720]+bestaudio/best"
        elif "Только видео" in option:
            ydl_opts["format"] = "bestvideo"
        elif "Только аудио" in option:
            ydl_opts.update(
                {
                    "format": "bestaudio/best",
                    "postprocessors": [
                        {
                            "key": "FFmpegExtractAudio",
                            "preferredcodec": "mp3",
                            "preferredquality": "192",
                        }
                    ],
                }
            )
        elif "Фото" in option:
            ydl_opts.update({"writethumbnail": True, "skip_download": True})
        else:
            ydl_opts["format"] = "bestvideo+bestaudio/best"

        return ydl_opts

    def download(
        self,
        url: str,
        save_path: str,
        option: str,
        service: str,
        on_progress: Callable[[float], None] | None = None,
        on_log: Callable[[str], None] | None = None,
    ) -> DownloadResult:
        if not os.path.exists(save_path):
            return DownloadResult(
                success=False,
                message=f"Путь сохранения не существует: {save_path}",
                save_path=save_path,
            )
        if not os.path.isdir(save_path):
            return DownloadResult(
                success=False,
                message=f"Путь сохранения не является директорией: {save_path}",
                save_path=save_path,
            )
        if not os.access(save_path, os.W_OK):
            return DownloadResult(
                success=False,
                message=f"Путь сохранения недоступен для записи: {save_path}",
                save_path=save_path,
            )

        last_file: str | None = None

        def p_hook(d: dict[str, Any]) -> None:
            if d.get("status") == "downloading":
                total = d.get("total_bytes") or d.get("total_bytes_estimate")
                downloaded = d.get("downloaded_bytes")
                percent = 0.0
                if total and downloaded:
                    percent = (downloaded / total) * 100.0
                else:
                    p_str = d.get("_percent_str", "0%")
                    if isinstance(p_str, str):
                        cleaned = clean_ansi(p_str).replace("%", "").strip()
                        try:
                            percent = float(cleaned)
                        except ValueError:
                            percent = 0.0
                if on_progress:
                    on_progress(percent)
            elif d.get("status") == "finished" and on_log:
                on_log("Обработка...")

        def pp_hook(d: dict[str, Any]) -> None:
            nonlocal last_file
            if d.get("status") == "finished":
                info_dict = d.get("info_dict")
                if info_dict:
                    filepath = info_dict.get("filepath") or info_dict.get("_filename")
                    if filepath:
                        last_file = filepath

        ydl_opts = self.build_ydl_opts(
            save_path, option, service, progress_hook=p_hook, postprocessor_hook=pp_hook
        )

        try:
            if on_log:
                on_log(f"Получение информации ({service})...")

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                if not last_file and info:
                    if "requested_downloads" in info and info["requested_downloads"]:
                        last_file = info["requested_downloads"][0].get("filepath")
                    else:
                        with contextlib.suppress(Exception):
                            last_file = ydl.prepare_filename(info)

            msg = f"Загрузка ({service}) успешно завершена!"
            if on_log:
                on_log(f"✅ {msg}")
            return DownloadResult(
                success=True,
                message=msg,
                save_path=save_path,
                downloaded_file=last_file,
            )
        except Exception as e:
            err_msg = str(e)
            if on_log:
                on_log(f"❌ Ошибка: {err_msg}")
            return DownloadResult(
                success=False,
                message=err_msg,
                save_path=save_path,
            )
