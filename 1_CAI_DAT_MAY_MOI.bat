@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ========================================================================
echo   CAI DAT HE THONG NHAN DIEN CU CHI NGON TAY Y TE (AI 3D + IoT)
echo ========================================================================
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo [LOI] Chua tim thay Python trong PATH!
    echo Hay cai Python 3.11 hoac 3.12 tai https://www.python.org/downloads/
    echo va nho tich o "Add python.exe to PATH" khi cai dat.
    pause
    exit /b 1
)

echo [1/4] Phien ban Python hien tai:
python --version
echo.

echo [2/4] Dang nang cap pip va cai dat thu vien tu requirements.txt...
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (
    echo [LOI] Cai dat thu vien that bai! Hay kiem tra ket noi Internet.
    pause
    exit /b 1
)
echo.

echo [3/4] Kiem tra tep cau hinh rieng pc_client\secrets_local.py...
if not exist "pc_client\secrets_local.py" (
    copy "pc_client\secrets_local.example.py" "pc_client\secrets_local.py" >nul
    echo [TAO MOI] Da tao pc_client\secrets_local.py tu ban mau.
    echo          Hay mo file nay de sua SERIAL_PORT (COM), BOT_TOKEN va CHAT_ID!
) else (
    echo [OK] Da co san pc_client\secrets_local.py.
)
echo.

echo [4/4] Kiem tra nap cac thu vien AI va Serial...
python -c "import cv2, mediapipe, serial, requests, numpy; print('[OK] Tat ca 5 thu vien (OpenCV, MediaPipe, PySerial, Requests, NumPy) san sang!')"
if errorlevel 1 (
    echo [LOI] Kiem tra import that bai!
    pause
    exit /b 1
)

echo.
echo ========================================================================
echo   HOAN TAT! Hay sua cong COM trong pc_client\secrets_local.py
echo   roi bam dup vao "2_CHAY_HE_THONG.bat" de khoi dong he thong.
echo ========================================================================
pause
