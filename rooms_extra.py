import time,math,tkinter as tk
from PIL import ImageTk
from home import sprite

class Wing:
 def __init__(self,life,name):
  self.life=life;self.name=name;self.r=life.r;self.start=time.monotonic();self.job=None
  self.c=c=tk.Canvas(self.r.c,width=900,height=self.r.H,bg='#292039',highlightthickness=0)
  c.place(x=0,y=0,relwidth=1,relheight=1)
  self.k=min(76,(self.r.H-115)/8.5);self.angle=-.47;self.cache={};self.refs=[]
  def btn(x,name,fn):
   b=life.g['button'](c,name,fn);b.place(x=x,y=14)
  btn(12,'‹ 내 방',self.close);btn(120,'공간 이동',lambda:life.menu('rooms'))
  btn(755,'시점 회전',self.turn)
  if name=='주방':btn(394,'냉장고로 요리',lambda:life.menu('cook'))
  elif name=='드레스룸':btn(394,'옷 갈아입기',lambda:life.menu('rack'))
  else:btn(394,'함께 독서',lambda:self.begin('read'))
  self.render()
 def close(self):
  self.life.wing=None;self.life.last=time.monotonic();self.c.destroy()
 def turn(self):self.angle=-.82 if self.angle>-.6 else -.35;self.render()
 def begin(self,j):
  if self.job is not None:return
  self.job=j;self.start=time.monotonic()
 def P(self,x,z,h=0):
  s,c=math.sin(self.angle),math.cos(self.angle)
  return 450+self.k*(x*c+z*s),self.r.H*.59+self.k*((z*c-x*s)*.54-h*.84)
 def box(self,x,z,h,w,d,H,color):
  c=self.c;P=self.P
  a,b=x-w/2,x+w/2;l,r=z-d/2,z+d/2
  def face(pts,f):
   shade='#'+''.join('%02x'%int(int(color[k:k+2],16)*f) for k in (1,3,5))
   c.create_polygon([P(*p) for p in pts],fill=shade,outline='#643b54',width=1,tags='room')
  face([(a,r,h),(b,r,h),(b,r,h+H),(a,r,h+H)],.85)
  face([(b,r,h),(b,l,h),(b,l,h+H),(b,r,h+H)],.68)
  face([(a,l,h+H),(b,l,h+H),(b,r,h+H),(a,r,h+H)],1)
 def render(self):
  c=self.c;b=self.box;c.delete('room');self.refs=[]
  color={'주방':'#a3d6ce','거실':'#efac96','드레스룸':'#c6a9da'}[self.name]
  b(0,0,-.3,8.2,7.2,.29,'#bd7780')
  for j in range(14):b(0,-3.25+j*.5,0,8,.5,.05,('#fbd2a8','#f4c69a')[j%2])
  b(0,-3.55,0,8.2,.14,3.95,color);b(-4,0,0,.15,7.1,3.95,color)
  b(-.2,-3.39,1.55,2.86,.12,1.98,'#fff1d3');b(-.2,-3.30,1.7,2.56,.05,1.68,'#a7d8f2')
  for x in (-.65,.25):b(x,-3.23,1.7,.07,.1,1.68,'#fff7dc')
  b(0,.45,.05,5.45,3.58,.04,color);b(0,.45,.09,5.21,3.34,.02,'#ffe5ce')
  if self.name=='주방':
   b(-3.1,-2.6,.05,1.42,1.38,2.98,'#8dd6ca')
   for h in (.22,1.91):
    b(-3.1,-1.86,h,1.36,.12,1.53 if h<1 else .98,'#c0f1e5');b(-2.65,-1.76,h+.19,.07,.1,.58,'#ffdf88')
   b(.68,-2.76,.05,5.7,1.25,1.4,'#d38266')
   for j in range(5):
    x=-1.52+1.1*j;b(x,-2.09,.16,1.01,.09,1.21,'#f8b890');b(x,-2.02,1.15,.31,.07,.08,'#ffedb1')
   b(.68,-2.76,1.45,5.85,1.41,.15,'#fff2d7')
   b(.75,-2.65,1.6,1.8,.88,.07,'#464059')
   for x in (.23,1.25):b(x,-2.65,1.67,.67,.65,.43,'#ee7c76');b(x,-2.65,2.1,.7,.66,.08,'#ffe2ac')
  if self.name=='거실':
   b(-.3,-2.25,.12,4.94,1.86,.56,'#df8589');b(-.3,-2.97,.66,4.94,.46,1.39,'#ed9994')
   for x in (-1.72,-.3,1.12):
    b(x,-2.05,.68,1.39,1.33,.25,'#ffc2ad');b(x,-2.59,.95,1.32,.27,.88,'#fff1d2')
   for x in (-2.6,2):b(x,-2.15,.6,.36,1.59,.72,'#ec9d87')
   b(2.95,-1.8,0,.09,.09,2.3,'#956559');b(2.95,-1.8,2.2,.92,.86,.74,'#ffecae')
  if self.name=='드레스룸':
   b(0,-2.58,.1,6.56,.98,.23,'#bc775e')
   for x in (-3.2,3.2):b(x,-2.58,.29,.11,.17,2.62,'#f9c998')
   b(0,-2.58,2.91,6.62,.14,.14,'#ffdaa7')
   ids=self.life.owned()
   for j,k in enumerate(ids):
    img=sprite(self.life.hangers[k-1],int(self.k*1.79));self.refs.append(img)
    c.create_image(*self.P((j-(len(ids)-1)/2)*min(1.45,5.25/max(1,len(ids)-1)),-2.5,3.12),image=img,anchor='n',tags='room')
  c.create_text(450,self.r.H-30,text=self.name+'    ·    루미와 고양이의 공간',fill='#ffdec3',font=('Malgun Gothic',13,'bold'),tags='room')
 def update(self):
  life=self.life;t=time.monotonic()-self.start;c=self.c;c.delete('action')
  if self.job is not None and t>6:
   if self.job=='read':life.record('reading');life.mood(0,-3,4,2)
   elif life.consume(self.job):life.record('cook')
   self.job=None;life.savehome()
  for j,i in enumerate((life.lumi,life.cat)):
   w=life.data['wear'];n=life.g['items'][i];x=(j*2-1)*1.05
   z,h=(.53,.12)
   if self.name=='거실':z,h=-1.88,.96
   if self.name=='주방':z=-1.14
   if self.job is not None:
    key='sofa' if self.job=='read' else 'fridge'
    a=dict(state='use',target=key,since=life.clock-t)
    pic=life.outfit(i,n,a,w,x,z) if w else life.art[n,'shelf' if key=='sofa' else 'fridge'][int(t*1.4)%3]
   elif w>2:pic=life.frame(w,j,0)
   elif w:pic=life.clothes[w-1+2*j]
   else:pic=life.g['pictures'][n]
   token=str(pic)
   if token not in self.cache:self.cache[token]=sprite(ImageTk.getimage(pic),round(self.k*(1.7 if j else 2.3)))
   c.create_image(*self.P(x,z,h+.025*math.sin(t*3+j)),image=self.cache[token],anchor='s',tags='action')
  if self.job is not None:
   c.create_text(450,84,text='책장을 넘기는 중…' if self.job=='read' else '보글보글 요리 중…',fill='#ffeec2',font=('Malgun Gothic',12,'bold'),tags='action')
