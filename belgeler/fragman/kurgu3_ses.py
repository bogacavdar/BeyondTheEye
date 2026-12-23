# Üçüncü sürüm: görüntü aynı, yalnızca açılış müziği değişti (awakening -> menu.ogg; lisansı bilinmeyen parça çıktı).
# Zamanlar parca2/zaman.json'dan; görüntü yeniden kodlanmaz.
import json, os, subprocess, shutil
F = 'D:/Oyunlarım/Beyond The Eye/Fix13/'
P = F + 'work/fragman/parca2/'
s = open(F + 'work/fragman/kurgu2.py', encoding='utf-8').read()
z = json.load(open(P + 'zaman.json'))
A = F + 'Godot/audio/'; M = F + 'Godot/assets/music/'
st = z['st']; fx = z['fx']; total = 51.917; BPH = 0.419
i = s.index('SND = {'); exec(s[i:s.index('fx = []', i)])
i = s.index('ins = ['); j = s.index("out = F + 'Fragman")
b = s[i:j].replace("awakening.mp3", "menu.ogg")
b = b.replace("[0:a]atrim=0:%.3f,asetpts=N/SR/TB,volume='if(lt(t,5),0.22+0.13*t/5,0.8)':eval=frame",
              "[0:a]atrim=start=1.5,asetpts=N/SR/TB,atrim=0:%.3f,volume='if(lt(t,5),0.45+0.35*t/5,1.0)':eval=frame")
assert 'menu.ogg' in b and 'start=1.5' in b
def run(a):
    r = subprocess.run(a, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode: print(r.stderr[-2000:]); raise SystemExit(1)
exec(b.replace("'ses.wav'", "'ses3.wav'"))
out = F + 'Fragman/BeyondTheEye_Fragman_TR.mp4'
old = F + 'work/fragman/BeyondTheEye_Fragman_TR_eski_muzik.mp4'
if not os.path.exists(old): shutil.copy2(out, old)
run(['ffmpeg', '-y', '-i', old, '-i', P + 'ses3.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', '-shortest', out])
print('ok', os.path.getsize(out))
