"""The little and the grand ones: rows 9 to 16 of the pet sheet."""
import cairocffi as C,math
from smooth import rgb,mandarin,frame as capy,K
from crew import D,pose,baby,elder,snail,crab,hedgehog,cat
def flower(d,x,y,h,r=1.3,mid='#e9b84f'):
    for a in range(5):d.ell(x+r*math.cos(a*1.257),y+r*math.sin(a*1.257),r*.9,r*.9,h)
    d.ell(x,y,r*.7,r*.7,mid)
def star(d,x,y,r,h='#f4dfa6',a=1):
    d.path([(x,y-r*2),(x+r*.5,y-r*.5),(x+r*2,y),(x+r*.5,y+r*.5),(x,y+r*2),(x-r*.5,y+r*.5),(x-r*2,y),(x-r*.5,y-r*.5)],h,a=a)
# ---- little ones: big heads, short legs, big eyes
def snailB(c,k):
    d=D(c);shut,sit,st=pose(k);e=st*1.2;h=2 if sit else 0
    d.path([(12-e,36),(15,32.6,20,32,25,32),(31,32,34,31,35.6,26+h),(36.4,20.6+h,46,20+h,47,26+h),(47.6+e,31,45+e,36,41+e,36)],g=('#c6dce4','#97b8c6'))
    for x,y,r in((17.6,27,5),(29,26.8,4.8),(23.4,22.6,6.6)):d.ell(x,y,r,r,g=('#f4f8fc','#b4c9da'))
    d.ell(23.4,27.2,7.4,5,g=('#dfe9f2','#a7bdd1'));d.line([(23.4,25.4),(26,25.4,26,29,23.4,29),(19.8,29,19.6,22.6,23.8,22.6)],'#7d97b0',1.3,.7)
    if sit and shut:d.line([(39.6,22+h),(39.8,20+h)],'#97b8c6',1.5);d.line([(43.2,22+h),(43.8,20.4+h)],'#97b8c6',1.5)
    else:
        for x,t in((39,38),(43.4,45)):d.line([(x,22.6+h),(t+e*.4,16+h)],'#97b8c6',1.6);d.ell(t+e*.4,15.6+h,1.7,1.7,'#b7d2dc')
    d.eye(42.6,26.4+h,shut,'#26353f',r=1.9);d.ell(39.4,29.4+h,1.9,1.2,'#ef9fae',.7);d.line([(45.6,29.4+h),(44.8,30.4+h,43.8,30.4+h,43,29.8+h)],'#4d6672',.8)
def crabB(c,k):
    d=D(c);shut,sit,st=pose(k);h=2 if sit else(-.6 if st else 0)
    for x,o in((23,-1),(28,1),(33,-1)):
        d.line([(x,31),(x+(0 if sit else o*st*2)-1,35.2)],'#d9735c',2)
    c.save();c.translate(0,h)
    d.path([(14.6,19.6),(17,31.6,18.4,32,20.2,31.2),(28.6,27),(29,16.8)],g=('#f2c98a','#cf9553'))
    for a in range(3):d.line([(18+a*3.8,18.4),(20+a*3.6,30-a*1.4)],'#b87a3c',.7,.6)
    d.ell(21.6,15.4,7,5.8,g=('#fff6df','#f3d493'));d.ell(21.4,10.4,1.8,1.8,g=('#e76f6b','#b9434a'))
    for a,(x,y) in enumerate(((17.6,15),(23.4,13.4),(25.4,16.6),(20.4,17.6))):d.line([(x,y),(x+1.1,y+.7)],('#7fc3bd','#e58fa4','#8fa8e0')[a%3],1)
    d.ell(34,27,8.6,6.2,g=('#f7a48e','#dd7860'));d.ell(43.4,27.4,3.2,2.9,g=('#f9b19c','#e07c64'));d.line([(44.4,26),(46,25)],'#b85a46',.8)
    for x in(34,39.6):d.line([(x,22.6),(x+.4,18)],'#dd7860',1.5)
    for x in(34.4,40):
        if shut:d.ell(x,17.2,2.1,2.1,'#f7a48e');d.line([(x-1.4,17.2),(x-.6,18.2,x+.6,18.2,x+1.4,17.2)],'#5a241b',.9)
        else:d.ell(x,17,2.6,2.7,'#ffffff');d.ell(x+.6,17.2,1.5,1.7,'#2c1c15');d.ell(x+1,16.5,.5,.55,'#ffffff')
    d.ell(31.4,28.6,1.8,1.1,'#ffd0c2',.8);d.line([(35.8,28.6),(36.8,30,38.4,30,39.2,28.8)],'#7a3022',.9);c.restore()
