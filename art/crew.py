import cairocffi as C,math
from smooth import rgb,mandarin,frame as capy,K
class D:
    def __init__(s,c):s.c=c;c.set_line_cap(C.LINE_CAP_ROUND);c.set_line_join(C.LINE_JOIN_ROUND)
    def f(s,h,a=1):s.c.set_source_rgba(*rgb(h,a));s.c.fill()
    def grad(s,y0,y1,a,b):
        g=C.LinearGradient(0,y0,0,y1);g.add_color_stop_rgba(0,*rgb(a));g.add_color_stop_rgba(1,*rgb(b));s.c.set_source(g);s.c.fill()
    def ell(s,x,y,rx,ry,h=None,a=1,g=None):
        s.c.new_path();s.c.save();s.c.translate(x,y);s.c.scale(rx,ry);s.c.arc(0,0,1,0,7);s.c.restore()
        s.grad(y-ry,y+ry,*g) if g else s.f(h,a)
    def path(s,p,h=None,g=None,a=1):
        c=s.c;c.new_path();c.move_to(*p[0])
        for q in p[1:]:c.curve_to(*q) if len(q)==6 else c.line_to(*q)
        c.close_path();ys=[p[0][1]]+[v for q in p[1:] for v in q[1::2]]
        s.grad(min(ys),max(ys),*g) if g else s.f(h,a)
    def line(s,p,h,w,a=1):
        c=s.c;c.new_path();c.move_to(*p[0])
        for q in p[1:]:c.curve_to(*q) if len(q)==6 else c.line_to(*q)
        c.set_source_rgba(*rgb(h,a));c.set_line_width(w);c.stroke()
    def eye(s,x,y,shut,h='#2c1c15',r=1.45):
        if shut:s.line([(x-1.6,y),(x-.8,y+1.1,x+.8,y+1.1,x+1.6,y)],h,1.1)
        else:s.ell(x,y,r,r*1.15,h);s.ell(x+.5,y-.6,.5,.55,'#ffffff')
def pose(k):return k in(4,6),k in(5,6),{1:1,3:-1}.get(k,0)   # eyes shut, sitting, step
def baby(c,k):
    d=D(c);shut,sit,st=pose(k);y=2.4 if sit else(-.6 if st else 0)
    if not sit:
        for x,o,h in((22,st,'#6f4a30'),(34,-st,'#6f4a30'),(18.5,-st,'#8d6040'),(31,st,'#8d6040')):d.line([(x,30),(x+o*1.8,34.4)],h,3.6)
    c.save();c.translate(0,y);d.ell(25,26.5,11,7.4,g=('#dbab7c','#b98258'))
    d.ell(35.5,20,10,9,g=('#e2b487','#c08c61'));d.ell(27.6,13,2.5,2.7,'#a57450');d.ell(27.8,13.4,1.2,1.4,'#7d5638')
    d.ell(43,22,3.6,3.2,'#d3a075');d.ell(45.2,20.4,1.2,.9,'#5a3a28');d.eye(37.6,19,shut,r=1.9);d.ell(35.8,23.4,2,1.3,'#ef9a86',.6)
    d.line([(44.4,24),(43.4,24.8,42.4,24.7,41.6,24.2)],'#5a3a28',.8)
    mandarin(c,34,8.6,2.6);c.restore()
def elder(c,k):
    d=D(c);shut,sit,st=pose(k);y=4 if sit else(-.6 if st else 0)
    capy(c,k,9)   # the grown capybara, without its fruit
    c.save();c.translate(0,y)
    d.path([(31.5,11),(33,18,35.5,24,39.5,26.5),(38,29.4),(32,27,28.6,20,27.6,11.6)],g=('#d9a45f','#b87a3c'));d.path([(29,21.5),(24,24,21,28,19.6,31.4),(25.4,30.6,29.6,28,32,25.6)],g=('#e0ae6c','#b87a3c'))
    d.line([(31,13),(32.4,19,34.6,24,38.4,27)],'#f4d9a8',.8,.8)
    for i,(x,yy,h) in enumerate(((33.6,8.6,'#f6d0d8'),(37.4,6.6,'#ffffff'),(41.4,6,'#f0a9b8'),(45.2,6.8,'#ffffff'),(48.6,8.6,'#f6d0d8'))):
        for a in range(5):d.ell(x+1.5*math.cos(a*1.257+i),yy+1.5*math.sin(a*1.257+i),1.25,1.25,h)
        d.ell(x,yy,.9,.9,'#e9b84f')
    mandarin(c,41.4,2.6,2.5);c.restore()
