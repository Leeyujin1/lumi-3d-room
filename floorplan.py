"""Floor plan shared by the renderer, pointer picking and navigation."""
from math import sin,cos,pi
from PIL import ImageDraw,ImageFont,Image
STATIONS={'kitchen':(-8,-2.18,2.47,.67),'lounge':(0,-9.02,2.23,.93)}
NAMES={'kitchen':'주방','lounge':'거실'}
SIDE={'kitchen':(-1,1.8)}
ROOMS=((-11,-5,-3,4.5),(-5,5,-11,-5),(-5,5,-5,5))
CORNERS=[(x,z) for l,r,b,f in ROOMS for x in (l,r) for z in (b,f)]+[(-3.75,8.6),(5.06,8.6)]
def inside(x,z):
 if any(l+.22<x<r-.22 and b+.22<z<f-.22 for l,r,b,f in ROOMS):return True
 if abs(z+5)<=.32 and abs(x)<1.94:return True
 return any(abs(x-5*s)<=.35 and abs(z-door)<.77 for s,door in SIDE.values())
def locate(x,z):
 if x<-5:return 'kitchen'
 if z<-5:return 'lounge'
 return ''
def limit(x,z,a,b):
 rect=next(((l,r,u,v) for l,r,u,v in ROOMS if l<=x<=r and u<=z<=v),ROOMS[-1])
 l,r,u,v=rect
 x=max(l+a,min(r-a,x));z=max(u+b,min(v-b,z))
 for s,door in SIDE.values():
  if abs(x-5*s)<a+.57 and abs(z-door)<b+.76:
   x=5*s+(1 if x>=5*s else -1)*(a+.6)
 if abs(z+5)<b+.5 and abs(x)<a+.75:z=-5+(1 if z>=-5 else -1)*(b+.55)
 return x,z
def door_states(r):
 states=[]
 for k,(s,d) in SIDE.items():
  states.append(k in r.open_doors or any(abs(a['x']-s*5)<1.28 and abs(a['z']-d)<1.3 for a in r.life.people.values()))
 return tuple(states)
def setup(r):
 r.open_doors=set()
 for k,(x,z,w,h) in STATIONS.items():
  r.sizes[k]=(w,h)
  for n in ('friend','kitty'):r.life.art[n,k]=r.life.art[n,{'kitchen':'fridge','lounge':'shelf'}[k]]
 if not r.cfg.get('connected_v1'):
  x,z=r.cfg.get('extras',{}).get('shelf',r.defaults['shelf'])
  if z<-3.6 and abs(x)<1.7:r.cfg.setdefault('extras',{})['shelf']=[-3.43,-10.4]
  r.cfg['connected_v1']=True
