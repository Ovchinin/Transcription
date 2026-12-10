Транскрибация для Linux / Alt Linux
===================================

Вариант A — скрипт установки (рекомендуется на Alt Linux)
---------------------------------------------------------
1. Распакуйте архив transcription-linux.tar.gz
2. Установите зависимости системы (пример для Alt):

     su - -c 'apt-get update'
     su - -c 'apt-get install python3 python3-module-venv python3-module-tkinter \
       python3-module-pip ffmpeg'

   На Ubuntu/Debian аналогично: python3 python3-venv python3-tk ffmpeg

3. Запустите:

     ./install_alt.sh

   Скрипт положит приложение в ~/.local/share/transkribaciya и создаст
   ярлык ~/.local/share/applications/transkribaciya.desktop

4. Запуск: из меню приложений «Транскрибация» или:

     ~/.local/share/transkribaciya/run.sh

Вариант B — без установки в меню
--------------------------------
Из каталога распакованного архива:

     ./run.sh

При первом запуске GUI предложит установить Whisper (faster-whisper).
Зона-дроп: если tkinterdnd2 встанет в venv — работает; иначе используйте «Выбрать».

Данные: ~/.local/share/transkribaciya/
