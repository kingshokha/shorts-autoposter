import numpy as np,soundfile as sf
from scipy.signal import butter,sosfilt,resample_poly,fftconvolve
from timeline import *
SR=48000; N=int(TOTAL*SR); vo=np.zeros(N); fx=np.zeros((N,2)); rng=np.random.default_rng(3)
def bp(x,a,b): return sosfilt(butter(2,[a,b],'band',fs=SR,output='sos'),x)
def add(t,x,g=1,pan=0):
    i=int(t*SR); x=x[:max(0,N-i)]; fx[i:i+len(x),0]+=x*g*(1-max(0,pan)); fx[i:i+len(x),1]+=x*g*(1+min(0,pan))
T_=lambda d:np.arange(int(d*SR))/SR
for t,n in V:
    x,sr=sf.read(f'{OUT}/tts/{n}.wav'); x=resample_poly(x,2,1); x=sosfilt(butter(2,75,'high',fs=SR,output='sos'),x); i=int(t*SR); vo[i:i+len(x)]+=x[:N-i]/max(np.sqrt(np.mean(x**2)),1e-4)*.085
def tick(f): t=T_(.07); return np.sin(2*np.pi*f*t)*np.exp(-t*85)+.4*np.sin(2*np.pi*f*2.7*t)*np.exp(-t*150)
def whoosh(d=.6,up=1):
    n=rng.normal(size=int(d*SR)); t=T_(d)/d; o=np.zeros_like(n); 
    for k in range(6): c=(300*2**(k*.75)); w=np.exp(-((t-(.2+.1*k if up else .75-.1*k))/.17)**2); o+=bp(n,c*.7,c*1.4)*w
    return o*np.sin(np.pi*t)**1.2
def pop(f=420): t=T_(.11); return np.sin(2*np.pi*np.cumsum(f*(1+1.6*np.exp(-t*55)))/SR)*np.exp(-t*42)
def bell(fs,d=.9,k=5): t=T_(d); return sum(np.sin(2*np.pi*f*t+i)*np.exp(-t*(k+i*1.6))/(i+1.3) for i,f in enumerate(fs))
def snore(d=1.1):
    t=T_(d); n=rng.normal(size=len(t)); f=62+16*t/d; saw=(np.cumsum(f)/SR)%1; e=np.sin(np.pi*np.clip(t/d,0,1))**1.4
    a=bp(n*(1-saw)**2,160,900)*2+bp((1-saw)**5-.2,90,700)*.9; w=T_(.55); wh=np.sin(2*np.pi*np.cumsum(1050-350*w/.55)/SR)*np.sin(np.pi*w/.55)**2*.10+bp(rng.normal(size=len(w)),900,2600)*np.sin(np.pi*w/.55)**2*.10
    return np.concatenate([a*e,np.zeros(int(.12*SR)),wh])
def clatter():
    o=np.zeros(int(1.0*SR))
    for t0 in(0,.07,.16,.22,.34,.47,.62): f=rng.uniform(700,1500); x=(np.sin(2*np.pi*f*T_(.12))*.5+bp(rng.normal(size=int(.12*SR)),f*.7,f*2.2)*1.3)*np.exp(-T_(.12)*48)*rng.uniform(.4,1); i=int(t0*SR); o[i:i+len(x)]+=x
    t=T_(.6); sp=bp(rng.normal(size=len(t)),500,5200)*np.exp(-t*8)*(1-np.exp(-t*60))*.8; o[int(.05*SR):int(.05*SR)+len(sp)]+=sp
    for i in range(9): x=np.sin(2*np.pi*np.cumsum(600+rng.uniform(300,900)*T_(.06)/.06)/SR)*np.exp(-T_(.06)*55)*.25; j=int(rng.uniform(.2,.85)*SR); o[j:j+len(x)]+=x[:len(o)-j]
    return o
def alarm(d=.85): t=T_(d); g=(np.sin(2*np.pi*21*t)>-.2)*1.; g=np.convolve(g,np.ones(200)/200,'same'); return (np.sin(2*np.pi*2150*t)+.6*np.sin(2*np.pi*2790*t)+.35*np.sin(2*np.pi*4320*t))*g*np.minimum(1,(d-t)*9)*np.minimum(1,t*60)
def paper():
    o=np.zeros(int(1.2*SR))
    for i in range(10): d=rng.uniform(.05,.14); x=bp(rng.normal(size=int(d*SR)),1800,8500)*np.hanning(int(d*SR)); j=int(rng.uniform(0,1.0)*SR); o[j:j+len(x)]+=x*rng.uniform(.3,1)
    return o