def shell(r,im,P,box,ring,dot,poly,screen):
 pen=ImageDraw.Draw(im);r.wing_mask=Image.new('L',im.size);hit=ImageDraw.Draw(r.wing_mask)
 for idx,(l,h,b,f) in enumerate(ROOMS[:-1]):
  x=(l+h)/2;z=(b+f)/2;w=h-l;d=f-b
  wall=('#89cbbd','#efab97')[idx]
  box(x,z,-.32,w,d,.32,'#9f6071')
  for j in range(int(d*2)):
   v=b+j*.5
   for k in range(3):
    a=l+w*k/3;u=a+w/3
    poly([(a,v,0),(u,v,0),(u,v+.5,0),(a,v+.5,0)],(('#d7ebe0','#add7ce') if idx==0 else ('#f0b999','#e9a785'))[(j+k)%2],'#b87774')
  box(x,b,.01,w,.15,3.96,wall)
  box(x,b+.11,.02,w,.12,.21,'#ffe6be')
  box(x,b,3.92,w,.19,.12,'#ffe2bc')
  for j in range(7):
   dot(l+.57+j*(w-1.14)/6,b+.13,3.61-.14*(j%2),.075,'#fff3ba')
  if idx==1:
   screen('room'+str(int(bool(r.cfg.get('night'))))+'.png',0,-10.88,.93,4.56,2.97,(213,12,690,303))
   box(0,-10.76,.85,4.76,.45,.12,'#ffbc87')
   if 'lRug' not in r.life.stored:ring(0,-6.93,.02,3.33,1.73,'#984e61');ring(0,-6.93,.04,3.21,1.63,'#f68794');ring(0,-6.93,.05,3.02,1.46,'#ffe2bd')
   for xx in (-4.95,4.95):box(xx,-8,.02,.12,6,.38,'#d08178')
   for xx in (() if 'lights' in r.life.stored else (-2.72,2.72)):
    box(xx,-9.36,0,.41,.42,.13,'#824958');box(xx,-9.36,.11,.09,.1,2.02,'#f2ad70')
    for j in range(6):box(xx,-9.36,2+j*.09,.78-.06*j,.75-.06*j,.1,'#ffe1a2')
  else:
   outer=11 if idx else -11
   box(outer,z,0,.13,d,.42,wall)
   box(x,4.47,0,w,.11,.24,wall)
   if 'kRug' not in r.life.stored:ring(x,.86,.02,2.36,1.93,'#855978');ring(x,.86,.03,2.24,1.83,'#ffcb95' if not idx else '#d493b7')
   if 'kRug' not in r.life.stored:ring(x,.86,.04,2.07,1.68,'#fff1d5')
   for xx in (() if 'upper' in r.life.stored else (-10,-8.97,-7.94,-6.91,-5.88)):
     box(xx,-2.77,2.29,.99,.44,1.02,'#fdf1d6');dot(xx,-2.51,2.49,.055,'#c57a69')
  hit.polygon([P(l,b,0),P(h,b,0),P(h,f,0),P(l,f,0)],idx+1)
def partitions(r,im,P,box,dot,wall,sidewall):
 pen=ImageDraw.Draw(im)
 for s in (-1,1):box(3.6*s,-5.05,0,2.8,.15,4.38,wall)
 # A continuous, rounded open arch with a cream inner edge.
 arch=[(-2.2,0)]+[(2.2*cos(pi-j*pi/40),1.72+2.24*sin(pi-j*pi/40)) for j in range(41)]+[(2.2,0)]
 for z,color in ((-5.11,'#965769'),(-4.98,wall)):
  pen.polygon([P(-2.2,z,4.38),P(2.2,z,4.38)]+[P(u,z,v) for u,v in reversed(arch[1:-1])],fill=color)
  pen.line([P(u,z,v) for u,v in arch],fill='#814759',width=max(3,int(.32*r.k)),joint='curve')
  pen.line([P(u,z,v) for u,v in arch],fill='#ffdfaf',width=max(2,int(.23*r.k)),joint='curve')
 for j in range(15):
  a=pi*(j+.5)/15;dot(2.2*cos(a),-4.92,1.72+2.24*sin(a),.05,'#fffce3')
 box(0,-5.05,4.34,10.12,.19,.09,'#ffe1c0')
 side=-1 if r.s0<=0 else 1
 r.panes={}
 r.glass_mask=Image.new('L',im.size)
 for idx,(key,(s,z)) in enumerate(SIDE.items()):
  x=s*5.01
  for a,b in [(-5,z-1.01),(z+1.01,5)]:
   h=3.86 if s==side and b<=-2 else .53
   box(x,(a+b)/2,0,.14,b-a,h,sidewall)
   box(x,(a+b)/2,h,.17,b-a,.08,'#ffdfc1')
  opened=r.pane_state[idx]
  for u in (-1,1):box(x,z+u,0,.18,.14,3.09,'#fff2db')
  box(x,z,3,.22,2.22,.17,'#f6c796');box(x,z,0,.24,2.1,.08,'#ffdfa7')
  corners=[P(x,z+v,y) for v,y in ((-.94,.08),(.94,.08),(.94,2.98),(-.94,2.98))]
  r.panes[key]=[(a/2,b/2) for a,b in corners]
  for sign in (-1,1):
   lo,hi=(.78,.94) if opened else (.02,.94)
   points=[P(x,z+sign*v,y) for v,y in ((lo,.09),(hi,.09),(hi,2.97),(lo,2.97))]
   pen=ImageDraw.Draw(im,'RGBA')
   ImageDraw.Draw(r.glass_mask).polygon(points,fill=165,outline=0,width=3)
   pen.polygon(points,fill=(145,229,246,89),outline='#f5fcfc',width=2)
   if not opened:
    pen.line([P(x,z+sign*.19,1.91),P(x,z+sign*.7,2.48)],fill=(255,255,255,158),width=3)
    pen.line([P(x,z+sign*.14,1.06),P(x,z+sign*.14,1.59)],fill='#ffdd8a',width=5)
  pen=ImageDraw.Draw(im)
  u,v=P(x,z,3.24)
  size=max(16,int(r.k*.48))
  pen.rounded_rectangle((u-size*2.25,v-size*.77,u+size*2.25,v+size*.77),radius=size*.45,fill='#533755')
  pen.text((u,v),NAMES[key],fill='#ffebc5',font=ImageFont.truetype('malgunbd.ttf',size),anchor='mm')
 if side<0:box(5,0,0,.14,10,.53,sidewall)
 if side>0:outer(r,im,P,box,sidewall)
