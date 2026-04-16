@echo off
chcp 65001 >nul
taskkill /f /im msedge.exe >nul 2>&1


start cmd /k "python main.py"


timeout /t 3 /nobreak >nul

echo Set WshShell=CreateObject("WScript.Shell") >%temp%\fullscreen.vbs
echo WshShell.Run "msedge http://127.0.0.1:5000",,False >>%temp%\fullscreen.vbs
echo WScript.Sleep 1000 >>%temp%\fullscreen.vbs
echo WshShell.SendKeys "{F11}" >>%temp%\fullscreen.vbs
cscript //nologo %temp%\fullscreen.vbs
del %temp%\fullscreen.vbs