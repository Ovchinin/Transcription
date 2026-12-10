@echo off
REM Лаунчер «Транскрибация» для Windows (двойной клик).
setlocal EnableExtensions
cd /d "%~dp0"

where powershell >nul 2>&1
if errorlevel 1 (
  echo PowerShell не найден. Установите PowerShell или запустите launcher.ps1 вручную.
  pause
  exit /b 1
)

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0launcher.ps1" %*
set EXITCODE=%ERRORLEVEL%
if not "%EXITCODE%"=="0" (
  echo.
  echo Приложение завершилось с кодом %EXITCODE%. См. логи в %%LOCALAPPDATA%%\Transkribaciya\logs\
  pause
)
exit /b %EXITCODE%
