# BeyondTheEye-Kurulum.exe'yi derler: bash derle.sh
cd "$(dirname "$0")"
MSYS_NO_PATHCONV=1 /c/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe /nologo /codepage:65001 /target:winexe /optimize+ /platform:anycpu /out:BeyondTheEye-Kurulum.exe \
 /win32icon:ikon.ico /win32manifest:app.manifest /resource:arka.jpg,arka.jpg /r:System.Windows.Forms.dll /r:System.Drawing.dll /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll Baslatici.cs
