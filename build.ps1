# 一键构建
python tools/make_icon.py
python tools/embed.py
python -m PyInstaller --noconfirm --clean --onefile --windowed `
  --icon "assets/yunguo.ico" --name "云果拍卖助手" `
  --collect-all winsdk --exclude-module numpy --exclude-module PIL yunguo/app_build.py
Write-Host "done: dist\云果拍卖助手.exe"
