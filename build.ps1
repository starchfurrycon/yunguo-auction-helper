# 一键构建 v2
python tools/make_icon.py
python tools/embed.py
python -m PyInstaller --noconfirm --clean --onefile --windowed `
  --icon "assets/yunguo.ico" --name "云果拍卖助手" `
  --collect-all ttkbootstrap --exclude-module PIL --exclude-module numpy yunguo/app_build.py
Write-Host "done: dist\云果拍卖助手.exe"