def peek(): t=T_(.42); f=340+330*np.sin(np.pi*t/.42*.9)**2+22*np.sin(2*np.pi*9*t); p=2*np.pi*np.cumsum(f)/SR; return (np.sin(p)+.3*np.sin(2*p))*np.sin(np.pi*t/.42)**.7
def popper():
    t=T_(.25); b=bp(rng.normal(size=len(t)),200,6000)*np.exp(-t*38)*1.8+np.sin(2*np.pi*np.cumsum(180*np.exp(-t*16))/SR)*np.exp(-t*20); o=np.zeros(int(1.6*SR)); o[:len(b)]+=b
    for i in range(16): x=np.sin(2*np.pi*rng.choice([2093,2637,3136,4186,5274])*T_(.35))*np.exp(-T_(.35)*13)*.13; j=int((.08+i*.06)*SR); o[j:j+len(x)]+=x
    return o
def glide(f0,f1,d,vib=0,h=.3): t=T_(d); f=f0+(f1-f0)*t/d+vib*np.sin(2*np.pi*7*t); p=2*np.pi*np.cumsum(f)/SR; return (np.sin(p)+h*np.sin(2*p)+h*.5*np.sin(3*p))*np.sin(np.pi*np.clip(t/d,0,1))**.6
def cat(*x): return np.concatenate(x)
sil=lambda d:np.zeros(int(d*SR))
def noise(d,a,b,k=8): t=T_(d); return bp(rng.normal(size=len(t)),a,b)*np.exp(-t*k)*(1-np.exp(-t*300))
def babble(d=1.1,f=210):
    t=T_(d); ff=f*(1+.18*np.sin(2*np.pi*2.3*t)+.08*np.sin(2*np.pi*5.1*t)); saw=((np.cumsum(ff)/SR)%1)*2-1; g=np.clip(np.sin(2*np.pi*6.2*t),0,1)**.6
    o=bp(saw,350,900)*(.6+.4*np.sin(2*np.pi*3.1*t))+bp(saw,1100,2400)*.6*(.5+.5*np.sin(2*np.pi*4.3*t+1)); return o*g*np.sin(np.pi*t/d)**.5
