# Kaba kurgu: kare dizileri -> sahne parçaları (yazı bindirmeli) -> birleştirme + oyun müzikleri/sesleri
import subprocess, os
F = 'D:/Oyunlarım/Beyond The Eye/Fix13/'
K = F + 'work/fragman/kare/'
Y = F + 'work/fragman/yazi/'
P = F + 'work/fragman/parca/'
G = F + 'Godot/'
os.makedirs(P, exist_ok=True)
os.makedirs(F + 'Fragman', exist_ok=True)
FPS = 60


def run(a):
    r = subprocess.run(a, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-1500:])
        raise SystemExit(1)


# (ad, [(dizi, başlangıç, kare)], yazı, yazı başı sn, yazı sonu sn, kararma)
S = [
    ('01', [('yildiz', 0, 300)], 'y1', 1.2, 4.6, None),
    ('02', [('uyanis', 0, 300)], 'y2', 1.4, 4.4, None),
    ('03', [('bolgeler', 6 + 96 * z, 90) for z in range(4)], None, 0, 0, None),
    ('04', [('koc', 90, 120)], 'y4', 0.15, 1.95, None),
    ('05', [('dovus', 40, 600)], None, 0, 0, None),
    ('06', [('lutuf', 4, 300)], 'y6', 0.3, 2.3, None),
    ('07', [('gecit', b * 110 + 4, n) for b, n in enumerate([100, 90, 80, 75, 70, 65, 60])], 'y7', 0.2, 1.9, None),
    ('08', [('dusus', 0, 150), ('kara', 0, 30)], 'y8', 1.2, 2.9, (0.6, 1.0)),
    ('09', [('balik', 0, 110)], None, 0, 0, None),
]
parts = []
for name, seq, txt, t0, t1, fade in S:
    lst = P + name + '.txt'
    n = 0
    with open(lst, 'w', encoding='utf-8') as fo:
        for d, st, cnt in seq:
            for i in range(st, st + cnt):
                fn = (K + d + '/%05d.jpg' % i) if d != 'kara' else (Y + 'kara.png')
                fo.write("file '%s'\nduration %.6f\n" % (fn, 1.0 / FPS))
                n += 1
    dur = n / FPS
    a = ['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', lst]
    vf = '[0:v]fps=60,scale=1920:1080,format=yuv420p'
    if fade:
        vf += ',fade=out:st=%.3f:d=%.3f' % fade
    vf += '[v0]'
    if txt:
        a += ['-loop', '1', '-t', '%.3f' % dur, '-i', Y + txt + '.png']
        vf += ';[1:v]format=rgba,fade=in:st=%.2f:d=0.35:alpha=1,fade=out:st=%.2f:d=0.35:alpha=1[t];[v0][t]overlay=format=auto[v]' % (t0, t1 - 0.35)
    else:
        vf += ';[v0]null[v]'
    a += ['-filter_complex', vf, '-map', '[v]', '-t', '%.4f' % dur, '-r', '60', '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-pix_fmt', 'yuv420p', P + name + '.mp4']
    run(a)
    parts.append((name, dur))
    print(name, round(dur, 3))
# 10: başlık kartı 4 sn
run(['ffmpeg', '-y', '-loop', '1', '-t', '4', '-i', Y + 'baslik.png', '-vf', 'fps=60,format=yuv420p,fade=in:st=0:d=0.8,fade=out:st=3.4:d=0.6',
     '-r', '60', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', P + '10.mp4'])
parts.append(('10', 4.0))
with open(P + 'hepsi.txt', 'w') as fo:
    for n, _ in parts:
        fo.write("file '%s%s.mp4'\n" % (P, n))
run(['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', P + 'hepsi.txt', '-c', 'copy', P + 'goruntu.mp4'])
st = {}
t = 0.0
for n, d in parts:
    st[n] = t
    t += d
total = t
print('baslangiclar', {k: round(v, 2) for k, v in st.items()}, 'toplam', round(total, 2))

# ses: oyunun kendi müzikleri ve sesleri
M = G + 'assets/music/'
A = G + 'audio/'
ins = [M + 'awakening.mp3', A + 'bossroar_1.ogg', M + 'boss.ogg', A + 'parry_1.ogg', A + 'heavyhit_1.ogg', M + 'boss.ogg']
e4 = st['04'] + 0.25
fc = (
    "[0:a]atrim=0:%.3f,asetpts=N/SR/TB,volume='if(lt(t,5),0.22+0.13*t/5,0.85)':eval=frame,afade=in:st=0:d=1.5,afade=out:st=%.3f:d=0.5[a0];"
    % (st['04'], st['04'] - 0.5)
    + "[1:a]adelay=%d|%d,volume=1.1[a1];" % (e4 * 1000, e4 * 1000)
    + "[2:a]atrim=0:%.3f,asetpts=N/SR/TB,afade=in:st=0:d=0.15,afade=out:st=%.3f:d=0.6,adelay=%d|%d,volume=0.9[a2];"
    % (st['08'] - st['05'], st['08'] - st['05'] - 0.6, st['05'] * 1000, st['05'] * 1000)
    + "[3:a]adelay=%d|%d,volume=0.9[a3];" % ((st['08'] + 1.1) * 1000, (st['08'] + 1.1) * 1000)
    + "[4:a]adelay=%d|%d,volume=1.2[a4];" % ((st['10'] - 0.05) * 1000, (st['10'] - 0.05) * 1000)
    + "[5:a]atrim=start=119.3,asetpts=N/SR/TB,afade=in:st=0:d=0.3,afade=out:st=3.2:d=0.8,adelay=%d|%d,volume=0.9[a5];"
    % (st['10'] * 1000, st['10'] * 1000)
    + "[a0][a1][a2][a3][a4][a5]amix=inputs=6:normalize=0:duration=longest,atrim=0:%.3f,alimiter=limit=0.95[a]" % total
)
a = ['ffmpeg', '-y']
for i in ins:
    a += ['-i', i]
a += ['-filter_complex', fc, '-map', '[a]', '-c:a', 'pcm_s16le', P + 'ses.wav']
run(a)
out = F + 'Fragman/BeyondTheEye_Fragman_TR_kaba.mp4'
run(['ffmpeg', '-y', '-i', P + 'goruntu.mp4', '-i', P + 'ses.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-shortest', out])
print('ok', out)
