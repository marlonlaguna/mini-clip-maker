@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if not exist "main.py" (
  echo [ERROR] Copia este BAT junto a main.py.
  pause
  exit /b 1
)
set "PY_CMD=py -3.12"
echo.
echo ============================================================
echo Generando episodio 06 de 30
echo ============================================================
%PY_CMD% main.py --guion "06_comparatives-superlatives-and-intensifiers" "guiones\english_course\06_comparatives-superlatives-and-intensifiers.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 06 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo Generando episodio 07 de 30
echo ============================================================
%PY_CMD% main.py --guion "07_prepositions-of-time-place-and-movement" "guiones\english_course\07_prepositions-of-time-place-and-movement.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 07 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo Generando episodio 08 de 30
echo ============================================================
%PY_CMD% main.py --guion "08_present-perfect-versus-past-simple" "guiones\english_course\08_present-perfect-versus-past-simple.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 08 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo Generando episodio 09 de 30
echo ============================================================
%PY_CMD% main.py --guion "09_present-perfect-simple-versus-continuous" "guiones\english_course\09_present-perfect-simple-versus-continuous.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 09 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo Generando episodio 10 de 30
echo ============================================================
%PY_CMD% main.py --guion "10_past-perfect-simple-and-past-perfect-continuous" "guiones\english_course\10_past-perfect-simple-and-past-perfect-continuous.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 10 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo Generando episodio 11 de 30
echo ============================================================
%PY_CMD% main.py --guion "11_future-continuous-and-future-perfect" "guiones\english_course\11_future-continuous-and-future-perfect.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 11 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo Generando episodio 12 de 30
echo ============================================================
%PY_CMD% main.py --guion "12_used-to-would-be-used-to-and-get-used-to" "guiones\english_course\12_used-to-would-be-used-to-and-get-used-to.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 12 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo Generando episodio 13 de 30
echo ============================================================
%PY_CMD% main.py --guion "13_modals-for-ability-permission-obligation-and-advice" "guiones\english_course\13_modals-for-ability-permission-obligation-and-advice.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 13 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo Generando episodio 14 de 30
echo ============================================================
%PY_CMD% main.py --guion "14_modals-of-deduction-and-probability" "guiones\english_course\14_modals-of-deduction-and-probability.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 14 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo Generando episodio 15 de 30
echo ============================================================
%PY_CMD% main.py --guion "15_zero-and-first-conditionals" "guiones\english_course\15_zero-and-first-conditionals.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 15 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo Generando episodio 16 de 30
echo ============================================================
%PY_CMD% main.py --guion "16_second-conditional" "guiones\english_course\16_second-conditional.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 16 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo Generando episodio 17 de 30
echo ============================================================
%PY_CMD% main.py --guion "17_third-conditional-and-mixed-conditionals" "guiones\english_course\17_third-conditional-and-mixed-conditionals.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 17 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo Generando episodio 18 de 30
echo ============================================================
%PY_CMD% main.py --guion "18_wish-if-only-and-should-have" "guiones\english_course\18_wish-if-only-and-should-have.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 18 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo Generando episodio 19 de 30
echo ============================================================
%PY_CMD% main.py --guion "19_gerunds-infinitives-and-meaning-changes" "guiones\english_course\19_gerunds-infinitives-and-meaning-changes.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 19 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo Generando episodio 20 de 30
echo ============================================================
%PY_CMD% main.py --guion "20_defining-and-non-defining-relative-clauses" "guiones\english_course\20_defining-and-non-defining-relative-clauses.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 20 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo Generando episodio 21 de 30
echo ============================================================
%PY_CMD% main.py --guion "21_passive-voice-and-have-something-done" "guiones\english_course\21_passive-voice-and-have-something-done.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 21 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo Generando episodio 22 de 30
echo ============================================================
%PY_CMD% main.py --guion "22_reported-speech-questions-and-requests" "guiones\english_course\22_reported-speech-questions-and-requests.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 22 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo Generando episodio 23 de 30
echo ============================================================
%PY_CMD% main.py --guion "23_indirect-questions-and-question-tags" "guiones\english_course\23_indirect-questions-and-question-tags.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 23 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo Generando episodio 24 de 30
echo ============================================================
%PY_CMD% main.py --guion "24_connectors-for-narrating-contrasting-and-arguing" "guiones\english_course\24_connectors-for-narrating-contrasting-and-arguing.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 24 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo Generando episodio 25 de 30
echo ============================================================
%PY_CMD% main.py --guion "25_phrasal-verbs-collocations-and-word-formation" "guiones\english_course\25_phrasal-verbs-collocations-and-word-formation.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 25 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo Generando episodio 26 de 30
echo ============================================================
%PY_CMD% main.py --guion "26_everyday-vocabulary-work-travel-health-and-technology" "guiones\english_course\26_everyday-vocabulary-work-travel-health-and-technology.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 26 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo Generando episodio 27 de 30
echo ============================================================
%PY_CMD% main.py --guion "27_english-pronunciation-stress-rhythm-and-linking" "guiones\english_course\27_english-pronunciation-stress-rhythm-and-linking.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 27 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo Generando episodio 28 de 30
echo ============================================================
%PY_CMD% main.py --guion "28_listening-comprehension-main-ideas-and-inference" "guiones\english_course\28_listening-comprehension-main-ideas-and-inference.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 28 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo Generando episodio 29 de 30
echo ============================================================
%PY_CMD% main.py --guion "29_reading-comprehension-arguments-and-meaning-in-context" "guiones\english_course\29_reading-comprehension-arguments-and-meaning-in-context.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 29 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo Generando episodio 30 de 30
echo ============================================================
%PY_CMD% main.py --guion "30_speaking-and-writing-debates-emails-and-arguments" "guiones\english_course\30_speaking-and-writing-debates-emails-and-arguments.txt"
if errorlevel 1 (
  echo [ERROR] El episodio 30 fallo. Se detuvo el proceso.
  pause
  exit /b 1
)
echo.
echo [OK] Episodios 06 al 30 procesados.
pause
