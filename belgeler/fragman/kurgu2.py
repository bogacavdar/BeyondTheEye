# İkinci kurgu: kare dizileri -> sahne parçaları (yazı bindirmeli) -> birleştirme; ses: oyunun müzikleri ve sesleri,
# olay günlüklerinden vuruş/savuşturma/atılma/kükreme sesleri, müzik vuruşlarda geri çekilir (sidechain).
# 5-7. sahnelerin kesmeleri boss müziğinin vuruşuna (125 BPM) oturur. Çıktı en çok 28 MB, ses tepesi -1 dBFS altı.
import subprocess, os, json
F = 'D:/Oyunlarım/Beyond The Eye/Fix13/'
K = F + 'work/fragman/kare/'
Y = F + 'work/fragman/yazi/'
P = F + 'work/fragman/parca2/'
G = F + 'Godot/'
A = G + 'audio/'
M = G + 'assets/music/'
os.makedirs(P, exist_ok=True)
FPS = 60
BEAT = 0.47891          # boss.ogg vuruş aralığı (ölçülen)
BPH = 0.419             # boss.ogg'da ilk vuruşun yeri


def run(a):
    r = subprocess.run(a, capture_output=True, text=True)
    if r.returncode != 0:
        print(' '.join(a)[:400])
        print(r.stderr[-2500:])
        raise SystemExit(1)
    return r


def ev(shot):
    return json.load(open(K + shot + '/olay.json', encoding='utf-8'))


def nb(b):
    return int(round(b * BEAT * FPS))


# --- sahne planı: her parça (dizi, başlangıç karesi, kare sayısı); 'tut' = ilk kareyi tekrarla
gec_act = {}
cur = None
for f, k in ev('gecit'):
    if k.startswith('boss:'):
        cur = int(k[5:])
    if k == 'st:act' and cur is not None and cur not in gec_act:
        gec_act[cur] = f
order = [3, 4, 7, 6, 8, 9, 10]
gec_beats = [4, 3, 3, 3, 2, 2, 2]
gec = []
for i, z in enumerate(order):
    n = nb(gec_beats[i])
    base = i * 140
    a = gec_act.get(z, base + 40)
    st = max(base, min(base + 140 - n, a - int(n * 0.42)))
    gec.append(('gecit', st, n))

S = [
    ('01', [('yildiz', 0, 300)], 'y1', 1.0, 4.7, None),
    ('02', [('uyanis', 0, 300)], 'y2', 0.7, 3.4, None),
    ('03', [('bolgeler', 6 + 96 * z, 90) for z in range(4)], None, 0, 0, None),
    ('04', [('koc', 0, 120)], 'y4', 0.15, 1.95, None),
    ('05', [('d_yakin', 10, nb(4)), ('d_atilma', 4, nb(3)), ('d_savus', 10, 80), ('d_savus', 150, nb(5) - 80),
            ('d_agir', 0, nb(4)), ('d_kalabalik', 20, nb(5))], None, 0, 0, None),
    ('06', [('lutuf', 297 - nb(10) + 1, nb(10))], 'y6', 0.25, 2.1, None),
    ('07', gec, 'y7', 0.2, 1.95, None),
    ('08', [('dusus', 0, 120), ('kara', 0, 60)], 'y8', 1.35, 2.95, 'star'),
    ('09', [('tut', 0, 18), ('balik', 0, 162)], None, 0, 0, None),
]

