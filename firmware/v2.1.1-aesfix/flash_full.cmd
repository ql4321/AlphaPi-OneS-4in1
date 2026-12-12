@echo off
setlocal
python "%~dp0flash_cli.py" --mode full %*
exit /b %errorlevel%
