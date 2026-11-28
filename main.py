import sys
import os
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QLineEdit,
    QPushButton, QComboBox, QFileDialog, QTextEdit, QProgressBar,
    QVBoxLayout, QHBoxLayout, QGridLayout, QMessageBox
)
from PyQt6.QtCore import Qt
from downloader import DownloadWorker

class DownloaderApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.initUI()
        self.worker = None

    def initUI(self):
        self.setWindowTitle("Media Downloader (YouTube & Instagram)")
        self.setMinimumWidth(650)
        self.setMinimumHeight(600)

        # Central widget and layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)

        # Title
        title_label = QLabel("📥 Загрузчик видео и фото с YouTube & Instagram")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #2c3e50;")
        main_layout.addWidget(title_label)

        # Grid layout for form inputs
        grid = QGridLayout()
        grid.setSpacing(10)

        # 1. URL Input
        lbl_url = QLabel("Ссылка на видео / фото:")
        self.input_url = QLineEdit()
        self.input_url.setPlaceholderText("https://www.youtube.com/watch?v=... или https://www.instagram.com/p/...")
        grid.addWidget(lbl_url, 0, 0, 1, 2)
        grid.addWidget(self.input_url, 1, 0, 1, 2)

        # 2. Save Directory
        lbl_dir = QLabel("Папка сохранения:")
        self.input_dir = QLineEdit()
        self.input_dir.setText(os.path.expanduser("~/Downloads"))
        self.btn_browse = QPushButton("Обзор...")
        self.btn_browse.clicked.connect(self.select_directory)
        
        dir_layout = QHBoxLayout()
        dir_layout.addWidget(self.input_dir)
        dir_layout.addWidget(self.btn_browse)

        grid.addWidget(lbl_dir, 2, 0, 1, 2)
        grid.addLayout(dir_layout, 3, 0, 1, 2)

        # 3. Processing Mode
        lbl_mode = QLabel("Режим обработки:")
        self.combo_mode = QComboBox()
        self.combo_mode.addItems(["Стандартный", "Плейлист / Пакетный", "Только информация"])
        grid.addWidget(lbl_mode, 4, 0)
        grid.addWidget(self.combo_mode, 5, 0)

        # 4. Download Option (Format / Quality)
        lbl_option = QLabel("Вариант скачивания:")
        self.combo_option = QComboBox()
        self.combo_option.addItems([
            "Лучшее качество (Видео+Аудио)",
            "1080p (Full HD)",
            "720p (HD)",
            "Только видео (без звука)",
            "Только аудио (MP3)",
            "Фото / Обложка"
        ])
        grid.addWidget(lbl_option, 4, 1)
        grid.addWidget(self.combo_option, 5, 1)

        # 5. Custom Filename (Optional)
        lbl_filename = QLabel("Имя файла (опционально, без расширения):  [оставьте пустым для авто]")
        self.input_filename = QLineEdit()
        self.input_filename.setPlaceholderText("my_custom_filename")
        grid.addWidget(lbl_filename, 6, 0, 1, 2)
        grid.addWidget(self.input_filename, 7, 0, 1, 2)

        main_layout.addLayout(grid)

        # 6. Download Button
        self.btn_download = QPushButton("⬇ СКАЧАТЬ")
        self.btn_download.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                font-weight: bold;
                font-size: 14px;
                padding: 12px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #2ecc71;
            }
            QPushButton:pressed {
                background-color: #1e8449;
            }
            QPushButton:disabled {
                background-color: #bdc3c7;
            }
        """)
        self.btn_download.clicked.connect(self.start_download)
        main_layout.addWidget(self.btn_download)

        # Progress Bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        main_layout.addWidget(self.progress_bar)

        # Log Output Area
        lbl_log = QLabel("Лог выполнения:")
        main_layout.addWidget(lbl_log)

        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setStyleSheet("background-color: #f8f9fa; font-family: Consolas, monospace; font-size: 11px;")
        main_layout.addWidget(self.log_output)

        # Apply global stylesheet
        self.setStyleSheet("""
            QMainWindow {
                background-color: #ffffff;
            }
            QLabel {
                font-size: 12px;
                color: #333333;
                font-weight: 500;
            }
            QLineEdit, QComboBox {
                padding: 6px;
                border: 1px solid #dcdde1;
                border-radius: 4px;
                background-color: #fdfdfd;
                font-size: 12px;
            }
            QLineEdit:focus, QComboBox:focus {
                border: 1px solid #3498db;
            }
        """)

    def select_directory(self):
        dir_path = QFileDialog.getExistingDirectory(self, "Выберите папку для сохранения", self.input_dir.text())
        if dir_path:
            self.input_dir.setText(dir_path)

    def log(self, message):
        self.log_output.append(message)
        self.log_output.verticalScrollBar().setValue(self.log_output.verticalScrollBar().maximum())

    def start_download(self):
        url = self.input_url.text().strip()
        save_path = self.input_dir.text().strip()
        mode = self.combo_mode.currentText()
        option = self.combo_option.currentText()
        custom_filename = self.input_filename.text().strip() or None

        if not url:
            QMessageBox.warning(self, "Внимание", "Пожалуйста, введите ссылку на видео или фото!")
            return

        if not save_path or not os.path.exists(save_path):
            QMessageBox.warning(self, "Внимание", "Укажите корректную папку сохранения!")
            return

        self.btn_download.setEnabled(False)
        self.progress_bar.setValue(0)
        self.log(f"--- Начало загрузки: {url} ---")

        self.worker = DownloadWorker(url, save_path, mode, option, custom_filename)
        self.worker.progress_signal.connect(self.handle_progress)
        self.worker.status_signal.connect(self.log)
        self.worker.finished_signal.connect(self.handle_finished)
        self.worker.error_signal.connect(self.handle_error)
        self.worker.start()

    def handle_progress(self, d):
        if '_percent_str' in d:
            percent_str = d['_percent_str'].strip().replace('%', '')
            try:
                val = float(percent_str)
                self.progress_bar.setValue(int(val))
            except ValueError:
                pass
        speed = d.get('_speed_str', 'N/A')
        eta = d.get('_eta_str', 'N/A')
        # status message update in log periodically or keep clean

    def handle_finished(self, success, message):
        self.btn_download.setEnabled(True)
        if success:
            self.progress_bar.setValue(100)
            self.log(f"✅ {message}")
            QMessageBox.information(self, "Успех", message)
        else:
            self.log(f"❌ {message}")

    def handle_error(self, err):
        self.log(f"❌ Ошибка: {err}")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = DownloaderApp()
    window.show()
    sys.exit(app.exec())
