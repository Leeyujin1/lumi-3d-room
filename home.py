import activity_time as timing
import random, time, math, json, datetime
import tkinter as tk
from PIL import Image,ImageTk,ImageDraw
from roomlife import Life

NAMES={'kitty':'고양이','friend':'루미'}
TASKS={'hug':'고양이를 쓰다듬고 꼭 안아 주었다.','nap':'고양이가 내 무릎에서 새근새근 잠들었다.','toy':'깃털 장난감으로 고양이와 한참 놀았다.','follow':'고양이와 방 안을 졸졸 따라다니며 놀았다.','clean':'바닥에 흩어진 물건을 바구니에 담았다.','pet':'머리를 쓰다듬어 줘서 기분이 좋았다.','window':'고양이가 창밖을 한참 바라봤다.','game':'주인님과 게임을 했다.','dress':'새 옷을 입어 봤다.','snack':'함께 간식을 먹었다.','bed':'이불을 덮고 푹 쉬었다.','shelf':'책장에서 책을 꺼내 읽었다.','pot':'화분에 물을 주었다.','mini':'작은 책상에서 공부했다.','desk':'컴퓨터 앞에 앉아 키보드를 두드렸다.'}
PAIRS=('hug','nap','toy','follow')
TALK={'pot':'쑥쑥 자라라!','shelf':'한 장만 더 읽을까?','fridge':'아삭아삭, 맛있어!','rack':'목도리 잘 어울려?','bath':'손을 깨끗이 씻자!','bed':'잘 자요…','mini':'같이 공부하자!','desk':'오늘은 뭘 만들까?','clean':'내가 치울게!','toy':'잡아 봐!','hug':'이리 와, 안아 줄게 ♥','nap':'쉿, 잠들었어.','follow':'나 잡아 봐!','window':'창밖에 뭐가 있지?'}
def grid(path,cols,rows,ys=None):
 with Image.open(path) as im:
  result=[]
  for r in range(rows):
   a,b=(ys[r],ys[r+1]) if ys else (round(im.height*r/rows),round(im.height*(r+1)/rows))
   for c in range(cols):
    tile=im.crop((round(c*im.width/cols),a,round((c+1)*im.width/cols),b))
    rect=tile.getchannel('A').point(lambda t:255 if t>110 else 0).getbbox()
    result.append(tile.crop(rect))
  return result
def sprite(im,h):
 return ImageTk.PhotoImage(im.resize((round(h*im.width/im.height),h),Image.Resampling.LANCZOS))
