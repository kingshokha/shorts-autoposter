"""Сборка серии. python3 build.py <WORK> <серия.py> art|preview|still <сек..>|render|all
art — слои, фон, карточки, озвучка; preview — лист из 20 кадров; render — готовый mp4 <WORK>/<slug>/<slug>.mp4"""
import sys,os,subprocess,json,time
W,E,M=os.path.abspath(sys.argv[1]),os.path.abspath(sys.argv[2]),sys.argv[3]; H=os.path.dirname(os.path.abspath(__file__)); os.environ.update(WHO_WORK=W,WHO_EP=E); sys.path.insert(0,H)
py=lambda *a:subprocess.run([sys.executable,f'{H}/{a[0]}',*map(str,a[1:])],check=True)
if not os.path.exists(f'{W}/blit.so') or os.path.getmtime(f'{W}/blit.so')<os.path.getmtime(f'{H}/blit.c'): subprocess.run(['gcc','-O3','-march=native','-ffast-math','-shared','-fPIC',f'{H}/blit.c','-o',f'{W}/blit.so','-lm'],check=True)
t0=time.time()
if M in('art','all'): py('bake.py'); py('tts.py'); print(f'art+tts {time.time()-t0:.0f}s')
if M=='look': py('bake.py')
if M in('preview','art','look','all'): py('engine.py','preview')
if M=='still': py('engine.py','still',*sys.argv[4:])
if M in('render','all'):
    from ep import OUT,SLUG; from timeline import TOTAL
    N=round(TOTAL*30); K=max(2,os.cpu_count() or 2); cut=[round(N*i/K) for i in range(K+1)]
    P=[subprocess.Popen([sys.executable,f'{H}/engine.py',str(a),str(b),f'{OUT}/part{i}.mp4']) for i,(a,b) in enumerate(zip(cut,cut[1:]))]; assert all(p.wait()==0 for p in P)
    py('sfx.py'); open(f'{OUT}/l.txt','w').write(''.join(f"file part{i}.mp4\n" for i in range(K))); ff=lambda *a:subprocess.run(['ffmpeg','-v','error','-y',*a],check=True,stderr=subprocess.DEVNULL)
    ff('-i',f'{OUT}/mix_raw.wav','-af','acompressor=threshold=-18dB:ratio=2.2:attack=8:release=120,loudnorm=I=-15:TP=-1.2:LRA=9','-ar','48000',f'{OUT}/mix.wav'); o=f'{OUT}/{SLUG}.mp4'
    ff('-f','concat','-i',f'{OUT}/l.txt','-i',f'{OUT}/mix.wav','-map','0:v','-map','1:a','-c:v','libx264','-preset','medium','-b:v','2300k','-maxrate','5000k','-bufsize','9000k','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','160k','-movflags','+faststart','-shortest',o)
    print(o); subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_name,width,height,pix_fmt,nb_frames','-show_entries','format=duration,size,bit_rate','-of','compact',o]); print(f'всего {time.time()-t0:.0f}s')
