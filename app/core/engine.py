import contextlib
import os
import re
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import yt_dlp

from app.config import get_ffmpeg_dir

# Глобальный флаг для остановки загрузки (thread-safe)
stop_flag = threading.Event()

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
    def __init__(self):
        # Заголовки для Twitter/X
        self.TWITTER_HEADERS = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": "https://twitter.com/",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        }

        # Счётчик повторных попыток для Instagram (сбрасывается при каждом запуске)
        self._instagram_retry_count = 0

        # Паттерны для Threads
        self.THREADS_URL_PATTERNS = [
            r"https?://(?:www\.)?threads\.net/(?P<id>\d+)",
            r"https?://(?:www\.)?threads\.com/(?P<id>[^/]+)",
            r"https?://(?:www\.)?twitter\.com/(?P<username>[\w-]+)/status/(?P<status_id>\d+)",
        ]

    def _is_threads_url(self, url: str) -> bool:
        """Проверить, является ли URL Threads."""
        return any(re.search(pattern, url) for pattern in self.THREADS_URL_PATTERNS)

    def _extract_threads_info(self, url: str) -> dict[str, Any] | None:
        """Извлечь информацию из Threads URL."""
        try:
            # Для Threads используем перенаправление на Twitter
            # Сначала пробуем получить редирект от Threads
            import urllib.request

            # Получаем редирект от Threads
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=10) as response:
                redirect_url = response.url

            # Если редирект на Twitter — используем его
            if "twitter.com" in redirect_url or "x.com" in redirect_url:
                twitter_url = redirect_url
            else:
                # Пробуем извлечь ID поста из URL Threads
                # Форматы: threads.net/share/ID, threads.net/tv/ID, threads.com/post/ID
                match = (
                    re.search(r"/share/([a-zA-Z0-9_]+)", url)
                    or re.search(r"/tv/([a-zA-Z0-9_]+)", url)
                    or re.search(r"/post/([a-zA-Z0-9_]+)", url)
                )
                if match:
                    post_id = match.group(1)
                    # Формируем Twitter URL (Threads использует ту же структуру что и Twitter)
                    twitter_url = f"https://twitter.com/i/status/{post_id}"
                else:
                    return None

            ydl_opts_threads = {
                "extractor_args": {
                    "twitter": {
                        "api": ["graphql"],
                        # Добавляем заголовки для Twitter
                        "headers": self.TWITTER_HEADERS,
                    }
                },
                "socket_timeout": 30,
            }

            with yt_dlp.YoutubeDL(ydl_opts_threads) as ydl:
                info = ydl.extract_info(twitter_url, download=False)
                if info and "url" in info:
                    return info

            return None
        except Exception:
            # Если редирект не сработал — пробуем напрямую Twitter
            try:
                match = (
                    re.search(r"/share/([a-zA-Z0-9_]+)", url)
                    or re.search(r"/tv/([a-zA-Z0-9_]+)", url)
                    or re.search(r"/post/([a-zA-Z0-9_]+)", url)
                )
                if match:
                    post_id = match.group(1)
                    twitter_url = f"https://twitter.com/i/status/{post_id}"

                    ydl_opts_threads = {
                        "extractor_args": {
                            "twitter": {
                                "api": ["graphql"],
                                "headers": self.TWITTER_HEADERS,
                            }
                        },
                        "socket_timeout": 30,
                    }

                    with yt_dlp.YoutubeDL(ydl_opts_threads) as ydl:
                        info = ydl.extract_info(twitter_url, download=False)
                        if info and "url" in info:
                            return info
            except Exception:
                pass

            return None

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
        # Проверка на Threads URL
        if self._is_threads_url(url):
            if on_log:
                on_log(f"Обнаружен URL Threads: {url}")

            threads_info = self._extract_threads_info(url)
            if threads_info:
                # Используем Twitter URL для скачивания
                twitter_url = url.replace("threads.net", "twitter.com").replace(
                    "threads.com", "twitter.com"
                )
                return self.download(
                    url=twitter_url,
                    save_path=save_path,
                    option=option,
                    service="Twitter (X)",
                    on_progress=on_progress,
                    on_log=on_log,
                )
            else:
                # Если не удалось извлечь информацию — пробуем напрямую как Twitter URL
                if on_log:
                    on_log("Не удалось извлечь информацию из Threads URL. Пробуем напрямую...")

                try:
                    match = (
                        re.search(r"/share/([a-zA-Z0-9_]+)", url)
                        or re.search(r"/tv/([a-zA-Z0-9_]+)", url)
                        or re.search(r"/post/([a-zA-Z0-9_]+)", url)
                    )
                    if match:
                        post_id = match.group(1)
                        twitter_url = f"https://twitter.com/i/status/{post_id}"

                        return self.download(
                            url=twitter_url,
                            save_path=save_path,
                            option=option,
                            service="Twitter (X)",
                            on_progress=on_progress,
                            on_log=on_log,
                        )
                    else:
                        return DownloadResult(
                            success=False,
                            message=f"Не удалось распознать Threads URL: {url}",
                            save_path=save_path,
                        )
                except Exception as e:
                    return DownloadResult(
                        success=False,
                        message=f"Ошибка обработки Threads URL: {e}",
                        save_path=save_path,
                    )

        # Проверка доступности сервиса (DNS и базовая проверка)
        if service == "Instagram":
            try:
                import socket

                socket.gethostbyname("www.instagram.com")
            except socket.gaierror as e:
                return DownloadResult(
                    success=False,
                    message=(
                        f"Instagram недоступен (DNS ошибка).\n\n"
                        f"Причина: {e}\n\n"
                        f"Возможные решения:\n"
                        f"1. Проверьте подключение к интернету\n"
                        f"2. Откройте https://www.instagram.com в браузере\n"
                        f"3. Если сайт открывается — проблема в yt-dlp (нужен прокси/VPN)\n"
                        f"4. Установите прокси-сервер для доступа к Instagram\n\n"
                        f"Подробности: {str(e)}"
                    ),
                    save_path=save_path,
                )
        elif service == "YouTube":
            try:
                import socket

                socket.gethostbyname("www.youtube.com")
            except socket.gaierror as e:
                return DownloadResult(
                    success=False,
                    message=(
                        f"YouTube недоступен (DNS ошибка).\n\n"
                        f"Причина: {e}\n\n"
                        f"Возможные решения:\n"
                        f"1. Проверьте подключение к интернету\n"
                        f"2. Откройте https://www.youtube.com в браузере\n"
                        f"3. Если сайт не открывается — исправьте DNS (см. выше)\n\n"
                        f"Подробности: {str(e)}"
                    ),
                    save_path=save_path,
                )

        # Проверка на ошибки соединения после успешного DNS
        import urllib.request

        try:
            urllib.request.urlopen(
                f"https://{service.lower().split()[0].replace('/', '')}.com", timeout=5
            )
        except Exception as conn_err:
            if service == "Instagram":
                return DownloadResult(
                    success=False,
                    message=(
                        f"Instagram недоступен (ошибка соединения).\n\n"
                        f"Причина: {conn_err}\n\n"
                        f"Возможные решения:\n"
                        f"1. Проверьте подключение к интернету\n"
                        f"2. Установите прокси-сервер для доступа к Instagram\n"
                        f"3. Попробуйте позже — сервис может быть временно недоступен\n\n"
                        f"Подробности: {str(conn_err)}"
                    ),
                    save_path=save_path,
                )
            elif service == "YouTube":
                return DownloadResult(
                    success=False,
                    message=(
                        f"YouTube недоступен (ошибка соединения).\n\n"
                        f"Причина: {conn_err}\n\n"
                        f"Возможные решения:\n"
                        f"1. Проверьте подключение к интернету\n"
                        f"2. Попробуйте позже — сервис может быть временно недоступен\n\n"
                        f"Подробности: {str(conn_err)}"
                    ),
                    save_path=save_path,
                )

        # Проверка на TransportError (блокировки)
        try:
            import urllib.request

            req = urllib.request.Request(
                f"https://{service.lower().split()[0].replace('/', '')}.com",
                headers={"User-Agent": "Mozilla/5.0"},
            )
            urllib.request.urlopen(req, timeout=10)
        except Exception as transport_err:
            err_str = str(transport_err).lower()

            if service == "Instagram":
                return DownloadResult(
                    success=False,
                    message=(
                        f"Instagram заблокировал доступ.\n\n"
                        f"Причина: {transport_err}\n\n"
                        f"Возможные решения:\n"
                        f"1. Instagram временно блокирует доступ для ботов (yt-dlp)\n"
                        f"2. Попробуйте скачать через браузер\n"
                        f"3. Установите прокси/VPN и попробуйте снова\n"
                        f"4. Подождите 10-30 минут и повторите попытку\n\n"
                        f"Подробности: {str(transport_err)}"
                    ),
                    save_path=save_path,
                )
            elif service == "YouTube":
                return DownloadResult(
                    success=False,
                    message=(
                        f"YouTube недоступен (ошибка соединения).\n\n"
                        f"Причина: {transport_err}\n\n"
                        f"Возможные решения:\n"
                        f"1. Проверьте подключение к интернету\n"
                        f"2. Попробуйте позже — сервис может быть временно недоступен\n\n"
                        f"Подробности: {str(transport_err)}"
                    ),
                    save_path=save_path,
                )
            elif service == "Twitter (X)" and "404" in err_str:
                return DownloadResult(
                    success=False,
                    message=(
                        f"Пост Twitter/X не найден или удалён.\n\n"
                        f"Причина: {transport_err}\n\n"
                        f"Возможные решения:\n"
                        f"1. Пост может быть удалён автором\n"
                        f"2. Пост может быть приватным (только для подписчиков)\n"
                        f"3. Проверьте правильность ссылки\n\n"
                        f"Подробности: {str(transport_err)}"
                    ),
                    save_path=save_path,
                )
            elif service == "Twitter (X)" and "403" in err_str:
                return DownloadResult(
                    success=False,
                    message=(
                        f"Twitter/X отклонил запрос.\n\n"
                        f"Причина: {transport_err}\n\n"
                        f"Возможные решения:\n"
                        f"1. X может требовать входа в аккаунт\n"
                        f"2. Обновите yt-dlp: pip install --upgrade yt-dlp\n"
                        f"3. Попробуйте позже или используйте публичную публикацию\n\n"
                        f"Подробности: {str(transport_err)}"
                    ),
                    save_path=save_path,
                )
            elif service == "Threads" and "404" in err_str:
                return DownloadResult(
                    success=False,
                    message=(
                        f"Пост Threads не найден или удалён.\n\n"
                        f"Причина: {transport_err}\n\n"
                        f"Возможные решения:\n"
                        f"1. Пост может быть удалён автором\n"
                        f"2. Пост может быть приватным (только для подписчиков)\n"
                        f"3. Проверьте правильность ссылки\n\n"
                        f"Подробности: {str(transport_err)}"
                    ),
                    save_path=save_path,
                )
            elif service == "Threads":
                return DownloadResult(
                    success=False,
                    message=(
                        f"Ошибка при скачивании Threads.\n\n"
                        f"Причина: {transport_err}\n\n"
                        f"Возможные решения:\n"
                        f"1. Попробуйте позже\n"
                        f"2. Проверьте правильность ссылки\n"
                        f"3. Убедитесь что пост публичный\n\n"
                        f"Подробности: {str(transport_err)}"
                    ),
                    save_path=save_path,
                )

        if not os.path.isdir(save_path):
            return DownloadResult(
                success=False,
                message=f"Папка сохранения не существует или недоступна: {save_path}",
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
            # Проверка флага остановки перед каждым обновлением прогресса
            if stop_flag.is_set():
                return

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
            # Проверка флага остановки перед началом загрузки
            if stop_flag.is_set():
                raise Exception("Загрузка отменена пользователем")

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
            # Если ошибка связана с отменой загрузки — не показываем как сбой приложения
            if stop_flag.is_set() and "отменена" in err_msg.lower():
                if on_log:
                    on_log("⏸ Загрузка отменена пользователем")
                return DownloadResult(
                    success=False,
                    message="Загрузка отменена пользователем",
                    save_path=save_path,
                )

            # Обработка ошибок Threads
            if service == "Threads":
                threads_error = any(
                    keyword in err_msg.lower()
                    for keyword in [
                        "404",
                        "not found",
                        "unavailable",
                        "private",
                        "restricted",
                        "deleted",
                        "removed",
                    ]
                )
                if threads_error:
                    return DownloadResult(
                        success=False,
                        message=(
                            f"Пост Threads не найден или недоступен.\n\n"
                            f"Причина: {err_msg}\n\n"
                            f"Возможные решения:\n"
                            f"1. Пост может быть удалён автором\n"
                            f"2. Пост может быть приватным (только для подписчиков)\n"
                            f"3. Проверьте правильность ссылки\n\n"
                            f"Подробности: {err_msg}"
                        ),
                        save_path=save_path,
                    )
                else:
                    return DownloadResult(
                        success=False,
                        message=(
                            f"Ошибка при скачивании Threads.\n\n"
                            f"Причина: {err_msg}\n\n"
                            f"Возможные решения:\n"
                            f"1. Попробуйте позже\n"
                            f"2. Проверьте правильность ссылки\n"
                            f"3. Убедитесь что пост публичный\n\n"
                            f"Подробности: {err_msg}"
                        ),
                        save_path=save_path,
                    )

            # Обработка ошибок Instagram (блокировки и таймауты) с повторными попытками
            if service == "Instagram":
                instagram_blocked = any(
                    keyword in err_msg.lower()
                    for keyword in [
                        "timeout",
                        "timed out",
                        "blocked",
                        "block",
                        "unable to access",
                        "access denied",
                        "connection refused",
                        "refused",
                        "failed to resolve",
                        "getaddrinfo failed",
                        "certificate verify failed",
                    ]
                )

                if instagram_blocked:
                    retry_count = getattr(self, "_instagram_retry_count", 0) + 1
                    self._instagram_retry_count = retry_count

                    if retry_count < 3:  # Максимум 2 повторные попытки
                        if on_log:
                            on_log(
                                f"""Instagram недоступен (попытка {retry_count}/3),
                                    повторяю через 8 секунд..."""
                            )

                        time.sleep(8)
                        return self.download(
                            url=url,
                            save_path=save_path,
                            option=option,
                            service=service,
                            on_progress=on_progress,
                            on_log=on_log,
                        )
                    else:
                        err_msg = (
                            f"Instagram заблокировал доступ.\n\n"
                            f"Причина: {err_msg}\n\n"
                            f"Возможные решения:\n"
                            f"1. Проверьте, не заблокирован ли Instagram в вашей стране\n"
                            f"""2. Попробуйте скачать через
                            браузер (yt-dlp требует обхода блокировок)\n"""
                            f"3. Установите прокси/VPN для доступа к Instagram\n\n"
                            f"Подробности: {err_msg}"
                        )

            if service == "Twitter (X)" and re.search(r"HTTP Error 403\b", err_msg, re.IGNORECASE):
                err_msg = (
                    "X отклонил запрос к видеопотоку (HTTP 403)."
                    "Обновление yt-dlp включено в эту версию."
                    "Если ошибка сохраняется, X может требовать входа в аккаунт или"
                    "ограничивать гостевой доступ; приложению пока не передаются  "
                    "cookies браузера. Повторите попытку позже"
                    "или используйте публичную публикацию.\n\n"
                    f"Подробности: {err_msg}"
                )
            if stop_flag.is_set():
                if on_log:
                    on_log("⏸ Загрузка отменена пользователем")
                return DownloadResult(
                    success=False,
                    message="Загрузка отменена пользователем",
                    save_path=save_path,
                )
            if on_log:
                on_log(f"❌ Ошибка: {err_msg}")
            return DownloadResult(
                success=False,
                message=err_msg,
                save_path=save_path,
            )
