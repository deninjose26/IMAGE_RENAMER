@echo off
echo Creating executable...
pip install pyinstaller
pyinstaller --clean --noconfirm ReNameX.spec
echo.
echo Build complete! The executable is in the 'dist' folder.
echo.
pause