def outer(r,im,P,box,sidewall):
 side=-1 if r.s0<=0 else 1
 # The posters occupy the two long outside walls, clear of the glass doors.
 X=-10.97 if side<0 else 5.01
 if side>0:box(-11,.75,0,.14,7.5,.53,sidewall)
 box(X,.75,0,.12,7.5,3.94,sidewall)
 for j in range(5):
  for row in range(2):
   z=.75+side*(j-2)*1.45;h=3.86-row*1.87
   r.texture(im,r.poster,P(X,z-side*.585,h),P(X,z+side*.585,h),P(X,z-side*.585,h-1.69))
def station(r,n,x,z,box,ring,dot,P,im):
 if n=='kitchen':
  box(x,z,0,4.94,1.28,1.21,'#aa7166')
  for j in range(5):
   xx=x-1.92+.96*j;box(xx,z+.65,.12,.91,.11,1.02,'#93d6bf');box(xx,z+.72,.91,.31,.08,.07,'#fff0b2')
  box(x,z,1.21,5.02,1.41,.15,'#fff1d8')
  box(x-.88,z,1.36,1.85,.99,.05,'#50405b')
  for xx in (x-1.34,x-.45):
   ring(xx,z,1.43,.39,.38,'#ea9584');box(xx,z,1.46,.63,.53,.37,'#ec8882');box(xx,z,1.83,.72,.61,.07,'#ffdea1');dot(xx,z,1.96,.09,'#75505f')
  box(x+1.16,z,1.37,1.53,.8,.05,'#7a98ae');box(x+1.16,z-.24,1.4,.09,.11,.6,'#d0e7e9');box(x+1.16,z,2,.09,.57,.11,'#d0e7e9')
 elif n=='lounge':
  box(x,z,0,4.45,1.8,.54,'#bf6a76');box(x,z-.67,.52,4.45,.47,1.42,'#ee967e')
  for j in sorted((-1,0,1),key=lambda j:-j*r.s0):
   box(x+j*1.32,z+.15,.55,1.29,1.25,.24,'#ffd3ae');box(x+j*1.32,z-.39,.81,1.26,.32,1,'#ffbc91')
  for s in (-1,1):
   box(x+2.06*s,z,.54,.37,1.79,.6,'#f49282')
   box(x+1.61*s,z-.08,.8,.53,.45,.61,'#fff2de')
   dot(x+1.61*s,z+.16,1.1,.068,'#e49182')
