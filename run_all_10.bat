@echo off
setlocal EnableExtensions
chcp 65001 >nul
title Mini Clip Maker - 10 English Shorts

set "PACKAGE_DIR=%~dp0"
for %%I in ("%PACKAGE_DIR%.") do set "PACKAGE_DIR=%%~fI"

set "APP_DIR="
if exist "%PACKAGE_DIR%\main.py" set "APP_DIR=%PACKAGE_DIR%"
if not defined APP_DIR if exist "%PACKAGE_DIR%\..\main.py" (
    for %%I in ("%PACKAGE_DIR%\..") do set "APP_DIR=%%~fI"
)

if not defined APP_DIR (
    echo ERROR: No encuentro main.py.
    echo Extrae este paquete dentro de la carpeta raiz de Mini Clip Maker,
    echo o copia run_all_10.bat y la carpeta guiones a la raiz del proyecto.
    pause
    exit /b 1
)

if /I not "%PACKAGE_DIR%"=="%APP_DIR%" (
    if not exist "%APP_DIR%\guiones" mkdir "%APP_DIR%\guiones"
    for %%F in ("%PACKAGE_DIR%\guiones\*.txt") do (
        if exist "%%~fF" copy /Y "%%~fF" "%APP_DIR%\guiones\" >nul
    )
)

cd /d "%APP_DIR%"
py -3.12 --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: No se encontro Python 3.12 con el comando py -3.12.
    pause
    exit /b 1
)

set "FAIL=0"
echo.
echo ==============================================
echo  MINI CLIP MAKER - GENERAR 10 VIDEOS EN SERIE
echo ==============================================
echo Los videos se procesaran uno por uno.
echo No cierres esta ventana mientras se generan.
echo.

call :run "Can You Answer This Interview Question in English?" "01_job_interview_about_yourself.txt"
call :run "How to Disagree Politely in English" "02_polite_disagreement.txt"
call :run "Stop Saying I Am Agree! English Mistake" "03_i_agree_not_i_am_agree.txt"
call :run "3 Phrasal Verbs You Can Use at Work" "04_three_phrasal_verbs.txt"
call :run "Actually vs Currently English Mistake" "05_actually_vs_currently.txt"
call :run "Small Talk in English One Easy Question" "06_small_talk_in_english.txt"
call :run "Make Your English Emails More Professional" "07_professional_email_phrase.txt"
call :run "What to Say When You Need Time to Think in English" "08_buy_time_while_speaking.txt"
call :run "Stop Saying Very Good 3 Better English Words" "09_better_than_very_good.txt"
call :run "Stop Translating Word by Word in English" "10_stop_translating_word_by_word.txt"

echo.
echo ==============================================
if "%FAIL%"=="0" (
    echo FINISHED: los 10 comandos terminaron sin errores reportados.
) else (
    echo FINISHED WITH ERRORS: revisa los mensajes anteriores.
)
echo Los videos se guardan en clips\ segun la configuracion del proyecto.
echo ==============================================
pause
exit /b %FAIL%

:run
echo.
echo ------------------------------------------------
echo Generando: %~1
echo Guion: %~2
echo ------------------------------------------------
py -3.12 main.py --guion "%~1" "%~2"
if errorlevel 1 (
    echo [ERROR] Fallo este guion: %~2
    set "FAIL=1"
) else (
    echo [OK] Termino este guion: %~2
)
exit /b 0
