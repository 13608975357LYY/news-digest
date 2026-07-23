@echo off
chcp 65001 >nul
cd /d "C:\Users\happyelements\news-digest"

echo ===== Push to GitHub =====
echo.
echo Enter your GitHub repo URL (e.g. https://github.com/YOURNAME/news-digest):
set /p REPO_URL=

git remote add origin %REPO_URL%
git branch -M main
git push -u origin main

echo.
echo ===== Done! =====
echo Your project is now live on GitHub!
pause
