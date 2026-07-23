@echo off
chcp 65001 >nul
cd /d "C:\Users\happyelements\news-digest"

echo ===== Git Commit =====
git config user.email "liyueying@example.com"
git config user.name "李玥莹"

git commit -m "feat: News Digest v1.0 - config-driven daily news with Excel + Feishu"
echo.
echo ===== Done! =====
echo Next: Create a GitHub repo at https://github.com/new
echo Then run: git_push.bat
pause
