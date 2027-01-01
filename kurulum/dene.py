import http.server,threading,hashlib,zipfile,os,subprocess,shutil,time,re
W=os.getcwd(); KOK=os.path.join(W,'kök deneme'); SRV=os.path.join(W,'srv'); hata=0
for d in(KOK,SRV): shutil.rmtree(d,ignore_errors=True)
os.makedirs(SRV); KES={'n':0}; istek=[]
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def do_GET(s):
        f=os.path.join(SRV,s.path.strip('/')); istek.append((s.path,s.headers.get('Range')))
        if not os.path.exists(f): s.send_error(404); return
        b=open(f,'rb').read(); r=s.headers.get('Range'); a=int(re.match(r'bytes=(\d+)-',r)[1]) if r else 0
        s.send_response(206 if r else 200); s.send_header('Content-Length',str(len(b)-a))
        if r: s.send_header('Content-Range',f'bytes {a}-{len(b)-1}/{len(b)}')
        s.end_headers(); b=b[a:]
        if KES['n'] and f.endswith('.zip'): KES['n']-=1; s.wfile.write(b[:len(b)//2]); s.wfile.flush(); s.connection.close(); return
        s.wfile.write(b)
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); PORT=srv.server_port; threading.Thread(target=srv.serve_forever,daemon=True).start(); U=f'http://127.0.0.1:{PORT}/'
sha=lambda f:hashlib.sha256(open(f,'rb').read()).hexdigest()
def yayin(v,bozuk=False,bas=1):
    z=os.path.join(SRV,v+'.zip')
    with zipfile.ZipFile(z,'w') as q: q.write('sahte.exe',f'BeyondTheEye-Fix13-{v}.exe'); q.writestr('dolgu.bin',os.urandom(3000000))
    shutil.copy('b2.exe',SRV+'/b2.exe')
    open(SRV+'/surum.txt','w').write(f"surum={v}\nadres={U}{v}.zip\nboyut={os.path.getsize(z)}\nsha256={'0'*64 if bozuk else sha(z)}\nbaslatici={bas}\nbaslatici_adres={U}b2.exe\nbaslatici_sha256={sha('b2.exe')}\n")
def calis(exe,*a,kaynak=None):
    t=time.time(); r=subprocess.run([exe,'/kok='+KOK,'/kaynak='+(kaynak or U.rstrip('/')),'/oto',*a],timeout=60); return r.returncode,round(time.time()-t,1)
acilan=lambda:open(KOK+'/acilan.txt').read().split() if os.path.exists(KOK+'/acilan.txt') else []
durum=lambda:dict(l.strip().split('=',1) for l in open(KOK+'/durum.txt'))
def ok(ad,b,*x):
    global hata; hata+=not b; print('KUR','ok  ' if b else 'HATA',ad,*x,flush=True)
B=os.path.join(KOK,'BeyondTheEye.exe')
yayin('1.0'); KES['n']=1; r=calis(os.path.join(W,'BeyondTheEye-Kurulum.exe'))
ok('kurulum, yarida kesilen indirme surer',r[0]==0 and os.path.exists(B) and durum()['simdiki']=='1.0' and any(i[1] for i in istek),r,[i for i in istek if i[1]]); ok('kisayol',os.path.exists(KOK+'/masaustu-deneme.lnk'),open(KOK+'/baslatici.log',encoding='utf-8-sig').read()); L=subprocess.run(['powershell','-NoProfile','-c',"(New-Object -ComObject WScript.Shell).CreateShortcut('"+KOK+"/masaustu-deneme.lnk').TargetPath"],capture_output=True).stdout.decode('cp857','ignore').strip(); ok('kisayol hedefi',L.endswith('BeyondTheEye.exe'),L)
r=calis(B); ok('guncelleme yokken acar',acilan()==['1.0'],r)
yayin('1.1'); r=calis(B); ok('guncelleyip acar',acilan()[-1]=='1.1' and durum()['onceki']=='1.0',r)
yayin('1.2',bozuk=True); r=calis(B); ok('bozuk dosyada eldekini acar',acilan()[-1]=='1.1' and durum()['simdiki']=='1.1',r)
yayin('1.3'); r=calis(B); time.sleep(1); ok('coken surumden geri doner',acilan()[-2:]==['1.3','1.1'] and durum()['kotu']=='1.3',r,acilan()[-2:])
n=len(istek); r=calis(B); ok('coken surumu yeniden indirmez',acilan()[-1]=='1.1' and not any('zip' in i[0] for i in istek[n:]),r)
yayin('1.10',bas=2); r=calis(B); ok('1.10 > 1.3, baslatici yenilenir',acilan()[-1]=='1.10' and sha(B)==sha('b2.exe'),r,durum())
r=calis(B); ok('eski surumler temizlenir',sorted(os.listdir(KOK+'/surumler'))==['1.1','1.10'] and not os.path.exists(B+'.eski'),os.listdir(KOK+'/surumler'))
r=calis(B,kaynak='http://127.0.0.1:1'); ok('internet yokken acar',acilan()[-1]=='1.10' and r[1]<12,r)
open(KOK+'/durum.txt','w').write('bozuk'); r=calis(B); ok('kayit bozuksa bulur',acilan()[-1]=='1.10',r)
open(KOK+'/benim.txt','w').write('x'); r=calis(B,'/kaldir'); time.sleep(4); ok('kaldirir, yabanci dosyaya dokunmaz',sorted(os.listdir(KOK))==['acilan.txt','benim.txt'],os.listdir(KOK))
print('KUR BITTI hata=',hata)
