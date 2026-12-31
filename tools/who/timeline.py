import json,random
from ep import *
D=json.load(open(f'{OUT}/tts.json')); V=[];T=[];FPS=30; Q=lambda x:round(x*FPS)/FPS; t=0; rnd=random.Random(SLUG); prev=None
for i,r in enumerate(R):
    oth=[q['c'] for q in R if q['c']!=r['c']]
    while True:
        rnd.shuffle(oth)
        if oth[0]!=prev: break
    hop=oth+[r['c']] if i<4 else [r['c']]; prev=r['c']
    q=D[f'{i}q']['dur']; d=dict(t0=t); a=t+(.12 if i==0 else .30); V.append((a,f'{i}q')); s0=a+q+.12
    d['hops']=[(Q(s0+k*.41),c) for k,c in enumerate(hop)]; last=d['hops'][-1][0]; d['zin']=Q(last+(.55 if i<4 else 1.25)); x=d['zin']+.62; d['easy']=[]
    for k,_ in enumerate(r['easy']): n=f'{i}'+'ab'[k]; V.append((x,n)); d['easy'].append(Q(x)); x+=D[n]['dur']+.26
    d['main']=Q(x+.04); V.append((d['main'],f'{i}w')); x=d['main']+D[f'{i}w']['dur']+.62
    d['sent']=x; V.append((x,f'{i}s')); d['words']=[x+w for w in D[f'{i}s']['words']]; x+=D[f'{i}s']['dur']; d['zout']=Q(x+.28); T.append(d); t=Q(d['zout']+.32)
END0=t; V.append((t+.45,'o')); CUT=Q(t+.45+D['o']['dur']+.75); x=CUT+.35
for n in('e1','e2','e3'): V.append((x,n)); x+=D[n]['dur']+.3
TOTAL=Q(x+.7)
