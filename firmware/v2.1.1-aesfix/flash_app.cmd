@echo off
setlocal
python "%~dp0flash_cli.py" --mode app %*
exit /b %errorlevel%
