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
        }

        ffmpeg_dir = get_ffmpeg_dir()
        if ffmpeg_dir:
            ydl_opts["ffmpeg_location"] = ffmpeg_dir

        if progress_hook:
            ydl_opts["progress_hooks"] = [progress_hook]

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

    @staticmethod
    def _final_filepath(info: dict[str, Any] | None, hook_filepath: str | None, ydl) -> str | None:
        """Prefer yt-dlp's postprocessed filepath over intermediate source files."""
        candidates: list[str] = []
        if info:
            final_path = info.get("filepath")
            if final_path:
                candidates.append(os.fspath(final_path))

        if hook_filepath:
            candidates.append(os.fspath(hook_filepath))

        if info:
            for requested in info.get("requested_downloads") or []:
                filepath = requested.get("filepath") if isinstance(requested, dict) else None
                if filepath:
                    candidates.append(os.fspath(filepath))

            with contextlib.suppress(Exception):
                prepared = ydl.prepare_filename(info)
                if prepared:
                    candidates.append(os.fspath(prepared))

        # Prefer an existing output, while preserving deterministic fallback for
        # mocked yt-dlp responses and sites that do not expose the final file.
        for candidate in candidates:
            if os.path.isfile(candidate):
                return os.path.abspath(candidate)
        return os.path.abspath(candidates[0]) if candidates else None

    def download(
        self,
        url: str,
        save_path: str,
        option: str,
        service: str,
        on_progress: Callable[[float], None] | None = None,
        on_log: Callable[[str], None] | None = None,
    ) -> DownloadResult:
        if not os.path.isdir(save_path):
            return DownloadResult(
                success=False,
                message=f"Папка сохранения не существует или недоступна: {save_path}",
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
                    filepath = info_dict.get("filepath")
                    if filepath:
                        last_file = os.fspath(filepath)

        ydl_opts = self.build_ydl_opts(
            save_path, option, service, progress_hook=p_hook, postprocessor_hook=pp_hook
        )

        try:
            if on_log:
                on_log(f"Получение информации ({service})...")

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                final_file = self._final_filepath(info, last_file, ydl)

            msg = f"Загрузка ({service}) успешно завершена!"
            if on_log:
                on_log(f"✅ {msg}")
            return DownloadResult(
                success=True,
                message=msg,
                save_path=save_path,
                downloaded_file=final_file,
            )
        except Exception as e:
            err_msg = str(e)
            if service == "Twitter (X)" and re.search(r"HTTP Error 403\b", err_msg, re.IGNORECASE):
                err_msg = (
                    "X отклонил запрос к видеопотоку (HTTP 403). Обновление yt-dlp включено "
                    "в эту версию. Если ошибка сохраняется, X может требовать входа в аккаунт "
                    "или ограничивать гостевой доступ; приложению пока не передаются cookies "
                    "браузера. Повторите попытку позже или используйте публичную публикацию.\n\n"
                    f"Подробности: {err_msg}"
                )
            if on_log:
                on_log(f"❌ Ошибка: {err_msg}")
            return DownloadResult(
                success=False,
                message=err_msg,
                save_path=save_path,
            )
