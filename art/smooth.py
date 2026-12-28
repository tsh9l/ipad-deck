import cairocffi as C,math,base64,io
from PIL import Image
def rgb(h,a=1):return tuple(int(h[i:i+2],16)/255 for i in(1,3,5))+(a,)
K=2
def frame(c,col,outfit):
    """one 56x38 pose, facing right"""
    sleep=col==6;sit=col in(5,6);dy=4 if sit else(-.6 if col in(1,3) else 0)
    def fill(h,a=1):c.set_source_rgba(*rgb(h,a));c.fill()
    def ell(x,y,rx,ry,h,a=1):c.save();c.translate(x,y);c.scale(rx,ry);c.arc(0,0,1,0,7);c.restore();fill(h,a)
    def rr(x,y,w,h,r,colr,rot=0):
        c.save();c.translate(x+w/2,y);c.rotate(rot);c.new_sub_path();x0=-w/2;c.arc(x0+w-r,h-r,r,0,math.pi/2);c.arc(x0+r,h-r,r,math.pi/2,math.pi);c.line_to(x0,0);c.line_to(x0+w,0);c.close_path();c.restore();fill(colr)
    sw={1:(.38,-.34,-.3,.36),3:(-.3,.36,.38,-.34)}.get(col,(0,0,0,0))
    if not sit:
        rr(14,25,4.6,10.6,2.1,'#6f4a30',sw[1]);rr(33,25,4.6,10.6,2.1,'#6f4a30',sw[3])
        rr(9,25,5,11,2.3,'#8d6040',sw[0]);rr(28.5,25,5,11,2.3,'#8d6040',sw[2])
    c.save();c.translate(0,dy)
    g=C.LinearGradient(0,9,0,32);g.add_color_stop_rgba(0,*rgb('#cf9a6b'));g.add_color_stop_rgba(1,*rgb('#a06c46'))
    # body and head as one soft shape
    c.move_to(4,23);c.curve_to(3.4,14.5,10,11.2,19,11.4);c.curve_to(26,11.4,30,11,34,9.4);c.curve_to(38,7.6,44,7.8,48.5,10);c.curve_to(52.6,11.8,53.6,14,53.4,17.4);c.curve_to(53.2,21.4,50.5,23,46,23);c.curve_to(42.5,23,41,24,39.6,27);c.curve_to(38.4,30.6,36,31.8,31,31.8);c.line_to(12,31.8);c.curve_to(6.4,31.8,4.4,28.6,4,23);c.close_path();c.set_source(g);c.fill()
    ell(20,29.2,11,2.3,'#e0b48a',.35)
    if sit:
        ell(12,31,5.4,2.2,'#8d6040');ell(32,31,5,2.1,'#8d6040')
    ell(37,9.2,2.5,2.7,'#8d6040');ell(37.3,9.6,1.2,1.4,'#6f4a30')
    ell(51.6,13.4,1.5,1.1,'#5a3a28')
    c.set_line_cap(C.LINE_CAP_ROUND);c.set_source_rgba(*rgb('#5a3a28',.8));c.set_line_width(.9);c.move_to(52.4,18.4);c.curve_to(50.8,19.6,49.4,19.4,48.6,18.7);c.stroke()
    ell(43.2,18.2,1.9,1.2,'#e58f7c',.55)
    if outfit==2 and not sleep:
        c.set_source_rgba(*rgb('#20222b'));c.set_line_width(1.1);c.move_to(37.5,12.4);c.line_to(47,13);c.stroke()
        for x,w in((42.2,5),(47.8,3.4)):
            c.new_path();c.move_to(x-w/2,12.2);c.line_to(x+w/2,12.2);c.curve_to(x+w/2,16.4,x-w/2,16.4,x-w/2,12.2);fill('#20222b')
        c.set_source_rgba(1,1,1,.5);c.set_line_width(.6);c.move_to(41,13);c.line_to(42.3,13);c.stroke()
    elif col in(4,6):
        c.set_source_rgba(*rgb('#3a261c'));c.set_line_width(1.1);c.move_to(43,13.6);c.curve_to(43.8,14.6,45.2,14.6,46,13.6);c.stroke()
    else:ell(44.6,13.6,1.35,1.6,'#2c1c15');ell(45.1,13,.45,.5,'#ffffff')
    if outfit==1:
        c.set_source_rgba(*rgb('#d8dde6'));c.set_line_width(.9);c.move_to(41,9.5);c.line_to(41,1);c.stroke()
        c.new_path();c.move_to(28,7);c.curve_to(29,-2.5,53,-2.5,54,7);c.curve_to(51.8,5.4,49.4,5.4,47.4,7);c.curve_to(45.2,5.4,43,5.4,41,7);c.curve_to(39,5.4,36.8,5.4,34.6,7);c.curve_to(32.6,5.4,30.2,5.4,28,7);fill('#d98b6a')
        c.move_to(34.6,7);c.curve_to(35.4,1,46.6,1,47.4,7);c.curve_to(45.2,5.4,43,5.4,41,7);c.curve_to(39,5.4,36.8,5.4,34.6,7);fill('#efb08f')
    elif outfit!=9:mandarin(c,42.2,4.6,4)
    c.restore()
def mandarin(c,x,y,r):
    g=C.RadialGradient(x-r*.35,y-r*.4,r*.1,x,y,r*1.1);g.add_color_stop_rgba(0,*rgb('#ffc271'));g.add_color_stop_rgba(1,*rgb('#ee8a2c'))
    c.save();c.translate(x,y);c.scale(r,r*.9);c.arc(0,0,1,0,7);c.restore();c.set_source(g);c.fill()
    c.move_to(x,y-r*.8);c.curve_to(x+r*.2,y-r*1.6,x+r,y-r*1.6,x+r*1.2,y-r*1.25);c.curve_to(x+r*.9,y-r*.75,x+r*.4,y-r*.7,x,y-r*.8);c.set_source_rgba(*rgb('#6f9f6a'));c.fill()
