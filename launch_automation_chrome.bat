@echo off
start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" ^
--remote-debugging-port=8989 ^
--user-data-dir="C:\Users\user\AppData\Local\Google\Chrome\User Data" ^
--profile-directory="AutomationProfile"