TASKS.update(puzzle='고양이와 알록달록한 퍼즐 조각을 맞췄다.',sticker='별과 하트 스티커로 앨범을 꾸몄다.',sync='함께 같은 동작을 따라 했다.')
TASKS.update(solopuzzle='바닥에 퍼즐을 펼쳐 놓고 한 조각씩 맞췄다.',solosticker='스티커로 앨범을 꾸몄다.',reading='고양이와 나란히 책을 읽었다.',snacking='고양이와 사과를 나눠 먹었다.')
TALK.update(reading='같이 읽을래?',snacking='사과 한 입씩!',puzzle='마지막 조각은 어디에 있지?',sticker='별 스티커 하나 붙여 볼까?',sync='같이 기지개 켜자!')
TALK['wash']='보송보송하게 빨래하자!'
TASKS['wash']='베란다에서 빨래를 하고 깨끗한 옷을 꺼냈다.'
class Home(Life):
 def __init__(self,r):
  super().__init__(r)
  g=self.g;D=g['D']
  wash=grid(D/'wash.png',3,2)
  self.art['friend','wash']=[sprite(im,h) for im,h in zip(wash[:3],[192,150,192])]
  self.art['kitty','wash']=[sprite(im,h) for im,h in zip(wash[3:],[142,120,142])]
  self.auto_balcony=False;self.wash_request=False
  self.file=g['W']/'home-v1.json'
  self.data=json.loads(self.file.read_text(encoding='utf8')) if self.file.exists() else dict(spent=0,owned=[],wear=0,mess=[],weather='자동',sky='자동',wall=0,floor=0,linen=0,food=[5,5,5],meters=[22,18,76,15],best=0)
  self.mess=self.data['mess']
  self.ids={g['items'][i]:i for i in r.ids}
  self.lumi=self.ids['friend'];self.cat=self.ids['kitty']
  self.pairs=[sprite(im,166) for im in grid(D/'together.png',3,3)]
  self.night=[sprite(im,h) for im,h in zip(grid(D/'nighttime.png',2,2),[116,92,137,137])]
  self.outfits={};self.dressed=set();self.sheets={};self.directory=D
  self.play_frames={}
  self.typing=grid(D/'typing_outfits.png',4,4,[0,319,615,940,1254])
  for job,cuts in [('puzzle',[0,326,612,949,1254]),('sticker',[0,312,614,940,1254]),('clean',[0,316,623,945,1254])]:
   tiles=grid(D/(job+'_outfits.png'),4,4,cuts)
   frames=self.play_frames[job]=[]
   for j,im in enumerate(tiles):
    start=j//4*4
    height=124 if j//4%2 else 156
    scale=height/max(tile.height for tile in tiles[start:start+4])
    frame=sprite(im,round(im.height*scale))
    frames.append(frame)
    self.dressed.add(str(frame))
  self.clothes=[sprite(im,193 if j<2 else 140) for j,im in enumerate(grid(D/'closet.png',2,2,[0,743,Image.open(D/'closet.png').height]))]
  tidy=grid(D/'tidy.png',3,3,[0,455,842,Image.open(D/'tidy.png').height])
  self.tidy=[sprite(im,h) for im,h in zip(tidy,[143,143,190,108,108,139])]
  craft=grid(D/'craft.png',3,5,[0,368,672,1018,1335,1619])
  self.craft=[sprite(im,156 if j//3%2==0 else 124) for j,im in enumerate(craft[:12])]
  self.litter=tidy[6:]+craft[12:14]
  self.nextcraft=6;self.which=0;self.queued=None;self.ui_clock=0;self.savedlight=None
  self.pair=None;self.request=None;self.nextpair=17;self.nextclean=55;self.nextwindow=36
  self.nextchat=24;self.nextnight=10;self.nextstat=10;self.manual=False
  self.words={};self.bursts=[];self.lastpet={};self.stroke={};self.lastsky=None
  self.ui=None
  self.forecast=None;self.weather_due=0;self.weather_label=None;self.offline=False
 def savehome(self):
  tmp=self.file.with_suffix('.tmp')
  tmp.write_text(json.dumps(self.data,ensure_ascii=False),encoding='utf8');tmp.replace(self.file)
 def record(self,key):
  if key in TASKS:self.g['pending'].append('home:'+TASKS[key])
 def mood(self,*amounts):
  self.data['meters']=[max(0,min(100,a+b)) for a,b in zip(self.data['meters'],amounts)]
  self.savehome()
 def say(self,i,text):
  self.words[i]=(text,time.monotonic()+3.1)
 def pet(self,i):
  if time.monotonic()-self.lastpet.get(i,-100)<1.3:return
  self.lastpet[i]=time.monotonic()
  self.say(i,'고마워 ♥' if i==self.lumi else '고르릉… ♥')
  self.bursts.append((i,time.monotonic()));self.record('pet');self.mood(0,0,3,1)
 def use(self,i,key):
  if not isinstance(key,str):return
  if key=='wash' and not self.r.balcony:self.r.balcony=True;self.auto_balcony=True
  super().use(i,key)
  if self.sharing(key):
   for b in self.people.values():
    b['since']=self.clock;b['until']=self.people[i]['until']
   if self.request==key:self.request=None
  self.say(i,TALK.get(key,'♪'));self.record(key)
  if key=='fridge':self.mood(-14,0,1,0)
  if key=='bed':
   self.mood(0,-22,2,0)
   if self.r.cfg.get('night') and self.savedlight is None:
    self.savedlight=self.r.cfg.get('main_light',True);self.r.last=None
 def start(self):
  self.pair=None
  if self.auto_door:self.r.opened=False
  if self.auto_balcony:self.r.balcony=False
  self.auto_door=False;self.auto_balcony=False
  super().start()
 def cancel(self):
  if self.pair:
   for j in self.people:
    a=self.people[j];self.idle(j,a['x'],a['z'])
   self.pair=None;self.nextpair=self.clock+30
 def scatter(self,key,x,z):
  if key not in ('fridge','shelf','mini','desk','rack','puzzle','sticker') or len(self.mess)>=10:return
  kind={'fridge':0,'rack':2,'puzzle':3,'sticker':4}.get(key,1)
  pts=[(u/3,v/3) for u,v in self.free if abs(u)<13 and abs(v)<13 and all(math.dist((u/3,v/3),m[:2])>.83 for m in self.mess)]
  if not pts:return
  pts.sort(key=lambda q:math.dist((x,z),q))
  u,v=random.choice(pts[2:16] or pts)
  self.mess.append([u,v,kind]);self.savehome()
 def path_to(self,i,point):
  return self.route(self.people[i],point)
 def send(self,i,point,job,duration,extra=None):
  path=self.path_to(i,point)
  if not path:return False
  self.people[i].update(state='go',target=job,path=path,dist=0,duration=timing.SECONDS.get(job,duration),extra=extra)
  return True
 def available(self,i,manual=False):
  a=self.people[i]
  if not manual and a['state']=='idle' and self.clock<a['until']:return False
  return a['state'] in ('idle','walk','yawn') and not a.get('hover')
 def invite(self,key):
  self.cancel();self.request=key;self.nextpair=self.clock;self.nextcraft=max(self.nextcraft,self.clock+30)
  if not self.g['moving']:self.g['toggle_motion']()
  self.say(self.lumi,'잠깐만, 곧 갈게!')
 def join(self,kind):
  if not self.free:return False
  pts=sorted(self.free,key=lambda q:abs(q[0]+3)+abs(q[1]-4))
  for u,v in pts[:65]:
   gap=5 if kind not in PAIRS else 2
   if (u+gap,v) not in self.free:continue
   goals=[(u/3,v/3),((u+gap)/3,v/3)]
   if all(self.path_to(i,p) for i,p in zip((self.lumi,self.cat),goals)):
    self.pair=kind
    for i,p in zip((self.lumi,self.cat),goals):self.send(i,p,'meet',0)
    return True
  return False
 def clean_request(self):
  if not self.mess:
   self.say(self.lumi,'이미 깨끗해!');return
  if not self.g['moving']:self.g['toggle_motion']()
  self.manual=True;self.nextclean=self.clock;self.nextcraft=self.clock+30
  self.say(self.lumi,'정리하러 갈게!')
 def outfit(self,i,n,a,wear,x,z):
  cat=int(n=='kitty');state=a['state'];key=a['target']
  sheet='motion';flip=False;h=140 if cat else 193
  if state in ('walk','go','enter','exit','chase'):
   frame=cat*4+int(a['dist']*3)%4;flip=a.get('face',1)>0
   if cat:h=126
  elif state in ('idle','waiting'):
   k=self.g['hovered'].get(i,(0,None))[1] if state=='idle' and a.get('hover') else None
   if k in (4,12):
    frame=8+cat*4+(3 if k==4 else 2)
   else:
    sheet='gaze'
    frame=8*cat+ (4 if k is None else (0,1,2,3,0,3,2,1,0,5,6,7,0,7,6,5)[k])
    flip=k in (0,1,2,3,13,14,15)
  elif state=='use' and key in ('pot','shelf','fridge','rack','bath','wash','desk','table'):
   t=self.clock-a['since']
   cx,cz=self.r.pos(key)
   flip=(cx-x)*self.r.c0+(cz-z)*self.r.s0>0
   sheet='items' if key in ('pot','shelf','fridge','rack') else 'chores'
   row=('pot','shelf','fridge','rack','bath','wash','desk','table').index(key)%4
   beat={'pot':2.6,'shelf':4.6,'fridge':2.8,'rack':3.5,'bath':1.1,'wash':2.7,'desk':.55,'table':2.2}[key]
   second=int(t%beat>beat*(.22 if key=='shelf' else .47))
   frame=row*4+cat*2+second
   if key in ('wash','table') and second:h=118 if cat else 158
   if key=='desk':
    h=145 if cat else 174
    mx,mz=self.r.offset('desk',0,-.3)
    dx,dz=cx+mx-x,cz+mz-z
    screen=dx*self.r.c0+dz*self.r.s0
    depth=dz*self.r.c0-dx*self.r.s0
    flip=screen>0
    if depth<.44*math.hypot(dx,dz):
     sheet='typing'
     frame=(2*(wear-1)+cat)*4+second+(0 if depth<-.4*math.hypot(dx,dz) else 2)
  else:
   sheet='rest';t=self.clock-a.get('since',self.clock)
   job=self.pair if state=='pair' else key
   if state=='yawn' or job=='sync':frame=1+cat*2
   elif state=='use' and key=='bed':
    frame=8+cat*2+int(bool(self.r.cfg.get('night')))
    dx,dz=self.r.offset(key,1,0)
    flip=(dx*self.r.c0+dz*self.r.s0<0)!=bool(cat)
   elif state=='use' and key in ('mini','sofa') or job=='reading':
    frame=(12 if key=='mini' else 4)+cat*2+int(t%3.2>2.55)
    h=125 if cat else 163
    if key in ('mini','sofa'):
     cx,cz=self.r.pos(key);flip=(cx-x)*self.r.c0+(cz-z)*self.r.s0>0
     if key=='sofa':
      dx,dz=self.r.offset(key,0,1);flip=dx*self.r.c0+dz*self.r.s0>0
    else:flip=not cat
   else:return
  sleeping=state=='use' and key=='bed'
  breath=round(2*math.sin((self.clock+cat*1.45)*1.65)) if sleeping else 0
  token=wear,sheet,frame,flip,breath
  if token not in self.outfits:
   if sheet=='typing':self.sheets[wear,sheet]=self.typing
   if (wear,sheet) not in self.sheets:
    name=('mint','star')[wear-1]
    cuts=[0,330,560,935,1254] if sheet=='motion' else [0,378,692,939,1254]
    if sheet=='items':cuts=[0,312,625,939,1254] if wear==1 else [0,316,629,943,1254]
    if sheet=='chores':cuts=[0,312,620,928,1254]
    if sheet=='gaze':cuts=[0,314,630,940,1254]
    self.sheets[wear,sheet]=grid(self.directory/(name+'_'+sheet+'.png'),4,4,cuts)
   im=self.sheets[wear,sheet][frame]
   if sheet in ('items','chores','gaze'):
    # Keep the same floor anchor as hands and hand-held objects extend.
    shift=0
    if sheet=='items' and frame<4:shift=(.06,.12,.04,.1)[frame]
    if sheet=='chores' and frame//4 in (1,3) and frame%2:shift=.14
    canvas=Image.new('RGBA',(round(im.height*1.55),im.height))
    canvas.paste(im,(round((canvas.width-im.width)/2-im.height*shift),0))
    im=canvas
   if flip:im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
   if sheet=='rest' and 8<=frame<12:h=round((139 if cat else 183)*im.height/im.width)
   if sleeping:
    width=139 if cat else 183
    pic=ImageTk.PhotoImage(im.resize((width,h+breath),Image.Resampling.LANCZOS))
   else:pic=sprite(im,h)
   self.outfits[token]=pic;self.dressed.add(str(pic))
  return self.outfits[token]
 def schedule(self):
  if self.pair or not self.free:return
  first,second=self.people.values()
  if all(a['state']=='idle' and self.available(i) for i,a in self.people.items()) and math.dist((first['x'],first['z']),(second['x'],second['z']))<.86:
   free=[p for p in self.free if math.dist((first['x'],first['z']),(p[0]/3,p[1]/3))>1.45]
   if free:
    p=min(free,key=lambda q:math.dist((second['x'],second['z']),(q[0]/3,q[1]/3)))
    second['x'],second['z']=p[0]/3,p[1]/3
  if self.manual and self.mess and not any(a['target']=='clean' for a in self.people.values()):
   for m in self.mess:
    if not self.walkable(*m[:2]):
     u,v=min(self.free,key=lambda q:math.dist((q[0]/3,q[1]/3),m[:2]))
     m[:2]=[u/3,v/3]
  if self.request in self.r.sizes:
   key=self.request
   if self.sharing(key):self.request=None;return
   for i,a in self.people.items():
    if a['target']==key:
     if a['state']=='use':a['until']=max(a['until'],self.clock+1)
     continue
    if a['state'] in ('idle','walk','yawn'):
     self.plan_for(i,key)
     if a['target']!=key:
      self.request=None;self.say(i,'가는 길을 비워 줘!')
      return
   return
  if self.request and not self.manual:
   if all(a["state"] in ("idle","walk","yawn") for a in self.people.values()):
    if self.join(self.request):self.request=None
   return
  jobs=[a.get('extra') for a in self.people.values() if a['target']=='clean']
  if self.manual and not self.mess and not jobs:
   self.manual=False;self.say(self.lumi,'청소 끝! 바닥이 반짝여.')
   self.nextpair=max(self.nextpair,self.clock+12);self.nextcraft=max(self.nextcraft,self.clock+18)
  if self.mess and self.clock>=self.nextclean:
   for i in self.people:
    if not self.available(i,self.manual):continue
    for m in self.mess:
     if m in jobs:continue
     if self.send(i,m[:2],'clean',2.7,m):
      jobs.append(m);self.say(i,'여기 정리할게!');break
  if self.manual:return
  if self.wash_request:
   if any(a['target']=='wash' for a in self.people.values()):self.wash_request=False
   else:
    for i in self.people:
     if self.available(i,True):
      self.plan_for(i,'wash');self.wash_request=False;return
  if self.queued or self.clock>=self.nextcraft:
   i,job=self.queued or ((self.lumi,self.cat)[self.which%2],('puzzle','sticker')[self.which%2])
   if self.available(i,bool(self.queued)):
    p=min(self.free,key=lambda q:abs(q[0]-(4 if i==self.cat else -4))+abs(q[1]-4))
    if self.send(i,(p[0]/3,p[1]/3),job,7):
     self.queued=None;self.which+=1;self.nextcraft=self.clock+62;return
  if self.nextpair<=self.clock and all(self.available(i) for i in self.people):
   action=self.request or random.choice(PAIRS+('puzzle','sticker','sync','reading','snacking'))
   if self.join(action):self.request=None;return
  if self.clock>=self.nextwindow and self.available(self.cat):
   if self.send(self.cat,(-1.17,-10.4),'window',7):self.nextwindow=self.clock+110
  if self.r.cfg.get('night') and self.clock>=self.nextnight and self.available(self.lumi):
   for i in self.people:
    if self.available(i):self.plan_for(i,'bed')
   self.nextnight=self.clock+175
 def plan_for(self,i,key):
  p=self.route(self.people[i],key)
  if p:self.people[i].update(state='walk',target=key,path=p,dist=0)
 def plan(self,i):
  if self.manual or self.request:return
  hunger,tired,_,_=self.data['meters']
  key='bed' if tired>=65 else 'fridge' if hunger>=65 else None
  if key:
   self.plan_for(i,key)
   if self.people[i]['state']=='walk':return
  super().plan(i)
 def arrival(self,i,a):
  job=a['target']
  if job=='meet':
   a['state']='waiting'
   if all(b['state']=='waiting' for b in self.people.values()):
    self.say(self.lumi,TALK[self.pair]);self.record(self.pair);self.mood(0,0,4,1)
    for j,b in self.people.items():b.update(state='pair',since=self.clock,until=self.clock+timing.SECONDS.get(self.pair,25))
    if self.pair=='follow':
     dest=max(self.free,key=lambda q:-abs(q[1]-3)+abs(q[0]/3-a['x']))
     path=self.path_to(self.lumi,(dest[0]/3,dest[1]/3))
     for j,b in self.people.items():
      b.update(state='chase',path=path[:],since=self.clock+(.48 if j==self.cat else 0),dist=0)
   return
  if job=='chase':return
  self.say(i,TALK[job]);a.update(state='doing',since=self.clock,until=self.clock+a['duration'])
  if job=='window':self.record(job)
  if job in ('puzzle','sticker'):self.record('solo'+job)
 def special(self,i,a,dt):
  state=a['state']
  if state in ('go','chase'):
   if state=='chase' and self.clock>=a['until']:self.finishpair();return True
   if state=='chase' and self.clock<a['since']:return True
   if not a['path']:
    if state=='go':self.arrival(i,a)
    elif all(not b['path'] for b in self.people.values()):
     leader=self.people[self.lumi]
     if self.clock>=leader['until']:self.finishpair()
     else:
      far=max(self.free,key=lambda q:math.dist((leader['x'],leader['z']),(q[0]/3,q[1]/3)) if abs(q[0])<13 and abs(q[1])<13 else 0)
      path=self.path_to(self.lumi,(far[0]/3,far[1]/3))
      if not path:self.finishpair()
      else:
       for b in self.people.values():b['path']=path[:]
    return True
   x,z=a['path'][0];dx=x-a['x'];dz=z-a['z'];d=math.hypot(dx,dz)
   step=min(d,dt*(2.35 if state=='chase' else 1.85))
   if d:
    a['x']+=dx*step/d;a['z']+=dz*step/d;a['dist']+=step
    a['face']=1 if dx*self.r.c0+dz*self.r.s0>0 else -1
   if d<=step:a['path'].pop(0)
   return True
  if state=='waiting':return True
  if state=='pair':
   if self.clock>=a['until']:self.finishpair()
   return True
  if state=='doing':
   if a['target']=='clean' and self.clock-a['since']>timing.SECONDS['clean']*.8 and a['extra'] in self.mess:
    self.mess.remove(a['extra']);self.say(i,'말끔해졌다!');self.mood(0,1,3,1);self.record('clean')
   if self.clock>=a['until']:
    if a['target'] in ('puzzle','sticker'):
     self.scatter(a['target'],a['x'],a['z']);self.mood(0,1,3,1)
    self.idle(i,a['x'],a['z'])
    if a['target']=='clean':self.nextclean=self.clock+(0 if self.manual or len(self.mess)>2 else 42)
   return True
  return False
 def finishpair(self):
  if self.pair in ('puzzle','sticker'):
   for a in self.people.values():self.scatter(self.pair,a['x'],a['z'])
  if self.pair in ('reading','snacking'):
   a=self.people[self.lumi];self.scatter('shelf' if self.pair=='reading' else 'fridge',a['x'],a['z'])
  self.pair=None;self.nextpair=self.clock+random.uniform(60,100)
  for j,b in self.people.items():self.idle(j,b['x'],b['z'])
 def service(self):
  if self.auto_balcony and not any(a['target'] in ('wash','hang') for a in self.people.values()):self.auto_balcony=False;self.r.balcony=False
  if self.savedlight is not None and not any(a['state']=='use' and a['target']=='bed' for a in self.people.values()):
   self.savedlight=None;self.r.last=None
  if self.clock>=self.nextstat:
   self.nextstat=self.clock+15;self.mood(2,1,-1 if self.mess else 0,0)
  if self.clock>=self.nextchat and self.people[self.lumi]['target']!='bed':
   self.nextchat=self.clock+random.uniform(70,125)
   h,f,m,b=self.data['meters']
   self.say(self.lumi,'간식 먹을까?' if h>55 else '조금 졸려…' if f>55 else random.choice(['같이 한 판 할래?','오늘은 뭐 하고 싶어?','쓰담쓰담 해 줘!','우리 같이 놀자 ♥']))
  self.schedule()
 def specialpic(self,i,a,n):
  t=self.clock-a.get('since',self.clock);g=self.g;state=a['state']
  job=self.pair if state=='pair' else a['target']
  if job=='clean':t=t*2.7/timing.SECONDS['clean']
  if job in self.play_frames and self.data['wear'] in (1,2):
   row=2*(self.data['wear']-1)+int(n=='kitty')
   # Reserve the final second for celebrating in both solo and paired play.
   phase=min(1,max(0,t/max(.1,a['until']-a['since']-1)))
   pose=3 if phase>=1 else int(phase*6)%3
   if job=='clean':pose=min(3,int(t/.65))
   return self.play_frames[job][4*row+pose]
  if job in ('puzzle','sticker'):
   idx=2 if t>timing.SECONDS[job]-1.2 else (0,1,1,0,1)[int(t*1.5)%5]
   return self.craft[(6 if job=='sticker' else 0)+(3 if n=='kitty' else 0)+idx]
  if job in ('reading','snacking'):
   frames=self.art[n,'shelf' if job=='reading' else 'fridge']
   return frames[0 if t<1.3 else 1 if t<4.1 else 2]
  if job=='sync':return g['activity_frame'](n,'yawn',t%2.3)
  if state=='pair':
   row=PAIRS.index(self.pair);frame=(0,1,0,1,2,2,1,2)[int(t*1.32)%8]
   return self.pairs[row*3+frame]
  if state=='doing':
   if a['target']=='window':return self.night[2+int(t*1.15)%2]
   return self.tidy[(0 if n=='friend' else 3)+(2 if t>1.95 else int(t*4)%2)]
  return g['pictures'][n]
 def sky_phase(self):
  from datetime import datetime,timezone,timedelta
  selected=self.data['sky']
  if selected!='자동':return '오후' if selected=='노을' else selected
  now=datetime.now(timezone(timedelta(hours=9)))
  return self.local_phase(now,self.data.get('chungju',{}))
 @staticmethod
 def local_phase(now,data):
  import math
  minute=now.hour*60+now.minute
  # Seasonal approximation when the daily forecast is missing or out of date.
  length=360+88*math.cos((now.timetuple().tm_yday-172)*2*math.pi/365)
  rise,setting=748-length,748+length
  stamp=now.date().isoformat()
  if all(str(data.get(k,'')).startswith(stamp+'T') for k in ('sunrise','sunset')):
   try:rise,setting=[int(data[k][11:13])*60+int(data[k][14:16]) for k in ('sunrise','sunset')]
   except ValueError:pass
  if minute<rise-20 or minute>=setting+25:return '밤'
  if minute<600:return '아침'
  return '낮' if minute<900 else '오후'
 def weather(self):
  if self.data['weather']!='자동':return self.data['weather']
  return self.data.get('chungju',{}).get('sky','맑음')
 def weather_status(self):
  last=self.data.get('chungju')
  if not last:return '충주시 · 연결 대기 중' if self.offline else '충주시 · 날씨 확인 중…'
  stamp=last['time'][5:].replace('T',' ')
  return f"충주시  {last['sky']}  {last['temp']:.1f}°C   ·   {stamp}" + ('  (마지막 자료)' if self.offline or self.forecast else '')
 def poll_weather(self):
  if self.data['weather']!='자동':return
  import queue,threading
  if self.forecast is not None:
   try:value=self.forecast.get_nowait()
   except queue.Empty:return
   self.forecast=None;self.offline=value is None
   self.weather_due=time.monotonic()+(120 if self.offline else 900)
   if value:
    self.data['chungju']=value
    try:self.savehome()
    except OSError:pass
   if self.weather_label and self.weather_label.winfo_exists():
    self.weather_label.configure(text=self.weather_status())
  if time.monotonic()<self.weather_due:return
  def fetch(out):
   try:
    from urllib.request import urlopen
    with urlopen('https://api.open-meteo.com/v1/forecast?latitude=36.991&longitude=127.926&current=temperature_2m,weather_code&daily=sunrise,sunset&forecast_days=1&timezone=Asia%2FSeoul',timeout=8) as res:
     result=json.load(res);now=result['current'];daily=result.get('daily',{})
    c=int(now['weather_code'])
    sky=('맑음' if c==0 else '대체로 맑음' if c==1 else '구름 조금' if c==2 else '흐림' if c==3 else '안개' if c in (45,48) else '눈' if c in (71,73,75,77,85,86) else '번개' if c>=95 else '비')
    out.put(dict(time=now['time'],temp=float(now['temperature_2m']),sky=sky,sunrise=daily.get('sunrise',[''])[0],sunset=daily.get('sunset',[''])[0]))
   except Exception:out.put(None)
  self.forecast=queue.SimpleQueue()
  threading.Thread(target=fetch,args=(self.forecast,),daemon=True).start()

 def _make_pill_img(self,w,h,fill_rgba,outline_rgba=None):
  S=2
  im=Image.new('RGBA',(w*S,h*S),(0,0,0,0))
  dr=ImageDraw.Draw(im)
  r=h*S//2
  dr.rounded_rectangle([1,1,w*S-2,h*S-2],radius=r,fill=fill_rgba,outline=outline_rgba,width=2 if outline_rgba else 0)
  return ImageTk.PhotoImage(im.resize((w,h),Image.Resampling.LANCZOS))

 def _draw_hud(self):
  c=self.r.c
  c.delete('glass_hud')
  self._hud_imgs=[]
  W=self.r.W
  items=[
   ('놀기',lambda:self.menu('play')),
   ('청소'+('' if len(self.mess)==0 else ' '+str(len(self.mess))),self.clean_request),
   ('상점',lambda:self.menu('shop')),
   ('꾸미기',lambda:self.menu('style')),
   ('생활',lambda:self.menu('life')),
   ('우리 집',lambda:self.menu('hub')),
  ]
  btn_w=56
  gap=5
  coin_w=92
  total_w=coin_w+gap+len(items)*btn_w+(len(items)-1)*gap+14
  h=36
  x0=max(12,W-12-total_w)
  y0=12
  # Outer true-transparent rounded glass capsule!
  bg_im=self._make_pill_img(total_w,h,(24,18,40,168),(255,180,215,65))
  self._hud_imgs.append(bg_im)
  c.create_image(x0,y0,image=bg_im,anchor='nw',tags=('glass_hud',))
  # Coin dot + crisp text
  c.create_oval(x0+13,y0+14,x0+22,y0+23,fill='#ffdc89',outline='',tags=('glass_hud',))
  self._hud_coin_id=c.create_text(x0+28,y0+h//2,text=str(self.coins())+' 코인',anchor='w',fill='#ffdc89',font=('Pretendard',9,'bold'),tags=('glass_hud',))
  # Individual floating rounded buttons!
  cx=x0+coin_w+6
  for idx,(label,fn) in enumerate(items):
   tag='hud_btn_'+str(idx)
   p_norm=self._make_pill_img(btn_w,26,(56,42,84,185),(180,150,220,55))
   p_hov=self._make_pill_img(btn_w,26,(255,96,136,215),(255,175,205,130))
   self._hud_imgs.extend([p_norm,p_hov])
   iid=c.create_image(cx,y0+5,image=p_norm,anchor='nw',tags=('glass_hud',tag))
   tid=c.create_text(cx+btn_w//2,y0+h//2,text=label,fill='#f4eef9',font=('Pretendard',9,'bold'),tags=('glass_hud',tag))
   def bind_btn(t,img_id,pn,ph,cb):
    c.tag_bind(t,'<Enter>',lambda e:(c.itemconfigure(img_id,image=ph),c.configure(cursor='hand2')))
    c.tag_bind(t,'<Leave>',lambda e:(c.itemconfigure(img_id,image=pn),c.configure(cursor='')))
    c.tag_bind(t,'<Button-1>',lambda e:cb())
   bind_btn(tag,iid,p_norm,p_hov,fn)
   if idx==1:self._hud_broom_id=tid
   cx+=btn_w+gap
  c.tag_raise('glass_hud')
  self._hud_sig=(self.r.W,self.coins(),len(self.mess))

 def setup(self):
  c=self.r.c
  # Keep hidden dummy self.top so studio.py's self.top call never errors!
  self.top=tk.Frame(c,bg='#1b1530')
  self.bank=tk.Label(self.top)
  self.broom=tk.Button(self.top)
  self._hud_imgs=[];self._hud_sig=None;self._hud_coin_id=None;self._hud_broom_id=None
  self._draw_hud()
  self.r.hint='캐릭터 클릭  확대    ·    머리 쓸기  ♥    ·    가구 클릭  이용    ·    우클릭  회전    ·    빈 곳 드래그  시점'
  self.r.tip.configure(text=self.r.hint)
  self.overlay_time=-1
  c.bind('<Motion>',self.rub,add='+')
 def rub(self,e):
  if self.r.hold:return
  for i,(a,b,c,d) in self.r.bounds.items():
   if a<e.x<c and b<e.y<b+(d-b)*.5 and self.r.inside(i,e.x,e.y):
    last,x,dist=self.stroke.get(i,(0,e.x,0))
    now=time.monotonic();dist=dist+abs(e.x-x) if now-last<.28 else 0
    if dist>25:self.pet(i);dist=0
    self.stroke[i]=(now,e.x,dist)
 def coins(self):
  return self.g['study'].total//60-self.data['spent']
 def overlay(self):
  r=self.r;c=r.c;now=time.monotonic()
  if now-self.ui_clock<.065:return
  self.ui_clock=now
  sig=(self.r.W,self.coins(),len(self.mess))
  if sig!=getattr(self,'_hud_sig',None):
   self._draw_hud()
  else:
   c.tag_raise('glass_hud')
  c.delete('effects')
  label='effects'
  for i,(msg,end) in list(self.words.items()):
   if now>end:
    self.words.pop(i,None);continue
   if i not in r.bounds or self.people[i].get('hover'):continue
   a,b,d,_=r.bounds[i];u=max(96,min(r.W-96,(a+d)/2));v=max(79,b-22)
   text=c.create_text(u,v,text=msg,font=('Pretendard',10,'bold'),fill='#4a2a44',tags=label)
   x,y,x2,y2=c.bbox(text)
   if any(other.get('hover') and j in r.bounds and
          x-9<r.bounds[j][2] and x2+9>r.bounds[j][0] and
          y-5<r.bounds[j][3] and y2+11>r.bounds[j][1] for j,other in self.people.items()):
    c.delete(text);continue
   c.create_polygon(u-5,y2+4,u+5,y2+4,u,y2+11,fill='#fff2dc',tags=label)
   c.create_rectangle(x-9,y-5,x2+9,y2+5,fill='#fff2dc',outline='',tags=label);c.tag_raise(text)
  self.bursts=[(i,t) for i,t in self.bursts if now-t<1]
  for i,t in self.bursts:
   if self.people[i].get('hover'):continue
   a,b,d,_=r.bounds[i]
   for j in (-1,0,1):c.create_text((a+d)/2+j*17,b-10-(now-t)*65+abs(j)*9,text='♥',fill='#ff719b',font=('Arial',15),tags=label)
  weather=self.weather()
  if weather in ('눈','비','번개') and not self.day['curtain']:
   for j in range(34):
    x=(j*1.137)%3.85-1.925
    z=-10.875
    h=3.5-(j*.614+self.clock*(.38 if weather=='눈' else 2.5))%2.12
    u,v=r.project(x,z,h)
    if r.hit(u,v):continue
    if weather=='눈':obj=c.create_oval(u-1.5,v-1.5,u+1.5,v+1.5,fill='white',outline='',tags=label)
    else:obj=c.create_line(u,v,u-2,v+6,fill='#a2c9ff',tags=label)
    c.tag_lower(obj,r.door_layer)
   if weather=='번개' and 3.0<self.clock%8<3.65:
    pts=[r.project(u,-10.87,h) for u,h in [(.35,3.6),(-.22,2.76),(.14,2.78),(-.41,1.81)]]
    c.create_line(pts[:3],fill='#fff8bf',width=2,tags=label)
 def menu(self,page='life',note=''):
  if self.ui and self.ui.winfo_exists():self.ui.destroy()
  t=self.g['panel']('루미의 방');self.ui=t;t.resizable(False,False)
  t.geometry('+%d+%d'%(self.g['root'].winfo_rootx()+155+max(0,(self.r.W-900)//2),self.g['root'].winfo_rooty()+80))
  body=tk.Frame(t,bg='#301f38',padx=18,pady=14);body.pack()
  def line(s,big=False):
   w=tk.Label(body,text=s,font=('Pretendard',14 if big else 10,'bold'),bg='#301f38',fg='#ffdbac' if big else '#ffe8ed',pady=6);w.pack();return w
  def row(buttons):
   f=tk.Frame(body,bg='#301f38');f.pack(fill='x')
   for text,cmd in buttons:
    b=self.g['button'](f,text,cmd);b.configure(padx=8);b.pack(side='left',padx=2,pady=3,expand=True,fill='x')
  def choose(key,val):
   self.data[key]=val;self.savehome();self.r.last=None
   if key=='wear':self.record('dress')
   self.menu(page,'저장했어!')
  def play(k):
   if k in self.stored:
    import storage
    return storage.open_panel(self,msg='먼저 가구를 꺼내 주세요.')
   if k in self.r.sizes:self.invite(k)
   elif k in PAIRS+('sync','puzzle','sticker','reading','snacking'):self.invite(k)
   t.destroy()
  def single(i,k):
   if not self.g['moving']:self.g['toggle_motion']()
   self.queued=(i,k);t.destroy()
  def buy(k,price):
   if self.coins()<price:return self.menu(page,'코인이 조금 더 필요해.')
   if k not in self.data['owned']:
    self.data['spent']+=price;self.data['owned'].append(k)
    if k in ('sofa','table'):self.toggle_item(k,True)
    self.savehome()
   self.menu(page,'구매했어! 옷은 행거에서 갈아입을 수 있어.')
  def feed(j):
   if self.data['food'][j]<=0:return self.menu(page,'다 먹었어. 내일 다시 채워질 거야.')
   self.data['food'][j]-=1;self.mood(-24,-3,5,1);self.record('snack')
   self.scatter('fridge',*self.r.pos('fridge'))
   self.say(self.lumi,'맛있다! 고마워 ♥');self.menu(page,'간식을 나눠 먹었어.')
  def style_item(k):
   self.toggle_item(k,k not in self.r.sizes);self.savehome();self.menu(page)
  line({'together':'가구 같이 쓰기','play':'같이 놀기','life':'오늘의 기분','shop':'작은 상점','style':'방 꾸미기','rack':'옷장','fridge':'냉장고','desk':'루미의 게임방','sky':'창밖 풍경','friend':'루미','kitty':'고양이'}[page],True)
  if note:line(note)
  if page in ('friend','kitty'):
   i=self.ids[page];obj=self.r.ids[i];src=self.r.c.itemcget(obj,'image')
   w,h=[int(self.r.c.tk.call('image',q,src)) for q in ('width','height')]
   tmp=ImageTk.PhotoImage('RGBA',size=(w,h));self.r.c.tk.call(str(tmp),'copy',src)
   raw=ImageTk.getimage(tmp);t.preview=sprite(raw.crop(raw.getbbox()),245)
   tk.Label(body,image=t.preview,bg='#301f38').pack()
   row([('쓰다듬기',lambda:self.pet(i)),('퍼즐 맞추기',lambda:single(i,'puzzle')),('스티커 붙이기',lambda:single(i,'sticker'))])
  if page=='life':row([('우리 집 · 생활 기록',lambda:self.menu('hub'))])
  if page in ('life','friend','kitty'):
   for title,val in zip(('배고픔','피로도','행복도','친밀도'),self.data['meters']):
    bar=tk.Canvas(body,width=352,height=30,bg='#301f38',highlightthickness=0);bar.pack()
    bar.create_text(37,14,text=title,fill='#fff0de');bar.create_rectangle(80,10,305,19,fill='#5a4059',outline='')
    bar.create_rectangle(80,10,80+val*2.25,19,fill='#f89caa' if title in ('배고픔','피로도') else '#91dfc4',outline='')
    bar.create_text(330,14,text=val,fill='white')
   line('둘이 함께 쌓은 생활 기록  ·  바닥에 남은 물건 '+str(len(self.mess))+'개')
   row([('냉장고',lambda:self.menu('fridge')),('옷장',lambda:self.menu('rack')),('게임방',lambda:self.menu('desk')),('날씨',lambda:self.menu('sky'))])
   row([('루미 확대',lambda:self.menu('friend')),('고양이 확대',lambda:self.menu('kitty'))])
  if page=='together':
   labels={'bed':'침대','desk':'컴퓨터','mini':'미니 책상','shelf':'책장','rack':'옷 행거','fridge':'냉장고','pot':'화분','wash':'세탁기','bath':'화장실','sofa':'소파','table':'협탁'}
   from furnish import FURN
   labels.update({k:v[0] for k,v in FURN.items()})
   from floorplan import NAMES as WINGS
   labels.update(WINGS)
   options=[(label,lambda k=k:play(k)) for k,label in labels.items() if k in self.r.sizes and k not in self.stored]
   for j in range(0,len(options),2):row(options[j:j+2])
   row([('돌아가기',lambda:self.menu('play'))])
  if page=='play':
   row([('숨바꼭질 · 술래잡기 · 베개 싸움',lambda:self.menu('games'))])
   row([('침대에서 같이 자기',lambda:play('bed')),('가구 같이 쓰기',lambda:self.menu('together'))])
   for batch in [[('안아 주기','hug'),('무릎 낮잠','nap'),('깃털 놀이','toy')],[('따라가기','follow'),('같이 하품','sync')],[('함께 독서','reading'),('함께 사과 먹기','snacking')],[('같이 퍼즐 맞추기','puzzle'),('같이 스티커 붙이기','sticker')]]:
    row([(name,lambda k=k:play(k)) for name,k in batch])
   for i in self.people:
    name=NAMES[self.g['items'][i]]
    row([(name+' 혼자 퍼즐',lambda i=i:single(i,'puzzle')),(name+' 혼자 스티커',lambda i=i:single(i,'sticker'))])
  if page=='shop':
   row([('의상 상점  ·  전체 6벌',lambda:self.menu('boutique'))])
   line(f'보유 {self.coins()} 코인   ·   공부 1분마다 1코인')
   for k,name,cost in [('mint','민트 세일러 세트',25),('star','별빛 마법사 세트',35),('sofa','살구 소파',45),('table','원목 협탁',25)]:
    if k in self.data['owned']:line(name+'   ✓ 보유 중')
    else:row([(f'{name}   ·   {cost} 코인으로 구매',lambda k=k,cost=cost:buy(k,cost))])
   row([('옷장 열기',lambda:self.menu('rack')),('가구 배치',lambda:self.menu('style'))])
  if page=='style':
   row([('계절 · 가구 색상',lambda:self.menu('decor')),('방 이동',lambda:self.menu('rooms'))])
   for k,title,options in [('wall','벽지',['장미','라벤더','민트']),('floor','마루',['체리','오크','호두']),('linen','침구',['딸기','바다','레몬'])]:
    line(title);row([(('✓ ' if self.data[k]==j else '')+name,lambda j=j,k=k:choose(k,j)) for j,name in enumerate(options)])
   for k,name in [('sofa','살구 소파'),('table','원목 협탁')]:
    if k in self.data['owned']:row([(name+(' 보관' if k in self.r.sizes else ' 배치'),lambda k=k:style_item(k))])
   row([('가구 상점',lambda:self.menu('shop')),('창밖 풍경',lambda:self.menu('sky'))])
  if page=='rack':
   line('루미와 고양이의 커플 의상')
   row([('기본 의상',lambda:choose('wear',0))])
   for j,(k,name) in enumerate([('mint','민트 세일러'),('star','별빛 마법사')]):
    if k in self.data['owned']:row([(name+' 입기',lambda j=j:choose('wear',j+1))])
   row([('의상 구매',lambda:self.menu('shop'))])
  if page=='fridge':
   row([('요리 만들기',lambda:self.menu('cook')),('간식 주문',lambda:self.menu('chores'))])
   if self.data.get('day')!=str(datetime.date.today()):
    self.data.update(day=str(datetime.date.today()),food=[5,5,5]);self.savehome()
   line('같이 먹을 간식을 골라 줘. 매일 5개씩 채워져!')
   for j,name in enumerate(['사과','우유','딸기 샌드위치']):row([(name+'   × '+str(self.data['food'][j]),lambda j=j:feed(j))])
  if page=='sky':
   for k,title,options in [('sky','시간대',['자동','아침','낮','오후','밤']),('weather','날씨',['자동','맑음','비','눈','번개'])]:
    line(title);row([(('✓ ' if ('오후' if self.data[k]=='노을' else self.data[k])==s else '')+s,lambda s=s,k=k:choose(k,s)) for s in options])
   if self.data['weather']=='자동':
    self.poll_weather()
    self.weather_label=line(self.weather_status())
    line('Open-Meteo  ·  15분마다 갱신  ·  한국 시간')
   else:line('충주시 날씨와 연결하려면 자동을 선택해 주세요.')
  if page=='desk':
   result=line('루미와 가위바위보 한 판!')
   choices=['가위','바위','보']
   def match(j):
    other=random.randrange(3);msg=['비겼어!','네가 이겼어!','루미 승!'][(j-other)%3]
    result.configure(text=f'나 {choices[j]}  ·  루미 {choices[other]}   {msg}');self.record('game');self.mood(0,0,1,1)
   row([(s,lambda j=j:match(j)) for j,s in enumerate(choices)])
   title=line('별 줍기   ·   15초 동안 별을 클릭해 봐!   최고 '+str(self.data['best']))
   arena=tk.Canvas(body,width=365,height=190,bg='#211b38',highlightthickness=0);arena.pack()
   def start():
    arena.delete('all');end=time.monotonic()+15;score=0;btn.configure(state='disabled')
    def star(e=None):
     nonlocal score
     if time.monotonic()>=end:return
     if e:score+=1
     arena.delete('all');arena.create_text(random.randrange(23,342),random.randrange(24,166),text='★',fill='#ffd47e',font=('Arial',27),tags='star')
     arena.tag_bind('star','<Button-1>',star)
    def countdown():
     left=end-time.monotonic()
     if left>0:
      title.configure(text=f'{math.ceil(left)}초   ·   별 {score}개');arena.after(100,countdown)
     else:
      self.data['best']=max(score,self.data['best']);self.record('game');self.mood(0,0,3,1)
      title.configure(text=f'별 {score}개   ·   최고 {self.data["best"]}개');arena.delete('all');btn.configure(state='normal')
    star();countdown()
   btn=self.g['button'](body,'별 줍기 시작',start);btn.pack(pady=4)
  row([('닫기',t.destroy)])
 def toggle_item(self,key,on):
  r=self.r
  if on:
   r.sizes[key]=(.98,.48) if key=='sofa' else (.45,.45)
   r.defaults[key]=(2.6,3.6) if key=='sofa' else (4.15,3.7)
   for a in self.people.values():
    if key not in a['bag']:a['bag'].append(key)
  else:
   for i,a in list(self.people.items()):
    if a['target']==key:self.idle(i,a['x'],a['z'])
    if key in a['bag']:a['bag'].remove(key)
   if self.request==key:self.request=None
   r.sizes.pop(key,None);r.defaults.pop(key,None)
  self.data[key]=on;r.last=None
