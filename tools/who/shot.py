import sys,os
WK=os.environ['WHO_WORK']
from lib import DEFS
from playwright.sync_api import sync_playwright
FONT="".join("@font-face{font-family:%s;src:url(file://%s/fonts/%s);font-weight:100 900}"%(f,WK,n) for f,n in(("Atk","Atk.ttf"),("Fr","Fraunces.ttf")))
class Shot:
    def __init__(s,w,h,sc): 
        s.p=sync_playwright().start(); s.b=s.p.chromium.launch(); s.pg=s.b.new_page(viewport=dict(width=w,height=h),device_scale_factor=sc); s.w,s.h=w,h
    def svg(s,inner,path,tex=True,bg=None,vb=None):
        vb=vb or f'0 0 {s.w} {s.h}'
        html=f'<style>{FONT}body{{margin:0;background:{bg or "transparent"}}}</style><svg width="{s.w}" height="{s.h}" viewBox="{vb}" xmlns="http://www.w3.org/2000/svg">{DEFS}<g{" filter=\"url(#tex)\"" if tex else ""}>{inner}</g></svg>'
        s.html(html,path,bg)
    def html(s,html,path,bg=None):
        open(WK+'/_t.html','w').write(html); s.pg.goto('file://'+WK+'/_t.html'); s.pg.evaluate('document.fonts.ready'); s.pg.screenshot(path=path,omit_background=not bg)
    def close(s): s.b.close(); s.p.stop()