parts = []
for name, seq, txt, t0, t1, extra in S:
    lst = P + name + '.txt'
    n = 0
    with open(lst, 'w', encoding='utf-8') as fo:
        for d, st, cnt in seq:
            for i in range(st, st + cnt):
                if d == 'kara':
                    fn = Y + 'kara.png'
                elif d == 'tut':
                    fn = K + 'balik/00000.jpg'
                else:
                    fn = K + d + '/%05d.jpg' % i
                assert os.path.exists(fn), fn
                fo.write("file '%s'\nduration %.6f\n" % (fn, 1.0 / FPS))
                n += 1
    dur = n / FPS
    a = ['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', lst]
    vf = '[0:v]fps=60,scale=1920:1080:in_range=pc:out_range=tv,format=yuv420p'
    if extra == 'star':
        vf += ',fade=out:st=1.45:d=0.6'
    vf += '[v0]'
    last = 'v0'
    ni = 1
    if extra == 'star':
        a += ['-loop', '1', '-t', '%.3f' % dur, '-i', Y + 'yildiz.png']
        vf += ';[%d:v]format=rgba,fade=in:st=1.75:d=0.5:alpha=1[s];[%s][s]overlay=format=auto[vs]' % (ni, last)
        last = 'vs'
        ni += 1
    if txt:
        a += ['-loop', '1', '-t', '%.3f' % dur, '-i', Y + txt + '.png']
        vf += ';[%d:v]format=rgba,fade=in:st=%.2f:d=0.3:alpha=1,fade=out:st=%.2f:d=0.3:alpha=1[t];[%s][t]overlay=format=auto[v]' % (ni, t0, t1 - 0.3, last)
    else:
        vf += ';[%s]null[v]' % last
    a += ['-filter_complex', vf, '-map', '[v]', '-t', '%.4f' % dur, '-r', '60', '-c:v', 'libx264', '-crf', '16', '-preset', 'fast', '-pix_fmt', 'yuv420p', P + name + '.mp4']
    run(a)
    parts.append((name, dur, seq))
    print(name, round(dur, 3))
run(['ffmpeg', '-y', '-loop', '1', '-t', '4', '-i', Y + 'baslik.png', '-vf', 'fps=60,scale=in_range=pc:out_range=tv,format=yuv420p,fade=in:st=0:d=0.7,fade=out:st=3.4:d=0.6',
     '-r', '60', '-c:v', 'libx264', '-crf', '16', '-preset', 'fast', '-pix_fmt', 'yuv420p', P + '10.mp4'])
parts.append(('10', 4.0, []))
with open(P + 'hepsi.txt', 'w') as fo:
    for n, _, _ in parts:
        fo.write("file '%s%s.mp4'\n" % (P, n))
run(['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', P + 'hepsi.txt', '-c', 'copy', P + 'goruntu.mp4'])
st = {}
t = 0.0
for n, d, _ in parts:
    st[n] = t
    t += d
total = t
print('baslangiclar', {k: round(v, 2) for k, v in st.items()}, 'toplam', round(total, 2))

# --- ses olayları: kare dizisi olaylarını zaman çizelgesine taşı
SND = {'swing': [A + 'swing_%d.ogg' % i for i in (1, 2, 3, 4)], 'hit': [A + 'hit_%d.ogg' % i for i in (1, 2, 3)],
       'heavy': [A + 'heavyhit_1.ogg'], 'parry': [A + 'parry_1.ogg'], 'dash': [A + 'cut_1.ogg'],
       'roar': [A + 'bossroar_%d.ogg' % i for i in (1, 2, 3)], 'fall': [A + 'hurt_1.ogg']}
VOL = {'swing': 0.55, 'hit': 0.6, 'heavy': 0.9, 'parry': 1.0, 'dash': 0.55, 'roar': 0.9, 'fall': 0.8}
fx = []   # (zaman, tür)
cache = {}
for name, dur, seq in parts:
    if name in ('01', '02', '03', '10'):
        continue
    tt = st[name]
    for d, s0, cnt in seq:
        if d in ('kara', 'tut'):
            tt += cnt / FPS
            continue
        if d not in cache:
            cache[d] = ev(d)
        for f, k in cache[d]:
            if s0 <= f < s0 + cnt:
                tm = tt + (f - s0) / FPS
                if k in ('swing', 'hit', 'parry', 'dash', 'roar', 'fall'):
                    fx.append((tm, k))
                if k == 'st:act' and name == '07':
                    fx.append((tm, 'heavy'))
        tt += cnt / FPS
