import activity_time as timing
import storage
from furnish import BASIC,THEMES,NAMES,preview
from furnish import FURN,ALIAS
import time,datetime,random,math,tkinter as tk
from tkinter import filedialog
from PIL import Image, ImageTk, ImageOps
from home import Home,grid,sprite,TALK,TASKS
import posebook,floorplan

SETS=[('mint','민트 세일러',25),('star','별빛 마법사',35),('moon','달빛 잠옷',25),('uniform','별빛 교복',30),('hoodie','살구 후드티',20),('bunny','토끼 잠옷',35)]
GAMES={'hide':('숨바꼭질',10),'tag':('술래잡기',25),'pillow':('베개 싸움',45)}
EVENTS={'parcel':'택배 정리','cook':'요리','hang':'빨래 널기','doze':'옆에서 낮잠','wash':'세탁','clean':'방 청소','mini':'공부','desk':'컴퓨터','shelf':'독서','bed':'잠자기','puzzle':'퍼즐','sticker':'스티커','hug':'포옹','reading':'함께 독서','toy':'깃털 놀이','nap':'무릎 낮잠','snacking':'사과 나눠 먹기','follow':'따라가기','sync':'같이 하품','fridge':'간식','window':'창밖 보기','pot':'물 주기','sofa':'소파에서 쉬기','rack':'옷 고르기','bath':'손 씻기','table':'협탁 정리'}
EVENTS.update({k:v[0] for k,v in GAMES.items()})
for k in ('parcel','cook','hang','doze',*GAMES):
 TALK[k]={'hide':'꼭꼭 숨어라!','tag':'잡아 봐!','pillow':'푹신푹신!','parcel':'택배가 왔어!','cook':'맛있게 만들자!','hang':'햇살에 말리자!','doze':'옆에서 쉴래…'}[k]
 TASKS[k]=EVENTS[k]+' 시간도 즐거웠다.'