def snail(c,k):
    d=D(c);shut,sit,st=pose(k);e=st*1.2;h=3 if sit else 0
    d.path([(5-e,36),(9,31.6,16,30.6,24,30.8),(32,31,36,30,38.5,24+h),(39.5,19+h,48,18+h,49,24+h),(49.8+e,29,47+e,36,43+e,36)],g=('#bcd3dc','#8fb0bf'))
    d.line([(9,34.6),(43,34.6)],'#dcebf0',1,.6)
    for x,yy,r,g in((14,24,7.4,('#dfe9f2','#a7bdd1')),(31,23.4,7.2,('#dfe9f2','#a7bdd1')),(22.5,16.6,10.4,('#f4f8fc','#a7bdd1')),(22.5,25,11,('#cddae6','#93abc2'))):d.ell(x,yy,r,r if r<9 else r*.86,g=g)
    d.line([(22.5,21.6),(26.4,21.6,26.6,27,22.6,27),(16.4,27,16,17.4,22.8,17.2),(30.4,17,31.4,25,29,28)],'#7d97b0',1.5,.75)
    if sit and shut:d.line([(43,20+h),(43.4,18+h)],'#8fb0bf',1.6);d.line([(46.6,20+h),(47.4,18.4+h)],'#8fb0bf',1.6)
    else:
        for x,t in((42.6,41.4),(46.6,48.4)):d.line([(x,20.6+h),(t+e*.4,12.6+h)],'#8fb0bf',1.7);d.ell(t+e*.4,12.2+h,1.7,1.7,'#a9c6d3')
    d.eye(45.6,24.4+h,shut,'#26353f');d.ell(43,27+h,1.7,1.1,'#ef9fae',.6);d.line([(48.6,27+h),(47.8,28+h,46.8,28+h,46,27.4+h)],'#4d6672',.8)
def crab(c,k):
    d=D(c);shut,sit,st=pose(k);h=2.6 if sit else(-.5 if st else 0)
    if not sit:
        for x,o in((24,-1),(29,1),(35,-1),(40,1)):d.line([(x,29),(x+o*st*2-2,32),(x+o*st*2-1,35.4)],'#c9614a',2.2)
    else:
        for x in(24,30,36):d.line([(x,33),(x-3,35.2)],'#c9614a',2.2)
    c.save();c.translate(0,h)
    d.path([(8,18.4),(12,34.4,14,34.6,16.4,33.6),(30,28.4),(30,12.4)],g=('#eec07f','#c98d4c'))
    for a in range(4):d.line([(11.4+a*4.6,16.8-a),(15.4+a*4,33.6-a*1.5)],'#b87a3c',.8,.65);
    for a in range(3):d.line([(10,22.6+a*4),(29,15.6+a*5.6)],'#b87a3c',.8,.65)
    for x,y,r,g in((12,14.6,5.4,('#ffe9ee','#f4b9c6')),(20,9.6,7,('#fff3f5','#f4b9c6')),(27,13,5.6,('#ffe9ee','#efa6b7'))):d.ell(x,y,r,r*.95,g=g)
    d.ell(19.6,3.4,2.1,2.1,g=('#e76f6b','#b9434a'));d.line([(20,1.6),(20.4,.6,21.2,0,22.4,-.2)],'#7d8f55',.8)
    for a,(x,y) in enumerate(((15,9.6),(22,8),(25.6,10.6),(18,13),(11,13))):d.line([(x,y),(x+1.3,y+.7)],('#7fc3bd','#f0b95a','#8fa8e0')[a%3],1)
    d.ell(35,25.6,9.4,6.6,g=('#f0917a','#cf6650'))
    d.line([(41,28),(47,28.6)],'#d9735c',2.8);d.ell(49.4,26,4.2,3.7,g=('#f49c86','#d2694f'));
    d.line([(50.6,24.4),(53,22.8)],'#a84a38',.9)
    for x in(36,41):d.line([(x,21),(x+.6,15.6)],'#d9735c',1.5)
    if shut:
        for x in(36.6,41.6):d.ell(x,15,1.9,1.9,'#f0917a');d.line([(x-1.3,15),(x-.6,15.9,x+.6,15.9,x+1.3,15)],'#5a241b',.9)
    else:
        for x in(36.6,41.6):d.ell(x,14.8,2.2,2.3,'#ffffff');d.ell(x+.6,14.9,1.2,1.4,'#2c1c15');d.ell(x+.9,14.3,.4,.45,'#ffffff')
    d.line([(37,27),(38.2,28.6,40,28.6,41,27.2)],'#7a3022',.9);c.restore()