def hogB(c,k):
    d=D(c);shut,sit,st=pose(k);h=2 if sit else(-.6 if st else 0)
    if not sit:
        for x,o in((19,st),(24,-st),(33,st),(37,-st)):d.line([(x,31),(x+o*1.5,34.6)],'#b99a8b',2.8)
    c.save();c.translate(0,h);P=[];cx,cy=25,25.4
    for i in range(19):
        a=math.radians(-14-i*9.6);r=13.4 if i%2 else 11;P.append((cx+r*math.cos(a),cy+r*.98*math.sin(a)))
    d.path([(35,24)]+P+[(13,31),(17,33.6,28,34,33,32.4)],g=('#7383c4','#3b4579'))
    d.ell(37.4,24.4,8.6,8,g=('#f3e0d1','#d9bba9'));d.path([(26.6,17.6),(31,13,39,13.6,42,17.2),(38,17.6,33,20,30.4,25)],g=('#7383c4','#4c588f'))
    for x,y,r in((18,20,.8),(24,15.8,.9),(20.6,27,.8),(27.4,22,.7)):star(d,x,y,r)
    d.ell(31.6,19.6,2.4,2.6,'#e6cbb9');d.ell(31.8,20,1.2,1.4,'#cf9a90');d.ell(46.2,25.6,1.5,1.3,'#3a2a35')
    d.eye(40.2,23.6,shut,'#2a2030',r=1.9);d.ell(37,27.6,2,1.3,'#ee9a94',.7);d.line([(44.4,28),(43.4,29,42.2,28.9,41.4,28.2)],'#6d4d4d',.8);c.restore()
def catB(c,k):
    d=D(c);shut,sit,st=pose(k);B=('#565a6b','#30323e')
    if sit:d.line([(18,34),(10,36,9,29,14,29)],'#363945',2.8);d.path([(17,36),(15.6,27,22,22.6,28,23),(34,23.4,35,30,34.4,36)],g=B);h=3
    else:
        d.line([(15,27),(8,25,8,17,12+st,15.6)],'#3c3f4d',2.8);h=-.6 if st else 0
        for x,o,hh in((20,st,'#262833'),(31,-st,'#262833'),(16.6,-st,'#3c3f4d'),(28,st,'#3c3f4d')):d.line([(x,30),(x+o*2.2,34.8)],hh,3.2)
        c.save();c.translate(0,h);d.ell(23.4,27.6,10.4,5.8,g=B);c.restore()
    c.save();c.translate(0,h)
    d.path([(28.8,15),(28.6,6.4),(35.8,10.4)],'#434755');d.path([(41,9.8),(48,6),(48.6,14.6)],'#434755');d.path([(30.4,13),(30.4,9),(34,11.2)],'#a07f8f');d.path([(43,11),(46.6,8.8),(46.8,13)],'#a07f8f')
    d.ell(38.6,18.8,10.8,9.2,g=('#5f6374','#393c49'))
    d.path([(31,25.4),(35,28.4,43,28.4,46.6,25.2),(47,27.2),(43,30.4,35,30.4,30.6,27.4)],g=('#8fd0c4','#5aa89b'));d.ell(39,30,1.5,1.6,g=('#f7dd92','#d3a05c'))
    if shut:
        for x in(35.6,43):d.line([(x-1.9,19),(x-.9,20.3,x+.9,20.3,x+1.9,19)],'#e9c08a',1.1)
    else:
        for x in(35.6,43):d.ell(x,18.8,2.7,2.8,'#f0cc7a');d.ell(x+.3,18.9,1.5,2.2,'#1b1c22');d.ell(x+.9,17.8,.7,.75,'#ffffff')
    d.path([(38.6,22),(40.2,22),(39.4,23)],'#d9929b');d.line([(37.8,23.8),(38.6,24.4,39.2,24.2,39.4,23.4),(39.6,24.2,40.2,24.4,41,23.8)],'#c7cad6',.7);c.restore()
# ---- grand ones: the grown pet with something earned
def snailE(c,k):
    snail(c,k);d=D(c)   # a garden on its cloud, and a little sun
    for x,y,r in((13,18.6,4),(19,11.6,4.4),(27,11.4,4.2),(33,17.6,3.8)):d.ell(x,y,r,r*.62,g=('#a8cf8a','#6d9f63'))
    for x,y,h in((13,16.4,'#f6d0d8'),(18,8.8,'#ffffff'),(28.4,9,'#f0a9b8'),(33.6,15.4,'#ffffff')):flower(d,x,y,h)
    d.line([(23,10.6),(23,5.2)],'#6d9f63',1.2);d.ell(23,3.6,2.7,2.7,g=('#ffe39a','#f0a94a'))
    for a in range(8):
        t=a*math.pi/4;d.line([(23+3.5*math.cos(t),3.6+3.1*math.sin(t)),(23+4.4*math.cos(t),3.6+3.6*math.sin(t))],'#ffd77a',.8)
