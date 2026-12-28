"""Scenery for each day, and the nests. All drawn here, as small SVGs."""
import base64
def svg(w,h,b):return '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">%s</svg>'%(w,h,w,h,b)
def uri(s):return 'data:image/svg+xml;base64,'+base64.b64encode(s.encode()).decode()
def e(x,y,rx,ry,f,o=''):return '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="%s"%s/>'%(x,y,rx,ry,f,' opacity="%s"'%o if o else '')
def p(d,f,o=''):return '<path d="%s" fill="%s"%s/>'%(d,f,' opacity="%s"'%o if o else '')
def l(d,c,w,o=''):return '<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round"%s/>'%(d,c,w,' opacity="%s"'%o if o else '')
def bloom(x,y,h,r=3):
    import math
    return ''.join(e(round(x+r*math.cos(a*1.257),1),round(y+r*math.sin(a*1.257),1),r*.85,r*.85,h) for a in range(5))+e(x,y,r*.65,r*.65,'#f3c65f')
W,H=104,48
shade=lambda x,y,rx:e(x,y,rx,2.6,'#10201c','.28')
picnic=svg(W,H,shade(50,43,46)+p('M8 44L22 33H86L98 44z','#f4ece0')+p('M15.600 40L22 33h10l-5 11h-9z M42 33h11v11H40z M64 33h11l5 11H66z','#d9685c','.85')+p('M12 41.200l3-2.600h76l3 2.600z','#d9685c','.55')
 +p('M52 21h28l-3 16H55z','#c98d4c')+p('M50.500 19.500h31v4.500h-31z','#dda863')+l('M55 20C57 5 75 5 77 20','#b87a3c',2.4)+l('M55 28h22M56 32.500h20','#a96f35',1.1,'.7')+l('M61 24l1 13M66 24v13M71 24l-1 13','#a96f35',1.1,'.7')+p('M57 19.500c1-6 8-6 9 0z','#e58fa4')
 +e(33,34,5.4,5,'#7bb36b')+p('M28 34.500a5 4.600 0 0 0 10 0z','#e56a62')+e(20.500,37.500,3.4,3,'#ee8a2c')+p('M20.500 34.600q1.600-3 3.800-2.200-1 2.200-3.800 2.200z','#6f9f6a'))
def garden(n):
    b=shade(54,43,46)+p('M12 44q3-6 10-6h58q8 0 11 6z','#6b4a36')+l('M22 41.500h9M42 42h12M64 41.500h9','#8a6448',1.4,'.8')
    cols=('#f0a9b8','#f3c65f','#b9a8ee','#ffffff','#ee8a78')
    for i,x in enumerate((20,34,48,62,76)):
        t=(9,17,25)[n]+(i*5%4)
        b+=l('M%s 39q%s-%s 0-%s'%(x,1.4 if i%2 else -1.4,t/2,t),'#5f9a5a',1.9)+p('M%s %sq6-5 8-1-3 4-8 1z M%s %sq-6-5-8-1 3 4 8 1z'%(x,39-t*.45,x,39-t*.3),'#78b56c')
        if n==1:b+=e(x,39-t,2.4,3.2,cols[i])
        if n==2:b+=bloom(x,39-t,cols[i],3.3)
    return svg(W,H,b+p('M86 30h12l-1.200 12h-9.600z','#7fa9c9')+p('M85 28.600h14v2.800H85z','#a9cde2')+l('M87 33l-7-5','#7fa9c9',2.2)+e(79.4,27.4,2.4,1.5,'#a9cde2')+l('M89 28.500q3-9 8 0','#6a93b3',1.8))
def balloon(x,y,c,d,r=7):return e(x,y,r,r*1.16,c)+e(x-r*.32,y-r*.42,r*.24,r*.34,'#ffffff','.6')+p('M%s %sl-1.800 2.600h3.600z'%(x,round(y+r*1.1,1)),d)
kite=svg(W,H,shade(52,43,20)+''.join(l('M%s %sQ%s 32 52 42'%(x,y,(x+52)/2),'#f4ece0',.8,'.7') for x,y in((30,20),(42,17),(53,16),(65,17),(75,21)))
 +balloon(30,13,'#8fbcf0','#6a97cc',6.4)+balloon(75,14,'#8fd6bd','#63ab92',6.4)+balloon(42,9,'#ee9a86','#c46f5d')+balloon(65,9.6,'#b9a8ee','#8f7dcb')+balloon(53.4,8.4,'#f3c65f','#cf9f3c')+p('M45 38h15l-1.600 6H46.600z','#c98d4c')+l('M46 40.500h13','#a96f35',1))
