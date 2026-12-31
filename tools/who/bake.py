"""Рисует слои персонажей, эффекты, фон, карточки -> $WHO_WORK/<slug>/art, ui"""
import json,numpy as np,cv2,os
from ep import *; import kit; from kit import *; import fxlib; from rooms import room; from shot import Shot,FONT
SC=1.25; meta=dict(ch={},fx={},geo={})
def go():
    s=Shot(1000,1300,SC)
    def save(inner,name,vb='-50 -50 1000 1300',tex=True):
        p=f'{OUT}/art/{name}.png'; s.svg(inner,p,vb=vb,tex=tex); im=cv2.imread(p,-1); ys,xs=np.where(im[...,3]>2)
        if not len(xs): return None
        x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1; im=im[y0:y1,x0:x1]; cv2.imwrite(p,im); o=[float(v) for v in vb.split()[:2]]
        return [name,o[0]+x0/SC,o[1]+y0/SC,(x1-x0)/SC,(y1-y0)/SC]
    comp={}
    for r in R:
        c=r['c']; meta['ch'][c]={}; g=dict(top=9e9,left=9e9,right=0)
        for p in 'AB':
            ls=r[p]['layers']() if 'layers' in r[p] else person(r['look'],r[p],r['base'],r.get('props',''),r.get('back','')); L_=[]
            for i,l in enumerate(ls):
                a=save(l[1],f'{c}_{p}{i}')
                if not a: continue
                d=dict(role=l[0],a=a[:3],piv=l[3] if len(l)>3 else None)
                if len(l)>2 and l[2]:
                    b=save(l[2],f'{c}_{p}{i}b'); d['blink']=b[:3]
                L_.append(d)
                if l[0]!='static': g['top']=min(g['top'],a[2]); g['left']=min(g['left'],a[1]); g['right']=max(g['right'],a[1]+a[3])
                if l[0]=='head': g['head'+p]=a[1:]
            meta['ch'][c][p]=L_
            if p=='B': comp[c]=''.join(l[1] for l in ls)
        meta['geo'][c]=g
    names={'qb'}
    for r in R:
        for p in 'AB': names|=fxlib.need(r[p].get('fxs',[]))
    for n in names: meta['fx'][n]=save(fxlib.sprite(n,EP.get('sprites',{})),'fx_'+n,vb='-500 -650 1000 1300',tex=n!='qb')[:3]
    s.close(); b=Shot(1680,2520,1); b.svg(room(EP['room']),f'{OUT}/art/room.png',bg='#fff',vb='-300 -300 1680 2520'); b.close()
    json.dump(meta,open(f'{OUT}/art/meta.json','w')); cards(comp)