def crabE(c,k):
    crab(c,k);d=D(c);shut,sit,st=pose(k);h=2.6 if sit else(-.5 if st else 0)
    c.save();c.translate(0,h)
    d.path([(7,13),(10,17,13,13,15.4,16.4),(18,12,21,15.6,24,12.2),(27,16,29,13,31.4,14.6),(32,9,28,7,26,8),(22,3,14,4,13,9),(8,8.6,6.6,11,7,13)],g=('#8a5a3f','#5f3a28'))
    for x,y,a in((11,10.6,'#ffd77a'),(16.6,7.6,'#7fc3bd'),(21.6,8.6,'#f4b9c6'),(26.6,10.6,'#ffd77a')):star(d,x,y,.75,a)
    d.line([(27.6,8),(31.4,.6)],'#e9c08a',1.6);d.ell(19.6,3.4,2.3,2.3,g=('#e76f6b','#b9434a'))
    for s in(-1,1):d.path([(39,25.2),(39+s*2,23.8,39+s*5,24.4,39+s*6.4,22.8),(39+s*6,26.8,39+s*2,27.6,39,26.2)],'#fff3ea')
    c.restore()
def hogE(c,k):
    hedgehog(c,k);d=D(c);shut,sit,st=pose(k);h=2.4 if sit else(-.5 if st else 0)
    c.save();c.translate(0,h)
    d.line([(8,28),(12,18,22,13,33,16)],'#b9a8ee',2.2,.35);d.line([(10,31),(15,22,24,18,32,21)],'#8fd0e0',1.8,.35)
    d.path([(22.6,5.4),(17.6,6,16.4,12.4,21,14.4),(18,8+3,19.6,7,22.6,5.4)],'#ffe6a6')
    for x,y,r in((13,22,1.1),(27,10.6,1),(9.6,27,.8),(24,25,1.2),(18,30,.8)):star(d,x,y,r,'#fff3cf')
    d.path([(44,29),(46,33.6,43.6,35.4,41,35),(37.6,34.4,36.6,31.6,37.4,29.4),(40,30.8,42.4,30.4,44,29)],g=('#ffffff','#d9dcea'));d.path([(39.6,20.4),(41,19,43.6,19,45.2,20.6),(43.4,20.6,41.6,20.6,39.6,21.4)],'#ffffff')
    c.restore()
def catE(c,k):
    cat(c,k);d=D(c);shut,sit,st=pose(k);h=1.4 if sit else(-.5 if st else 0)
    c.save();c.translate(0,h)
    if sit:d.path([(13.4,34),(12.6,24,22,16.4,30,17.6),(34,18.6,36,22,36.4,27),(30,33,20,35,13.4,34)],g=('#7a4a86','#4c2f63'));P=((18,28),(24,23),(30,27))
    else:d.path([(8.6,25.6),(8,17.6,16,16.2,23,16.6),(30,16.8,34,17,36.6,20),(33,27,20,29.4,8.6,25.6)],g=('#7a4a86','#4c2f63'));P=((14,21.4),(20.4,19.4),(27,22))
    for x,y in P:star(d,x,y,.9)
    d.path([(34,19.8),(38,23,46,23,49.6,19.8),(50.4,22),(46,26,37,26,33.4,22)],g=('#f7dd92','#d3a05c'))
    d.path([(36,8.4),(35.2,1.4),(38.6,4.6),(41.6,.2),(44.6,4.4),(48,1),(47.4,8),(43.6,6.6,39.6,6.8,36,8.4)],g=('#f7dd92','#d9a44e'));d.ell(41.7,5.2,1,1.1,'#c9607a')
    for s in(-1,1):
        for t in(0,1.6):d.line([(43+s*4,18+t*.6),(43+s*9.4,17+t*1.8)],'#ffffff',.6,.8)
    c.restore()
ROWS=[lambda c,k,r=r:capy(c,k,r) for r in range(3)]+[baby,elder,snail,crab,hedgehog,cat,snailB,crabB,hogB,catB,snailE,crabE,hogE,catE]
def sheet():
    s=C.ImageSurface(C.FORMAT_ARGB32,392*K,38*len(ROWS)*K)
    for r,fn in enumerate(ROWS):
        for k in range(7):
            c=C.Context(s);c.scale(K,K);c.rectangle(k*56,r*38,56,38);c.clip();c.translate(k*56+1.4,r*38+2);c.scale(.95,.95);fn(c,k)
    return s
def small():
    """The sheet as a small PNG with 256 colours, alpha kept."""
    from PIL import Image;import io
    b=io.BytesIO();sheet().write_to_png(b);im=Image.open(io.BytesIO(b.getvalue())).convert('RGBA')
    o=io.BytesIO();im.save(o,'PNG',optimize=True);return o.getvalue(),im
if __name__=='__main__':
    from PIL import Image
    b,im=small();print(len(b),im.size);im.save('/tmp/fam.png')
    q=im.crop((0,9*76,784,17*76));bg=Image.new('RGBA',q.size,(90,140,130,255));bg.alpha_composite(q);bg.resize((q.width*2,q.height*2),3).save('/tmp/fam2.png')
