@echo off
chcp 65001 >nul
title 大蛇丸桌面寵物 安裝程式
echo ==========================================
echo    大蛇丸桌面寵物 安裝程式
echo ==========================================
echo.
echo 請先關掉桌面上正在執行的寵物（右鍵 - 結束），再按任意鍵繼續...
pause >nul

echo [1/4] 檢查 Python 並安裝 PySide6 ...
python --version >nul 2>&1
if errorlevel 1 (
    echo 找不到 Python！請先到 https://www.python.org/downloads/ 安裝，並勾選 Add python.exe to PATH
    pause
    exit /b 1
)
python -m pip install --upgrade PySide6
if errorlevel 1 (
    echo PySide6 安裝失敗，請把這個畫面截圖給 Claude
    pause
    exit /b 1
)

echo.
echo [2/4] 從 GitHub 下載最新版大蛇丸 ...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $z=Join-Path $env:TEMP 'desktop-pet.zip'; $x=Join-Path $env:TEMP 'desktop-pet-x'; Invoke-WebRequest 'https://codeload.github.com/rossi1122/desktop-pet/zip/refs/heads/main' -OutFile $z -UseBasicParsing; if (Test-Path $x) { Remove-Item $x -Recurse -Force }; Expand-Archive $z $x -Force; New-Item -ItemType Directory -Force 'C:\DesktopPet' | Out-Null; if (Test-Path 'C:\DesktopPet\sprites') { Remove-Item 'C:\DesktopPet\sprites' -Recurse -Force }; Copy-Item (Join-Path $x 'desktop-pet-main\*') 'C:\DesktopPet' -Recurse -Force"
if errorlevel 1 (
    echo 下載失敗，請確認網路連線，或把這個畫面截圖給 Claude
    pause
    exit /b 1
)

echo.
echo [3/4] 設定開機自動啟動 ...
for /f "delims=" %%i in ('python -c "import sys,os;print(os.path.join(os.path.dirname(sys.executable),'pythonw.exe'))"') do set "PYW=%%i"
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Startup')+'\DesktopPet.lnk'); $s.TargetPath='%PYW%'; $s.Arguments=[char]34+'C:\DesktopPet\launcher.pyw'+[char]34; $s.WorkingDirectory='C:\DesktopPet'; $s.Save()"

echo.
echo [4/4] 啟動大蛇丸 ...
start "" "%PYW%" "C:\DesktopPet\launcher.pyw"

echo.
echo ==========================================
echo  安裝完成！大蛇丸會出現在工作列上方。
echo  之後開機會自動啟動，有新功能時會自動更新，
echo  並跳出視窗告訴你更新了什麼。
echo ==========================================
pause