BG='#302039'; PANEL='#493051'; GOLD='#ffdda2'
def today():return str(datetime.date.today())
def season():return ('겨울','봄','여름','가을')[time.localtime().tm_mon%12//3]
class Studio(Home):
 def __init__(self,r):
  super().__init__(r)
  self.ex=self.data.setdefault('studio',{})
  self.ex.setdefault('themes',{});self.ex.setdefault('collection',[]);self.page=0;self.series=0;self.collect=False
  d=self.ex
  for k,v in dict(log=[],badges=[],colors={},hair=0,pin=0,bonus=0,opened=0,dirt=0,laundry='clean',parcel='none',rooms=[],away=[],recipes=0,delivery=0,chores=0,plays=0,style=0,preferred='auto',routine=True).items():d.setdefault(k,v)
  self.hangers=grid(self.directory/'hangers.png',3,2,[0,491,1024])
  self.faces=grid(self.directory/'faces.png',4,4,[0,328,651,980,1254])
  self.reach=grid(self.directory/'shelf_outfits.png',4,6)
  self.newtyping=grid(self.directory/'extra_typing.png',4,4,[0,306,617,912,1254])
  for k,(label,_,_,_,act) in FURN.items():
   EVENTS[k]=act;TALK[k]={'keys':'도레미 ♪','garden':'꽃이 피었어!','tank':'밥 먹자, 물고기야!','tea':'차 한 잔 할래?'}.get(k,act)
   if k in ALIAS:
    for n in ('friend','kitty'):self.art[n,k]=self.art[n,'shelf' if k=='tank' else ALIAS[k]]
  d.pop('album',None);d.pop('photos',None)
  if self.data['wear'] not in self.owned():self.data['wear']=0
  self.hanging=False;self.nextcare=1;self.nextdream=0;self.nextsave=0;self.nextgame=80;self.nextstudy=26
  self.tasks=[];self.cooking=None;self.effects={}
  self.announced=False
  self.pins=grid(self.directory/'action_pins.png',3,2)
  EVENTS.update(kitchen='주방에서 요리',lounge='거실 휴식')
  TALK.update(kitchen='보글보글 맛있게!',lounge='푹신한 소파야!')
  self.return_home()
 def toggle_item(self,key,on):
  return storage.toggle(self,key,on,self.install_item)
 def install_item(self,key,on):
  if not on:return super().toggle_item(key,False)
  if key not in self.data['owned']:return False
  r=self.r;_,_,w,h,_=FURN[key]
  a,b=(w,h) if r.rot(key)%2==0 else (h,w)
  point=r.cfg.get('extras',{}).get(key)
  if not point:
   def clear(x,z):
    if abs(x)+a>4.92 or abs(z)+b>4.92:return False
    for door in (-2.72,3.53):
     if z+b>3.47 and abs(x-door)<a+.85:return False
    if any(abs(x-u)<a+.31 and abs(z-v)<b+.31 for u,v in [(-2.6,4.1),(3.55,4.4)]):return False
    if any(abs(x-v['x'])<a+.3 and abs(z-v['z'])<b+.3 for v in self.people.values()):return False
    for other in r.sizes:
     if other in ('bath','wash',key):continue
     u,v=r.pos(other);m,n=r.extent(other)
     if abs(x-u)<a+m+.23 and abs(z-v)<b+n+.23:return False
    return True
   candidates=[(x/2,z/2) for x in range(-9,10) for z in range(-9,10) if clear(x/2,z/2)]
   def room_for_use(q):
    x,z=q
    return any(self.walkable(x+dx,z+dz) for dx,dz in [(a+.5,0),(-a-.5,0),(0,b+.5),(0,-b-.5)])
   candidates=[q for q in candidates if room_for_use(q)]
   if not candidates:return False
   point=max(candidates,key=lambda q:abs(q[0])+abs(q[1])-2*(q[1]>2)-2*(q[1]+b>3.8))
   r.cfg.setdefault('extras',{})[key]=list(point)
  r.sizes[key]=(w,h);r.defaults[key]=tuple(point)
  for a in self.people.values():
   if key not in a['bag']:a['bag'].append(key)
  self.data[key]=True;r.last=None
  return True
 def owned(self):
  return [j for j,(k,_,_) in enumerate(SETS,1) if k in self.data['owned']]
 def coins(self):return super().coins()+self.ex['bonus']
 def season(self):return season() if self.ex['preferred']=='auto' else self.ex['preferred']
 def savehome(self):
  if hasattr(self,'ex'):self.ex['seen']=time.time()
  super().savehome()
 def restock(self):
  if self.data.get('day')!=today():self.data.update(day=today(),food=[5,5,5])
 def return_home(self):
  d=self.ex;now=time.time();self.restock()
  mins=max(0,int((now-d.get('seen',now))/60))
  if mins>=5:
   events=[]
   if d['parcel']=='ordered' and d['eta']<=now:
    d['parcel']='arrived';events.append('택배가 도착했어.')
   if d['laundry']=='drying' and d['dry']<=now:
    d.update(laundry='clean',dirt=0);events.append('빨래가 다 말랐어.')
   if mins>=20 and self.mess:
    self.mess.pop();d['chores']+=1;events.append('고양이가 바닥을 정리했어.')
   meters=self.data['meters'];meters[1]=max(0,meters[1]-min(35,mins//3));meters[0]=min(100,meters[0]+min(20,mins//6))
   events.append('루미와 고양이가 쉬었어.')
   d['away']=[str(mins)+'분 동안의 생활 요약']+events
  self.savehome()
 def feeling(self):
  h,f,m,b=self.data['meters']
  return 3 if f>=65 else 2 if h>=70 or m<35 else 1 if m>=75 else 0
 def note(self,title):
  log=self.ex['log'];log.insert(0,[time.strftime('%m.%d  %H:%M'),title]);del log[80:]
 def record(self,key):
  super().record(key)
  if key in EVENTS:self.note(EVENTS[key])
  if key=='clean':self.ex['chores']+=1
  if key in GAMES or key in ('hug','reading','nap','toy','sync','puzzle','sticker','snacking'):
   self.ex['plays']+=1
 def use(self,i,key):
  super().use(i,key)
  if key=='wash' and self.ex['laundry'] in ('dirty','clean'):
   self.ex.update(laundry='washing',wash_end=time.time()+timing.WASH)
  if key=='bed':self.nextdream=self.clock+3
 def plan(self,i):
  if not self.request and not self.manual and self.ex['routine']:
   h,f,m,b=self.data['meters']
   if m<35 and h<65 and f<65 and not self.pair and all(self.available(j) for j in self.people):
    if self.join('hug'):return
   if h<65 and f<65 and random.random()<.34:
    hour=time.localtime().tm_hour
    key=random.choice(('mini','desk','shelf') if i==self.lumi else ('pot','bed','shelf')) if 6<=hour<22 else random.choice(('bed','shelf','mini') if i==self.lumi else ('bed','bed','pot'))
    self.plan_for(i,key)
    if self.people[i]['state']=='walk':return
  super().plan(i)
 def join(self,kind):
  if kind not in GAMES:return super().join(kind)
  if self.data['meters'][3]<GAMES[kind][1]:return False
  if not super().join(kind):return False
  return True
 def arrival(self,i,a):
  super().arrival(i,a)
  if a['state']=='pair' and self.pair in GAMES:
   for b in self.people.values():b['until']=self.clock+timing.SECONDS[self.pair]
   self.round=0
  if a['state']=='doing' and a['target'] in ('parcel','cook','hang','doze'):
   if a['target']=='hang':
    self.hanging=not self.r.balcony;self.r.balcony=True
    a.update(state='carry_in',path=[(3.53,5.6),(3.44,6.48)],dist=0)
 def special(self,i,a,dt):
  if a['state'] in ('carry_in','carry_out'):
   if a['path']:
    x,z=a['path'][0];dx=x-a['x'];dz=z-a['z'];dist=math.hypot(dx,dz);step=min(dist,dt*1.85)
    if dist:
     a['x']+=dx*step/dist;a['z']+=dz*step/dist;a['dist']+=step;a['face']=1 if dx*self.r.c0+dz*self.r.s0>0 else -1
    if step>=dist:a['path'].pop(0)
   elif a['state']=='carry_in':a.update(state='doing',since=self.clock,until=self.clock+timing.SECONDS['hang'])
   else:self.idle(i,a['x'],a['z'])
   return True
  if a['state']=='pair' and self.pair in ('tag','hide'):
   t=self.clock-a['since']
   if self.clock>=a['until']:self.finishpair();return True
   delay=(0 if i==self.cat else (3.5 if self.pair=='hide' else .65))
   if t<delay:return True
   if i==self.cat and not a.get('path'):
    options=sorted(self.free,key=lambda q:-math.dist((a['x'],a['z']),(q[0]/3,q[1]/3)))
    if self.pair!='hide' or not a.get('hidden'):
     dest=random.choice(options[:35]);a['path']=self.path_to(i,(dest[0]/3,dest[1]/3))
     self.people[self.lumi]['path']=a['path'][:]
     a['hidden']=True
   if a.get('path'):
    x,z=a['path'][0];dx=x-a['x'];dz=z-a['z'];dist=math.hypot(dx,dz);step=min(dist,dt*(2.75 if i==self.lumi else 2.42))
    if dist:
     a['x']+=dx*step/dist;a['z']+=dz*step/dist;a['dist']+=step;a['face']=1 if dx*self.r.c0+dz*self.r.s0>0 else -1
    if step>=dist:a['path'].pop(0)
   return True
  if a['state']=='doing' and self.clock>=a['until'] and a['target'] in ('cook','parcel','hang','doze'):
   self.complete(a['target'])
   if a['target']=='hang':
    a.update(state='carry_out',path=[(3.53,5.6),(3.53,4.45)],dist=0)
    return True
  return super().special(i,a,dt)
 def complete(self,key):
  d=self.ex
  if key=='cook' and self.cooking is not None:
   self.restock()
   if self.consume(self.cooking):self.say(self.lumi,'맛있게 잘 먹었어!')
   self.cooking=None
  elif key=='parcel' and d['parcel']=='arrived':
   d.update(parcel='none',delivery=d['delivery']+1)
   self.data['food']=[n+2 for n in self.data['food']]
   self.say(self.lumi,'간식을 냉장고에 넣었어!')
  elif key=='hang':d.update(laundry='drying',dry=time.time()+timing.DRY)
  elif key=='doze':self.mood(0,-8,1,1)
  self.record(key);self.savehome()
 def consume(self,j):
  recipe=((0,1),(1,2),(0,2))[j];food=self.data['food']
  if not all(food[k]>0 for k in recipe):return False
  for k in recipe:food[k]-=1
  self.ex['recipes']+=1;self.mood(-36,-4,7,2);return True
 def request_job(self,key):
  a=self.people.get(self.lumi)
  if a and a['state']=='idle':a['until']=self.clock
  if key not in self.tasks:self.tasks.append(key)
  if not self.g['moving']:self.g['toggle_motion']()
 def schedule(self):
  if self.pair or self.request or self.manual or not self.free:return super().schedule()
  d=self.ex
  if self.tasks and self.available(self.lumi):
   job=self.tasks[0];a=self.people[self.lumi]
   if job=='wash':
    self.plan_for(self.lumi,'wash')
    if a['target']=='wash':self.tasks.pop(0);return
   else:
    point={'parcel':(-2.6,4.1),'hang':(3.55,4.4),'cook':self.approach('kitchen')}[job]
    if self.send(self.lumi,point,job,6):self.tasks.pop(0);return
  if d['routine'] and self.clock>=self.nextstudy and self.available(self.cat):
   a=self.people[self.lumi]
   if a['state']=='use' and a['target'] in ('mini','desk'):
    opts=sorted(self.free,key=lambda q:abs(math.dist((q[0]/3,q[1]/3),(a['x'],a['z']))-1.35))
    if self.send(self.cat,tuple(v/3 for v in opts[0]),'doze',8):self.nextstudy=self.clock+95;return
  if self.clock>=self.nextgame and all(self.available(j) for j in self.people):
   self.nextgame=self.clock+145
   choices=[k for k,(_,v) in GAMES.items() if self.data['meters'][3]>=v]
   if choices and self.join(random.choice(choices)):return
  super().schedule()
 def service(self):
  d=self.ex;now=time.time()
  if self.hanging and not any(a['target'] in ('hang','wash') for a in self.people.values()):
   self.hanging=False;self.r.balcony=False
  if self.clock>=self.nextcare or (d['parcel']=='ordered' and d['eta']<=now) or (d['laundry']=='washing' and d['wash_end']<=now) or (d['laundry']=='drying' and d['dry']<=now):
   self.nextcare=self.clock+10;self.restock()
   if d['parcel']=='ordered' and d['eta']<=now:d['parcel']='arrived';self.say(self.lumi,'택배 도착!')
   if d['laundry']=='washing' and now>=d['wash_end']:d['laundry']='wet'
   if d['laundry']=='drying' and now>=d['dry']:d.update(laundry='clean',dirt=0);self.say(self.lumi,'빨래가 뽀송해졌어!')
   if d['laundry']=='clean':
    d['dirt']=min(100,d['dirt']+3)
    if d['dirt']>=100:d['laundry']='dirty'
   for key,needed in [('parcel',d['parcel']=='arrived'),('hang',d['laundry']=='wet'),('wash',d['laundry']=='dirty'),('cook',self.cooking is not None)]:
    if key in ('wash','hang') and 'wash' in self.stored:continue
    if needed and not any(a['target']==key for a in self.people.values()) and key not in self.tasks:self.tasks.append(key)
   if 'kitchen' in self.r.sizes and d['routine'] and self.cooking is None and self.data['meters'][0]>60 and min(self.data['food'][:2])>0:
    self.cooking=0;self.tasks.append('cook')
   self.unlock();self.savehome()
  if self.clock>=self.nextdream:
   for i,a in self.people.items():
    if a['state']=='use' and a['target']=='bed':
     self.say(i,random.choice(['☁ 딸기 케이크…','☁ 구름 위를 날아…','☁ 고양이 왕국…','☁ 별이 반짝…']));self.nextdream=self.clock+6
  super().service()
 def unlock(self):
  d=self.ex
  for name,value,goal in self.goals():
   if value>=goal and name not in d['badges']:
    d['badges'].append(name);d['bonus']+=3;self.say(self.lumi,'★ '+name+' 달성!')
 def goals(self):
  d=self.ex
  return [('다정한 친구',self.data['meters'][3],50),('함께 놀자',d['plays'],5),('정리왕',d['chores'],10),('우리 집 요리사',d['recipes'],3),('집중의 달인',self.g['study'].total//60,60),('첫 택배',d['delivery'],1)]
 def frame(self,w,cat,pose,flip=False):
  token=('extra',w,cat,pose,flip)
  if token in self.outfits:return self.outfits[token]
  if w not in self.sheets:
   cuts=[0,358,637 if w==5 else 619,939,1254] if w in (4,5) else [0,326,616,936,1254]
   self.sheets[w]=grid(self.directory/(SETS[w-1][0]+'.png'),4,4,cuts)
  k=(4*cat+pose) if pose<4 else (8+4*cat+pose-4)
  im=self.sheets[w][k]
  if flip:im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
  h=(140 if cat else 193) if pose<4 else (125 if cat else 158)
  if pose==4:h=round((139 if cat else 183)*im.height/im.width)
  if pose==7:h-=16
  pic=sprite(im,h);self.dressed.add(str(pic));self.outfits[token]=pic
  return pic
 def face(self,row,m):
  token=('face',row,m)
  if token not in self.outfits:
   pic=sprite(self.faces[row*4+m],140 if row==3 else 193)
   self.dressed.add(str(pic));self.outfits[token]=pic
  return self.outfits[token]
 def outfit(self,i,n,a,wear,x,z):
  cat=int(n=='kitty');state=a['state'];job=self.pair if state=='pair' else a['target']
  t=self.clock-a.get('since',self.clock)
  if not wear and state=='doing' and job=='cook':return posebook.cooking(self,n,x,z,t)
  custom=posebook.extra(self,n,a,wear,job,t)
  if custom:return custom
  if state in ('carry_in','carry_out'):a=dict(a,state='walk');state='walk'
  if state=='use' and wear>=3:
   usekey={'lounge':'sofa'}.get(job,job)
   pic=posebook.action(self,n,a,wear,x,z,usekey)
   if pic is not None:return pic
  if state=='doing' and job=='cook' and wear>=3:
   return posebook.action(self,n,dict(a,target='kitchen'),wear,x,z,'kitchen')
  if state=='use' and job in floorplan.STATIONS:
   if not wear:return None
   alias={'lounge':'sofa','kitchen':'fridge'}[job]
   if alias=='sofa' and alias not in self.r.sizes:
    return super().outfit(i,n,dict(a,state='doing',target='reading'),wear,x,z)
   cx,cz=self.r.pos(job);u,v=self.r.pos(alias)
   return super().outfit(i,n,dict(a,target=alias),wear,u+x-cx,v+z-cz)
  if state=='use' and wear and job in ('desk','keys','shelf'):
   cx,cz=self.r.pos(job)
   dx,dz=cx-x,cz-z
   depth=dz*self.r.c0-dx*self.r.s0;flip=dx*self.r.c0+dz*self.r.s0>0
   rear=depth<-.22*math.hypot(dx,dz)
   if (job=='shelf' and rear) or (job!='shelf' and wear>2):
    shelf=job=='shelf'
    phase=int(.95<t<a['until']-a['since']-.85) if shelf else int(rear)
    token=('shelf' if shelf else 'typing2',wear,cat,phase,flip)
    if token not in self.outfits:
     sheet,base=(self.reach,1) if shelf else (self.newtyping,3)
     im=sheet[4*(wear-base)+cat*2+phase]
     if flip:im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
     img=sprite(im,(140 if cat else 193) if shelf else (145 if cat else 174))
     self.outfits[token]=img;self.dressed.add(str(img))
    return self.outfits[token]
  if state=='use' and job in ALIAS:
   fake=ALIAS[job];a=dict(a,target=fake)
   if fake=='desk':
    u,v=self.r.pos('desk');cx,cz=self.r.pos(job);x+=u-cx;z+=v-cz
   job=fake
  if state=='idle' and not a.get('hover') and not cat and self.ex['hair'] and wear<=2:
   return self.face((2,0,1)[wear],self.feeling())
  if state=='pair' and job in ('tag','hide'):
   state='walk' if a.get('path') else 'idle'
   a=dict(a,state=state)
  if wear<=2:
   if state=='doing' and job=='doze':
    return super().outfit(i,n,dict(a,state='use',target='bed'),wear,x,z) if wear else self.night[cat]
   if state=='doing' and job in ('cook','hang','parcel') or state=='pair' and job=='pillow':
    if not wear:return self.tidy[3*cat+int(t*2)%2]
    key={'cook':'fridge','hang':'wash','parcel':'table','pillow':'table'}[job]
    return super().outfit(i,n,dict(a,state='use',target=key),wear,x,z)
   if not wear:return None
   return super().outfit(i,n,a,wear,x,z)
  flip=False;pose=0
  if state in ('walk','go','chase','enter','exit'):
   pose=(1,2,3,2)[int(a['dist']*3)%4];flip=a.get('face',1)>0
  elif state=='idle' and a.get('hover'):
   k=self.g['hovered'].get(i,(0,None))[1]
   if k is not None:return posebook.look(self,wear,cat,k)
  elif state not in ('idle','waiting'):
   if job in ('bed','doze'):pose=4
   elif job in ('reading','shelf','mini','sofa'):pose=5 if t%4<3.3 else 6
   elif state=='pair' and job in ('hug','nap','toy'):return None
   else:pose=6+int(t*(3 if job=='desk' else 1.35))%2
   if state=='use':
    cx,cz=self.r.pos(job);dx,dz=cx-x,cz-z
    if job=='bed':dx,dz=self.r.offset(job,1,0)
    if job=='sofa':dx,dz=self.r.offset(job,0,1)
    flip=dx*self.r.c0+dz*self.r.s0>0
   elif state=='pair':flip=not cat
  return self.frame(wear,cat,pose,flip)
 def specialpic(self,i,a,n):
  key=self.pair if a['state']=='pair' else a['target']
  if key in GAMES or key in ('cook','hang','parcel','doze'):
   pic=self.outfit(i,n,a,self.data['wear'],a['x'],a['z'])
   if pic:return pic
   return self.g['pose'](n,0,0,int(a.get('dist',0)*12)%16,a.get('face',1)) if a.get('path') else self.g['pictures'][n]
  return super().specialpic(i,a,n)
 def setup(self):
  super().setup()
  b=self.g['button'](self.top,'우리 집',lambda:self.menu('hub'));b.configure(padx=8,pady=6,bg='#844c73');b.pack(side='left',padx=1)
 def overlay(self):
  if time.monotonic()-self.ui_clock<.065:return
  super().overlay()
  r=self.r;c=r.c;d=self.ex
  if not self.announced and self.clock>1:
   self.announced=True
   if d['away']:self.say(self.lumi,'다녀왔어? 우리 집에 소식이 있어!')
  def text(x,y,s,color='#ffde91',size=13):
   c.create_text(x,y,text=s,fill=color,font=('Malgun Gothic',size,'bold'),tags='effects')
  for i,a in self.people.items():
   if i not in r.bounds:continue
   x0,y,x1,b=r.bounds[i];x=(x0+x1)/2
   t=self.clock-a.get('since',self.clock)
   if a['state']=='use' and a['target']=='keys':text(x+16,y-8+5*math.sin(t*4),'♫','#ffd786',16)
   if a['state']=='idle' and not a.get('hover') and i not in self.words:
    text(x,y-9,('♪','♥','☂','Zzz')[self.feeling()],'#ffe0ee',11)
   if a['state']=='pair' and self.pair=='hide' and i==self.cat and a.get('hidden') and not a.get('path') and t<timing.SECONDS['hide']-3:
    c.itemconfigure(r.ids[i],state='hidden')
    text(x,b-9,'?')
 def rack_art(self,im,P,x,z):
  r=self.r;ids=self.owned()
  if not ids:return
  dx,dz=r.offset('rack',1,0)
  if dx*r.c0+dz*r.s0<0:ids=ids[::-1]
  for idx,j in enumerate(ids):
   pos=(idx-(len(ids)-1)/2)*min(.78,1.55/max(1,len(ids)-1))
   u,v=r.offset('rack',pos,.1)
   px,py=P(x+u,z+v,2.37)
   art=self.hangers[j-1];h=int(r.k*3.3);w=int(h*art.width/art.height)
   thumb=art.resize((w,h),Image.Resampling.LANCZOS)
   im.paste(thumb,(px-w//2,py),thumb)
   self.rack_pick.ellipse((px-w//3,py+h*.35,px+w//3,py+h*.88),self.rack_tag)
 def menu(self,page='life',note=''):
  if page=='shop':page='furniture';self.collect=False;self.page=0
  if page not in ('furniture','rack','hub','goals','decor','days','chores','rooms','games','look','cook','color','boutique'):
   return super().menu(page,note)
  if self.ui and self.ui.winfo_exists():self.ui.destroy()
  t=self.g['panel']('루미의 집');self.ui=t;t.configure(bg=BG);t.resizable(False,False)
  t.refs=[];d=self.ex;g=self.g;self.restock()
  body=tk.Frame(t,bg=BG,padx=18,pady=14);body.pack()
  def line(s,color='#ffe8ed',size=10):
   tk.Label(body,text=s,bg=BG,fg=color,font=('Malgun Gothic',size,'bold'),pady=4).pack()
  def row(*things):
   f=tk.Frame(body,bg=BG);f.pack(fill='x',pady=3)
   for label,fn in things:
    b=g['button'](f,label,fn);b.configure(padx=12,pady=6);b.pack(side='left',fill='x',expand=True,padx=2)
  def nav(label,key):return (label,lambda:self.menu(key))
  def save(msg='저장했어요.',dest=page):
   self.r.last=None;self.savehome();self.menu(dest,msg)
  def setval(key,v):d[key]=v;save()
  def leave(fn):
   t.destroy();fn()
  title=dict(furniture='가구 상점',rack='나의 옷장',boutique='의상 상점',hub='우리 집',days='오늘의 일과',goals='도전 과제',decor='방 꾸미기',color='가구 색상',rooms='방 이동',games='친구와 놀기',look='헤어와 액세서리',chores='살림과 택배',cook='오늘의 요리')
  line(title[page],GOLD,15)
  if note:line(note,'#ace4d2')
  if page=='furniture':
   row(('가구 보관함   ·   '+str(self.coins())+' 코인',lambda:storage.open_panel(self)))
   def switch(j):self.series=j;self.page=0;self.menu(page)
   row(*[(('✓ ' if self.series==j else '')+v,lambda j=j:switch(j)) for j,v in enumerate(THEMES)])
   series=self.series
   def has(k):
    return (k in BASIC or k in self.data['owned']) if not series else [k,series] in d['collection']
   def price(k):
    base=FURN[k][1] if k in FURN else 0
    return base if series==0 else 12+base//2+2*series
   def change(k):
    new=not has(k)
    if new and price(k)>self.coins():return self.menu(page,'코인이 부족해요.')
    if k not in self.r.sizes:
     added=k not in self.data['owned']
     if added:self.data['owned'].append(k)
     if not self.toggle_item(k,True):
      if added:self.data['owned'].remove(k)
      return self.menu(page,'배치할 공간을 먼저 비워 주세요.')
    if new:
     self.data['spent']+=price(k)
     if series:d['collection'].append([k,series])
    d['themes'][k]=series
    d['colors'].pop(k,None)
    self.r.save();save(THEMES[series]+' · '+NAMES[k]+' 적용 완료')
   def store(k):
    self.toggle_item(k,False);self.r.save();save(NAMES[k]+' 보관 완료')
   def turn(i):self.page=i;self.menu(page)
   def filter_owned():self.collect=not self.collect;turn(0)
   keys=[k for k in NAMES if not self.collect or has(k)]
   pages=max(1,(len(keys)+5)//6);self.page=min(self.page,pages-1)
   cards=tk.Frame(body,bg=BG);cards.pack(pady=3)
   if not keys:line('이 테마에서 구매한 가구가 없어요.')
   for pos,k in enumerate(keys[self.page*6:self.page*6+6]):
    owned=has(k);on=k in self.r.sizes and d['themes'].get(k,0)==series
    f=tk.Frame(cards,bg=PANEL,highlightthickness=2,highlightbackground=GOLD if on else '#734e69')
    f.grid(row=pos//3,column=pos%3,padx=4,pady=4)
    art=ImageTk.PhotoImage(preview(k,series));t.refs.append(art)
    tk.Label(f,image=art,bd=0).pack()
    tk.Label(f,text=NAMES[k],bg=PANEL,fg='#ffedeb',font=('Malgun Gothic',10,'bold')).pack(pady=3)
    caption='✓ 사용 중' if on else ('적용' if k in self.r.sizes else '꺼내기') if owned else str(price(k))+' 코인 · 구매'
    btn=g['button'](f,caption,lambda k=k:change(k));btn.configure(pady=4);btn.pack(fill='x')
    if on:btn.configure(state='disabled',disabledforeground=GOLD)
    if k in self.r.sizes:
     btn=g['button'](f,'보관',lambda k=k:store(k));btn.configure(bg=PANEL,pady=2);btn.pack(fill='x')
    else:tk.Label(f,text='소장 중' if owned else '구매 시 바로 적용',bg=PANEL,fg='#e3c1dd',font=('Malgun Gothic',9)).pack(pady=3)
   row(('‹',lambda:turn((self.page-1)%pages)),('전체 보기' if self.collect else '보유만 보기',filter_owned),(str(self.page+1)+' / '+str(pages)+'   ›',lambda:turn((self.page+1)%pages)))
   row(nav('의상 상점','boutique'),nav('가구 색상','color'),nav('가구 같이 쓰기','together'))
  if page=='hub':
   row(nav('둘의 하루  ·  배달, 외출, 놀이, 커튼','daily'))
   emotion=self.feeling();w=self.data['wear']
   faces=tk.Frame(body,bg=BG);faces.pack(pady=3)
   for idx in ((w-1 if w in (1,2) else 2),3):
    portrait=sprite(self.faces[idx*4+emotion],86 if idx!=3 else 70)
    t.refs.append(portrait);tk.Label(faces,image=portrait,bd=0,bg=BG).pack(side='left',anchor='s',padx=5)
   line(self.season()+'   ·   '+('평온해','신나!','위로가 필요해','졸려')[self.feeling()]+'   ·   친밀도 '+str(self.data['meters'][3]))
   if d['away']:line('  '.join(d['away'][:2]),'#ffd1df',9)
   row(nav('옷장','rack'),nav('옷 가게','boutique'),nav('헤어 · 장식','look'))
   row(nav('방 이동','rooms'),nav('가구 상점','shop'),nav('살림 · 택배','chores'))
   row(nav('놀이','games'),nav('요리','cook'),nav('방 꾸미기','decor'))
   row(nav('일과 · 외출 기록','days'),nav('업적 · 선물','goals'))
  if page in ('rack','boutique'):
   shop=page=='boutique';owned=self.owned()
   line(('보유 '+str(self.coins())+' 코인' if shop else '커플 의상   ·   '+str(len(owned))+'벌 소장'),GOLD)
   def select(j):
    k,name,price=SETS[j-1]
    if shop:
     if j in self.owned():return
     if self.coins()<price:return self.menu(page,'코인이 부족해요.')
     self.data['owned'].append(k);self.data['spent']+=price;save(name+' 구매 완료')
    elif j in self.owned() or j==0:
     self.data['wear']=j;self.record('dress');save(('기본 의상' if j==0 else name)+' 착용 중')
   cards=tk.Frame(body,bg=BG);cards.pack(pady=7)
   for pos,j in enumerate(range(1,7) if shop else owned):
    k,name,cost=SETS[j-1];on=self.data['wear']==j
    f=tk.Frame(cards,bg=PANEL,highlightbackground=GOLD if on else '#714766',highlightthickness=2)
    f.grid(row=pos//3,column=pos%3,padx=4,pady=4)
    canvas=tk.Canvas(f,width=150,height=137,bg='#fce7e1',highlightthickness=0);canvas.pack()
    thumb=sprite(self.hangers[j-1],119);t.refs.append(thumb);canvas.create_image(75,68,image=thumb)
    tk.Label(f,text=name,bg=PANEL,fg='#fff2eb',font=('Malgun Gothic',10,'bold')).pack(pady=3)
    caption=('보유 중' if j in owned else str(cost)+' 코인 · 구매') if shop else ('✓ 착용 중' if on else '입기')
    b=g['button'](f,caption,lambda j=j:select(j));b.pack(fill='x')
    if (shop and j in owned) or (not shop and on):b.configure(state='disabled',disabledforeground=GOLD)
    if not shop:
     canvas.bind('<Button-1>',lambda e,j=j:select(j))
     clothes=[self.clothes[j-1+2*cat] if j<=2 else self.frame(j,cat,0) for cat in (0,1)]
     portraits=[sprite(ImageTk.getimage(q),110 if k==0 else 74) for k,q in enumerate(clothes)]
     t.refs.extend(portraits)
     canvas.create_image(46,124,image=portraits[0],anchor='s',tags='tryon',state='hidden')
     canvas.create_image(112,124,image=portraits[1],anchor='s',tags='tryon',state='hidden')
     def over(e,c=canvas):
      c.itemconfigure(1,state='hidden');c.itemconfigure('tryon',state='normal')
     def out(e,c=canvas):
      c.itemconfigure(1,state='normal');c.itemconfigure('tryon',state='hidden')
     canvas.bind('<Enter>',over);canvas.bind('<Leave>',out)
   if not owned and not shop:line('아직 구매한 옷이 없어요.')
   elif not shop:line('옷에 마우스를 올리면 둘의 착용 모습이 보여요.',GOLD,9)
   if shop:row(nav('내 옷장','rack'))
   else:row(('기본 옷으로',lambda:select(0)),nav('의상 구매','boutique'),nav('헤어 · 장식','look'))
  if page=='look':
   line('정면 헤어   ·   기본, 민트, 별빛 의상에서 사용')
   row(*[(('✓ ' if d['hair']==j else '')+v,lambda j=j:setval('hair',j)) for j,v in enumerate(('긴 머리','단발'))])
   line('커플 헤어핀',GOLD,12)
   pair=tk.Frame(body,bg=PANEL);pair.pack(fill='x')
   for cat in (0,1):
    w=self.data['wear']
    if not cat and d['hair'] and w<=2:pic=self.face((2,0,1)[w],self.feeling())
    elif w>2:pic=self.frame(w,cat,0)
    elif w:pic=self.clothes[w-1+2*cat]
    else:pic=self.g['pictures'][('friend','kitty')[cat]]
    im=posebook.pin_sprite(self,ImageTk.getimage(pic),d['pin'],cat)
    portrait=sprite(im,122 if cat else 158);t.refs.append(portrait)
    tk.Label(pair,image=portrait,bg=PANEL,bd=0).pack(side='left',anchor='s',expand=True,pady=6)
   tiles=tk.Frame(body,bg=BG);tiles.pack(pady=6)
   for j,im in enumerate(self.pins,1):
    thumb=ImageTk.PhotoImage(ImageOps.contain(im,(55,46),method=Image.Resampling.LANCZOS));t.refs.append(thumb)
    tk.Button(tiles,text=posebook.PINS[j],image=thumb,compound='top',font=('Malgun Gothic',10,'bold'),bg=GOLD if j==d['pin'] else '#f6e1e5',fg=BG,relief='flat',width=106,height=78,cursor='hand2',command=lambda j=j:setval('pin',j)).grid(row=(j-1)//3,column=(j-1)%3,padx=3,pady=3)
   row(('장식 빼기',lambda:setval('pin',0)))
  if page=='games':
   line('함께 놀거나 쓰다듬으면 친밀도가 올라요.')
   for k,(name,need) in GAMES.items():
    def play(k=k,need=need):
     if self.data['meters'][3]<need:self.menu(page,'친밀도 '+str(need)+'부터 열려요.');return
     leave(lambda:self.invite(k))
    row((name+('   ·   친밀도 '+str(need) if self.data['meters'][3]<need else '   ✓'),play))
   row(nav('다른 놀이','play'))
  if page=='days':
   line('아침 · 독서와 화분 돌보기     낮 · 공부와 놀이')
   line('저녁 · 간식과 정리     밤 · 휴식과 낮잠')
   row(('생활 패턴 '+('끄기' if d['routine'] else '켜기'),lambda:setval('routine',not d['routine'])))
   for s in d['away']:line(s,GOLD,9)
   for stamp,label in d['log'][:9]:line(stamp+'   ·   '+label)
  if page=='goals':
   self.unlock();self.savehome()
   line('배지마다 3코인   ·   집중 30분마다 선물 1개')
   for name,v,goal in self.goals():line(('★  ' if name in d['badges'] else '☆  ')+name+'     '+str(min(v,goal))+' / '+str(goal),GOLD if name in d['badges'] else '#e2cde2')
   count=max(0,g['study'].total//1800-d['opened'])
   def gift():
    if g['study'].total//1800<=d['opened']:return
    reward=random.randint(5,12);d['opened']+=1;d['bonus']+=reward;save(str(reward)+' 코인 선물!')
   row(('선물 상자 열기   × '+str(count),gift))
  if page=='decor':
   line('계절   ·   '+self.season())
   row(*[(label,lambda k=k:setval('preferred',k)) for k,label in [('auto','자동'),('봄','봄'),('여름','여름'),('가을','가을'),('겨울','겨울')]])
   row(nav('가구 색상','color'),nav('벽지 · 바닥','style'))
  if page=='color':
   for key,label in [('shelf','책장'),('desk','책상'),('mini','미니 책상'),('bed','침대'),('sofa','소파'),('table','협탁'),('rack','행거'),('fridge','냉장고'),('pot','화분')]+[(k,FURN[k][0]) for k in ALIAS]:
    if key not in self.r.sizes:continue
    def paint(k,v):d['themes'][k]=0;d['colors'][k]=v;save()
    row(*[((label if j==0 else v)+(' ✓' if d['colors'].get(key,0)==j else ''),lambda k=key,j=j:paint(k,j)) for j,v in enumerate(('기본','민트','라일락','핑크'))])
   line('가구 이름을 누르면 기본색으로 돌아와요.')
  if page=='chores':
   line('빨래   ·   '+dict(clean='깨끗함',dirty='세탁 필요',washing='세탁 중',wet='널기 대기',drying='건조 중')[d['laundry']]+'   ·   오염도 '+str(d['dirt'])+'%')
   def wash():
    if 'wash' in self.stored:return storage.open_panel(self,msg='세탁기를 먼저 꺼내 주세요.')
    if d['laundry'] not in ('dirty','clean'):return self.menu(page,'이미 빨래 중이에요.')
    self.request_job('wash');t.destroy()
   row(('세탁하고 널기',wash),('바닥 청소',lambda:leave(self.clean_request)))
   line('간식 꾸러미   ·   '+dict(none='주문 가능',ordered='배송 중',arrived='도착')[d['parcel']])
   def order():
    if d['parcel']!='none':return self.menu(page,'이미 주문했어요.')
    if self.coins()<3:return self.menu(page,'코인이 부족해요.')
    self.data['spent']+=3;d.update(parcel='ordered',eta=time.time()+timing.PARCEL);self.nextcare=min(self.nextcare,self.clock+1);save('잠시 후 루미가 직접 정리할게요.')
   row(('간식 3종 × 2 주문   ·   3코인',order),nav('요리','cook'))
  if page=='cook' and 'kitchen' in self.stored:return storage.open_panel(self,msg='주방 조리대를 먼저 꺼내 주세요.')
  if page=='cook':
   line('사과 %d     우유 %d     샌드위치 %d'%tuple(self.data['food']))
   for j,v in enumerate(('사과 우유','밀크 토스트','사과 샌드위치')):
    def cook(j=j):
     if self.cooking is not None:return self.menu(page,'요리 중이에요.')
     if not all(self.data['food'][k] for k in ((0,1),(1,2),(0,2))[j]):return self.menu(page,'재료가 부족해요.')
     self.cooking=j;self.request_job('cook');t.destroy()
    row((v+' 만들기',cook))
  if page=='rooms':
   line('유리문은 가까이 가면 열려요. 거실은 아치로 이어져요.')
   for k,label in floorplan.NAMES.items():
    if k in self.stored:continue
    row([label+'에 같이 가기',lambda k=k:leave(lambda:self.invite(k))])
   row(nav('주방 요리','cook'),nav('옷장','rack'))
  if page!='hub':row(nav('‹ 우리 집','hub'))
  t.update_idletasks()
  root=g['root'];x=root.winfo_rootx()+(root.winfo_width()-t.winfo_reqwidth())//2;y=root.winfo_rooty()+max(8,(root.winfo_height()-t.winfo_reqheight())//2)
  t.geometry('+%d+%d'%(max(0,x),max(0,min(y,t.winfo_screenheight()-t.winfo_reqheight()-80))))