one=svg(26,46,l('M13 23Q10 34 13 46','#f4ece0',1.1,'.85')+balloon(13,12,'#ee9a86','#c46f5d',9.4))
beach=svg(W,H,e(52,43,48,4,'#e8d3a2')+l('M64 42L58 12','#f4ece0',2)+p('M34 19C38 4 74-2 82 15z','#f4ece0')+p('M34 19C38 8 48 5 57 4.500 50 9 47 13 46.500 17.500z M69.500 5C76 7 80 10 82 15l-11.600 1.300C71.500 12 71 8 69.500 5z','#e56a62')
 +p('M10 42v-9h4v2h3v-2h4v2h3v-2h4v9z','#d9bd82')+p('M15.500 33v-7h7v7z','#e3ca92')+l('M19 26v-7','#8d6040',1.1)+p('M19 19l6 1.800-6 2z','#8fbcf0')+p('M17 42v-4a2 2 0 0 1 4 0v4z','#a98650')+p('M84 35h11l-1.600 8h-7.800z','#6fb3c9')+l('M85 35q4.500-7 9 0','#4f91a8',1.3)+e(76,42,3.4,2.2,'#f0a9b8')+l('M76 40v3.600M74 40.600l1 3M78 40.600l-1 3','#cf7f92',.8))
boat=svg(72,42,l('M36 30V3','#f4ece0',1.8)+p('M38 5Q56 13 57 25H38z','#f7f3ea')+p('M34 8Q24 15 21 25h13z','#e56a62')+p('M36 2l8 2.400-8 2.600z','#f3c65f')+p('M6 28h60q-3 12-13 12H19Q9 40 6 28z','#c98d4c')+p('M6 28h60l-1 4H7z','#e9c08a')+l('M13 35.500h46','#a96f35',1.1,'.7'))
music=svg(W,H,e(54,43,44,4,'#7a4a86','.85')+e(54,43,36,2.8,'#b9a8ee','.45')+p('M42 28h30l3 14H39z','#8a5a3f')+p('M39.500 26h35v4h-35z','#a9714d')+l('M46 36h22','#e9c08a',1.4)+e(57,25.6,12,2.2,'#24262f')+e(57,25.4,3.6,.8,'#e56a62')+l('M66 25q9-1 7-12','#d3a05c',2.4)+p('M73 15C67 15 60 8 59 0 71-1 84 1 91 7 88 13 81 16 73 15z','#f0cc92')+p('M59 0q4 6 12 8 10 2 20-1-10-6-32-7z','#c48f4c')+l('M75 34h5v-4','#d3a05c',1.6)
 +p('M14 34h12l-2 9h-8z','#d9685c')+p('M20 34C10 30 10 22 13 18c5 3 7 9 7 16z M20 34c10-4 10-11 7-15-5 3-7 8-7 15z M20 34C16 24 18 16 20 12c3 5 4 13 0 22z','#5f9a5a')+e(92,38,5,4.6,'#4c588f')+e(92,38,1.3,1.2,'#f4dfa6'))
party=svg(W,H,shade(52,43,40)+p('M22 27h60v4H22z','#f7f3ea')+p('M22 31h60v3q-5 5-10 0-5 5-10 0-5 5-10 0-5 5-10 0-5 5-10 0-5 5-10 0z','#f0a9b8')+l('M27 34v9M77 34v9','#d9c7b5',2.2)
 +p('M38 14h28v13H38z','#fff3e2')+p('M38 14h28v3.500q-3.500 4-7 0-3.500 4-7 0-3.500 4-7 0-3.500 4-7 0z','#ee9a86')+l('M45 14V7M52 14V6M59 14V7','#8fbcf0',1.7)+e(45,4.8,1.3,2,'#ffd77a')+e(52,3.8,1.3,2,'#ffd77a')+e(59,4.8,1.3,2,'#ffd77a')
 +p('M8 32h13v11H8z','#8fbcf0')+l('M14.500 32v11M8 36h13','#f7f3ea',1.8)+l('M14.500 32q-6-6-5-1M14.500 32q6-6 5-1','#f7f3ea',1.5)+p('M84 35h11v8H84z','#b9a8ee')+l('M89.500 35v8','#ffd77a',1.7)+l('M89.500 35q-5-5-4-1M89.500 35q5-5 4-1','#ffd77a',1.4))
