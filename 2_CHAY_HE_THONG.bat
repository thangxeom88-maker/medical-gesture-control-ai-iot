@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ========================================================================
echo   KHOI DONG HE THONG DIEU KHIEN & CANH BAO Y TE BANG CU CHI TAY (AI + IoT)
echo   (Nhan Ctrl + C trong cua so nay de dung he thong an toan)
echo ========================================================================
echo.
python pc_client\gesture_detector.py
if errorlevel 1 (
    echo.
    echo [CANH BAO] Chuong trinh vua dung do co loi. Hay kiem tra thong bao phia tren.
    pause
)
