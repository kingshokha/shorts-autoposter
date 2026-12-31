"""Озвучка серии (Kokoro af_heart) + точные тайминги слов примера из самой модели."""
import json,os,numpy as np,soundfile as sf,onnxruntime as ort
from kokoro_onnx import Kokoro
from ep import *
MD=f'{WK}/models'; VOICE='af_heart'
def durmodel():
    p=f'{MD}/kokoro-dur.onnx'
    if not os.path.exists(p):
        import onnx; m=onnx.load(f'{MD}/kokoro-v1.0.onnx'); r=[n for n in m.graph.node if n.op_type=='Round'][0]; c=[n for n in m.graph.node if r.output[0] in n.input][0]
        m.graph.output.append(onnx.helper.make_tensor_value_info(c.output[0],1,None)); onnx.save(m,p)
    return ort.InferenceSession(p,providers=['CPUExecutionProvider'])
S={}; cap=lambda s:s[0].upper()+s[1:]; LV=lambda l:{'A':'A','B':'B','C':'C'}[l[0]]+' '+{'1':'one','2':'two'}[l[1]]
for i,r in enumerate(R):
    S[f'{i}q']=(r['q'],.95)
    for k,(l,w) in enumerate(r['easy']): S[f'{i}'+'ab'[k]]=(cap(w)+'.',.9)
    S[f'{i}w']=(cap(r.get('say',r['w']))+'.',.85); S[f'{i}s']=(r['s'],.88)
S['o']=(f"Five words for {EP.get('your','your '+N1)}, up to {LV(TOP_)}.",.98); S['e1']=(f"Which {O1} are you?",.98); S['e2']=("Tell us in the comments!",1.0); S['e3']=("Follow for new words every day.",.98)
def main():
    k=Kokoro(f'{MD}/kokoro-v1.0.onnx',f'{MD}/voices-v1.0.bin'); ses=durmodel(); out={}; PH=EP.get('phonemes',{})
    for n,(t,sp) in S.items():
        ph=k.tokenizer.phonemize(t,'en-us')
        for a,b in PH.items():
            q=k.tokenizer.phonemize(a,'en-us').strip(); ph=ph.replace(q,b)
        tok=k.tokenizer.tokenize(ph); v=k.get_voice_style(VOICE)[len(tok)]; fd={}
        for i in ses.get_inputs(): fd[i.name]=np.array([[0,*tok,0]],np.int64) if i.name in('tokens','input_ids') else v.astype('float32') if i.name=='style' else np.array([sp],np.float32 if 'float' in i.type else np.int32)
        r=ses.run(None,fd); x,d=r[0].ravel().astype('float32'),r[-1].ravel(); 
        if 'int' in [i.type for i in ses.get_inputs() if i.name=='speed'][0]: x,_=k.create(ph,voice=VOICE,speed=sp,is_phonemes=True,trim=False)
        spf=len(x)/d.sum()/24000; cs=np.concatenate([[0],np.cumsum(d)])*spf; e=np.where(np.abs(x)>.012)[0]; o=max(0,e[0]-600); off=o/24000
        y=x[o:e[-1]+2400].copy(); m=min(1200,len(y)); y[-m:]*=np.linspace(1,0,m); sf.write(f'{OUT}/tts/{n}.wav',y,24000); out[n]=dict(text=t,dur=len(y)/24000)
        if n.endswith('s'):
            ws=[];st=None
            for i,ch in enumerate(ph):
                if ch==' ':
                    if st is not None: ws.append(st); st=None
                elif st is None: st=cs[i+1]
            if st is not None: ws.append(st)
            W=t.split()
            if len(ws)!=len(W): # запасной вариант — по длине слов
                L=np.cumsum([0]+[len(w)+1 for w in W]); ws=[off+a/L[-1]*len(y)/24000 for a in L[:-1]]; print('! тайминг слов приблизительный:',t)
            out[n]['words']=[round(max(0,float(a)-off),3) for a in ws]
        print(f"{n:3s} {len(y)/24000:.2f}s {t}  /{ph}/")
    json.dump(out,open(f'{OUT}/tts.json','w'),indent=1)
if __name__=='__main__': main()