camp=svg(W,H,shade(58,43,42)+p('M46 43L68 8l28 35z','#d98a4f')+p('M46 43L68 8l3 35z','#eaa566')+p('M58 43L68.600 18 74 43z','#3d2a33')+p('M58 43l10.600-25-2.600 25z','#f4d9a8')+l('M68 8l-1.500-5M68 8l2.500-4.500','#8d6040',1.6)+l('M96 43l5 1M46 43l-4 1','#f4ece0',1)+l('M14 42l14-4M14 38l14 4','#8d6040',3.2)+e(9,43,3,1.8,'#8d97a5')+e(33,43,3,1.8,'#8d97a5')+e(21,44,3.4,1.6,'#a4adba'))
fire=svg(24,26,e(12,17,11,8.6,'#ffb45a','.28')+p('M12 1C15 8 21 11 20 18c-.6 5-4 7-8 7s-7.400-2-8-7C3.400 13 9 9 12 1z','#f08a3c')+p('M12 9c2 5 5 6 4.500 10-.4 3-2.400 4.500-4.500 4.500S8 22 7.500 19C7 15.500 11 13.500 12 9z','#ffd77a'))
tree=svg(W,H,shade(52,43,30)+p('M49 36h6v8h-6z','#6b4a36')+p('M52 2l11 14h-5l9 11h-6l9 11H34l9-11h-6l9-11h-5z','#3f7f58')+p('M52 2l11 14h-5l9 11h-6l9 11H52z','#2f6747')+l('M44 18q8 5 16-1M40 30q12 6 24-1','#f4dfa6',1.2)+''.join(e(x,y,1.9,1.9,c) for x,y,c in((47,14,'#e56a62'),(56,20,'#8fbcf0'),(44,25,'#f3c65f'),(52,27,'#e58fa4'),(61,33,'#e56a62'),(42,35,'#8fd6bd')))+p('M52-1l1.500 3.200 3.500.4-2.600 2.400.7 3.500L52 6.800l-3.100 1.700.7-3.500L47 2.600l3.500-.4z','#ffd77a')
 +p('M14 32h15v11H14z','#d9685c')+l('M21.500 32v11M14 36.500h15','#f4dfa6',1.9)+l('M21.500 32q-6-6-5-1M21.500 32q6-6 5-1','#f4dfa6',1.5)+p('M76 34h13v9H76z','#6d8fd0')+l('M82.500 34v9','#f7f3ea',1.8)+l('M82.500 34q-5-6-4-1M82.500 34q5-6 4-1','#f7f3ea',1.4))
