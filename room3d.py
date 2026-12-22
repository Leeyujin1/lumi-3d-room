import activity_time as timing
import storage
import floorplan,posebook
import numpy as np
import furnish
import studio,daily
import roomlife
from math import sin,cos,radians,pi
from PIL import Image,ImageDraw,ImageTk,ImageFilter
import tkinter as tk
from types import SimpleNamespace
from functools import lru_cache

def clamp(x,a,b):return max(a,min(b,x))
def tint(col,f):
 return tuple(min(255,round(int(col[i:i+2],16)*f)) for i in (1,3,5))

class Room:
 def _pill(self,w,h,fill_rgba,outline_rgba=None):
  S=2
  im=Image.new('RGBA',(w*S,h*S),(0,0,0,0))
  ImageDraw.Draw(im).rounded_rectangle([1,1,w*S-2,h*S-2],radius=h*S//2,fill=fill_rgba,outline=outline_rgba,width=2 if outline_rgba else 0)
  return ImageTk.PhotoImage(im.resize((w,h),Image.Resampling.LANCZOS))

 def __init__(self,g):
  self.g=g;self.cfg=g['cfg'];self.src=g['scene']
  self.W=900
  self.H=min(838,max(471,self.src.winfo_screenheight()-357))
  self.c=tk.Canvas(self.src,width=self.W,height=self.H,bg='#2c203c',highlightthickness=0)
  self.ide=self.c.create_image(0,0,anchor='nw',state='hidden');self.last_code=None
  self.desk_layer=self.c.create_image(0,0,anchor='nw')
  self.sofa_layer=self.c.create_image(0,0,anchor='nw')
  self.bg=self.c.create_image(0,0,anchor='nw')
  self.ids={i:self.c.create_image(0,0,anchor='s') for i in g['actors']}
  self.fade_nodes={};self.faded=set();self.silhouettes={};self.actor_masks={}
  self.images={};self.bounds={};self.hold=None;self.active=False
  self.yaw,self.pitch=self.cfg.get('view_angle',[-23,26])
  self.c.bind('<Button-1>',self.press)
  self.c.bind('<B1-Motion>',self.motion)
  self.c.bind('<ButtonRelease-1>',self.release)
  self.c.bind('<Button-3>',self.rotate)
  with Image.open(g['D']/'poster.png') as src:self.poster=src.convert('RGBA').resize((240,340),Image.Resampling.LANCZOS)
  self.c.bind('<MouseWheel>',self.scroll)
  self.tip=tk.Label(self.c,text='빈 곳 드래그  시점 회전    ·    휠  높이    ·    가구 우클릭  90° 회전',font=('Pretendard',9),bg='#181228',fg='#ddd2f0',padx=8,pady=2)
  self.tip.place(x=9,y=self.H-28)
  self.home=tk.Button(self.c,text='시점 초기화',command=self.reset,relief='flat',bg='#503655',fg='white',cursor='hand2')
  self._pill_imgs=[];self._sw_items={}
  self._home_img=self._pill(88,28,(28,20,46,190),(255,180,215,85))
  self._home_img_h=self._pill(88,28,(255,96,136,215),(255,185,215,150))
  self._home_iid=self.c.create_image(self.W-12,self.H-10,image=self._home_img,anchor='se',tags=('r3d_hud','r3d_home'))
  self._home_tid=self.c.create_text(self.W-56,self.H-24,text='시점 초기화',fill='#f5f0fb',font=('Pretendard',9,'bold'),tags=('r3d_hud','r3d_home'))
  self.c.tag_bind('r3d_home','<Enter>',lambda e:(self.c.itemconfigure(self._home_iid,image=self._home_img_h),self.c.configure(cursor='hand2')))
  self.c.tag_bind('r3d_home','<Leave>',lambda e:(self.c.itemconfigure(self._home_iid,image=self._home_img),self.c.configure(cursor='')))
  self.c.tag_bind('r3d_home','<Button-1>',lambda e:self.reset())
  self.door_layer=self.c.create_image(0,0,anchor='nw')
  self.sizes=self.sizes.copy();self.defaults=self.defaults.copy()
  import more
  self.life=more.Life(self)
  floorplan.setup(self)
  storage.setup(self)
  self.marker=self.c.create_oval(0,0,0,0,outline='#ffec9e',width=2,state='hidden')
  self.last=None
  self.balcony=False;self.opened=False;self.near=False
  self.hint=self.tip.cget('text')+'    ·    WC 클릭  문 열기/닫기'
  self.tip.configure(text=self.hint,bg='#141026',fg='#c9bddb',font=('Pretendard',8,'bold'),padx=14,pady=4)
  self.c.bind('<Motion>',self.door_hover)
  self.c.bind('<Leave>',lambda e:self.door_hover(None))
  self.switches={};self._sw_btns={}
  for j,(key,label) in enumerate([('main_light','방 조명'),('lamp','스탠드')]):
   btn=tk.Button(self.c,command=lambda k=key:self.switch(k))
   btn.place=lambda *a,**k:None;btn.place_configure=lambda *a,**k:None
   self.switches[key]=(btn,label)
   px=12+j*104
   im_on=self._pill(96,30,(255,220,145,255),(255,245,205,220))
   im_off=self._pill(96,30,(28,20,46,245),(180,150,220,120))
   self._pill_imgs.extend([im_on,im_off])
   # Real tk.Label clickable rounded pill -> 100% immune to canvas z-order/drag!
   lb=tk.Label(self.c,text=label,image=im_off,compound='center',
    font=('Pretendard',9,'bold'),fg='#f5f0fb',bg='#1c142e',
    bd=0,highlightthickness=0,cursor='hand2')
   lb.place(x=px,y=12,width=96,height=30)
   lb.bind('<Button-1>',lambda e,k=key:(self.switch(k),'break')[1])
   lb.bind('<ButtonRelease-1>',lambda e:'break')
   self._sw_btns[key]=(lb,im_on,im_off,label)
   self.caption(key)
  # ── Spinning Watermelon Vinyl LP Turntable Deck (clickable ON/OFF + floating notes!) ──
  self._lp_on=True;self._lp_deg=0.0;self._lp_notes=[];self._lp_beat=0.0;self._lp_mm=None;self._lp_live=False
  self._lp_w,self._lp_h=186,108
  self._lp=tk.Canvas(self.c,width=self._lp_w,height=self._lp_h,bg='#141026',highlightthickness=1,highlightbackground='#4a3362',cursor='hand2')
  self._lp.place(x=12,y=self.H-142,width=self._lp_w,height=self._lp_h)
  self._lp.bind('<Button-1>',lambda e:self._toggle_lp())
  self._draw_lp()
  self._tick_lp()
  self.life.setup()
 def resize_view(self,width,height):
  if (width,height)==(self.W,self.H) or min(width,height)<160:return
  self.W,self.H=width,height
  self.c.place_configure(width=width,height=height)
  self.tip.place_configure(y=height-28)
  if hasattr(self,'_lp'):self._lp.place_configure(x=12,y=height-142)
  self.c.coords(self._home_iid,width-12,height-10)
  self.c.coords(self._home_tid,width-56,height-24)
  self.last=None
  self.life.lastfx=-10
  self.life.ui_clock=0
  self.update()
 def caption(self,key):
  btn,label=self.switches[key];on=self.cfg.get(key,True)
  btn.configure(text=label+(' 끄기' if on else ' 켜기'),bg='#ffe0ac' if on else '#514062',fg='#492535' if on else '#fff3eb')
  if hasattr(self,'_sw_btns') and key in self._sw_btns:
   lb,im_on,im_off,txt=self._sw_btns[key]
   lb.configure(image=im_on if on else im_off,text=('● ' if on else '○ ')+txt,fg='#381e12' if on else '#f5f0fb',bg='#ffdc91' if on else '#1c142e')
   lb.lift()
 def _toggle_lp(self):
  self._lp_on=not self._lp_on
  self._draw_lp()
 def _draw_lp(self):
  import math
  c=self._lp;c.delete('all')
  cx,cy=50,56
  # Warm walnut/obsidian platter base shadow
  c.create_oval(cx-42,cy-42,cx+42,cy+42,fill='#0b0816',outline='#3b2a52',width=1)
  # Black vinyl disc
  c.create_oval(cx-38,cy-38,cx+38,cy+38,fill='#14131c',outline='#2e2a3d',width=1)
  # Grooves
  for r in (33,28,23,19):
   c.create_oval(cx-r,cy-r,cx+r,cy+r,outline='#262235',width=1)
  # Rotating iridescent sheen arcs!
  a=self._lp_deg
  c.create_arc(cx-34,cy-34,cx+34,cy+34,start=a,extent=36,style='arc',outline='#5f527f',width=4)
  c.create_arc(cx-34,cy-34,cx+34,cy+34,start=a+180,extent=36,style='arc',outline='#6b4c6f',width=4)
  c.create_arc(cx-25,cy-25,cx+25,cy+25,start=a+12,extent=24,style='arc',outline='#8a7db0',width=2)
  c.create_arc(cx-25,cy-25,cx+25,cy+25,start=a+192,extent=24,style='arc',outline='#ff8fb0',width=2)
  # Watermelon pink center label + tiny green rim + seeds!
  c.create_oval(cx-14,cy-14,cx+14,cy+14,fill='#4cc47c',outline='')
  c.create_oval(cx-12,cy-12,cx+12,cy+12,fill='#ff6088',outline='')
  for k in range(3):
   ra=math.radians(a+k*120)
   sx,sy=cx+7*math.cos(ra),cy+7*math.sin(ra)
   c.create_oval(sx-1.3,sy-1.3,sx+1.3,sy+1.3,fill='#1d1220',outline='')
  # Spindle hole
  c.create_oval(cx-2.5,cy-2.5,cx+2.5,cy+2.5,fill='#0f0c1d',outline='#ffdc91',width=1)
  # Tonearm (drops onto record when ON, parks outside when OFF!)
  px,py=92,22
  tx,ty=(74,56) if self._lp_on else (96,74)
  c.create_line(px,py,tx,ty,fill='#d9d0e8',width=2.5,capstyle='round')
  c.create_oval(px-5,py-5,px+5,py+5,fill='#ffdc91',outline='#4a3362',width=1)
  c.create_rectangle(tx-3,ty-2,tx+3,ty+4,fill='#ff6088' if self._lp_on else '#7f7296',outline='')
  # ── Dual Bass-Booming Stereo Speakers + Shockwave Rings + 5-Bar LED EQ! ──
  beat=max(0.0,min(1.0,self._lp_beat)) if self._lp_on else 0.0
  import random as _rnd
  for idx,sx0 in enumerate((110,148)):
   hop=beat*3.2
   ytop=14-hop;ybot=98-hop*0.35
   c.create_rectangle(sx0,ytop,sx0+31,ybot,fill='#1d1532',outline='#ff7aa2' if beat>0.58 else '#4d3966',width=1.5 if beat>0.58 else 1)
   # Top tweeter pulsing + bright gold/pink flash on beat!
   tr=5.5+beat*2.0
   tcx,tcy=sx0+15.5,28-hop
   c.create_oval(tcx-tr,tcy-tr,tcx+tr,tcy+tr,fill='#0d0a16',outline='#ffdc91' if beat>0.4 else '#5b4d70',width=1.2)
   c.create_oval(tcx-2.4-beat,tcy-2.4-beat,tcx+2.4+beat,tcy+2.4+beat,fill='#ff8fb0' if self._lp_on else '#463b59',outline='')
   # Main BIG bass-pumping woofer cone!
   wcx,wcy=sx0+15.5,61-hop*0.8
   wr=7.5+beat*5.2
   if beat>0.5:
    sr=11.5+(beat-0.5)*7.5
    c.create_oval(wcx-sr,wcy-sr,wcx+sr,wcy+sr,outline='#ff6088',width=1.5)
   c.create_oval(wcx-12.5,wcy-12.5,wcx+12.5,wcy+12.5,fill='#0c0914',outline='#7a5e99',width=1)
   c.create_oval(wcx-wr,wcy-wr,wcx+wr,wcy+wr,fill='#26193f',outline='#ff6088' if beat>0.45 else '#ff9db6',width=2 if beat>0.5 else 1.5)
   cr=3.2+beat*2.8
   c.create_oval(wcx-cr,wcy-cr,wcx+cr,wcy+cr,fill='#ff6088' if self._lp_on else '#4e4263',outline='')
   # 5-bar bouncing LED equalizer inside each speaker!
   for bi in range(5):
    bx=sx0+5+bi*5
    bh=int(2+beat*(10+_rnd.randint(0,5)) if self._lp_on else 2)
    bcol='#ff6088' if bh>9 else ('#ffda8a' if bh>6 else '#7ce8a8')
    c.create_line(bx,ybot-4,bx,ybot-4-bh,fill=bcol if self._lp_on else '#3f3452',width=2.5,capstyle='round')
  # Status badge + tiny live-audio SYNC dot!
  _lbl=('LP LIVE' if self._lp_live else 'LP ON') if self._lp_on else 'LP OFF'
  c.create_text(10,11,text=_lbl,anchor='w',fill='#7ce8a8' if (self._lp_on and self._lp_live) else ('#ff8fb0' if self._lp_on else '#8c7da3'),font=('Pretendard',7,'bold'))
  # Floating musical notes!
  for nx,ny,sym,life in self._lp_notes:
   c.create_text(nx,ny,text=sym,fill='#ffb8cd' if life>0.5 else '#ffda93',font=('Pretendard',9,'bold'))
 def _tick_lp(self):
  import random,math
  if not hasattr(self,'_lp'):return
  try:
   _live=None
   try:
    import mmap,struct
    if self._lp_mm is None:
     self._lp_mm=mmap.mmap(-1,32,r'Local\LumiPulseAudioV1',access=mmap.ACCESS_READ)
    self._lp_mm.seek(0)
    _raw=self._lp_mm.read(32)
    _v=float(struct.unpack_from('<d',_raw,4)[0])
    if 0.001<_v<=1.5:_live=min(1.0,_v)
   except Exception:
    self._lp_mm=None
   if self._lp_on:
    if _live is not None:
     self._lp_live=True;self._lp_beat=self._lp_beat*0.25+_live*0.75
    else:
     self._lp_live=False;self._lp_beat=(math.sin(math.radians(self._lp_deg*2.5))+1)*0.45
    self._lp_deg=(self._lp_deg+5+self._lp_beat*10)%360
    if random.random()<(0.06+self._lp_beat*0.2):
     self._lp_notes.append([random.randint(18,76),52,random.choice(('♪','♫')),1.0])
   else:
    self._lp_beat*=0.7
   self._lp_notes=[[x+0.25,y-1.1,s,l-0.03] for x,y,s,l in self._lp_notes if l>0.05 and y>4]
   self._draw_lp()
   self._lp.lift()
  except Exception:
   pass
  finally:
   try:self.c.after(50,self._tick_lp)
   except Exception:pass
 def switch(self,key):
  if self.life.savedlight is not None:
   self.life.savedlight=None;self.cfg[key]=False;self.last=None
  self.cfg[key]=not self.cfg.get(key,True)
  self.caption(key);self.update();self.save()
 def save(self):
  self.cfg['view_angle']=[self.yaw,self.pitch];self.g['persist']()
 def reset(self,e=None):
  self.yaw,self.pitch=-23,26;self.save()
 def scroll(self,e):
  self.pitch=clamp(self.pitch+(2 if e.delta>0 else -2),15,43);self.save()
 def start_room(self):
  self.active=True
  self.cfg.pop('three_d',None)
  self.life.start()
  storage.sync_lamp(self)
  self.src.configure(height=self.H)
  self.c.place(x=0,y=0,width=self.W,height=self.H)
  self.update();self.save()
 sizes={'wash':(1.94,1.72),'desk':(1.92,.85),'bed':(1.96,1.18),'pot':(.48,.48),'shelf':(.96,.37),'rack':(1.06,.45),'fridge':(.64,.64),'bath':(1.42,1.07),'mini':(1.06,.60)}
 defaults={'shelf':(.23,-4.48),'rack':(2.32,-4.43),'fridge':(4.22,-4.22),'bath':(-1.52,3.77),'mini':(2.70,2.4)}
 def rot(self,n):
  if n in floorplan.STATIONS or n in ('bath','wash'):return 0
  return self.cfg.get('angles3d',{}).get(n,0)
 def offset(self,n,u,v):
  return ((u,v),(-v,u),(-u,-v),(v,-u))[self.rot(n)]
 def extent(self,n):
  a,b=self.sizes[n] if n in self.sizes else self.stock_sizes[n]
  return (b,a) if self.rot(n)%2 else (a,b)
 def limit(self,n,x,z):
  a,b=self.extent(n)
  return floorplan.limit(x,z,a,b)
 def pos(self,n):
  if n in floorplan.STATIONS:return floorplan.STATIONS[n][:2]
  if n=="wash":return 3.02,6.77
  if n=="bath":return (-.48,6.14)
  if n in self.defaults:
   return self.limit(n,*self.cfg.get('extras',{}).get(n,self.defaults[n]))
  data=self.cfg.get('rotation_pos',{}).get(n)
  if data and list(self.basepos(n))==data[0]:return self.limit(n,*data[1])
  return self.limit(n,*self.basepos(n))
 def setpos(self,n,x,z):
  x,z=self.limit(n,x,z)
  if n in self.defaults:
   self.cfg.setdefault('extras',{})[n]=[x,z];return
  i=next(i for i,v in self.g['items'].items() if v==n)
  im=self.g['pictures'][n]
  a,b=self.sizes[n]
  target=[x,z]
  x,z=clamp(x,a-5,5-a),clamp(z,b-5,5-b)
  self.src.coords(i,(x+5-a)*(900-im.width())/(10-2*a),323-im.height()+(z+5-b)*148/(10-2*b))
  self.cfg[n]=self.src.coords(i)
  self.cfg.setdefault("rotation_pos",{})[n]=[list(self.basepos(n)),target]
 def rotate(self,e):
  if self.hold:return
  n=self.hit(e.x,e.y)
  if n and n not in floorplan.STATIONS:
   self.cfg.setdefault('angles3d',{})[n]=(self.rot(n)+1)%4
   self.update();self.save()
 def texture(self,im,tex,A,B,C):
  u,v=A;dx=B[0]-u;dy=B[1]-v;h=C[1]-v
  if dx<2 or h<1:return
  top=min(0,dy)
  sx=tex.width/dx;sy=tex.height/h
  img=tex.transform((dx,h+abs(dy)),Image.Transform.AFFINE,(sx,0,0,-dy*sy/dx,sy,top*sy),Image.Resampling.BILINEAR)
  im.paste(img,(u,v+top),img)

 def basepos(self,n):
  i=next(i for i,v in self.g['items'].items() if v==n)
  x,y=self.src.coords(i);im=self.g['pictures'][n]
  a,b={'desk':(1.92,.85),'bed':(1.96,1.18),'pot':(.48,.48)}[n]
  if n=='pot' and [x,y]==[542,286]:return (-4.21,1.66)
  return (x/(900-im.width())*(10-2*a)+a-5,(y+im.height()-323)/148*(10-2*b)+b-5)
 def project(self,x,z,h=0):
  return (self.cx+self.k*(x*self.c0+z*self.s0),self.cy+self.k*((z*self.c0-x*self.s0)*self.sp-h*self.cp))
 def world(self,u,v,h=0):
  x=(u-self.cx)/self.k;z=((v-self.cy)/self.k+h*self.cp)/self.sp
  return x*self.c0-z*self.s0,x*self.s0+z*self.c0
 def render(self):
  a,b=radians(self.yaw),radians(self.pitch)
  self.c0,self.s0,self.cp,self.sp=cos(a),sin(a),cos(b),sin(b)
  corners=floorplan.CORNERS
  U=[x*self.c0+z*self.s0 for x,z in corners]
  V=[(z*self.c0-x*self.s0)*self.sp-h*self.cp for x,z in corners for h in (-.35,4.25 if z<6 else 3.1)]
  self.k=min((self.W-46)/(max(U)-min(U)),(self.H-86)/(max(V)-min(V)))
  self.cx=self.W/2-self.k*(max(U)+min(U))/2
  self.cy=self.H/2-2-self.k*(max(V)+min(V))/2
  light=self.cfg.get('main_light',True) and self.life.savedlight is None;lamp=self.cfg.get('lamp',True) and self.life.savedlight is None
  decor=self.life.data
  N=2;night=self.cfg.get('night',0)
  im=Image.new('RGB',(self.W*2,self.H*2),'#241c38' if night else '#54344e')
  pen=ImageDraw.Draw(im)
  sofa_mask=Image.new('L',im.size);sofa_pen=ImageDraw.Draw(sofa_mask);sofa_front=False
  mask=Image.new('L',im.size)
  pick=ImageDraw.Draw(mask);tag=0
  cover=Image.new('L',im.size);coverpen=ImageDraw.Draw(cover);opacity=255
  def P(*p):return tuple(round(v*N) for v in self.project(*p))
  def poly(coords,col,outline=None):
   if tag and n in ('bath','wash'):coverpen.polygon([P(*p) for p in coords],opacity)
   if sofa_front:sofa_pen.polygon([P(*p) for p in coords],255)
   if tag:pick.polygon([P(*p) for p in coords],tag)
   pen.polygon([P(*p) for p in coords],fill=col,outline=outline,width=2)
  def box(x,z,h,w,l,t,col):
   if tag:
    theme=self.life.ex['themes'].get(n,0)
    col=furnish.finish(col,theme)
    shade=self.life.ex['colors'].get(n,0)
    if shade:
     raw=tuple(int(col[k:k+2],16) for k in (1,3,5))
     tone=((0,0,0),(101,195,175),(169,135,220),(237,124,167))[shade]
     col='#'+''.join('%02x'%max(0,min(255,round(a*.38+b*.62+(sum(raw)/3-146)*.38))) for a,b in zip(raw,tone))
    du,dv=self.offset(n,x-cx,z-cz);x,z=cx+du,cz+dv
    if self.rot(n)%2:w,l=l,w
   x0,x1=x-w/2,x+w/2;z0,z1=z-l/2,z+l/2;H=h+t
   side=x1 if self.s0<0 else x0
   poly([(x0,z1,h),(x1,z1,h),(x1,z1,H),(x0,z1,H)],tint(col,.78),'#583245')
   poly([(side,z0,h),(side,z1,h),(side,z1,H),(side,z0,H)],tint(col,.58),'#583245')
   poly([(x0,z0,H),(x1,z0,H),(x1,z1,H),(x0,z1,H)],col,'#69364d')
   pattern=self.life.more['patterns'].get(n,0) if tag else 0
   if pattern and min(w,l)>.35:
    for a in range(6):
     for b in range(1 if pattern==1 else 6):
      if (a+b)%2:continue
      left=x0+a*w/6;right=left+w/6
      back=z0+b*l/6;front_edge=z1 if pattern==1 else back+l/6
      poly([(left,back,H),(right,back,H),(right,front_edge,H),(left,front_edge,H)],tint(col,.82))
  def ring(x,z,h,w,l,col):
   if tag:
    du,dv=self.offset(n,x-cx,z-cz);x,z=cx+du,cz+dv
    if self.rot(n)%2:w,l=l,w
    col=furnish.finish(col,self.life.ex['themes'].get(n,0))
   poly([(x+w*cos(j*pi/36),z+l*sin(j*pi/36),h) for j in range(72)],col)
  def dot(x,z,h,r,col):
   if tag:
    du,dv=self.offset(n,x-cx,z-cz);x,z=cx+du,cz+dv
   u,v=P(x,z,h);R=self.k*N*r;pen.ellipse((u-R,v-R,u+R,v+R),col)
   if tag and n in ('bath','wash'):coverpen.ellipse((u-R,v-R,u+R,v+R),opacity)
   if tag:pick.ellipse((u-R,v-R,u+R,v+R),tag)
  def screen(path,x,z,h,w,t,crop=None):
   with Image.open(self.g['D']/path) as src:
    tex=src.convert('RGBA')
    if crop:tex=tex.crop(crop)
    if path.startswith('room'):
     floorplan.window(tex,self.life.lastsky,self.life.weather(),self.life.season())
     daily.panes(tex,self.life)
   u,v=P(x-w/2,z,h+t)
   dx=self.k*N*w*self.c0/tex.width
   dy=self.k*N*t*self.cp/tex.height
   slope=-self.s0*self.sp/self.c0
   width=int(dx*tex.width)+2
   offset=int(min(0,slope*width))-1
   size=(width,int(dy*tex.height+abs(slope*width))+4)
   img=tex.transform(size,Image.Transform.AFFINE,(1/dx,0,0,-slope/dy,1/dy,offset/dy),Image.Resampling.BILINEAR)
   im.paste(img,(u,v+offset),img)
  floorplan.shell(self,im,P,box,ring,dot,poly,screen)
  if self.s0<=0:floorplan.outer(self,im,P,box,['#975775' if night else '#cc7b82','#8e79b1','#69aa9e'][decor['wall']])
  # Cache the surface behind each object once per camera or layout change.
  under={}
  def capture(name,x,z):
   u,v=P(x,z,0)
   radius=int(self.k*N*4.6)
   bounds=(max(0,u-radius)//2*2,max(0,v-radius)//2*2,min(im.width,u+radius)//2*2,min(im.height,v+radius)//2*2)
   under[name]=(bounds,im.crop(bounds))
  locations={n:self.pos(n) for n in self.sizes}
  self.zorder=sorted(locations,key=lambda n:locations[n][1]*self.c0-locations[n][0]*self.s0)
  rear=[k for k in self.zorder if locations[k][1]<-5 or (locations[k][0]<-5 and self.s0<=0)]
  daily.shadows(self,im,P,locations,(rear,True))
  for n in rear+[None]+[k for k in self.zorder if k not in rear]:
   if n is None:
    tag=0
    from PIL import ImageChops
    previous=im.copy()
    box(0,0,-.32,10.16,10.16,.31,'#9a5462')
    for j in range(20):
     z=-4.75+j*.5
     for m in range(-1,5):
      l=max(-5,-5+m*2.5+(j%2)*1.25);r=min(5,-2.5+m*2.5+(j%2)*1.25)
      if r>l:poly([(l,z-.25,0),(r,z-.25,0),(r,z+.25,0),(l,z+.25,0)],[('#cb826c','#d78e72','#d48871'),('#deb88a','#dfac80','#f0c598'),('#906159','#845353','#9c6656')][decor['floor']][(j+m)%3],'#a15c60')
    if self.lounge_active:uncovered=im.copy()
    floorplan.partitions(self,im,P,box,dot,['#ac6b8b' if night else '#e39795','#ad95ca','#96c8bb'][decor['wall']],['#975775' if night else '#cc7b82','#8e79b1','#69aa9e'][decor['wall']])
    for x in ([] if 'wallShelf' in self.life.stored else [-3.64,3.64]):
     box(x,-4.7,2,1.9,.45,.12,'#ffbc87')
     for j,col in enumerate(['#ffeeaa','#8fd1b7','#ff838d','#89599e','#efab70']):
      box(x-.64+j*.19,-4.7,2.12,.17,.28,.44+.09*(j%3),col)
     box(x+.52,-4.7,2.12,.38,.32,.33,'#e57a76')
     for j in [-1,0,1]:dot(x+.52+j*.13,-4.7,2.65-.09*abs(j),.16,'#629b83')
    cord=[P(-4.9+j*.098,-4.48,4.04-.38*abs(sin(j*pi/33))) for j in range(101)]
    pen.line(cord,'#4d2c48',width=3)
    for j in range(2,100,4):
     x=-4.9+j*.098;h=3.96-.38*abs(sin(j*pi/33))
     if not light:dot(x,-4.48,h,.065,'#937690');continue
     dot(x,-4.48,h,.084,'#ffae5e');dot(x,-4.48,h,.055,{'봄':'#ffb7de','여름':'#8ceadd','가을':'#ffb960','겨울':'#daf6ff'}[self.life.season()])
    if self.lounge_active:
     fade=Image.new('L',im.size)
     ImageDraw.Draw(fade).polygon([P(x,-5,h) for x,h in ((-5,0),(5,0),(5,4.5),(-5,4.5))],192)
     im.paste(uncovered,(0,0),fade)
    if 'rug' not in self.life.stored:
     for w,l,col in [(2.76,1.75,'#984359'),(2.66,1.68,'#ffba92'),(2.48,1.55,'#da6b83'),(2.28,1.4,'#ef8792')]:ring(0,.58,.015,w,l*1.5,col)
     for j in range(24):ring(2.38*cos(j*pi/12),.58+2.205*sin(j*pi/12),.02,.052,.052,'#ffe7b1')
    for mx,mz,kind in self.life.mess:
     u,v=P(mx,mz,0)
     w=int(self.k*N*(.95 if kind in (3,4) else .72))
     scrap=self.life.litter[kind].resize((w,round(w*.51)),Image.Resampling.LANCZOS)
     im.paste(scrap,(u-w//2,v-scrap.height//2),scrap)
    daily.shadows(self,im,P,locations,(rear,False))
    occlusion=ImageChops.difference(previous,im).convert('L').point(lambda c:255 if c else 0)
    mask.paste(0,(0,0,*mask.size),occlusion)
    self.wing_mask.paste(0,(0,0,*mask.size),occlusion)
    if self.lounge_active:occlusion=ImageChops.subtract(occlusion,fade)
    if self.s0<=0:occlusion=ImageChops.subtract(occlusion,self.glass_mask)
    self.arch_mask=occlusion.resize((self.W,self.H))
    continue
   x,z=locations[n];cx,cz=x,z;tag=list(self.sizes).index(n)+1
   front=self.offset(n,1,0)[0]*self.c0+self.offset(n,1,0)[1]*self.s0>0
   if n not in ('bath','wash'):capture(n,x,z)
   if n in floorplan.STATIONS:floorplan.station(self,n,x,z,box,ring,dot,P,im)
   elif n=='desk':
    ring(x,z,0,2.1,1,'#945260')
    self.desk_near=not front
    def bench():
     for u in (-.98,.98):box(x+u,z+1.25,.04,.18,.48,.72,'#aa675e')
     box(x,z+1.25,.76,2.42,.77,.18,'#de8481')
    if not front:bench()
    for u in (-1.62,1.62):
     for v in (-.56,.56):box(x+u,z+v,0,.18,.18,1.32,'#ab5b58')
    box(x+1.12,z,.25,1.12,1.3,1,'#bd7162')
    for j in range(3):
     box(x+1.12,z+.67,.3+j*.31,1,.06,.27,'#f59276');dot(x+1.12,z+.72,.44+j*.31,.05,'#ffcd82')
    box(x,z,1.24,3.8,1.65,.16,'#ffc58c')
    box(x,z-.3,1.4,.68,.4,.07,'#584063');box(x,z-.3,1.45,.16,.14,.34,'#533554')
    box(x,z-.3,1.65,1.75,.14,1.09,'#744a74')
    if front:
     def Q(u,h):
      a,b=self.offset(n,u,-.21)
      return P(x+a,z+b,h)
     with Image.open(self.g['D']/'desk.png') as source:
      self.texture(im,source.convert('RGBA').crop((63,15,174,75)),Q(-.785,2.67),Q(.785,2.67),Q(-.785,1.74))
    box(x,z+.36,1.4,1.18,.39,.07,'#f8bdd0')
    for j in range(9):box(x-.48+j*.12,z+.36,1.47,.09,.21,.022,'#fff2df')
    box(x+1.3,z+.1,1.4,.32,.32,.39,'#ffdddd')
    if front:bench()
   elif n=='bed':
    ring(x,z,0,2.16,1.34,'#995368')
    box(x,z,0,3.85,2.26,.46,'#b96361')
    box(x+1.81,z,.4,.21,2.3,1.04,'#ffa682')
    box(x-.09,z,.46,3.59,2.17,.37,'#fff2d4')
    box(x+1.11,z,.83,.85,1.6,.21,'#fff9ed')
    box(x-.62,z,.58,2.59,2.28,.34,['#ff91a2','#5d9fcc','#f5c865'][decor['linen']])
    for j in range(6):box(x-1.78+j*.42,z,.92,.13,2.27,.012,['#ffd1bf','#abe1fa','#fff1ba'][decor['linen']])
    box(x+.46,z,.9,.31,2.31,.09,'#ffe2cd')
   elif n=='shelf':
    ux,uz=self.offset(n,1,0)
    near=1 if uz*self.c0-ux*self.s0>0 else -1
    if front:box(x,z-.32,0,1.88,.09,2.47,'#834953')
    box(x-near*.9,z,0,.11,.72,2.47,'#da8766')
    palette=['#89c9bb','#fac782','#e77d8e','#a88abc','#fff1ba','#76a6c7']
    for j in range(3):
     h=.13+j*.78
     box(x,z,h-.11,1.72,.68,.11,'#f1ad79')
     if front:
      for k in (range(9) if near>0 else range(8,-1,-1)):
       X=x-.72+k*.18
       book=.46+.055*((k+2*j)%4)
       box(X,z+.04,h,.162,.49,book,palette[(k+j*2)%6])
       box(X,z+.289,h+.12,.13,.012,.045,'#ffe7b3')
    box(x+near*.9,z,0,.11,.72,2.47,'#de865c')
    if not front:box(x,z-.33,0,1.89,.07,2.45,'#bb715e')
    box(x,z,2.44,1.94,.75,.12,'#ffc584')
   elif n=='rack':
    for sign in [-1,1]:
     X=x+sign*.98
     box(X,z,0,.13,.8,.1,'#df9277')
     box(X,z,.08,.073,.073,2.23,'#ffce9c')
    box(x,z,2.27,2.1,.09,.09,'#ffcf99')
    box(x,z,.14,2,.68,.09,'#d18a67')
    self.life.rack_pick=pick;self.life.rack_tag=tag
    self.life.rack_art(im,P,x,z)
   elif n=='fridge':
    box(x,z,0,1.16,1.06,.13,'#595060')
    box(x,z-.08,.13,1.23,1.04,2.43,'#aadbd2')
    if front:
     if getattr(self.life,'fridge_open',False):
      box(x,z+.51,.14,1.21,.1,2.42,'#f2ffff')
      box(x+.66,z+1.07,.14,.12,1.16,2.42,'#b5efe3')
      for j,count in enumerate(self.life.data['food']):
       box(x,z+.64,.2+.76*j,1.19,.35,.08,'#8ad6d6')
       if count:
        from posebook import atlas
        tile=atlas(self.g['D']/'play_icons.png',3,3)[j]
        dx,dz=self.offset(n,0,.74);u,v=P(x+dx,z+dz,.6+.76*j)
        size=int(self.k*N*.5);tile=tile.resize((size,size),Image.Resampling.LANCZOS)
        im.paste(tile,(u-size//2,v-size//2),tile)
     else:
      for low,h in [(.14,1.52),(1.71,.84)]:
       box(x,z+.51,low,1.21,.17,h,'#b5efe3')
       box(x-.46,z+.616,low+.12,.07,.07,min(.59,h-.19),'#fff6d3')
      box(x+.19,z+.61,1.81,.39,.03,.48,'#fff1bb')
      dot(x+.19,z+.64,2.26,.074,'#f55376')
      dot(x-.13,z+.64,2.36,.061,'#ffb144')

   elif n=='wash':
    from PIL import ImageFont
    if self.balcony:
     box(3.02,6.77,-.32,3.98,3.5,.45,'#7b7ea2')
     for j in range(8):
      for k in range(7):box(1.30+.49*j,5.27+.49*k,.13,.49,.49,.025,['#aacecb','#e3ebe2'][(j+k)%2])
     box(1.95,5.12,.15,1.78,.16,2.88,'#94bccc')
     for q in range(5):box(1.95,5.22,.2+q*.55,1.78,.045,.50,'#c3e6df')
     box(4.61,5.12,.15,.72,.16,2.88,'#a4d6ca')
     for j in range(8):
      box(4.95,5.22+.46*j,.15,.09,.08,1.10,'#9baac8')
     box(4.95,6.77,1.21,.11,3.54,.10,'#fff1cf')
     if 'wash' not in self.life.stored:
      capture(n,x,z);opacity=254
      box(1.98,5.89,.16,1.48,1.23,1.81,'#d7e8ee')
      box(1.98,5.89,1.94,1.54,1.26,.09,'#faffff')
      box(1.98,6.53,1.54,1.40,.07,.30,'#9cbbd3')
      box(1.7,6.58,1.60,.57,.06,.18,'#334d6c')
      dot(1.82,6.63,1.69,.04,'#89ffbd')
      dot(2.42,6.6,1.69,.115,'#fffaf0')
      for radius,col in [(.59,'#ecf8ff'),(.52,'#586880'),(.42,'#39618d'),(.34,'#70abcf')]:
       poly([(1.98+radius*cos(j*pi/20),6.56,.91+radius*sin(j*pi/20)) for j in range(40)],col)
      for j in range(3):dot(1.77+.12*j,6.6,.90+.055*j,.06,'#dbfcff')
      for j,col in enumerate(['#ffc488','#ef8db6']):
       box(1.61+.38*j,5.89,2.03,.29,.31,.42,col);box(1.61+.38*j,5.89,2.45,.18,.17,.10,'#f5f0ff')
      for X in [3.59,4.83]:box(X,7.23,.15,.06,.07,1.83,'#e7c999')
      box(4.21,7.23,1.96,1.34,.06,.07,'#ffe4bd')
      for j,col in enumerate(['#84c1bb','#ffb5bf','#ffdf95']):
       box(3.81+.4*j,7.23,1.07+.09*j,.34,.08,.90-.09*j,col)
       box(3.81+.4*j,7.24,1.92,.06,.11,.17,'#fff0ce')
     opacity=255
     box(3.04,8.48,.12,3.92,.08,.15,'#8b9fb0')
     box(4.26,5.82,.16,.09,1.4,2.58,'#a4ccd5')
    for X in [2.83,4.24]:box(X,5.12,.02,.11,.24,2.94,'#dde8d5')
    box(3.53,5.12,2.88,1.54,.24,.14,'#fff4dc')
    box(3.53,5.12,0,1.55,.24,.17,'#bdd8ce')
    if not self.balcony:
     before=im.copy();opacity=91
     box(3.53,5.12,.16,1.32,.07,2.70,'#9ee6e7')
     balcony_glass=im.copy();opacity=255
     im.paste(before)
     box(3.53,5.19,1.04,1.34,.06,.065,'#ddffff')
     box(4.05,5.2,1.19,.055,.08,.40,'#fff6c7')
    box(3.53,5.29,2.84,1.11,.08,.36,'#435977')
    pen.text(P(3.53,5.35,2.99),'베란다',font=ImageFont.truetype('malgunbd.ttf',int(self.k*.34)),fill='#fff8e8',anchor='mm')

   elif n=='bath':
    if not self.opened:
     # The annex is omitted entirely until the door opens.
     for dx in (-3.50,-1.95):box(dx,5.10,0,.15,.23,3.02,'#f2bc91')
     box(-2.72,5.10,2.80,1.73,.23,.22,'#ffd7a7')
     box(-2.72,5.10,0,1.55,.27,.10,'#ffcf9e')
     behind=im.copy();opacity=90
     box(-2.725,5.10,.10,1.39,.12,2.69,'#86c9c9')
     box(-2.725,5.18,.27,1.14,.045,.86,'#b3e6de')
     box(-2.725,5.18,1.32,1.14,.045,1.27,'#b3e6de')
     box(-2.725,5.22,1.51,.88,.035,.90,'#e1faf4')
     glass=im.copy();opacity=255
     im.paste(Image.blend(behind,im,.35))
     box(-2.725,5.25,1.73,.71,.05,.46,'#426876')
     from PIL import ImageFont
     pen.text(P(-2.725,5.30,1.96),'WC',font=ImageFont.truetype('arialbd.ttf',int(self.k*.45)),fill='#fff4cc',anchor='mm')
     dot(-2.21,5.28,1.18,.092,'#ffd87e')
     continue

    # Cutaway annex. The threshold meets the front edge of the main floor.
    box(-1.35,6.78,-.32,4.72,3.56,.43,'#75a7aa')
    for j in range(10):
     for k in range(8):
      box(-3.42+j*.46,5.24+k*.44,.11,.46,.44,.025,['#cae8e4','#e8f2e7'][(j+k)%2])
    for j in range(7):
     for k in range(6):
      box(x-1.2+j*.4,5.10,.135+k*.47,.40,.15,.47,['#c6e9e3','#b4dcd9'][k%2])
    box(x,5.1,2.95,2.84,.18,.09,'#8cbabb')
    if self.s0<=0:
     box(-3.62,6.8,.13,.14,3.51,2.83,'#99c8c9')
     for k in range(6):
      for j in range(7):box(-3.54,5.31+j*.49,.135+k*.47,.04,.49,.47,'#bbe2dd' if k!=3 else '#79b7bc')
     box(-3.62,6.8,2.95,.2,3.55,.09,'#94bfba')
    else:
     box(.95,6.8,.13,.14,3.51,2.83,'#99c8c9')
     box(-3.62,6.8,.13,.14,3.51,.35,'#99c8c9')
    # Open door frame, wood threshold and small glazed transom.
    for dx in (-3.50,-1.95):box(dx,5.10,.13,.15,.23,2.87,'#f2bc91')
    box(-2.72,5.1,2.80,1.73,.23,.22,'#ffd7a7')
    box(-2.72,5.1,.12,1.51,.3,.05,'#f7cc97')
    box(-3.45,5.87,.16,.10,1.36,2.58,'#92c8c7')
    box(-3.38,5.87,1.44,.04,1.04,1.04,'#cef1ea')
    dot(-3.31,6.36,1.19,.088,'#ffd87e')
    box(-2.74,5.25,2.87,.65,.05,.28,'#426876')
    u,v=P(-2.74,5.3,2.88)
    from PIL import ImageFont
    pen.text((u,v),'WC',font=ImageFont.truetype('arialbd.ttf',int(self.k*.36)),fill='#fff4cc',anchor='mm')
    if 'bath' not in self.life.stored:
     capture(n,x,z);opacity=254
     box(x+.68,z-.88,1.26,1.06,.09,1.08,'#ffc893')
     box(x+.68,z-.81,1.34,.91,.05,.91,'#9ccbe5')
     for j in range(2):box(x+.44+j*.12,z-.77,1.53+j*.13,.06,.03,.47,'#f1ffff')
     box(x+.68,z-.78,2.47,.83,.18,.10,'#fff2c3')
     box(-2.65,7.48,.14,1.37,1.19,.04,'#66abae')
     for j in range(3):box(-2.66,7.16+j*.32,.18,1.23,.055,.01,'#caeeee')
     box(-1.35,8.52,.12,4.70,.09,.11,'#84b6b8')
     if self.s0<=0:box(.94,6.8,.12,.1,3.5,.26,'#9bcfcb')
     box(x+.68,z-.49,.14,1.1,.78,.83,'#77b8ae')
     box(x+.68,z-.49,.97,1.21,.91,.12,'#fff6e4')
     ring(x+.68,z-.46,1.10,.44,.32,'#77b8c8')
     ring(x+.68,z-.46,1.11,.34,.24,'#dfefed')
     box(x+.68,z-.77,1.09,.07,.08,.29,'#b9c8d4')
     box(x+.68,z-.66,1.35,.07,.28,.06,'#eaf6ff')
     box(x-.64,z-.66,.14,.81,.4,1.04,'#f2faf7')
     box(x-.64,z-.66,1.17,.87,.45,.08,'#ffffff')
     dot(x-.64,z-.67,1.26,.054,'#8faeb4')
     box(x-.64,z-.03,.14,.56,.74,.47,'#d7e9ef')
     for j in range(9):ring(x-.64,z-.01,.48+j*.028,.36+.011*j,.48+j*.012,'#d0e1ea')
     for h,w,d,color in [(.74,.46,.59,'#ffffff'),(.75,.32,.43,'#7796ab'),(.76,.26,.34,'#a2d6e5')]:ring(x-.64,z-.01,h,w,d,color)
    opacity=255
    box(x+.66,z+.56,.14,1.08,.61,.03,'#f39da5')
    if not front:box(x,z-1.05,.1,2.84,.08,2.35,'#94cdd2')
   elif n=='sofa':
    box(x,z,.06,1.94,.94,.4,'#c36565')
    # Paint far arm, seats and near arm in camera order. The back spans both arms.
    ux,uz=self.offset(n,1,0);vx,vz=self.offset(n,0,1)
    near=.87 if uz*self.c0-ux*self.s0>0 else -.87
    back_near=vz*self.c0-vx*self.s0<0
    def backrest():box(x,z-.35,.46,1.94,.24,.67,'#f7987e')
    def arm(u):box(x+u,z+.12,.46,.2,.7,.38,'#ef9178')
    if not back_near:backrest()
    arm(-near)
    for u in (-near*.44,near*.44):box(x+u,z+.12,.46,.75,.69,.16,'#ffbe90')
    sofa_front=True
    arm(near)
    if back_near:backrest()
    sofa_front=False
   elif n=='table':
    box(x,z,0,.72,.68,.10,'#9d5f51')
    box(x,z,.1,.79,.76,.8,'#c07863')
    # Only the outward-facing front panel carries drawer details.
    ux,uz=self.offset(n,0,1)
    facing=uz*self.c0-ux*self.s0
    if facing>.04:
     def panel(u,h):
      dx,dz=self.offset(n,u,.382)
      return x+dx,z+dz,h
     for y in (.135,.52):
      poly([panel(-.345,y),panel(.345,y),panel(.345,y+.33),panel(-.345,y+.33)],furnish.finish('#f6b97f',self.life.ex['themes'].get(n,0)),'#69364d')
      if facing>.19:dot(x,z+.399,y+.165,.046,'#ffeaac')
    box(x,z,.9,.9,.9,.08,'#ffd2a0')
   elif n in furnish.ALIAS:
    fu,fv=self.offset(n,0,1)
    furnish.draw_object(n,x,z,box,dot,ring,fv*self.c0-fu*self.s0>0 if n in ('claw','tv') else front)
    if n=='tree':
     for j in range(self.life.day['ornaments']):
      dot(x+(.61-.032*j)*cos(j*2.4),z+.26,.72+j*.134,.105,('#ff8095','#ffea8d','#a3d9ff')[j%3])
   elif n=='mini':
    for u in [-.89,.89]:
     for v in [-.44,.44]:box(x+u,z+v,0,.13,.13,.66,'#cb805f')
    box(x,z,.63,2.12,1.19,.14,'#ffd49e')
    for u in [-.42,.03]:box(x+u,z+.1,.78,.43,.56,.04,'#fff4db')
    for j in range(3):box(x-.43,z+.23-j*.12,.82,.28,.02,.01,'#cf9898')
    box(x+.7,z-.27,.78,.39,.36,.08,'#c47458')
    box(x+.7,z-.27,.86,.065,.065,.57,'#ecab6a')
    dot(x+.7,z-.27,1.39,.14,'#fff7b8' if lamp else '#ad8769')
    for j in range(6):
     w=.52-.048*j
     box(x+.7,z-.27,1.41+j*.055,w,w,.057,'#ffce75' if lamp else '#a7777c')
    du,dv=self.offset(n,.7,-.27)
    self.bulb=self.project(x+du,z+dv,1.5)

   else:
    ring(x,z,0,.52,.47,'#93535a')
    box(x,z,0,.61,.61,.57,'#f6806e');box(x,z,.48,.74,.74,.14,'#ffb67f')
    stage=self.life.day['plant']
    for j in range(3+stage):
     dot(x+.26*cos(j*2),z+.24*sin(j*2),.79+.09*j,.235,['#528b78','#74bb8a','#97cc83'][j%3])
    if stage>=3:
     for j in (-1,0,1):
      u=x+j*.26;h=1.53-abs(j)*.16
      for m in range(5):dot(u+.11*cos(m*1.257),z+.15,h+.11*sin(m*1.257),.079,'#ffd6df')
      dot(u,z+.19,h,.12 if stage==4 else .067,'#ed5366' if stage==4 else '#ffe88b')
    box(x,z+.31,.18,.17,.035,.16,'#fff3bc')
   theme=self.life.ex['themes'].get(n,0)
   if theme and n in furnish.NAMES:furnish.decorate(n,x,z,theme,box,dot,ring)
  self.mask=mask
  if not self.opened:
   im.paste(behind,(0,0),cover.point(lambda t:255 if t==90 else 0))
  normal=im
  if not light:im=Image.blend(im,Image.new('RGB',im.size,'#191938'),.63 if night else .45)
  if lamp and 'mini' in self.sizes:
   u,v=self.bulb
   R=round(self.k*2.6);U,V=round(u*N),round(v*N)
   area=(U-R,V-R,U+R,V+R)
   glow=Image.radial_gradient('L').resize((2*R,2*R)).point(lambda c:max(0,255-c*1.44))
   warm=Image.blend(normal.crop(area),Image.new('RGB',glow.size,'#ffca65'),.26)
   im.paste(warm,(U-R,V-R),glow)
  if not hasattr(self,'arch_layer'):self.arch_layer=self.c.create_image(0,0,anchor='nw')
  arch=im.resize((self.W,self.H),Image.Resampling.LANCZOS)
  # The partition must never repaint foreground objects over their faded versions.
  foreground=mask.point(lambda v:255 if 0<v<=len(self.sizes) and list(self.sizes)[v-1] not in rear else 0)
  self.arch_mask.paste(0,(0,0,self.W,self.H),foreground.resize((self.W,self.H),Image.Resampling.NEAREST))
  arch.putalpha(self.arch_mask)
  self.arch_photo=ImageTk.PhotoImage(arch)
  self.c.itemconfigure(self.arch_layer,image=self.arch_photo)
  self.c.itemconfigure(self.desk_layer,image='')
  self.desk_image=None
  if 'desk' in self.sizes and self.desk_near:
   tag_id=list(self.sizes).index('desk')+1
   desk_mask=mask.point(lambda t:255 if t==tag_id else 0)
   rect=desk_mask.getbbox()
   if rect:
    layer=im.crop(rect);layer.putalpha(desk_mask.crop(rect))
    self.desk_image=ImageTk.PhotoImage(layer.resize((layer.width//2,layer.height//2),Image.Resampling.LANCZOS))
    self.c.itemconfigure(self.desk_layer,image=self.desk_image)
    self.c.coords(self.desk_layer,rect[0]//2,rect[1]//2)
  self.c.itemconfigure(self.sofa_layer,image='')
  self.sofa_image=None
  rect=sofa_mask.getbbox()
  if rect:
   layer=im.crop(rect);layer.putalpha(sofa_mask.crop(rect))
   self.sofa_image=ImageTk.PhotoImage(layer.resize((layer.width//2,layer.height//2),Image.Resampling.LANCZOS))
   self.c.itemconfigure(self.sofa_layer,image=self.sofa_image)
   self.c.coords(self.sofa_layer,rect[0]//2,rect[1]//2)
  self.fade_parts={}
  for node in self.fade_nodes.values():self.c.itemconfigure(node,state='hidden',image='')
  self.faded=set()
  self.pick_names=list(self.sizes)
  small=(self.W,self.H)
  visible=np.array(mask.resize(small,Image.Resampling.NEAREST))
  annex=np.asarray(cover.resize(small,Image.Resampling.NEAREST))
  for name in ('bath','wash'):
   visible[(visible==self.pick_names.index(name)+1)&(annex!=254)]=0
  self.fade_map=visible
  for name,(bounds,base) in under.items():
   l,t,r,b=(v//2 for v in bounds)
   cut=Image.fromarray((visible[t:b,l:r]==self.pick_names.index(name)+1).astype('uint8')*172)
   rect=cut.getbbox()
   if not rect:continue
   x0,y0,x1,y1=rect
   base=base.crop(tuple(2*v for v in rect))
   if not light:base=Image.blend(base,Image.new('RGB',base.size,'#191938'),.63 if night else .45)
   patch=base.resize((x1-x0,y1-y0),Image.Resampling.LANCZOS)
   patch.putalpha(cut.crop(rect))
   self.fade_parts[name]=(l+x0,t+y0,patch)
  self.photo=ImageTk.PhotoImage(im.resize((self.W,self.H),Image.Resampling.LANCZOS))
  self.c.itemconfigure(self.bg,image=self.photo)
  bounds=cover.getbbox()
  x0,y0,x1,y1=bounds
  bounds=(x0//2*2,y0//2*2,(x1+1)//2*2,(y1+1)//2*2)
  alpha=cover.crop(bounds)
  layer=im.crop(bounds)
  if not self.opened:
   pane=glass.crop(bounds)
   if not light:pane=Image.blend(pane,Image.new('RGB',pane.size,'#191938'),.63 if night else .45)
   layer.paste(pane,(0,0),alpha.point(lambda t:255 if t==90 else 0))
  if not self.balcony:
   panel=balcony_glass.crop(bounds)
   if not light:panel=Image.blend(panel,Image.new('RGB',panel.size,'#191938'),.63 if night else .45)
   layer.paste(panel,(0,0),alpha.point(lambda t:255 if t==91 else 0))
  layer.putalpha(alpha)
  self.foreground=ImageTk.PhotoImage(layer.resize((layer.width//2,layer.height//2),Image.Resampling.LANCZOS))
  self.c.itemconfigure(self.door_layer,image=self.foreground)
  self.c.tag_raise('r3d_hud')
  self.c.coords(self.door_layer,bounds[0]//2,bounds[1]//2)
  self.cover=cover
 def hit(self,u,v):
  if 0<=u<self.W and 0<=v<self.H:
   k=self.mask.getpixel((int(u*2),int(v*2)))
   if k and k<=len(self.sizes):
    name=list(self.sizes)[k-1]
    return '' if name in ('bath','wash') else name
  return ''
 def door_hit(self,u,v,margin=0,balcony=False):
  if not hasattr(self,'k'):return False
  x=((u-self.cx)/self.k-5.10*self.s0)/self.c0
  height=((5.10*self.c0-x*self.s0)*self.sp-(v-self.cy)/self.k)/self.cp
  if balcony:return 2.76-margin<=x<=4.32+margin and -.03-margin<=height<=3.09+margin
  return -3.62-margin<=x<=-1.83+margin and -.03-margin<=height<=3.08+margin
 def door_hover(self,e):
  balcony=bool(e and self.door_hit(e.x,e.y,.25,True))
  near=bool(e and not self.hold and (balcony or self.door_hit(e.x,e.y,.26)))
  self.c.configure(cursor='hand2' if near else '')
  if near!=self.near:
   self.near=near
   self.tip.configure(text=('클릭해서 화장실 문 닫기' if self.opened else '클릭해서 화장실 문 열기') if near else self.hint)
   if near and balcony:self.tip.configure(text='클릭해서 베란다 문 '+('닫기' if self.balcony else '열기'))
   if self.active:self.update()

 def actor_at(self,x,y,glass):
  if not glass:return next((j for j in reversed(self.ids) if self.inside(j,x,y)),None)
  # Match the painted pixels in stacking order. The glass itself stays clickable.
  actors={obj:i for i,obj in self.ids.items()}
  for obj in reversed(self.c.find_overlapping(x,y,x+1,y+1)):
   if obj not in actors or self.c.itemcget(obj,'state')=='hidden':continue
   i=actors[obj];mask=self.actor_masks.get(i)
   bounds=self.c.bbox(obj)
   if mask is None or not bounds:continue
   px,py=int(x-bounds[0]),int(y-bounds[1])
   if 0<=py<mask.shape[0] and 0<=px<mask.shape[1] and mask[py,px]:return i
  return None
 def press(self,e):
  if self.life.scene and abs(e.x-self.W/2)<252 and abs(e.y-self.H/2)<192:return
  self.moved=False
  door=floorplan.pane_hit(self,e.x,e.y)
  balcony_hit=self.door_hit(e.x,e.y,.25,True)
  bath_hit=self.door_hit(e.x,e.y,.38)
  i=self.actor_at(e.x,e.y,door or balcony_hit or bath_hit)
  if door and i is None and not (self.door_hit(e.x,e.y) or self.door_hit(e.x,e.y,0,True)):
   self.open_doors.symmetric_difference_update([door]);self.update();return
  if balcony_hit and i is None:
   if self.balcony:
    for j,a in list(self.life.people.items()):
     if a['target'] in ('wash','hang'):self.life.idle(j,3.53,4.44)
   self.life.auto_balcony=False
   self.balcony=not self.balcony;self.tip.configure(text='클릭해서 베란다 문 '+('닫기' if self.balcony else '열기'));self.update();return
  if bath_hit and i is None:
   if self.opened:
    for j,a in list(self.life.people.items()):
     if a['target']=='bath':self.life.idle(j,-2.72,4.46)
   self.life.auto_door=False
   self.opened=not self.opened
   self.near=True
   self.tip.configure(text='클릭해서 화장실 문 닫기' if self.opened else '클릭해서 화장실 문 열기')
   self.update();return
  n='' if i else self.hit(e.x,e.y)
  if self.balcony and not i and self.drop_target(e.x,e.y)=='wash':
   if not self.g['moving']:self.g['toggle_motion']()
   self.life.wash_request=True;self.life.say(self.life.lumi,'빨래하러 갈게!');return
  if n in floorplan.STATIONS:
   if n=='kitchen':self.life.menu('cook')
   elif n=='dressing':self.life.menu('rack')
   else:self.life.invite(n)
   return
  if n:
   self.hold=(n,e.x,e.y,self.yaw,self.pitch,self.pos(n));return
  self.hold=(i,e.x,e.y,self.yaw,self.pitch,self.src.coords(i) if i else None)
  if i:self.g['start_item'](i,SimpleNamespace(x=e.x,y=e.y))
 def motion(self,e):
  if not self.hold:return
  i,x,y,a,b,pos=self.hold
  if not self.moved and abs(x-e.x)+abs(y-e.y)<5:return
  self.moved=True
  if i in self.ids and self.life.pair:self.life.cancel()
  if not i:
   self.yaw=clamp(a+(e.x-x)*.18,-44,44);self.pitch=clamp(b-(e.y-y)*.13,15,43)
  elif i in self.ids:self.g['move'](e)
  else:
   dx,dz=self.world(e.x-x+self.cx,e.y-y+self.cy)
   self.setpos(i,pos[0]+dx,pos[1]+dz)
 def release(self,e):
  if not self.hold:return
  i=self.hold[0];self.hold=None
  if isinstance(i,str) and not self.moved and i in furnish.FURN:
   self.life.invite(i);return
  if isinstance(i,str) and not self.moved and i in ('fridge','desk','rack'):
   self.life.menu(i);return
  if not i and not self.moved:
   station=floorplan.floor_hit(self,e.x,e.y)
   if station in self.sizes:self.life.invite(station);return
  if not i or isinstance(i,str):self.save();return
  if not self.g['swing']:
   self.g['drag'].clear();self.life.menu(self.g['items'][i]);return
  if i in self.ids and self.g['swing']:
   fx,fy=self.foot(e.x,e.y)
   key=self.drop_target(fx,fy)
   x,z=self.world(fx,fy)
   if not floorplan.inside(x,z):
    x=clamp(x,-4.25,4.25);z=clamp(z,-4.6,4.6)
   if self.life.request in self.sizes:self.life.request=None
   self.life.idle(i,x,z)
   if key:
    self.life.use(i,key)
   if key!='bath' and self.life.auto_door and not any(a['target']=='bath' for a in self.life.people.values()):
    self.opened=False;self.life.auto_door=False
   pic=self.g['pictures'][self.g['items'][i]]
   e=SimpleNamespace(x=450+x*90,y=323+(z+5)*148/10-pic.height(),place='')
   self.c.itemconfigure(self.marker,state='hidden')
  self.g['release'](e)
 def foot(self,x,y):
  i,_,_,_,angle,_=self.g['swing']
  return roomlife.feet(self.g['items'][i],angle,round(self.k/102,2),x,y)
 def drop_target(self,u,v):
  if 'wash' not in self.life.stored and self.balcony and 0<=u<self.W and 0<=v<self.H and self.mask.getpixel((int(u*2),int(v*2)))==list(self.sizes).index('wash')+1:return 'wash'
  if 'bath' not in self.life.stored and self.opened and 0<=u<self.W and 0<=v<self.H and self.mask.getpixel((int(u*2),int(v*2)))==list(self.sizes).index('bath')+1:return 'bath'
  result=self.hit(u,v)
  return result
 def in_front(self,i):
  a=self.life.people[i]
  return (self.g['swing'] and self.g['swing'][0]==i) or a.get('visible_z',a['z'])>5.1
 def inside(self,i,u,v):
  if not self.in_front(i) and 0<=u<self.W and 0<=v<self.H and self.cover.getpixel((int(u*2),int(v*2)))==255:return False
  if self.c.itemcget(self.ids[i],'state')=='hidden':return False
  a,b,c,d=self.bounds.get(i,(0,0,0,0))
  return a<=u<c and b<=v<d
 def pointer(self,u,v):
  for i in self.ids:
   if self.inside(i,u,v):
    a,b,c,d=self.bounds[i];x,y=self.src.coords(i)
    if i in self.g['looks']:x+=20;y+=self.g['PAD']
    pic=self.g['pictures'][self.g['items'][i]]
    return x+(u-a)*pic.width()/(c-a),y+(v-b)*pic.height()/(d-b)
  return -999,-999
 def blockers(self,i,u,v,alpha):
  a=self.life.people[i]
  h,w=alpha.shape
  x,y=round(u-w/2),round(v-h)
  l,t=max(0,x),max(0,y)
  r,b=min(self.W,x+w),min(self.H,y+h)
  if l>=r or t>=b:return
  pixels=self.fade_map[t:b,l:r][alpha[t-y:b-y,l-x:r-x]]
  depth=a.get('visible_z',a['z'])*self.c0-a['x']*self.s0
  for idx,count in enumerate(np.bincount(pixels)):
   if not idx or not count:continue
   n=self.pick_names[idx-1]
   if n not in self.fade_parts or (a['state']=='use' and a['target']==n):continue
   if count<(3 if n in self.faded else max(6,int(w*h*.008))):continue
   fx,fz=self.pos(n)
   if n=='wash':fx,fz=(1.98,5.89) if a['x']<3 else (4.21,7.23)
   if n=='bath':fx,fz=(.2,5.65) if a['x']>-.48 else (-1.12,6)
   if fz*self.c0-fx*self.s0>depth+.04:yield n
 def show_through(self,names):
  for n in self.faded-names:self.c.itemconfigure(self.fade_nodes[n],state='hidden')
  for n in names-self.faded:
   x,y,pic=self.fade_parts[n]
   if n not in self.fade_nodes:self.fade_nodes[n]=self.c.create_image(0,0,anchor='nw')
   node=self.fade_nodes[n]
   if not hasattr(pic,'tk_patch'):pic.tk_patch=ImageTk.PhotoImage(pic)
   self.c.itemconfigure(node,image=pic.tk_patch,state='normal')
   self.c.coords(node,x,y)
   self.c.tag_raise(node,self.bg)
  self.faded=names
 def update(self):
  if not self.active:return
  self.life.tick()
  self.life.poll_weather()
  phase=self.life.sky_phase()
  if self.life.lastsky!=phase:
   self.life.lastsky=phase
   self.cfg['night']=int(phase=='밤')
   self.src.itemconfigure(self.g['wall'],image=self.g['pictures']['room'+str(self.cfg['night'])])
   self.last=None
  self.pane_state=floorplan.door_states(self)
  self.lounge_active=any(a['z']<-5 for a in self.life.people.values())
  key=(phase,self.lounge_active,self.pane_state,self.life.season(),tuple(self.life.owned()),self.life.weather(),self.balcony,tuple(tuple(m) for m in self.life.mess),self.opened,self.cfg.get('main_light',True),self.cfg.get('lamp',True),self.yaw,self.pitch,self.cfg.get('night'),*((self.pos(n),self.rot(n)) for n in self.sizes))
  if key!=self.last:
   self.layer_order=None;self.render();self.last=key
   for switch in self.switches:
    self.caption(switch)
    if self.life.savedlight is not None:self.switches[switch][0].configure(text=self.switches[switch][1]+' 켜기',bg='#514062',fg='#fff3eb')
  obscured=set()
  previous=None
  for i,obj in self.ids.items():
   n=self.g['items'][i];pic=self.g['pictures'][n]
   x,y=self.src.coords(i)
   if i in self.g['looks']:x+=20;y+=self.g['PAD']
   place=self.cfg.get(n+'_place')
   carry=self.g['swing'] and self.g['swing'][0]==i
   if carry:
    u,v=x+150,y+32
    src=self.src.itemcget(i,'image')
    fx,fy=self.foot(u,v)
    self.c.coords(self.marker,fx-10,fy-4,fx+10,fy+4)
    self.c.itemconfigure(self.marker,state='normal',outline='#80ffd7' if self.drop_target(fx,fy) else '#ffe8ab')
    self.c.tag_raise(self.marker)
   else:src,u,v,place=self.life.draw(i)
   scale=round(self.k/(155 if place=='bed' and not carry and self.life.shared_bed() else 132 if not carry and place and self.life.sharing(place) else 128 if place=='mini' and not carry else 102),2)
   dim=self.life.savedlight is not None or not self.cfg.get('main_light',True) and not (place=='mini' and self.cfg.get('lamp',True))
   wear=self.life.data['wear']
   variant=wear if wear in (1,2) and src not in self.life.dressed and not any(str(img)==src for img in self.life.clothes) else 0
   pin=self.life.ex.get('pin',0)
   if posebook.together(self.life) or carry:pin=0
   side=posebook.pin_side(self.life,i) if pin else 1
   gold=self.life.more["gold"] and not posebook.together(self.life)
   cache=(src,scale,dim,variant,pin,side,gold,place=='bed',n)
   if cache not in self.images:
    w,h=[int(self.c.tk.call('image',q,src)) for q in ('width','height')]
    tmp=ImageTk.PhotoImage('RGBA',size=(w,h))
    self.c.tk.call(str(tmp),'copy',src)
    raw=ImageTk.getimage(tmp)
    if variant:
     rgb=np.array(raw);red,green,blue=[rgb[:,:,j].astype('int16') for j in range(3)]
     active=(red-green>42)&(blue-green>10)&(red>105)
     y,x=np.ogrid[:h,:w]
     mask=np.clip((1-((x/w-.5)/.31)**2-((y/h-.64)/.23)**2)*3,0,1)
     mix=(mask*active)[:,:,None]
     tone=np.stack((green+15,red,red-15) if variant==1 else ((red+green)//2,green,red),axis=2)
     rgb[:,:,:3]=rgb[:,:,:3]*(1-mix)+tone*mix
     raw=Image.fromarray(rgb)
    if gold:
     rgb=np.array(raw);red,green,blue=rgb[:,:,:3].astype('int16').transpose(2,0,1)
     mask=(red>green+22)&(blue>green+4)&(np.arange(h)[:,None]>h*.44)
     rgb[mask,1]=(red[mask]*.78).astype('uint8');rgb[mask,2]=(red[mask]*.29).astype('uint8')
     raw=Image.fromarray(rgb)
    if pin:raw=posebook.pin_sprite(self.life,raw,pin,n=='kitty',place=='bed',side)
    if dim:
     from PIL import ImageEnhance
     raw=ImageEnhance.Brightness(raw).enhance(.7)
    sprite=raw.resize((round(w*scale),round(h*scale)),Image.Resampling.LANCZOS)
    self.silhouettes[cache]=np.asarray(sprite.getchannel('A'))>100
    self.images[cache]=ImageTk.PhotoImage(sprite)
    if len(self.images)>160:
     visible={self.c.itemcget(obj,'image') for obj in self.ids.values()}
     old=next(k for k,v in self.images.items() if str(v) not in visible and k!=cache)
     self.images.pop(old);self.silhouettes.pop(old,None)
   img=self.images[cache]
   if carry:v+=img.height()-32*scale
   hide=posebook.together(self.life) and self.life.people[i]['state']=='pair' and n=='kitty'
   self.c.itemconfigure(obj,image=img,state='hidden' if hide else 'normal')
   self.c.coords(obj,u,v)
   self.actor_masks[i]=self.silhouettes[cache]
   ww=min(img.width(),pic.width()*scale);hh=min(img.height(),pic.height()*scale)
   if place=='bed':ww=img.width()
   self.bounds[i]=(u-ww/2,v-hh,u+ww/2,v)
   if not hide and not carry:
    obscured.update(self.blockers(i,u,v,self.silhouettes[cache]))
  self.show_through(obscured)
  order=sorted(self.ids,key=lambda j:self.bounds[j][-1])
  rear=[i for i in order if (self.life.people[i].get('visible_z',0)<-5 or (self.s0<=0 and self.life.people[i]['x']<-5)) and not (self.g['swing'] and self.g['swing'][0]==i)]
  order=[i for i in order if i not in rear]
  typing=[i for i in order if self.life.people[i]['state']=='use' and self.life.people[i]['target']=='desk' and not (self.g['swing'] and self.g['swing'][0]==i)]
  furnish.screen(self,typing)
  seated=[i for i in order if self.life.people[i]['state']=='use' and self.life.people[i]['target']=='sofa' and not (self.g['swing'] and self.g['swing'][0]==i)]
  layers=(tuple(rear),tuple(order),tuple(typing),tuple(seated),frozenset(self.faded),
          tuple(i for i in order if self.in_front(i)))
  if layers!=getattr(self,'layer_order',None):
   self.layer_order=layers
   for i in rear:self.c.tag_raise(self.ids[i])
   self.c.tag_raise(self.arch_layer)
   for i in typing:self.c.tag_raise(self.ids[i])
   self.c.itemconfigure(self.desk_layer,state='normal' if typing and 'desk' not in self.faded and self.desk_image else 'hidden')
   self.c.tag_raise(self.desk_layer)
   for i in seated:self.c.tag_raise(self.ids[i])
   self.c.itemconfigure(self.sofa_layer,state='normal' if seated and 'sofa' not in self.faded and self.sofa_image else 'hidden')
   self.c.tag_raise(self.sofa_layer)
   for i in order:
    if i not in seated and i not in typing:self.c.tag_raise(self.ids[i])
   self.c.tag_raise(self.door_layer)
   if self.faded.intersection(('bath','wash')):
    for name in self.faded.intersection(('bath','wash')):self.c.tag_raise(self.fade_nodes[name])
   for i in order:
    if self.in_front(i):self.c.tag_raise(self.ids[i])
   self.c.tag_raise(self.marker)
  self.life.overlay()
  if hasattr(self,"camera"):
   self.camera.center()
   if self.camera.cine:self.c.itemconfigure("effects",state="hidden")
  if hasattr(self,'timers'):self.timers.refresh()