def pane_hit(r,u,v):
 for k,points in getattr(r,'panes',{}).items():
  cross=[(b[0]-a[0])*(v-a[1])-(b[1]-a[1])*(u-a[0]) for a,b in zip(points,points[1:]+points[:1])]
  if min(cross)>=0 or max(cross)<=0:return k
  x,y=r.project(SIDE[k][0]*5,SIDE[k][1],3.24)
  if abs(u-x)<27 and abs(v-y)<13:return k
def floor_hit(r,u,v):
 if 0<=u<r.W and 0<=v<r.H:
  j=r.wing_mask.getpixel((int(u*2),int(v*2)))
  if j:return ('kitchen','lounge')[j-1]

def window(tex,phase,sky,season):
 # Paint only the panes so the curtains and window frame keep their texture.
 scene=Image.new('RGB',tex.size)
 pen=ImageDraw.Draw(scene)
 top,bottom,sun,cloud={
  '아침':((127,191,246),(255,213,167),(124,113),'#fff2e5'),
  '낮':((64,155,242),(191,238,255),(245,65),'#f9fcff'),
  '오후':((151,126,210),(255,157,100),(356,111),'#ffd7c7'),
  '밤':((28,34,83),(86,81,148),(263,75),'#817fa9')
 }[phase]
 night=phase=='밤'
 clear=sky in ('맑음','대체로 맑음','구름 조금')
 for y in range(30,270):
  f=min(1,(y-30)/185)
  rgb=[int(a*(1-f)+b*f) for a,b in zip(top,bottom)]
  if not clear:
   grey=(46 if night else 142)+int(34*f)+(24 if sky in ('안개','눈') else 0)
   rgb=[int(.3*c+.7*grey) for c in rgb]
  pen.line((60,y,410,y),fill=tuple(rgb))
 if clear:
  x,y=sun
  if night:
   for j in range(32):
    a=68+j*79%337;b=37+j*31%88
    pen.ellipse((a,b,a+2,b+2),fill='#fff6c8')
  pen.ellipse((x-20,y-20,x+20,y+20),fill='#fff8c0')
  if night:pen.ellipse((x-9,y-25,x+23,y+9),fill='#343760')
 if sky=='안개':
  for j in range(5):
   x=72+(j*87)%204;y=49+j*18
   pen.rounded_rectangle((x,y,x+128,y+7),4,fill='#777995' if night else '#dde4ed')
 else:
  if not clear:cloud='#555774' if night else '#b9c6d8'
  for x,y in [(108,71),(341,82),(227,101),(149,119),(286,50),(390,115)][:1 if sky=='맑음' else 2 if sky=='대체로 맑음' else 3 if clear else 6]:
   for dx,dy,r in [(-20,0,12),(0,-7,18),(19,0,13)]:
    pen.ellipse((x+dx-r,y+dy-r,x+dx+r,y+dy+r),fill=cloud)
   pen.rectangle((x-20,y,x+19,y+11),fill=cloud)
 for j in range(19):
  x=57+j*20;y=218-(j*13%41)
  pen.rectangle((x,y,x+19,270),fill='#49476e' if night else '#877da2' if phase=='오후' else '#7998bd')
  if night:
   for u in (4,12):
    for yy in range(y+6,251,13):pen.rectangle((x+u,yy,x+u+3,yy+5),fill='#ffe8ac')
 leaves={'봄':'#ffb4d0','여름':'#71bd91','가을':'#ffac56','겨울':'#effbff'}[season]
 for j in range(14):
  x=67+j*27;y=262-(j*7%9)
  pen.ellipse((x-16,y-10,x+16,y+15),fill=leaves if not night else '#575578')
 for l,r in ((69,175),(184,310),(319,409)):
  tex.paste(scene.crop((l,33,r,270)),(l,33))
