@echo off
rem ============================================================
rem  Compilation d'OMSI Asset Checker en executable Windows
rem  Prerequis : Python 3.10+ installe, pip fonctionnel
rem  Usage : double-cliquer sur build_exe.exe ou l'executer
rem          depuis une invite de commandes
rem ============================================================
echo.
echo [1/3] Installation des dependances...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pyinstaller

echo.
echo [2/3] Verification des tests...
python -m pytest tests -q
if errorlevel 1 (
    echo Les tests ont echoue : compilation annulee.
    pause
    exit /b 1
)

echo.
echo [3/3] Compilation de l'executable...
pyinstaller --clean --noconfirm OMSI_Asset_Checker.spec
if errorlevel 1 (
    echo La compilation a echoue.
    pause
    exit /b 1
)

echo.
echo Termine ! L'executable se trouve dans :
echo   dist\OMSI-Asset-Checker\OMSI-Asset-Checker.exe
echo.
pause
