Транскрибация для Windows
=========================

1. Установите Python 3.12 с https://www.python.org/downloads/windows/
   (отметьте «Add python.exe to PATH»; Python 3.14 не подходит).

2. Распакуйте этот архив в любую папку.

3. Запустите Transkribaciya.cmd двойным кликом.

4. При первом запуске подтвердите установку Whisper + ffmpeg из приложения.

Данные и логи: %LOCALAPPDATA%\Transkribaciya\
Зона-дроп работает (tkinterdnd2), как на macOS.

Системный ffmpeg не обязателен — приложение скачает через imageio-ffmpeg.
Опционально: winget install Gyan.FFmpeg