def uri(surf,n=0):
    b=io.BytesIO();surf.write_to_png(b)
    if n:
        im=Image.open(io.BytesIO(b.getvalue())).convert('RGBA').quantize(n,method=2,dither=0);b=io.BytesIO();im.save(b,'PNG')
    return 'data:image/png;base64,'+base64.b64encode(b.getvalue()).decode()
def sheet():
    s=C.ImageSurface(C.FORMAT_ARGB32,392*K,114*K)
    for r in range(3):
        for k in range(7):
            c=C.Context(s);c.scale(K,K);c.rectangle(k*56,r*38,56,38);c.clip();c.translate(k*56+1.4,r*38+2);c.scale(.95,.95);frame(c,k,r)
    return s
def fruit():
    s=C.ImageSurface(C.FORMAT_ARGB32,36,40);c=C.Context(s);c.scale(2,2);mandarin(c,9,12,7.4);return s
SV=lambda b,w,h:'data:image/svg+xml;base64,'+base64.b64encode(('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">%s</svg>'%(w,h,w,h,b)).encode()).decode()
def hills(base,amp,seed,fill):
    pts=[(x,base-amp*(.55*math.sin(x/88+seed)+.3*math.sin(x/41+seed*2.1)+.15*math.sin(x/23+seed*3))) for x in range(0,781,26)]
    d='M0 126V%.0f'%pts[0][1]
    for a,b in zip(pts,pts[1:]):d+='Q%d %.0f %d %.1f'%(a[0],a[1],(a[0]+b[0])/2,(a[1]+b[1])/2)
    return '<path fill="%s" d="%sV126z"/>'%(fill,d)
def land(p):
    b='<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient><radialGradient id="s"><stop offset="0" stop-color="%s" stop-opacity=".55"/><stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient></defs>'%(p['g1'],p['g2'],p['sun'],p['sun'])
    if p.get('stars'):
        import random;R=random.Random(9)
        b+=''.join('<circle cx="%d" cy="%d" r="%s" fill="#fff" opacity="%s"/>'%(R.randrange(770),R.randrange(4,56),R.choice(('.6','.8','1.1')),R.choice(('.4','.6','.9'))) for _ in range(60))
    b+='<circle cx="296" cy="55" r="36" fill="url(#s)"/><circle cx="296" cy="55" r="12" fill="%s"/>'%p['sun']
    b+=hills(62,13,1.2,p['h1'])+hills(71,10,3.1,p['h2'])+hills(79,6,5.2,p['h3'])
    def tree(x,y,s):
        return '<path d="M%s %sv-%s" stroke="%s" stroke-width="%s"/><ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="%s"/><path fill="%s" d="M%s %sa%s %s 0 0 1 %s 0z" opacity=".5"/>'%(x,y,16*s,p['t'],2*s,x,y-22*s,9.5*s,12*s,p['l'],p['l2'],x-9.5*s,y-22*s,9.5*s,12*s,19*s)+''.join('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>'%(x+a*s,y+c*s,1.6*s,p['o']) for a,c in((-4,-18),(4,-24),(1,-14),(-2,-28)))
    b+='<path fill="url(#g)" d="M0 84Q200 80 400 83T770 82V126H0z"/>'
    b+=tree(344,85,1)+tree(361,85,.72)+tree(566,84,1)+tree(700,84,.8)+tree(24,85,.7)
    b+='<ellipse cx="220" cy="86" rx="50" ry="4.500" fill="%s"/><path d="M190 85.500h26M224 87.500h22" stroke="#fff" stroke-opacity=".45" stroke-linecap="round"/>'%p['w']
    return SV(b,770,126)
DAY=dict(g1='#5f8f68',g2='#2f5344',sun='#fff0cf',h1='#7fa9ad',h2='#66958c',h3='#578573',t='#5b4636',l='#3f7357',l2='#5a9070',o='#f0a04b',w='#a9cdd6')
CLOUDY=dict(DAY,sun='#c3ccd3',h1='#7e8f9b',h2='#687d86',h3='#58716f',g1='#55786a',g2='#2c4740',w='#94a9b5')
DUSK=dict(g1='#5a5a66',g2='#2c2c3c',sun='#ffdcae',h1='#a8707f',h2='#80607a',h3='#655570',t='#3b2f3a',l='#4a4a60',l2='#6a5f74',o='#f0a04b',w='#d9a090')
NIGHT=dict(g1='#26364a',g2='#141c2b',sun='#eef1f7',h1='#2b3a5c',h2='#243250',h3='#202c46',t='#1a2233',l='#22344a',l2='#2d455c',o='#c98a4e',w='#3f5b86',stars=1)
CLOUD=SV('<g fill="#fff"><ellipse cx="26" cy="12" rx="22" ry="4"/><ellipse cx="22" cy="8.500" rx="9" ry="6"/><ellipse cx="33" cy="9.500" rx="7" ry="4.500"/></g>',52,18)
HEART=SV('<path fill="#f08a9c" d="M7 12.500C2.500 9.500 1 7 1 4.700A3.200 3.200 0 0 1 7 3a3.200 3.200 0 0 1 6 1.700c0 2.300-1.500 4.800-6 7.800z"/>',14,13)
if __name__=='__main__':
    s=sheet();s.write_to_png('sm.png');im=Image.open('sm.png').convert('RGBA');bg=Image.new('RGBA',im.size,(70,110,120,255));bg.alpha_composite(im);bg.resize((im.width*2,im.height*2)).save('sm.png');print(len(uri(s,64)),len(land(DAY)),len(land(NIGHT)))
