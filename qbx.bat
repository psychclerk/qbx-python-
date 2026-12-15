@echo off
rem QBX launcher.
rem
rem Usage:
rem   qbx.bat                       -> interactive shell hint
rem   qbx.bat script.bas            -> run a QBX program
rem   qbx.bat ide [file.bas]        -> run the Python IDE
rem
rem When this batch is double-clicked (or started with cmd /c), the console
rem window would normally close the moment the QBX program exits. The final
rem "cmd /k" below drops into an interactive shell in the same console
rem instead, so the console stays live: you can run another program, or
rem type "exit" to close it when you are done.
rem
rem If you run this from an already-open command prompt, you will get a
rem nested shell after each run; type "exit" to return to your prompt.

python -m qbx %*

echo.
echo QBX session ended - console kept open. Type "exit" to close.
cmd /k
