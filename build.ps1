# Build with the current Windows Python. Use the already checked-in icons.
$ErrorActionPreference = "Stop"
Push-Location -LiteralPath $PSScriptRoot
try {
    python -m unittest discover -s tests
    if ($LASTEXITCODE -ne 0) { throw "Tests failed" }
    $version = python -c "from yunguo.app import VERSION; print(VERSION)"
    if ($LASTEXITCODE -ne 0 -or $version -notmatch '^\d+\.\d+\.\d+$') { throw "Invalid version" }
    $name = "yunguo-auction-helper-v$version"
    $fileVersion = $version.Replace(".", ",") + ",0"
    New-Item -ItemType Directory -Path build -Force | Out-Null
    @"
VSVersionInfo(
    ffi=FixedFileInfo(filevers=($fileVersion), prodvers=($fileVersion),
                      mask=63, flags=0, OS=0x40004, fileType=1, subtype=0, date=(0,0)),
    kids=[StringFileInfo([StringTable("040904B0", [
        StringStruct("FileDescription", "Yunguo Auction Helper"),
        StringStruct("FileVersion", "$version"),
        StringStruct("OriginalFilename", "$name.exe"),
        StringStruct("ProductName", "Yunguo Auction Helper"),
        StringStruct("ProductVersion", "$version")])]),
        VarFileInfo([VarStruct("Translation", [1033, 1200])])])
"@ | Set-Content -Encoding ascii -LiteralPath "build/version.txt"
    python -m PyInstaller --noconfirm --onefile --windowed --noupx `
        --version-file "build/version.txt" `
        --paths . --icon "assets/yunguo.ico" --add-data "assets/avatar.png:assets" `
        --name $name yunguo/app.py
    if ($LASTEXITCODE -ne 0) { throw "Build failed" }
    Get-FileHash -LiteralPath "dist\$name.exe" -Algorithm SHA256 | Format-List
} finally {
    Pop-Location
}