fx.append((st['04'] + 0.2, 'roar'))
fx.append((st['10'] - 0.04, 'heavy'))                # 9. sahne vuruş anında kesilir: büyük vuruş
fx.append((st['08'] + 1.85, 'parry'))                # karartmada tek çınlama
# aynı anda çok ses olmasın: 40 ms içindeki aynı türü ele
fx.sort()
clean = []
for tm, k in fx:
    if clean and clean[-1][1] == k and tm - clean[-1][0] < 0.06:
        continue
    clean.append((tm, k))
fx = clean
print('ses olayi', len(fx))

ins = [M + 'awakening.mp3', M + 'boss.ogg', M + 'boss.ogg']
fc = []
fc.append("[0:a]atrim=0:%.3f,asetpts=N/SR/TB,volume='if(lt(t,5),0.22+0.13*t/5,0.8)':eval=frame,afade=in:st=0:d=1.2,afade=out:st=%.3f:d=0.5[aw]" % (st['04'], st['04'] - 0.5))
gend = st['08'] - st['05']
fc.append("[1:a]atrim=start=%.3f,asetpts=N/SR/TB,atrim=0:%.3f,afade=in:st=0:d=0.05,afade=out:st=%.3f:d=0.45,volume=0.85,adelay=%d|%d[bm]" % (BPH, gend, gend - 0.45, st['05'] * 1000, st['05'] * 1000))
fc.append("[2:a]atrim=start=119.3,asetpts=N/SR/TB,afade=in:st=0:d=0.3,afade=out:st=3.2:d=0.8,volume=0.85,adelay=%d|%d[tl]" % (st['10'] * 1000, st['10'] * 1000))
k_i = {}
lbl = []
for j, (tm, k) in enumerate(fx):
    lst = SND[k]
    c = k_i.get(k, 0)
    k_i[k] = c + 1
    ins.append(lst[c % len(lst)])
    idx = len(ins) - 1
    fc.append("[%d:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=%.2f,adelay=%d|%d[e%d]" % (idx, VOL[k], tm * 1000, tm * 1000, j))
    lbl.append('[e%d]' % j)
fc.append("%samix=inputs=%d:normalize=0:duration=longest,apad=whole_dur=%.3f,asplit=2[sfx][key]" % (''.join(lbl), len(lbl), total + 0.1))
fc.append("[aw][bm][tl]amix=inputs=3:normalize=0:duration=longest,aformat=sample_rates=48000:channel_layouts=stereo[mus]")
fc.append("[mus][key]sidechaincompress=threshold=0.04:ratio=5:attack=4:release=220:makeup=1[md]")
fc.append("[md][sfx]amix=inputs=2:normalize=0:duration=longest,atrim=0:%.3f,alimiter=limit=0.8:level=false[a]" % total)
a = ['ffmpeg', '-y']
for i in ins:
    a += ['-i', i]
a += ['-filter_complex', ';'.join(fc), '-map', '[a]', '-ar', '48000', '-c:a', 'pcm_s16le', P + 'ses.wav']
run(a)

out = F + 'Fragman/BeyondTheEye_Fragman_TR.mp4'
X = ['-c:v', 'libx264', '-preset', 'slow', '-b:v', '3650k', '-maxrate', '6000k', '-bufsize', '8000k', '-profile:v', 'high', '-level', '4.2',
     '-pix_fmt', 'yuv420p', '-color_range', 'tv', '-passlogfile', P + 'pass']
run(['ffmpeg', '-y', '-i', P + 'goruntu.mp4'] + X + ['-pass', '1', '-an', '-f', 'null', '-'])
run(['ffmpeg', '-y', '-i', P + 'goruntu.mp4', '-i', P + 'ses.wav', '-map', '0:v', '-map', '1:a'] + X +
    ['-pass', '2', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', '-shortest', out])
for f in os.listdir(P):
    if f.startswith('pass'):
        os.remove(P + f)
print('ok', out, os.path.getsize(out))
json.dump({'st': st, 'fx': fx}, open(P + 'zaman.json', 'w'))