SFX=dict( # имя: (звук, громкость)
 snore=(lambda:snore(.62),.075),clatter=(lambda:cat(whoosh(.3,1)*.7,clatter()),.12),alarm=(alarm,.03),paper=(paper,.07),peek=(peek,.045),popper=(popper,.15),
 sob=(lambda:cat(glide(520,360,.32,18),sil(.08),glide(500,330,.34,20),sil(.06),glide(470,300,.4,22)),.035),laugh=(lambda:cat(*[cat(glide(430-i*18,360-i*18,.09),sil(.05)) for i in range(6)]),.045),growl=(lambda:bp((((np.cumsum(70+14*np.sin(2*np.pi*3*T_(.9)))/SR)%1)*2-1),90,700)*np.sin(np.pi*T_(.9)/.9),.10),
 steam=(lambda:noise(.8,2500,9000,3.5),.09),munch=(lambda:cat(*[cat(noise(.11,700,4200,30),sil(.09)) for _ in range(5)]),.16),gulp=(lambda:cat(glide(260,120,.12),sil(.05),glide(180,320,.09)),.10),boing=(lambda:(lambda t:np.sin(2*np.pi*np.cumsum(180+160*np.exp(-t*5)*np.sin(2*np.pi*11*t))/SR)*np.exp(-t*5))(T_(.7)),.12),
 heartbeat=(lambda:cat(*[cat(glide(75,48,.13,0,.1),sil(.08),glide(68,42,.13,0,.1),sil(.3)) for _ in range(2)]),.35),coins=(lambda:sum(np.pad(bell([2600+i*230,4100+i*170],.35,13),(int(i*.07*SR),int((8-i)*.07*SR))) for i in range(8)),.05),buzz=(lambda:cat(*[cat(bp(np.sign(np.sin(2*np.pi*155*T_(.22))),120,900),sil(.12)) for _ in range(2)]),.06),
 ding=(lambda:bell([1318,1976,2637],1.0,4),.07),sad=(lambda:cat(glide(392,385,.28,5),glide(370,362,.28,5),glide(349,300,.7,12)),.05),harp=(lambda:sum(np.pad(bell([f,f*2],.6,6),(int(i*.05*SR),int((9-i)*.05*SR))) for i,f in enumerate((523,587,659,784,880,1047,1175,1319,1568,1760))),.05),
 thud=(lambda:glide(110,45,.22,0,.2)+noise(.22,100,900,22)*.8,.25),slam=(lambda:noise(.35,80,2500,16)*1.5+np.pad(glide(90,40,.2),(0,int(.15*SR))),.20),kiss=(lambda:cat(glide(900,1700,.05),noise(.06,1800,6000,60)),.09),camera=(lambda:cat(noise(.05,1500,7000,70),sil(.06),noise(.07,1200,6000,55)),.13),
 babble=(babble,.10),gasp=(lambda:noise(.38,900,5000,2)*np.linspace(.2,1,int(.38*SR)),.08),sigh=(lambda:noise(.8,350,2600,3),.09),yawn=(lambda:glide(240,420,.45,4)*.7,.05),splash=(lambda:noise(.6,400,5000,7),.12),creak=(lambda:glide(180,310,.5,30,.7),.045),whip=(lambda:whoosh(.25,1),.12),zap=(lambda:bp(np.sign(np.sin(2*np.pi*np.cumsum(900-1400*T_(.3))/SR)),300,6000)*np.exp(-T_(.3)*7),.06),
 bubbles=(lambda:cat(*[cat(glide(300+rng.uniform(0,300),700+rng.uniform(0,400),.06),sil(.05)) for _ in range(8)]),.07),drum=(lambda:cat(noise(.1,150,3500,30),sil(.06),noise(.1,150,3500,30),sil(.14),noise(.5,3000,12000,7)),.12),plane=(lambda:bp(rng.normal(size=int(1.0*SR)),80,900)*np.sin(np.pi*T_(1.0))**1,.10),bell=(lambda:bell([880,1760,2640],1.0,3.5),.06),cough=(lambda:cat(noise(.13,300,2600,18),sil(.1),noise(.16,300,2400,15)),.16),chime=(lambda:cat(bell([1047,2093],.35,6),bell([784,1568],.8,4)),.06),none=(lambda:np.zeros(10),0))
if __name__=='__main__':
    PAN={r['c']:dict(BL=-.45,BC=0,BR=.45,FL=-.35,FR=.35)[r['slot']] for r in R}
    for i,d in enumerate(T):
        for k,(t,c) in enumerate(d['hops']): add(t,tick(820+90*k if k<len(d['hops'])-1 or i==4 else 1500),.085,PAN[c])
        add(d['hops'][-1][0]+.06,bell([1568,2349,3136],.5,9),.045); add(d['zin']-.02,whoosh(.72,1),.11); add(d['zout']-.02,whoosh(.66,0),.085); add(d['main']-.02,pop(300),.16)
        q=R[i].get('sfx',[]); q=[q] if isinstance(q,str) else q; at=d['main']+D[f'{i}w']['dur']*.85
        for z in q: # 'имя' или ('имя', сдвиг от конца слова, множитель громкости)
            n,o,m=(z,0,1) if isinstance(z,str) else (tuple(z)+(0,1))[:3] if len(z)<3 else z; f,g=SFX[n]; add(at+o,f(),g*m)
        add(d['zout']+.72,pop(520),.17,PAN[R[i]['c']])
    add(CUT-.04,whoosh(.4,1),.10); add(CUT+.02,bell([784,1175,1568,2349],1.2,4),.05)
    ir=np.exp(-T_(.28)*22)*rng.normal(size=int(.28*SR)); ir=bp(ir,300,6000); ir/=np.sqrt((ir**2).sum())
    wet=fftconvolve(vo,ir)[:N]*.045
    mix=np.stack([vo+wet,vo+wet],1)+fx+np.stack([fftconvolve(fx[:,k],ir)[:N]*.12 for k in(0,1)],1)
    sf.write(f'{OUT}/mix_raw.wav',mix/max(1,np.abs(mix).max()/.95),SR)
