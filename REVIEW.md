# PR Review: `feat/v1.0.1.13-refactor` (`v1.0.1.12` -> `v1.0.1.13`)

- [x] [@code1] Закрыть `SIM105` в `downloader.py` (`contextlib.suppress(Exception)`), чтобы `ruff check .` проходил без ошибок.
- [x] [@code1] В `tests/ui/test_main_window.py` замокать `save_config` во всех тестах с `DownloaderApp` (не только в `test_start_download_success_flow`), а в `test_start_download_success_flow` замокать `SuccessDialog`, чтобы модальное окно не открывалось при прогоне тестов.
- [x] [@code1] Упростить создание `version_btn` в `app/ui/main_window.py` (`create_widgets`), убрав дублирование кода в блоке `except`.