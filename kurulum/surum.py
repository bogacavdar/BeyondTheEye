# Yayın klasöründe surum.txt üretir: python surum.py 0.23 <yukle klasörü>
# Klasörde BeyondTheEye-Windows.zip ve BeyondTheEye-Kurulum.exe bulunmalı; surum.txt de aynı sürüme yüklenir.
import sys,os,re,hashlib,zipfile
no,k=sys.argv[1:3]; A=f'https://github.com/bogacavdar/BeyondTheEye/releases/download/v{no}/'
sha=lambda f:hashlib.sha256(open(os.path.join(k,f),'rb').read()).hexdigest()
z,b='BeyondTheEye-Windows.zip','BeyondTheEye-Kurulum.exe'
assert any(no+'.exe' in n for n in zipfile.ZipFile(os.path.join(k,z)).namelist()),'zip başka sürüm'
kod=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'Baslatici.cs'),encoding='utf-8').read()
open(os.path.join(k,'surum.txt'),'w',newline='\n').write(f'surum={no}\nadres={A}{z}\nboyut={os.path.getsize(os.path.join(k,z))}\nsha256={sha(z)}\nbaslatici={re.search(r"BASLATICI = (\d+)",kod)[1]}\nbaslatici_adres={A}{b}\nbaslatici_sha256={sha(b)}\n')