def hedgehog(c,k):
    d=D(c);shut,sit,st=pose(k);h=2.4 if sit else(-.5 if st else 0)
    if not sit:
        for x,o in((16,st),(22,-st),(33,st),(38,-st)):d.line([(x,31),(x+o*1.6,34.6)],'#a98a7c',3)
    c.save();c.translate(0,h)
    d.path([(30,17),(38,15.4,45,20,49.6,25.4),(50.6,27,49.4,28.6,47,29),(43,32.4,36,33.4,26,33)],g=('#ead2c0','#cfae9b'))
    P=[];cx,cy=24,24.6
    for i in range(23):
        a=math.radians(-6-i*9.4);r=17.6 if i%2 else 14.2;P.append((cx+r*1.05*math.cos(a),cy+r*.98*math.sin(a)))
    d.path([(37,24)]+P+[(6.6,31),(12,33.6,28,34,34,32.4)],g=('#54639c','#262d55'))
    for x,y,r in((14,17,.8),(20,12,1),(27,14,.8),(17,24,1),(25,21,1.1),(11,26,.7),(31,20,.7),(22,29,.8),(30,28,.7)):
        d.path([(x,y-r*2),(x+r*.5,y-r*.5),(x+r*2,y),(x+r*.5,y+r*.5),(x,y+r*2),(x-r*.5,y+r*.5),(x-r*2,y),(x-r*.5,y-r*.5)],'#f4dfa6',a=.95)
    d.ell(35.6,18.4,2.7,2.9,'#d9b8a4');d.ell(35.8,18.8,1.4,1.6,'#c58f86');d.ell(49.8,25.4,1.7,1.5,'#3a2a35')
    d.eye(42.6,23.4,shut,'#2a2030');d.ell(40,27,2,1.2,'#ee9a94',.6);d.line([(47.4,28),(46.4,29,45.2,28.9,44.4,28.2)],'#6d4d4d',.8);c.restore()
def cat(c,k):
    d=D(c);shut,sit,st=pose(k);B=('#4a4d5c','#24262f')
    if sit:
        d.line([(16,34),(5,36,5,27,11,28)],'#2b2d38',3.4);d.path([(14,36),(12,24,22,17,30,18),(38,19,38,28,37,36)],g=B);d.ell(34,35,4.4,1.8,'#3a3d4a');h=1.4
    else:
        d.line([(11,22),(3,20,3,11,8+st,8)],'#30323e',3.4);h=-.5 if st else 0
        for x,o,hh in((17,st,'#1f2129'),(34,-st,'#1f2129'),(12.6,-st,'#30323e'),(30,st,'#30323e')):d.line([(x,27),(x+o*3,34.6)],hh,3.7)
        c.save();c.translate(0,h);d.path([(8,24),(8,17.6,16,16.6,23,17),(30,17.2,36,16,38,20),(39,27,36,30,31,29.6),(14,29.8),(9.6,29.8,8,27.6,8,24)],g=B);c.restore()
    c.save();c.translate(0,h)
    d.path([(33.4,12),(33.6,3.6),(40,8)],'#363945');d.path([(43.6,7.4),(49.8,3.6),(50.4,12)],'#363945');d.path([(35,10),(35.2,6.2),(38.4,8.6)],'#8a6f7c');d.path([(45.6,8.4),(48.6,6.2),(48.8,10)],'#8a6f7c')
    d.ell(42,14.4,9.2,7.8,g=('#50535f','#2f313c'))
    d.path([(33.8,19.8),(37,23.4,46,23.6,50,19.8),(50.8,22),(46,26,37,26,33,22)],g=('#f0cc92','#d3a05c'));d.path([(35.6,22.6),(30,25,27.6,29,28.6,31),(33,30,37,27,38,24.4)],g=('#e9c08a','#c48f4c'))
    if shut:
        for x in(39.4,46):d.line([(x-1.7,14),(x-.8,15.1,x+.8,15.1,x+1.7,14)],'#e9c08a',1.1)
    else:
        for x in(39.4,46):d.ell(x,14,2.1,2.2,'#f0cc7a');d.ell(x+.3,14,.8,1.8,'#1b1c22');d.ell(x+.7,13.2,.45,.5,'#ffffff')
    d.path([(42.2,17),(43.8,17),(43,18)],'#d9929b');d.line([(41.4,18.8),(42.2,19.4,42.8,19.2,43,18.4),(43.2,19.2,43.8,19.4,44.6,18.8)],'#c7cad6',.7);c.restore()
def crew_sheet():
    rows=[lambda c,k,r=r:capy(c,k,r) for r in range(3)]+[baby,elder,snail,crab,hedgehog,cat]
    s=C.ImageSurface(C.FORMAT_ARGB32,392*K,38*len(rows)*K)
    for r,fn in enumerate(rows):
        for k in range(7):
            c=C.Context(s);c.scale(K,K);c.rectangle(k*56,r*38,56,38);c.clip();c.translate(k*56+1.4,r*38+2);c.scale(.95,.95);fn(c,k)
    return s
if __name__=='__main__':
    from PIL import Image
    crew_sheet().write_to_png('/tmp/cr.png');im=Image.open('/tmp/cr.png').convert('RGBA').crop((0,3*76,784,684));bg=Image.new('RGBA',im.size,(70,125,140,255));bg.alpha_composite(im);bg.resize((im.width*2,im.height*2),3).save('/tmp/cr2.png')
    import os;print(os.path.getsize('/tmp/cr.png'))
