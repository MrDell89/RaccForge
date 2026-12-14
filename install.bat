@echo off
echo ============================================
echo   RaccForge — Installation
echo ============================================

python -m venv venv
call venv\Scripts\activate

pip install --upgrade pip
pip install -r raccforge\requirements.txt

echo.
echo ============================================
echo   Installation complete!
echo   Run: python main.py
echo ============================================
pause
