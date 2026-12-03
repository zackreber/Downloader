@echo off
echo ========================================
echo Сборка Downloader приложения
echo ========================================

REM Очистка предыдущей сборки
if exist build\ rmdir /s /q build
if not exist dist\ rmdir /s /q dist

REM Проверка Python
python --version >nul 2>&1
if errorlevel 1 (
    echo Ошибка: Python не найден!
    exit /b 1
)

echo Сборка с PyInstaller...
pyinstaller --clean --noconfirm downloader.spec

if errorlevel 1 (
    echo Ошибка сборки!
    pause
    exit /b 1
)

echo ========================================
echo Сборка завершена!
echo Файл exe: dist\downloader.exe
echo ========================================
pause