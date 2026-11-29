from __future__ import annotations

import json
import os
import re
import shutil
from collections.abc import Callable
from pathlib import Path

from media_downloader.binaries import Binaries, probe_encoder
from media_downloader.commands import (
    FILE_PREFIX,
    PROGRESS_PREFIX,
    SELECTION_PREFIX,
    build_download_command,
    common_args,
    encode_command,
    worker_command,
)
from media_downloader.models import Event, Job, Mode
from media_downloader.process import Cancelled, ProcessError, ProcessRunner
from media_downloader.recovery import (
    TransferProfile,
    recoverable_transfer_error,
    redact_media_urls,
    transfer_profiles,
)
from media_downloader.services import extractor_args
from media_downloader.storage import read_json, write_json


def unique_path(path: Path) -> Path:
    candidate = path
    index = 2
    while candidate.exists():
        candidate = path.with_stem(f"{path.stem} ({index})")
        index += 1
    return candidate


class DownloadEngine:
    def __init__(self, binaries: Binaries, emit: Callable[[Event], None]) -> None:
        self.binaries = binaries
        self.emit = emit
        self._encoder: str | None = None

    def run(self, job: Job, runner: ProcessRunner) -> list[str]:
        options = job.options
        if options.mode not in {Mode.PROGRESSIVE, Mode.THUMBNAIL} and not self.binaries.ffmpeg:
            raise ProcessError(
                "Не найден FFmpeg. Поместите ffmpeg.exe в папку bin и перезапустите."
            )
        if options.aria2 and not self.binaries.aria2:
            raise ProcessError("Aria2 включён, но aria2c.exe не найден в bin или PATH.")
        options.folder.mkdir(parents=True, exist_ok=True)
        encoding = options.mode in {Mode.MP4, Mode.MKV, Mode.VIDEO}
        workspace = options.folder / ".vd-work" / job.id
        destination = workspace if encoding else options.folder
        destination.mkdir(parents=True, exist_ok=True)
        files: list[Path] = []

        def consume(line: str) -> None:
            if line.startswith("VD_THUMB:"):
                try:
                    thumbnails = json.loads(line[len("VD_THUMB:") :]) or []
                    for thumbnail in thumbnails:
                        filename = Path(thumbnail.get("filepath") or "")
                        if filename.is_file() and filename not in files:
                            files.append(filename)
                            self.emit(Event("output", job.id, {"path": str(filename)}))
                except (ValueError, TypeError, AttributeError):
                    return
            elif line.startswith(PROGRESS_PREFIX):
                try:
                    progress = json.loads(line[len(PROGRESS_PREFIX) :])
                except ValueError:
                    return
                self.emit(Event("progress", job.id, progress))
            elif line.startswith(FILE_PREFIX):
                try:
                    filename = Path(json.loads(line[len(FILE_PREFIX) :]))
                except (ValueError, TypeError):
                    return
                if options.mode != Mode.THUMBNAIL and filename not in files:
                    files.append(filename)
                    if not encoding and filename.is_file():
                        self.emit(Event("output", job.id, {"path": str(filename)}))
            elif line.startswith(SELECTION_PREFIX):
                try:
                    selection = json.loads(line[len(SELECTION_PREFIX) :])
                except ValueError:
                    return
                self.emit(
                    Event(
                        "log",
                        job.id,
                        {
                            "message": f"Выбран формат: {selection.get('format')}; высота: "
                            f"{selection.get('height')}; аудио: {selection.get('audio_codec')}; "
                            f"каналов: {selection.get('channels')}."
                        },
                    )
                )
            else:
                self.emit(Event("log", job.id, {"message": redact_media_urls(line)}))

        self._download(job, destination, runner, consume)
        runner.check_cancelled()
        if not files or any(not file.is_file() for file in files):
            raise ProcessError("Загрузчик завершился, но итоговый файл не найден.")
        if not encoding:
            return [str(file) for file in files]
        if self._encoder is None and options.gpu and options.mode != Mode.VIDEO:
            self.emit(Event("log", job.id, {"message": "Проверка GPU реальным кодированием…"}))
            self._encoder = probe_encoder(self.binaries.ffmpeg)
        encoder = (self._encoder or "libx264") if options.gpu else "libx264"
        outputs = []
        completed = read_json(workspace / "completed.json", {})
        if not isinstance(completed, dict):
            completed = {}

        def encode_line(line: str) -> None:
            if line.startswith("out_time="):
                self.emit(
                    Event(
                        "progress",
                        job.id,
                        {
                            "stage": "encoding",
                            "time": line.partition("=")[2],
                            "encoder": encoder,
                        },
                    )
                )
            elif "=" not in line or "Error" in line:
                self.emit(Event("log", job.id, {"message": line}))

        for index, source in enumerate(files, 1):
            runner.check_cancelled()
            previous = completed.get(str(source))
            if isinstance(previous, str):
                previous_path = Path(previous)
                if (
                    previous_path.parent.resolve() == options.folder.resolve()
                    and previous_path.is_file()
                    and previous_path.stat().st_size > 0
                ):
                    outputs.append(previous)
                    self.emit(Event("output", job.id, {"path": previous}))
                    continue
            suffix = ".mp4" if options.mode == Mode.MP4 else ".mkv"
            target = unique_path(options.folder / source.with_suffix(suffix).name)
            temporary = workspace / f"encoded-{index}{suffix}"
            temporary.unlink(missing_ok=True)

            self.emit(Event("progress", job.id, {"stage": "encoding", "encoder": encoder}))
            try:
                try:
                    runner.run(
                        encode_command(self.binaries.ffmpeg, source, temporary, options, encoder),
                        encode_line,
                    )
                except ProcessError:
                    if encoder == "libx264":
                        raise
                    runner.check_cancelled()
                    temporary.unlink(missing_ok=True)
                    encoder = "libx264"
                    self._encoder = encoder
                    self.emit(
                        Event(
                            "log",
                            job.id,
                            {
                                "message": "GPU не справился с видео. Повтор кодирования на CPU.",
                            },
                        )
                    )
                    runner.run(
                        encode_command(self.binaries.ffmpeg, source, temporary, options, encoder),
                        encode_line,
                    )
                runner.check_cancelled()
                if not temporary.is_file() or temporary.stat().st_size == 0:
                    raise ProcessError("FFmpeg не создал итоговый файл.")
                # Windows rename and POSIX hard-link publication refuse to overwrite.
                while True:
                    try:
                        if os.name == "nt":
                            temporary.rename(target)
                        else:
                            os.link(temporary, target)
                            temporary.unlink()
                        break
                    except FileExistsError:
                        target = unique_path(target)
                outputs.append(str(target))
                self.emit(Event("output", job.id, {"path": str(target)}))
                completed[str(source)] = str(target)
                write_json(workspace / "completed.json", completed)
            finally:
                temporary.unlink(missing_ok=True)
        # Only remove the private workspace after the whole job succeeds.
        try:
            shutil.rmtree(workspace)
        except OSError as exc:
            self.emit(Event("log", job.id, {"message": f"Файлы готовы; очистка не удалась: {exc}"}))
        try:
            workspace.parent.rmdir()
        except OSError:
            pass
        return outputs

    def _download(self, job: Job, destination: Path, runner: ProcessRunner, consume) -> None:
        profiles = transfer_profiles(job.url, job.options.mode, self.binaries.aria2 is not None)
        explanations = {
            TransferProfile.SINGLE_CONNECTION: (
                "Обрыв потока. Повтор через Aria2 одним соединением с тем же качеством и звуком."
            ),
            TransferProfile.SMALL_CHUNKS: (
                "Обрыв потока. Повтор небольшими частями с обновлением медиассылок."
            ),
            TransferProfile.STEREO: "Поток снова оборвался. Повтор с резервной стереодорожкой; "
            "разрешение видео сохраняется.",
        }
        for index, profile in enumerate(profiles):
            runner.check_cancelled()
            if index:
                message = explanations[profile]
                self.emit(Event("log", job.id, {"message": message}))
                self.emit(Event("progress", job.id, {"stage": "recovering", "message": message}))
            try:
                runner.run(
                    build_download_command(job, self.binaries, destination, profile), consume
                )
                return
            except ProcessError as exc:
                runner.check_cancelled()
                if index == len(profiles) - 1 or not recoverable_transfer_error(exc):
                    raise

    def inspect(self, url: str, runner: ProcessRunner) -> dict:
        lines = []
        runner.run(
            worker_command()
            + common_args(self.binaries)
            + extractor_args(url)
            + [
                "--no-playlist",
                "--playlist-items",
                "1",
                "--skip-download",
                "--dump-single-json",
                "--",
                url,
            ],
            lines.append,
        )
        for line in reversed(lines):
            try:
                info = json.loads(line)
                if isinstance(info, dict):
                    return {
                        key: info.get(key)
                        for key in (
                            "title",
                            "duration",
                            "uploader",
                            "width",
                            "height",
                            "webpage_url",
                        )
                    }
            except ValueError:
                continue
        raise ProcessError("Не удалось прочитать сведения о видео.")


def friendly_error(error: Exception) -> str:
    if isinstance(error, Cancelled):
        return "Отменено. Частичные загрузки сохранены для повторного запуска."
    message = redact_media_urls(re.sub(r"\x1b\[[0-9;]*m", "", str(error)).strip())
    if "Sign in" in message or "login" in message.lower():
        return "Сайт требует авторизацию или проверку доступа. " + message[-1200:]
    return message[-2000:] or type(error).__name__
