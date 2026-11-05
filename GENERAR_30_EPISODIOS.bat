@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if not exist "main.py" (
  echo [ERROR] Put this BAT in the Mini Clip Maker project root, next to main.py.
  pause
  exit /b 1
)
if not exist "guiones\english_course" (
  echo [ERROR] The guiones\english_course folder is missing.
  pause
  exit /b 1
)
set "PY_CMD=py -3.12"
echo.
echo ===============================================================
echo Generating episode 01 / 30: Sentence Structure, Auxiliaries, Questions and Negatives
echo ===============================================================
%PY_CMD% main.py --guion "01_sentence-structure-auxiliaries-questions-and-negatives" "guiones\english_course\01_sentence-structure-auxiliaries-questions-and-negatives.txt"
if errorlevel 1 (
  echo [ERROR] Episode 01 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 02 / 30: Present Simple, Present Continuous and Stative Verbs
echo ===============================================================
%PY_CMD% main.py --guion "02_present-simple-present-continuous-and-stative-verbs" "guiones\english_course\02_present-simple-present-continuous-and-stative-verbs.txt"
if errorlevel 1 (
  echo [ERROR] Episode 02 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 03 / 30: Past Simple, Past Continuous and Irregular Verbs
echo ===============================================================
%PY_CMD% main.py --guion "03_past-simple-past-continuous-and-irregular-verbs" "guiones\english_course\03_past-simple-past-continuous-and-irregular-verbs.txt"
if errorlevel 1 (
  echo [ERROR] Episode 03 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 04 / 30: Future with Will, Going To and Present Continuous
echo ===============================================================
%PY_CMD% main.py --guion "04_future-with-will-going-to-and-present-continuous" "guiones\english_course\04_future-with-will-going-to-and-present-continuous.txt"
if errorlevel 1 (
  echo [ERROR] Episode 04 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 05 / 30: Articles, Countable Nouns and Quantifiers
echo ===============================================================
%PY_CMD% main.py --guion "05_articles-countable-nouns-and-quantifiers" "guiones\english_course\05_articles-countable-nouns-and-quantifiers.txt"
if errorlevel 1 (
  echo [ERROR] Episode 05 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 06 / 30: Comparatives, Superlatives and Intensifiers
echo ===============================================================
%PY_CMD% main.py --guion "06_comparatives-superlatives-and-intensifiers" "guiones\english_course\06_comparatives-superlatives-and-intensifiers.txt"
if errorlevel 1 (
  echo [ERROR] Episode 06 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 07 / 30: Prepositions of Time, Place and Movement
echo ===============================================================
%PY_CMD% main.py --guion "07_prepositions-of-time-place-and-movement" "guiones\english_course\07_prepositions-of-time-place-and-movement.txt"
if errorlevel 1 (
  echo [ERROR] Episode 07 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 08 / 30: Present Perfect versus Past Simple
echo ===============================================================
%PY_CMD% main.py --guion "08_present-perfect-versus-past-simple" "guiones\english_course\08_present-perfect-versus-past-simple.txt"
if errorlevel 1 (
  echo [ERROR] Episode 08 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 09 / 30: Present Perfect Simple versus Continuous
echo ===============================================================
%PY_CMD% main.py --guion "09_present-perfect-simple-versus-continuous" "guiones\english_course\09_present-perfect-simple-versus-continuous.txt"
if errorlevel 1 (
  echo [ERROR] Episode 09 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 10 / 30: Past Perfect Simple and Past Perfect Continuous
echo ===============================================================
%PY_CMD% main.py --guion "10_past-perfect-simple-and-past-perfect-continuous" "guiones\english_course\10_past-perfect-simple-and-past-perfect-continuous.txt"
if errorlevel 1 (
  echo [ERROR] Episode 10 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 11 / 30: Future Continuous and Future Perfect
echo ===============================================================
%PY_CMD% main.py --guion "11_future-continuous-and-future-perfect" "guiones\english_course\11_future-continuous-and-future-perfect.txt"
if errorlevel 1 (
  echo [ERROR] Episode 11 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 12 / 30: Used To, Would, Be Used To and Get Used To
echo ===============================================================
%PY_CMD% main.py --guion "12_used-to-would-be-used-to-and-get-used-to" "guiones\english_course\12_used-to-would-be-used-to-and-get-used-to.txt"
if errorlevel 1 (
  echo [ERROR] Episode 12 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 13 / 30: Modals for Ability, Permission, Obligation and Advice
echo ===============================================================
%PY_CMD% main.py --guion "13_modals-for-ability-permission-obligation-and-advice" "guiones\english_course\13_modals-for-ability-permission-obligation-and-advice.txt"
if errorlevel 1 (
  echo [ERROR] Episode 13 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 14 / 30: Modals of Deduction and Probability
echo ===============================================================
%PY_CMD% main.py --guion "14_modals-of-deduction-and-probability" "guiones\english_course\14_modals-of-deduction-and-probability.txt"
if errorlevel 1 (
  echo [ERROR] Episode 14 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 15 / 30: Zero and First Conditionals
echo ===============================================================
%PY_CMD% main.py --guion "15_zero-and-first-conditionals" "guiones\english_course\15_zero-and-first-conditionals.txt"
if errorlevel 1 (
  echo [ERROR] Episode 15 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 16 / 30: Second Conditional
echo ===============================================================
%PY_CMD% main.py --guion "16_second-conditional" "guiones\english_course\16_second-conditional.txt"
if errorlevel 1 (
  echo [ERROR] Episode 16 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 17 / 30: Third Conditional and Mixed Conditionals
echo ===============================================================
%PY_CMD% main.py --guion "17_third-conditional-and-mixed-conditionals" "guiones\english_course\17_third-conditional-and-mixed-conditionals.txt"
if errorlevel 1 (
  echo [ERROR] Episode 17 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 18 / 30: Wish, If Only and Should Have
echo ===============================================================
%PY_CMD% main.py --guion "18_wish-if-only-and-should-have" "guiones\english_course\18_wish-if-only-and-should-have.txt"
if errorlevel 1 (
  echo [ERROR] Episode 18 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 19 / 30: Gerunds, Infinitives and Meaning Changes
echo ===============================================================
%PY_CMD% main.py --guion "19_gerunds-infinitives-and-meaning-changes" "guiones\english_course\19_gerunds-infinitives-and-meaning-changes.txt"
if errorlevel 1 (
  echo [ERROR] Episode 19 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 20 / 30: Defining and Non-defining Relative Clauses
echo ===============================================================
%PY_CMD% main.py --guion "20_defining-and-non-defining-relative-clauses" "guiones\english_course\20_defining-and-non-defining-relative-clauses.txt"
if errorlevel 1 (
  echo [ERROR] Episode 20 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 21 / 30: Passive Voice and Have Something Done
echo ===============================================================
%PY_CMD% main.py --guion "21_passive-voice-and-have-something-done" "guiones\english_course\21_passive-voice-and-have-something-done.txt"
if errorlevel 1 (
  echo [ERROR] Episode 21 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 22 / 30: Reported Speech, Questions and Requests
echo ===============================================================
%PY_CMD% main.py --guion "22_reported-speech-questions-and-requests" "guiones\english_course\22_reported-speech-questions-and-requests.txt"
if errorlevel 1 (
  echo [ERROR] Episode 22 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 23 / 30: Indirect Questions and Question Tags
echo ===============================================================
%PY_CMD% main.py --guion "23_indirect-questions-and-question-tags" "guiones\english_course\23_indirect-questions-and-question-tags.txt"
if errorlevel 1 (
  echo [ERROR] Episode 23 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 24 / 30: Connectors for Narrating, Contrasting and Arguing
echo ===============================================================
%PY_CMD% main.py --guion "24_connectors-for-narrating-contrasting-and-arguing" "guiones\english_course\24_connectors-for-narrating-contrasting-and-arguing.txt"
if errorlevel 1 (
  echo [ERROR] Episode 24 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 25 / 30: Phrasal Verbs, Collocations and Word Formation
echo ===============================================================
%PY_CMD% main.py --guion "25_phrasal-verbs-collocations-and-word-formation" "guiones\english_course\25_phrasal-verbs-collocations-and-word-formation.txt"
if errorlevel 1 (
  echo [ERROR] Episode 25 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 26 / 30: Everyday Vocabulary: Work, Travel, Health and Technology
echo ===============================================================
%PY_CMD% main.py --guion "26_everyday-vocabulary-work-travel-health-and-technology" "guiones\english_course\26_everyday-vocabulary-work-travel-health-and-technology.txt"
if errorlevel 1 (
  echo [ERROR] Episode 26 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 27 / 30: English Pronunciation, Stress, Rhythm and Linking
echo ===============================================================
%PY_CMD% main.py --guion "27_english-pronunciation-stress-rhythm-and-linking" "guiones\english_course\27_english-pronunciation-stress-rhythm-and-linking.txt"
if errorlevel 1 (
  echo [ERROR] Episode 27 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 28 / 30: Listening Comprehension: Main Ideas and Inference
echo ===============================================================
%PY_CMD% main.py --guion "28_listening-comprehension-main-ideas-and-inference" "guiones\english_course\28_listening-comprehension-main-ideas-and-inference.txt"
if errorlevel 1 (
  echo [ERROR] Episode 28 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 29 / 30: Reading Comprehension: Arguments and Meaning in Context
echo ===============================================================
%PY_CMD% main.py --guion "29_reading-comprehension-arguments-and-meaning-in-context" "guiones\english_course\29_reading-comprehension-arguments-and-meaning-in-context.txt"
if errorlevel 1 (
  echo [ERROR] Episode 29 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo ===============================================================
echo Generating episode 30 / 30: Speaking and Writing: Debates, Emails and Arguments
echo ===============================================================
%PY_CMD% main.py --guion "30_speaking-and-writing-debates-emails-and-arguments" "guiones\english_course\30_speaking-and-writing-debates-emails-and-arguments.txt"
if errorlevel 1 (
  echo [ERROR] Episode 30 failed. Stopping the batch.
  pause
  exit /b 1
)
echo.
echo [OK] All 30 episodes finished successfully.
pause
exit /b 0
