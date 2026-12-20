import activity_time as timing
import floorplan,posebook
import math,random,time
from collections import deque
from PIL import Image,ImageTk

def feet(name,angle,scale,x,y):
 # The kitten's tail hangs lower than its paws.
 a=math.radians(round(angle/2)*2)
 dx,dy=(0,130) if name=='kitty' else (4,182)
 return (x+scale*(dx*math.cos(a)+dy*math.sin(a)),y+scale*(dy*math.cos(a)-dx*math.sin(a)))

def load_frames(g):
 art={}
 for row,n in enumerate(('friend','kitty')):
  with Image.open(g['D']/(n+'_use.png')) as sheet, Image.open(g['D']/'typing.png') as typing:
   for j,key in enumerate(('pot','shelf','fridge','rack','bath','desk')):
    src=typing if key=='desk' else sheet
    h=src.height/(2 if key=='desk' else 5);w=src.width/3
    r=row if key=='desk' else j
    frames=[]
    for k in range(3):
     cell=src.crop((round(k*w),round(h*r),round((k+1)*w),round(h*(r+1))))
     alpha=cell.getchannel('A').point(lambda a:255 if a>112 else 0)
     rect=alpha.getbbox()
     raw=cell.crop(rect)
     size=(205 if key=='desk' else 193) if n=='friend' else (174 if key=='desk' else 139)
     # Align the boots/paws, ignoring props protruding on the left.
     band=alpha.crop((0,int(rect[3]-.085*rect[3]),cell.width,rect[3])).getbbox()
     pivot=(band[0]+band[2])/2 if band else w/2
     if key=='pot' and k>0:pivot=w*(.53 if n=='friend' else .56)
     factor=size/raw.height
     frame=Image.new('RGBA',(264,size))
     frame.paste(raw.resize((round(raw.width*factor),size),Image.Resampling.LANCZOS),(round(132-(pivot-rect[0])*factor),0))
     frames.append(ImageTk.PhotoImage(frame))
    art[n,key]=frames
 return art

