Транскрибация для Linux / Alt Linux
===================================

Установка с иконкой в меню приложений
-------------------------------------
1. Распакуйте transcription-linux.tar.gz
2. Системные пакеты (Alt):

     su - -c 'apt-get update'
     su - -c 'apt-get install python3 python3-module-venv python3-module-tkinter \
       python3-module-pip ffmpeg'

   Ubuntu/Debian: python3 python3-venv python3-tk ffmpeg

3. Запустите:

     ./install_alt.sh

   Появится:
   - ярлык в меню приложений «Транскрибация» с иконкой
   - ~/Desktop/transkribaciya.desktop (если есть рабочий стол)
   - команда ~/.local/bin/transkribaciya

4. Запуск: из меню или `transkribaciya` / `./run.sh`

Без установки в меню
--------------------
     ./run.sh

Данные: ~/.local/share/transkribaciya/
Иконки: ~/.local/share/icons/hicolor/*/apps/transkribaciya.png