def heart(x,y,s,c):return '<path transform="translate(%s %s) scale(%s)" fill="%s" d="M0 4C-5 .600-6-3-4-5.200-2-7 0-5.500 0-3.800 0-5.500 2-7 4-5.200 6-3 5 .600 0 4z"/>'%(x,y,s,c)
hearts=svg(W,H,shade(52,43,18)+''.join(l('M%s %sQ%s 32 52 42'%(x,y,(x+52)/2),'#f4ece0',.8,'.7') for x,y in((32,22),(52,18),(72,22)))+heart(32,15,1.7,'#f0a9b8')+heart(72,15,1.7,'#ee9a86')+heart(52,11,2.1,'#e0607a')+p('M45 38h15l-1.600 6H46.600z','#e9c08a')+bloom(18,37,'#f0a9b8')+l('M18 40v4','#5f9a5a',1.6)+bloom(88,37,'#ffffff')+l('M88 40v4','#5f9a5a',1.6))
def pump(x,y,s):return '<g transform="translate(%s %s) scale(%s)">'%(x,y,s)+e(-6,0,6,8,'#e07f2f')+e(6,0,6,8,'#e07f2f')+e(0,0,7,8.6,'#f09a45')+l('M0-8q0-4 3-5','#6d8a4a',2.4)+p('M-6-1l2.500-4 2.500 4zM1-1l2.500-4L6-1z','#4a2412')+p('M-6 2.500q6 5 12 0-2 5-6 5t-6-5z','#4a2412')+'</g>'
pumpkin=svg(W,H,shade(52,43,42)+pump(26,34,1.05)+pump(52,30,1.5)+pump(80,35,.9)+l('M8 41q6-3 10 1M88 41q5-3 9 1','#5f8a55',1.6))
def lantern(x,y,s=1):return '<g transform="translate(%s %s) scale(%s)">'%(x,y,s)+l('M0-12v-6','#d3a05c',1.2)+e(0,0,10,10,'#d9453f')+e(0,0,5,10,'#ef6a5c','.7')+p('M-5-11.500H5v3H-5zM-5 8.500H5v3H-5z','#f3c65f')+l('M0 11.500v7M-2 11.500v5M2 11.500v5','#f3c65f',1)+'</g>'
lanterns=svg(W,H,shade(52,43,40)+l('M12 44V6M92 44V6','#8a5a3f',2.6)+l('M12 8Q52 14 92 8','#8a5a3f',1.6)+lantern(30,26,.72)+lantern(52,28,.82)+lantern(74,26,.72))
def string(odd):
    import math
    cols=('#ffd77a','#ee9a86','#8fd6bd','#b9a8ee','#8fbcf0');b='' if odd else l('M0 0'+''.join('Q%s 15 %s 1'%(x+35,x+70) for x in range(0,770,70)),'#1d2430',1.1,'.75')
    for i in range(44):
        if i%2!=odd:continue
        t=(i%4+.5)/4;x=(i//4)*70+70*t;y=2*(1-t)*t*15+1
        b+=e(round(x,1),round(y+4,1),5.4,5.4,cols[i%5],'.25')+e(round(x,1),round(y+4,1),2.3,3,cols[i%5])
    return svg(770,20,b)
NW,NH=44,26
nest=dict(
 capy=svg(NW,NH,e(22,22,21,4,'#5a7f45')+p('M2 20Q22 30 42 20 40 11 35 14 22 20 9 14 4 11 2 20z','#b99a55')+l('M5 17l8 4M12 15l6 6M39 17l-8 4M32 15l-6 6M20 18l4 4','#8f7338',1.1,'.7')+e(22,14.500,8.5,5,'#cf9a6b')+e(17,10.5,1.6,1.7,'#a57450')+l('M19.500 14.500q1.500 1.200 3 0M24.500 14.500q1.500 1.200 3 0','#5a3a28',1)),
 snail=svg(NW,NH,p('M2 22Q12 12 42 20 34 27 18 26 6 26 2 22z','#6fa765')+l('M6 22q18-4 32-1','#4f8a4c',1)+''.join(e(x,y,4.8,5.8,'#e6eef6')+e(x-1.4,y-2,1.3,1.8,'#ffffff')+l('M%s %sq3-1 2.600 1.600t-2.800.6'%(x-.6,y+.4),'#a7bdd1',1) for x,y in((13,17),(22.5,15),(32,17.4)))),
 crab=svg(NW,NH,e(22,23,20,3.4,'#e8d3a2')+''.join('<g transform="rotate(%s %s 22)">'%(r,x)+p('M%s 8L%s 23h-12z'%(x,x+6),'#dba45f')+l('M%s 14l-6 5M%s 12l5 8'%(x+2,x-1.5),'#b87a3c',.9)+'</g>' for x,r in((11,-9),(33,9),(22,0)))+e(20,19.6,1.4,1.6,'#ffffff')+e(24,19.6,1.4,1.6,'#ffffff')+e(20.3,19.8,.7,.9,'#2c1c15')+e(24.3,19.8,.7,.9,'#2c1c15')),
 hog=svg(NW,NH,e(22,23.500,20,2.6,'#10201c','.25')+p('M3 24Q6 10 22 8 38 10 41 24z','#b5672f')+''.join('<path transform="translate(%s %s) rotate(%s)" d="M0-5Q4 0 0 5-4 0 0-5z" fill="%s"/>'%(x,y,r,c) for x,y,r,c in((9,19,40,'#d98a4f'),(15,13,-30,'#e9b45f'),(22,11,70,'#c9553f'),(29,14,20,'#e9b45f'),(35,19,-40,'#d98a4f'),(19,20,80,'#c9553f'),(27,21,-70,'#e9b45f'),(13,21,-10,'#8f4a26')))+p('M22 14.500l.9 2 2 .9-2 .9-.9 2-.9-2-2-.9 2-.9z','#f4dfa6')),
 cat=svg(NW,NH,e(22,24,18,2,'#10201c','.25')+p('M7 11h30v13H7z','#c99a63')+p('M7 11h30v3.500H7z','#a87a48')+p('M7 11L1 7l5-3 6 7zM37 11l6-4-5-3-6 7z','#ddb27c')+p('M15 11l1-7 4 4h4l4-4 1 7z','#363945')+e(19.4,9.4,1.2,1.2,'#f0cc7a')+e(24.6,9.4,1.2,1.2,'#f0cc7a')+heart(22,19.500,.75,'#d9685c')))
PROPS=dict(picnic=picnic,garden0=garden(0),garden1=garden(1),garden2=garden(2),balloons=kite,beach=beach,music=music,party=party,camp=camp,festive=tree,hearts=hearts,pumpkins=pumpkin,lanterns=lanterns)
if __name__=='__main__':
    h='<body style="margin:0;background:#6f9d86;zoom:2">'+''.join('<img src="%s" style="margin:6px;border-bottom:1px solid #0003">'%uri(s) for s in list(PROPS.values())+[one,boat,fire]+list(nest.values()))+'<br><img src="%s"><br><img src="%s">'%(uri(string(0)),uri(string(1)))
    open('/tmp/sc.html','w').write(h);print(sum(len(uri(s)) for s in list(PROPS.values())+[one,boat,fire,string(0),string(1)]+list(nest.values())))
    from playwright.sync_api import sync_playwright
    with sync_playwright() as q:b=q.chromium.launch();g=b.new_page(viewport={'width':1500,'height':760});g.goto('file:///tmp/sc.html');g.screenshot(path='/tmp/sc.png');b.close()