class Life:
 def __init__(self,r):
  self.r=r;self.g=r.g;self.art=load_frames(r.g);self.people={}
  self.last=time.monotonic();self.clock=0;self.auto_door=False
  self.flipped={};self.rear={}
  with Image.open(self.g['D']/'rear_actions.png') as sheet:
   for j,key in enumerate(('pot','shelf','fridge','rack')):
    for col,n in enumerate(('friend','kitty')):
     frames=[]
     for f in range(2):
      k=col*2+f
      cell=sheet.crop(tuple(round(t) for t in (k*sheet.width/4,j*sheet.height/4,(k+1)*sheet.width/4,(j+1)*sheet.height/4)))
      alpha=cell.getchannel('A').point(lambda v:255 if v>110 else 0)
      rect=alpha.getbbox()
      band=alpha.crop((0,rect[3]-18,cell.width,rect[3])).getbbox()
      pivot=(band[0]+band[2])/2
      size=193 if n=='friend' else 139
      raw=cell.crop(rect);factor=size/raw.height
      frame=Image.new('RGBA',(264,size))
      frame.paste(raw.resize((round(raw.width*factor),size),Image.Resampling.LANCZOS),(round(132-(pivot-rect[0])*factor),0))
      frames.append(ImageTk.PhotoImage(frame))
     self.rear[n,key]=frames

 def idle(self,i,x,z,delay=None):
  if delay is None:delay=random.uniform(18,30)
  self.people[i]=dict(x=x,z=z,state='idle',target='',since=self.clock,until=self.clock+delay,bag=self.people.get(i,{}).get('bag',[]))
 def start(self):
  self.last=time.monotonic()
  self.geometry=None
  for i in self.r.ids:
   n=self.g['items'][i];im=self.g['pictures'][n];x,y=self.g['actors'][i]
   self.idle(i,(x+im.width()/2-450)/90,(y+im.height()-323)*10/148-5)
   key=self.r.cfg.get(n+'_place')
   if key in self.r.sizes and key not in self.stored and key!='bath':self.use(i,key)
 def use(self,i,key):
  a=self.people[i]
  if key=='bath' and not self.r.opened:self.r.opened=True;self.auto_door=True
  a.update(origin=(a['x'],a['z']),target=key,state='use',since=self.clock,until=self.clock+timing.SECONDS.get(key,30))
 def walkable(self,x,z):
  if not floorplan.inside(x,z):return False
  for key in self.r.sizes:
   if key in ('wash','bath'):continue
   u,v=self.r.pos(key);w,d=self.r.extent(key)
   if abs(x-u)<w+.12 and abs(z-v)<d+.12:return False
  return True
 def approach(self,key,origin=None):
  if key=='wash':return 3.53,4.46
  if key=='bath':return -2.72,4.46
  x,z=self.r.pos(key);w,d=self.r.sizes[key]
  if key=='kitchen' and self.walkable(x,z+d+.52):return x,z+d+.52
  if key=='fridge' and x<-3 and z>3 and self.r.rot(key)==3 and self.walkable(x+1.62,z-.94):return x+1.62,z-.94
  choices=[]
  for u,v in [(0,d+.46),(-w-.42,0),(w+.42,0),(0,-d-.45),(-w*.63,d+.45),(w*.63,d+.45)]:
   du,dv=self.r.offset(key,u,v)
   pos=x+du,z+dv
   if not self.walkable(*pos):continue
   cost=math.dist(pos,origin or (0,0))
   if key=='shelf':cost+=0 if v>0 else 40
   if key!='pot':cost+=0 if v>0 else 6 if v==0 else 12
   choices.append((cost,pos))
  return min(choices)[1] if choices else (x,z)
 def oriented(self,n,key,pic,idx,x,z):
  r=self.r;cx,cz=r.pos(key)
  dx,dz=cx-x,cz-z
  if key=='bed':dx,dz=r.offset(key,1,0)
  if key in ('sofa','lounge'):dx,dz=r.offset(key,0,1)
  if key=='bath':dx,dz=.20-x,5.55-z
  screen=dx*r.c0+dz*r.s0
  depth=dz*r.c0-dx*r.s0
  rear=depth<-.34*math.hypot(dx,dz)
  if (n,key) in self.rear and rear:
   pic=self.rear[n,key][int(idx!=0)]
  flip=screen<0 if key=='bed' else screen>0
  if not flip:return pic
  if str(pic) not in self.flipped:
   self.flipped[str(pic)]=ImageTk.PhotoImage(ImageTk.getimage(pic).transpose(Image.Transpose.FLIP_LEFT_RIGHT))
  return self.flipped[str(pic)]

 def route(self,a,key):
  if isinstance(key,str) and (key not in self.r.sizes or key in self.stored):return []
  # Breadth-first search on a 1/3 unit floor grid, allowing only clear corners.
  tx,tz=self.approach(key,(a['x'],a['z'])) if isinstance(key,str) else key
  free=self.free
  if not free:return []
  first=min(free,key=lambda q:(q[0]/3-a['x'])**2+(q[1]/3-a['z'])**2)
  todo=deque([first]);prev={first:None}
  while todo:
   x,z=todo.popleft()
   for dx,dz in ((1,0),(-1,0),(0,-1),(0,1),(1,1),(-1,1),(1,-1),(-1,-1)):
    q=x+dx,z+dz
    if q in prev or q not in free or (x+dx,z) not in free or (x,z+dz) not in free:continue
    prev[q]=(x,z);todo.append(q)
  q=min(prev,key=lambda q:(q[0]/3-tx)**2+(q[1]/3-tz)**2)
  if math.dist((q[0]/3,q[1]/3),(tx,tz))>1.65:return []
  path=[]
  while q is not None:
   path.append((q[0]/3,q[1]/3));q=prev[q]
  return path[::-1]
 def plan(self,i):
  a=self.people[i]
  if not a['bag']:
   a['bag']=[k for k in self.r.sizes ];random.shuffle(a['bag'])
  for key in list(a['bag']):
   if key not in self.r.sizes:continue
   path=self.route(a,key)
   if not path:continue
   a['bag'].remove(key)
   a.update(state='walk',target=key,path=path,dist=0,goal=self.r.pos(key),rot=self.r.rot(key))
   return
  a['until']=self.clock+2
 def tick(self):
  now=time.monotonic();elapsed=min(1,max(0,now-self.last));dt=min(.1,elapsed);self.last=now
  if not self.g['moving'] or not self.r.c.winfo_ismapped():return
  self.clock+=elapsed
  geometry=tuple((self.r.pos(k),self.r.rot(k)) for k in self.r.sizes)
  if getattr(self,'geometry',None)!=geometry and not self.r.hold:
   self.geometry=geometry
   self.free={(x,z) for x in range(-32,33) for z in range(-32,15) if self.walkable(x/3,z/3)}
   for a in self.people.values():
    if a['state']=='walk':a.update(state='idle',target='',until=self.clock+.25)
  if self.r.hold:return
  self.service()
  for i,a in list(self.people.items()):
   if self.people[i] is not a or self.special(i,a,dt):continue
   state=a['state'];key=a['target']
   if state=='idle':
    if self.clock>=a['until'] and not a.get('hover'):
     if random.random()<.18:a.update(state='yawn',since=self.clock,until=self.clock+timing.SECONDS['yawn'])
     else:self.plan(i)
   elif state=='yawn':
    if self.clock>=a['until']:self.idle(i,a['x'],a['z'])
   elif state=='use':
    if self.clock>=a['until']:
     if key in ('shelf','rack','fridge','desk','mini') and (len(self.mess)<2 or random.random()<.43):
      self.scatter(key,a['x'],a['z'])
     if key=='wash':
      a.update(state='exit',path=[(3.44,6.52),(3.53,4.46)],dist=0)
     elif key=='bath':
      a.update(state='exit',path=[(-2.72,5.85),(-2.72,4.46)],dist=0)
     else:self.idle(i,*self.approach(key,a['origin']))
   else:
    if not a['path']:
     if state=='exit':
      if key=='wash' and self.auto_balcony and not any(j!=i and b['target']==key for j,b in self.people.items()):self.r.balcony=False;self.auto_balcony=False
      if key=='bath' and self.auto_door and not any(j!=i and b['target']==key for j,b in self.people.items()):self.r.opened=False;self.auto_door=False
      self.idle(i,a['x'],a['z'])
     elif state=='walk' and key=='wash':
      self.auto_balcony=self.auto_balcony or not self.r.balcony;self.r.balcony=True
      a.update(state='enter',path=[(3.53,5.6),(2.94,7.25)])
     elif state=='walk' and key=='bath':
      self.auto_door=self.auto_door or not self.r.opened;self.r.opened=True
      a.update(state='enter',path=[(-2.72,5.9),(.06,6.85)])
     else:self.use(i,key)
     continue
    x,z=a['path'][0];dx=x-a['x'];dz=z-a['z'];d=math.hypot(dx,dz)
    step=min(d,dt*1.85)
    if d>0:
     a['x']+=dx*step/d;a['z']+=dz*step/d;a['dist']+=step
     a['face']=1 if dx*self.r.c0+dz*self.r.s0>0 else -1
    if step>=d:a['path'].pop(0)
 def sharing(self,key):
  return len(self.people)==2 and all(b['state']=='use' and b['target']==key for b in self.people.values())
 def shared_bed(self):
  return self.sharing('bed')
 def gaze_hit(self,i,px,py):
  r=self.r
  if r.inside(i,px,py):return True
  if i not in r.bounds or not (0<=px<r.W and 0<=py<r.H):return False
  l,t,right,bottom=r.bounds[i]
  # Extend eye tracking only. Dragging and furniture clicks retain their hit boxes.
  extra=max(42,round(r.k*.6))
  if not (l-12<=px<right+12 and t-extra<=py<bottom):return False
  if any(j!=i and r.inside(j,px,py) for j in r.ids):return False
  return r.inside(i,min(right-1,max(l,px)),max(t,py))

 def dress_glance(self,pic,wear,slot):
  token=('neck',wear,slot,str(pic))
  if token in self.outfits:return self.outfits[token]
  # Animate around the collar with a gradual transition to a stationary torso.
  angle=math.radians({1:-11,5:-9,7:9,11:11,13:-11,17:-9,19:9,23:11}[slot])
  src=ImageTk.getimage(pic)
  w,h=src.size
  pad=round(.14*h)
  frame=Image.new('RGBA',(w+2*pad,h+pad))
  frame.paste(src,(pad,pad))
  cx,cy=frame.width/2,pad+.44*h
  def point(x,y):
   u=max(0,min(1,(cy+.07*h-y)/(.17*h)))
   theta=angle*u*u*(3-2*u)
   c,s=math.cos(theta),math.sin(theta)
   return (cx+c*(x-cx)-s*(y-cy),cy+s*(x-cx)+c*(y-cy))
  mesh=[]
  for y in range(0,frame.height,3):
   end=min(frame.height,y+3);right=frame.width
   mesh.append(((0,y,right,end),point(0,y)+point(0,end)+point(right,end)+point(right,y)))
  turned=frame.transform(frame.size,Image.Transform.MESH,mesh,Image.Resampling.BICUBIC)
  result=ImageTk.PhotoImage(turned)
  self.outfits[token]=result;self.dressed.add(str(result))
  return result

 def draw(self,i):
  r=self.r;g=self.g;a=self.people[i];n=g['items'][i];key=a['target'];state=a['state']
  x,z=a['x'],a['z'];h=0;clock=self.clock
  pic=g['pictures'][n]
  if state!='idle':
   a.pop('hover',None)
   g['hovered'].pop(i,None)
   g['fine_angles'].pop(i,None)
  if state in ('waiting','pair','doing'):
   pic=self.specialpic(i,a,n)
   if state=='pair' and posebook.together(self):
    x=sum(b['x'] for b in self.people.values())/2
    z=sum(b['z'] for b in self.people.values())/2
  elif state=='use':
   elapsed=clock-a['since'];cx,cz=r.pos(key)
   if key in ('bed','mini','desk','sofa','lounge'):
    dx,dz=r.offset(key,0,{'bed':.35,'mini':.56,'desk':1.25,'sofa':.15,'lounge':.32}[key])
    x,z=cx+dx,cz+dz
    if key in ('sofa','desk','lounge') and self.sharing(key):
     seat=(.46 if key=='sofa' else .73)*(1 if n=='kitty' else -1)
     sx,sz=r.offset(key,seat,0)
     x+=sx;z+=sz
    h={'bed':.99,'mini':.81,'desk':.94,'sofa':.62,'lounge':.81}[key]
   elif key=='wash':x,z,h=2.94,7.25,.17
   elif key=='bath':x,z,h=.12,6.92,.14
   else:x,z=self.approach(key,a['origin'])
   a['x'],a['z']=x,z
   idx=0
   if key in ('sofa','lounge'):
    pic=g['activity_frame'](n,'desk',clock)
   elif key in floorplan.STATIONS:
    pic=self.art[n,key][int(elapsed*1.2)%2]
   elif key=='table':
    pic=self.art[n,'shelf'][1+int(elapsed%2.4<.55)]
   elif key in ('mini','bed'):
    kind='desk' if key=='mini' else 'bed'
    pic=g['activity_frame'](n,kind,clock) if g['moving'] else a.get('still',g['cycles_art'][n,kind][0])
    a['still']=pic
   else:
    if key=='desk':idx=2 if elapsed%5>4.1 else int(elapsed*5)%2
    elif key=='shelf':idx=0 if elapsed<.8 or elapsed>9.3 else 2 if elapsed%3<.48 else 1
    elif key=='bath':idx=2 if elapsed>4.2 else int(elapsed*2)%2
    else:idx=0 if elapsed<1.3 else 1 if elapsed<3.8 else 2
    pic=self.art[n,key][idx]
   if key=='bed' and self.r.cfg.get('night'):pic=self.night[int(n=='kitty')]
   if key=='kitchen' and not self.data['wear']:pic=posebook.cooking(self,n,x,z,elapsed)
   elif key!='wash':pic=self.oriented(n,key,pic,idx,x,z)
   h+=.018*math.sin(elapsed*3)
   if key not in ('bath','wash'):
    remaining=a['until']-clock
    if elapsed<.44 or remaining<.44:
     t=min(1,max(0,min(elapsed,remaining)/.44))
     u=t*t*(3-2*t)
     ox,oz=a['origin'] if elapsed<.44 else self.approach(key,a['origin'])
     x,z=ox+(x-ox)*u,oz+(z-oz)*u
     h=h*u+.15*math.sin(math.pi*t)
     if t<.4:pic=g['pictures'][n]
  elif state in ('walk','enter','exit','go','chase','carry_in','carry_out'):
   phase=int(a['dist']*12)%16
   pic=g['pose'](n,0,0,phase,a.get('face',1));h=.05*abs(math.sin(phase*math.pi/8))
   if z>5:h+=.14
  elif state=='yawn':pic=g['activity_frame'](n,'yawn',(clock-a['since'])*2.3/timing.SECONDS['yawn'])
  else:
   px,py=r.c.winfo_pointerxy();px-=r.c.winfo_rootx();py-=r.c.winfo_rooty()
   px,py=px+r.c.canvasx(0),py+r.c.canvasy(0)
   was_hover=a.get('hover')
   a['hover']=state=='idle' and g['moving'] and self.gaze_hit(i,px,py)
   if was_hover and not a['hover']:a['until']=max(a['until'],clock+3)
   if a['hover']:
    l,t,rr,b=r.bounds[i]
    # Anchor the gaze to the planted feet, independent of padding in each pose.
    scale=round(r.k/102,2)
    height=193 if n=='friend' and self.data['wear'] else g['pictures'][n].height()
    eye_y=b-(height-g['eyes'][n][2])*scale
    _,pic=g['follow'](i,n,(px-(l+rr)/2)/scale,(py-eye_y)/scale,clock)
   else:g['hovered'].pop(i,None)
   h=0
  wear=self.data['wear']
  if wear or getattr(self,'ex',{}).get('hair'):
   if state=='use' and pic is g['pictures'][n] and wear:
    custom=self.frame(wear,int(n=='kitty'),0) if wear>2 else self.clothes[wear-1+2*(n=='kitty')]
   else:custom=self.outfit(i,n,a,wear,x,z)
   if custom is not None:
    pic=custom
    if wear and state=='idle' and n=='friend' and a.get('hover') and g['hovered'].get(i,(0,None))[1] is not None:
     slot=g['fine_angles'].get(i)
     if slot in g['glances']:pic=self.dress_glance(pic,wear,slot)
  a['visible_z']=z
  u,v=r.project(x,z,h)
  if state=='use' and key=='bed' and self.shared_bed():
   u+=r.k*(.62 if n=='kitty' else -.48)
   v+=r.k*(.10 if n=='kitty' else -.06)
  elif state=='use' and key in ('sofa','desk','lounge') and self.sharing(key):
   # Retain depth separation when the seat axis points toward the camera.
   dx,dz=r.offset(key,1,0)
   axis=dx*r.c0+dz*r.s0
   gap=.46 if key=='sofa' else .73
   u+=r.k*max(0,.48-abs(axis)*gap)*(1 if axis>=0 else -1)*(1 if n=='kitty' else -1)
  elif state=='use' and self.sharing(key):
   # Use a common approach even when the two routes came from opposite sides.
   if key not in ('wash','bath','sofa','mini','desk') and .44<=elapsed<=a['until']-a['since']-.44:
    u,v=r.project(*self.approach(key),h)
   gap=.48 if key in ('mini','sofa','bath','wash') else .59
   u+=r.k*gap*(1 if n=='kitty' else -1)
   v+=r.k*(.05 if n=='kitty' else -.05)
  return str(pic),u,v,key if state=='use' else ''