def cards(comp):
    CSS=FONT+open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'cards.css')).read(); P=Shot(960,820,1); U={}
    FIT="document.querySelectorAll('.fit').forEach(e=>{let f=parseFloat(getComputedStyle(e).fontSize);const m=e.parentElement.clientWidth-(e.dataset.r|0);while(e.scrollWidth>m&&f>24){f-=1;e.style.fontSize=f+'px'}})"
    def shot(body,name,js=None):
        P.html(f'<style>{CSS}</style>{body}',f'{OUT}/ui/{name}.png'); P.pg.evaluate(FIT); P.pg.screenshot(path=f'{OUT}/ui/{name}.png',omit_background=True); return P.pg.evaluate(js) if js else None
    q="(s)=>{const r=document.querySelector(s).getBoundingClientRect();return [r.x,r.y,r.width,r.height]}"
    tit=lambda i:f'<div class="t"><span class="fit" data-r="110">{T1}</span><b>{i}</b></div>'
    for i,r in enumerate(R):
        w=f'<div class="who">{r["who"]}</div><div class="w"><span class="fit" data-r="150">{r["w"]}?</span><span class="lv">{r["lv"]}</span></div><div class="tr"></div>'
        U[f'h{i}']=dict(track=shot(f'<div class="hc"><div style="visibility:hidden">{tit("1 / 5")}</div>{w}</div>',f'h{i}',f'({q})(".tr")'))
        shot(f'<div class="hc" style="background:none;box-shadow:none">{tit(f"{i+1} / 5")}</div>',f't{i}')
        W=r['s'].split(); ws=' '.join(f'<span class="ww">{x}</span>'+('<br>' if x[-1] in '.!?' and k<len(W)-1 else '') for k,x in enumerate(W))
        inner=''.join(f'<div class="e"><i>{a}</i><span>{b}</span></div>' for a,b in r['easy'])+f'<div class="m"><i><span>{r["lv"]}</span></i><b class="fit" data-r="140" style="font-weight:800">{r["w"]}</b></div><div class="g"><i>Meaning</i><span>{r["m"]}</span></div><div class="s">{ws}</div>'+(f'<div class="src">{EP.get("src","Levels: Oxford, CEFR-J")}</div>' if i==0 else '')
        for st in('dim','act','done'): d=shot(f'<div class="dc {st}">{inner}</div>',f'd{i}_{st}','()=>{const f=e=>{const r=e.getBoundingClientRect();return [r.x,r.y,r.width,r.height]};return {card:f(document.querySelector(".dc")),e:[...document.querySelectorAll(".e")].map(f),m:f(document.querySelector(".m")),mw:f(document.querySelector(".m b")),s:f(document.querySelector(".s")),w:[...document.querySelectorAll(".ww")].map(f)}}')
        shot(f'<div class="dc dbg"><div style="visibility:hidden">{inner}</div></div>',f'd{i}_bg'); U[f'd{i}']=d
        U['c_'+r['c']]=shot(f'<div class="chip">{r["w"]}</div>','c_'+r['c'],f'({q})(".chip")')
    shot(f'<div class="hc" style="padding-bottom:36px"><div class="t"><span class="fit">{T1}</span></div><div style="font-weight:800;font-size:68px;line-height:78px;margin-top:10px;letter-spacing:-.5px">5 words for {EP.get("your","your "+N1)},<br>up to {TOP_}</div></div>','hend')
    P.close(); json.dump(U,open(f'{OUT}/ui/ui.json','w'))
    S9=Shot(1000,1300,1); e=[R[i] for i in EP.get('end',(0,2,4))]
    for r in e: S9.svg(comp[r['c']],f'{OUT}/ui/p_{r["c"]}.png',vb='-50 -50 1000 1300')
    S9.close(); E=Shot(1080,1920,1)
    def ph(r,x,y,rt,bg,z,sc=1):
        hx,hy,hw,hh=meta['geo'][r['c']]['headB']; k=.56; cx=hx+hw/2 if hw<330 else 450; al=';text-align:right' if rt>0 else ''
        return f'<div class="ph" style="left:{x}px;top:{y}px;transform:rotate({rt}deg) scale({sc});z-index:{z}"><div class="im" style="background:{bg}"><img src="file://{OUT}/ui/p_{r["c"]}.png" style="position:absolute;width:{1000*k}px;left:{153-(cx+50)*k:.0f}px;top:{150-(hy+hh/2+50)*k:.0f}px"></div><div class="b" style="right:22px{al}"><i>{r["lv"]}</i><div class="wd">{r["w"]}</div>{"<p>"+r["m"]+"</p>" if rt==0 else ""}</div></div>'
    body=f'''<div style="position:absolute;left:0;top:1300px;width:1080px;height:640px;background:#f2b134"></div><div class="fr" style="position:absolute;left:110px;top:288px;font-weight:700;font-size:40px;letter-spacing:0">@machovee_eng</div>
    <div class="fr" style="position:absolute;left:106px;top:350px;width:860px;font-weight:650;font-size:104px;line-height:112px"><span class="fit" style="display:inline-block;white-space:nowrap;position:relative;z-index:2">Which {O1}</span><br><span style="background:linear-gradient(transparent 58%,#fbdc9c 58%,#fbdc9c 94%,transparent 94%);padding-right:10px">are you?</span></div>
    <div style="position:absolute;left:110px;top:586px;font-weight:750;font-size:38px">Tell us in the comments.</div>{ph(e[0],84,742,-9,'#cfdde2',1)}{ph(e[1],666,742,9,'#e6d5ea',1)}{ph(e[2],375,700,0,'#fbe3b4',3,1.06)}
    <div class="fr" style="position:absolute;left:110px;top:1346px;font-weight:700;font-size:44px;line-height:50px;letter-spacing:-.3px">New words<br><span style="font-size:32px;line-height:40px">every day</span></div><div class="fr" style="position:absolute;left:430px;top:1352px;background:#17171a;color:#fff;border-radius:46px;padding:19px 40px 24px;font-weight:650;font-size:40px;line-height:44px;letter-spacing:0">+ &nbsp;Follow @machovee_eng</div>'''
    E.html(f'<style>{CSS}body{{background:#f6f3ec}}</style>{body}',f'{OUT}/ui/end.png',bg='#fff'); E.pg.evaluate(FIT)
    E.pg.evaluate("document.querySelectorAll('.wd').forEach(e=>{let f=50;while(e.scrollWidth>e.clientWidth&&f>22){f--;e.style.fontSize=f+'px'}})"); E.pg.screenshot(path=f'{OUT}/ui/end.png'); E.close()
if __name__=='__main__': go()
