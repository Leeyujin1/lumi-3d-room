"""Companion activities, camera and extra room controls."""
import tkinter as tk
from tkinter import ttk
import time,math,random
from pathlib import Path
from PIL import Image,ImageTk,ImageOps
import daily,posebook,activity_time as timing,studio
from home import sprite
from functools import partial
BG='#30233e';INK='#fff3df';PINK='#ffc0d7'
D=Path(__file__).parent
MOMENTS={'groom':('서로 꾸며 주기','리본을 달아 줄게!',24),'nurse':('고양이의 간호','따끈한 차 한 잔 마실게.',45),'festival':('계절 놀이','오늘은 같이 놀자!',35)}
for key,(label,speech,seconds) in MOMENTS.items():
 daily.ACTIONS[key]=(label,speech)
 studio.EVENTS[key]=label;studio.TALK[key]=speech;timing.SECONDS[key]=seconds
studio.EVENTS['cursor']='마우스 따라가기'
GAMES=['연못 낚시','인형 뽑기','별빛 리듬']
PLACES=['정원','다락방','홈시어터']
def button(p,title,fn):
 b=tk.Button(p,text=title,command=fn,bg='#694662',fg=INK,activebackground='#995373',activeforeground='white',font=('Malgun Gothic',10,'bold'),bd=0,cursor='hand2',padx=11,pady=7)
 b.pack(side='left',expand=True,fill='x',padx=3);return b
def line(p,text='',size=10,color=INK):
 b=tk.Label(p,text=text,bg=BG,fg=color,font=('Malgun Gothic',size,'bold'),wraplength=550,justify='left')
 b.pack(anchor='w',pady=4);return b
def row(p):
 f=tk.Frame(p,bg=BG);f.pack(fill='x',pady=3);return f
class Life(daily.Daily):
 def __init__(self,r):
  super().__init__(r)
  self.more=self.ex.setdefault('more',{})
  for k,v in dict(seconds=0,traits=[0,0,0],letters=[],wins=[0,0,0],visits=[],patterns={},gold=False,awards=[],cold=False,follow=False,days={},auto_pjs=None).items():self.more.setdefault(k,v)
  self.last_more=0;self.next_more=0;self.next_cursor=0;self.next_auto=90
  self.moments={};self.icons={};self.mini=None
 def icon(self,n,h=58):
  if (n,h) not in self.icons:self.icons[n,h]=sprite(posebook.atlas(D/'play_icons.png',3,3)[n],h)
  return self.icons[n,h]
 def personality(self):
  t=self.more['traits']
  return '수줍은 새 친구' if sum(t)<3 else ['다정한 친구','장난꾸러기','호기심 많은 탐험가'][t.index(max(t))]
 def trait(self,n):
  self.more['traits'][n]+=1
 def pet(self,i):
  before=self.lastpet.get(i)
  super().pet(i)
  if self.lastpet.get(i)!=before:self.trait(0)
 def finishpair(self):
  k=self.pair
  if k in ('groom','nurse','comfort','hug'):self.trait(0)
  elif k in ('market','park','festival'):self.trait(2)
  else:self.trait(1)
  if k=='nurse':
   self.more['cold']=False;self.mood(-5,-55,12,4);self.say(self.lumi,'이제 한결 가벼워!')
  if k=='festival':self.award('계절의 친구')
  super().finishpair()
 def award(self,name):
  if name in self.more['awards']:return
  self.more['awards'].append(name);self.ex['bonus']+=5
  self.note('비밀 업적 · '+name);self.say(self.lumi,name+' 달성! +5 코인');self.savehome()
 def daily_pic(self,i,n,a,w):
  job=self.job(a)
  if job not in MOMENTS:return super().daily_pic(i,n,a,w)
  t=self.clock-a['since']
  idx=3 if job=='nurse' else self.season_frame() if job=='festival' else (0,1,2,1)[int(t/2)%4]
  if idx not in self.moments:self.moments[idx]=sprite(posebook.atlas(D/'moments.png',3,3)[idx],196)
  return self.moments[idx]
 def season_frame(self):
  return {'봄':6,'여름':7,'가을':8,'겨울':5 if time.localtime().tm_mon==12 else 4}.get(self.season(),4)
 def gift(self):
  day=studio.today();m=self.more
  if m['days'].get('gift')==day:return
  m['days']['gift']=day
  msg=random.choice(['네가 머리를 쓰다듬어 줄 때가 하루 중 제일 좋아.','우리 고양이가 네 자리를 따뜻하게 데워 뒀어.','오늘은 잠깐 쉬어 가도 좋아. 내가 옆에 있을게.'])
  m['letters'].insert(0,[day,msg,self.season_frame()]);self.ex['bonus']+=2
  self.say(self.lumi,'편지함에 선물을 넣었어!');self.note('루미의 선물 편지 · 2 코인');self.savehome()
 def service(self):
  m=self.more;now=self.clock
  m['seconds']+=min(1,max(0,now-self.last_more));self.last_more=now
  if now>=self.next_more:
   self.next_more=now+5
   if now>55:self.gift()
  if self.ex['routine'] and self.people[self.lumi]['state']=='idle' and self.clock>=self.people[self.lumi]['until']:self.routine(time.localtime().tm_hour,studio.today())
  super().service()
 def routine(self,h,day):
  m=self.more;d=m['days'];a=self.people[self.lumi]
  if self.pair or self.request or self.manual:return
  if 6<=h<22 and m['auto_pjs'] is not None:
   old=m['auto_pjs'];m['auto_pjs']=None
   if self.data['wear'] in (3,6):self.data['wear']=old if old in self.owned() else 0
   self.savehome()
  if not self.available(self.lumi) or a['state']!='idle':return
  if self.data['meters'][1]>=82 and d.get('cold')!=day:
   d['cold']=day;m['cold']=True;self.say(self.lumi,'에취… 고양이랑 잠깐 쉴게.')
  if m['cold']:
   if 'nurse' not in self.todo:self.todo.insert(0,'nurse')
   return
  period='night' if h>=22 or h<6 else 'morning' if h<11 else 'noon' if h<16 else 'evening'
  if d.get(period)!=day:
   d[period]=day
   if period=='night':
    suits=[w for w in (3,6) if w in self.owned()]
    if suits and m['auto_pjs'] is None:
     m['auto_pjs']=self.data['wear'];self.data['wear']=suits[0]
   key={'morning':'bath','night':'bed','noon':'mini','evening':'shelf'}[period]
   self.savehome()
   if key in self.r.sizes and key not in self.stored:self.plan_for(self.lumi,key);return
  if self.clock>=self.next_auto and not self.todo and not self.tasks:
   self.next_auto=self.clock+220
   if d.get('festival')!=day:d['festival']=day;self.todo.append('festival')
   else:self.todo.append({'다정한 친구':'groom','장난꾸러기':'jump','호기심 많은 탐험가':'park'}.get(self.personality(),'groom'))
 def cursor_walk(self,i):
  r=self.r;c=r.c
  u,v=c.winfo_pointerxy();u-=c.winfo_rootx();v-=c.winfo_rooty()
  if not (0<=u<c.winfo_width() and 0<=v<c.winfo_height()):return False
  pos=r.world(c.canvasx(u),c.canvasy(v))
  a=self.people[i]
  if not self.walkable(*pos) or math.dist((a['x'],a['z']),pos)<.7:return False
  path=self.route(a,pos)
  if not path:return False
  a.update(state='go',path=path,target='cursor',dist=0,until=self.clock+7,reroute=self.clock+.55)
  return True
 def plan(self,i):
  if self.more['follow'] and self.clock>=self.next_cursor and not (self.todo or self.request or self.manual or self.tasks) and self.cursor_walk(i):
   self.next_cursor=self.clock+60;return
  super().plan(i)
 def special(self,i,a,dt):
  if a['target']=='cursor':
   if self.clock>=a['until'] or not self.more['follow']:self.idle(i,a['x'],a['z']);return True
   if self.clock>=a['reroute']:
    until=a['until'];dist=a['dist'];self.cursor_walk(i);a.update(until=until,dist=dist,reroute=self.clock+.55)
  return super().special(i,a,dt)
 def arrival(self,i,a):
  if a['target']=='cursor':self.idle(i,a['x'],a['z']);return
  super().arrival(i,a)
 def menu(self,page='life',note=''):
  if page!='fridge':return super().menu(page,note)
  self.restock()
  t=self.panel('냉장고')
  self.fridge_open=True;self.r.last=None
  def shut(e):
   if e.widget==t:self.fridge_open=False;self.r.last=None
  t.bind('<Destroy>',shut)
  line(t,'냉장고  ·  오늘의 재료',15,PINK);line(t,note or '간식을 고르면 둘이 나눠 먹어요.')
  def feed(j):
   if self.data['food'][j]<=0:return self.menu('fridge','재료가 다 떨어졌어요.')
   self.data['food'][j]-=1;self.mood(-24,-3,5,1);self.record('snack')
   if 'fridge' in self.r.sizes:self.scatter('fridge',*self.r.pos('fridge'))
   self.menu('fridge','맛있게 먹었어요 ♥')
  for j,name in enumerate(('사과','우유','딸기 샌드위치')):
   f=row(t);f.configure(bg='#edeafa')
   tk.Label(f,image=self.icon(j),bg='#edeafa').pack(side='left',padx=20,pady=5)
   button(f,f"{name}    × {self.data['food'][j]}",partial(feed,j))
  f=row(t);button(f,'요리 만들기',lambda:self.menu('cook'));button(f,'주문',lambda:self.menu('chores'))
 def panel(self,name):
  if self.ui and self.ui.winfo_exists():self.ui.destroy()
  t=self.ui=self.g['panel'](name);t.configure(bg=BG,padx=18,pady=14)
  t.bind('<Escape>',lambda e:t.destroy())
  return t
 def hub(self,notice=''):
  t=self.panel('루미와 더 놀기');m=self.more
  line(t,'루미와 더 놀기',16,PINK)
  line(t,f"{self.personality()}  ·  함께한 시간 {int(m['seconds']//60)}분  ·  {self.coins()} 코인")
  line(t,notice or ('감기 기운이 있어요' if m['cold'] else '오늘의 컨디션  ·  '+('피곤해요' if self.data['meters'][1]>60 else '좋아요')),10,'#ffda9b')
  def run(k):
   t.destroy();self.queue_fun(k)
  def switch(key):
   m[key]=not m[key];self.savehome();self.hub()
  def mode(fn):
   t.destroy();fn()
  f=row(t)
  for key,title in [('groom','서로 꾸미기'),('nurse','간호와 휴식'),('festival',['눈사람','트리 꾸미기','벚꽃 놀이','물놀이','단풍 놀이'][self.season_frame()-4]),('comfort','화해하기')]:
   button(f,title,partial(run,key))
  f=row(t);button(f,'따라오기 '+('켜짐' if m['follow'] else '꺼짐'),lambda:switch('follow'))
  button(f,'냉장고',lambda:self.menu('fridge'));button(f,'선물 편지함',self.mail);button(f,'비밀 업적',self.badges)
  line(t,'공간과 놀이',11,PINK)
  for names,fn in [(PLACES,self.visit),(GAMES,self.game)]:
   f=row(t)
   for j,name in enumerate(names):button(f,name,partial(fn,j))
  f=row(t);button(f,'가구 색과 무늬',self.fabric)
  line(t,'화면과 카메라',11,PINK)
  f=row(t);cam=self.r.camera
  for label,fn in [('축소  −',lambda:cam.zoom(-1)),('확대  +',lambda:cam.zoom(1)),('루미 추적  F7',cam.track),('기본 시점',cam.reset)]:button(f,label,partial(mode,fn))
  f=row(t);button(f,'시네마  F8',lambda:mode(cam.cinema));button(f,'바탕화면 미니',lambda:mode(self.desktop))
  line(t,'Ctrl + 휠로 확대 · 축소    /    Esc로 시네마 종료',9)
 def mail(self,j=0):
  t=self.panel('선물 편지함');letters=self.more['letters']
  if not letters:line(t,'루미와 1분쯤 함께 보내면 첫 편지가 도착해요.')
  else:
   day,msg,frame=letters[j];line(t,day+'   ·   루미의 그림 편지   +2 코인',12,PINK)
   t.art=sprite(posebook.atlas(D/'moments.png',3,3)[frame],196)
   tk.Label(t,image=t.art,bg=BG).pack();line(t,msg)
   f=row(t)
   if j:button(f,'새 편지',lambda:self.mail(j-1))
   if j+1<len(letters):button(f,'이전 편지',lambda:self.mail(j+1))
  button(row(t),'돌아가기',self.hub)
 def badges(self):
  t=self.panel('비밀 업적');m=self.more
  line(t,'숨은 기록',16,PINK)
  for title,hint in [('계절의 친구','제철에만 할 수 있는 놀이'),('세 곳의 열쇠','새 공간 세 곳을 모두 찾아가 보기'),('별빛 챔피언','세 가지 미니게임에서 한 번씩 승리하기')]:
   line(t,'★ '+title+'   +5 코인' if title in m['awards'] else '？   '+hint)
  line(t,'  ·  '.join(f'{s} {v}승' for s,v in zip(GAMES,m['wins'])))
  if '별빛 챔피언' in m['awards']:
   def toggle():
    m['gold']=not m['gold'];self.savehome();self.badges()
   button(row(t),'한정 황금빛 의상 '+('벗기' if m['gold'] else '입기'),toggle)
  else:line(t,'별빛 챔피언 보상   ·   황금빛 의상 색상',10,PINK)
  button(row(t),'돌아가기',self.hub)
 def fabric(self):
  t=self.panel('가구 공방');line(t,'배치한 가구의 색과 무늬',14,PINK)
  names={**studio.EVENTS,'desk':'컴퓨터 책상','table':'협탁','mini':'미니 책상','pot':'화분','rack':'행거','shelf':'책장','bed':'침대','fridge':'냉장고','sofa':'소파'}
  keys=[k for k in self.r.sizes if k not in ('bath','wash','kitchen','lounge')]
  if not keys:line(t,'먼저 가구를 꺼내 주세요.');return
  select=ttk.Combobox(t,state='readonly',values=[names.get(k,k) for k in keys]);select.pack(fill='x',pady=9);select.current(0)
  def change(field,j):
   k=keys[select.current()]
   if field=='colors':self.ex['colors'][k]=j
   else:self.more['patterns'][k]=j
   self.r.last=None;self.savehome();refresh()
  def refresh(*_):
   k=keys[select.current()]
   status.configure(text='현재  ·  '+colors[self.ex['colors'].get(k,0)]+'   '+patterns[self.more['patterns'].get(k,0)])
  colors=['테마 기본','민트','라일락','장미'];patterns=['무지','줄무늬','체크']
  status=line(t);select.bind('<<ComboboxSelected>>',refresh);refresh()
  for field,labels in [('colors',colors),('patterns',patterns)]:
   f=row(t)
   for j,s in enumerate(labels):button(f,s,partial(change,field,j))
  button(row(t),'완료',t.destroy)
 def visit(self,j):
  t=self.panel(PLACES[j]);m=self.more
  if j not in m['visits']:m['visits'].append(j);self.savehome()
  if len(m['visits'])==3:self.award('세 곳의 열쇠')
  with Image.open(D/'places.png') as im:
   h=im.height//3;t.bg=ImageTk.PhotoImage(im.crop((0,j*h+4,im.width,(j+1)*h-4)).resize((810,270),Image.Resampling.LANCZOS))
  c=tk.Canvas(t,width=810,height=270,highlightthickness=0);c.pack();c.create_image(0,0,image=t.bg,anchor='nw')
  objs=[c.create_image(0,0,anchor='s') for _ in range(2)]
  state=line(t,['연못을 눌러 낚시를 시작해요.','왼쪽 보물 상자를 열어 보세요.','스크린을 누르면 짧은 그림극를 상영해요.'][j],11,PINK)
  start=time.monotonic();screen=c.create_image(405,78);t.movie=[]
  def story():
   t.movie=[self.icon(n,100) for n in (3,4,5,6,7,8)]
   state.configure(text='상영 중  ·  연못에서 만난 친구들')
  def chest():
   if m['days'].get('chest')==studio.today():state.configure(text='오늘의 보물은 이미 찾았어요.');return
   self.ex['bonus']+=3;m['days']['chest']=studio.today();self.savehome();state.configure(text='보물 상자에서 3코인을 찾았어요!')
  action=[lambda:self.game(0),chest,story][j]
  c.bind('<Button-1>',lambda e:action() if (e.x>550 if j==0 else e.x<235 if j==1 else 220<e.x<590) else None)
  f=row(t);button(f,['연못 낚시','보물 찾기','그림극 상영'][j],action);button(f,'방으로',t.destroy)
  def tick():
   sec=time.monotonic()-start
   if t.movie:c.itemconfigure(screen,image=t.movie[int(sec/3)%len(t.movie)])
   for n,obj in enumerate(objs):
    x=(310+100*n)+(0 if j==2 else 90*math.sin(sec*.52))
    c.coords(obj,x,238);c.itemconfigure(obj,image=self.walk_sprite(n,sec,math.cos(sec*.52)>0,j==2))
   t.after(100,tick)
  tick()
 def walk_sprite(self,n,sec,right,still=False):
  i=(self.lumi,self.cat)[n];name=self.g['items'][i];a=self.people[i]
  w=self.data['wear'];face=1 if right else -1
  if w:
   pose=dict(a,state='idle' if still else 'walk',target='',dist=sec*2,face=face,hover=False)
   pic=self.outfit(i,name,pose,w,0,0)
   if pic:return pic
  return self.g['pictures'][name] if still else self.g['pose'](name,0,0,int(sec*16)%16,face)
 def game(self,j):
  t=self.panel(GAMES[j]);line(t,GAMES[j]+'     ·     승리하면 2코인',14,PINK)
  c=tk.Canvas(t,width=510,height=200,bg='#251e36',highlightthickness=0);c.pack()
  info=line(t,['물고기가 보이면 스페이스로 낚아채세요.','인형 위에서 스페이스를 눌러 집게를 내려요.','별이 중앙의 선을 지날 때 스페이스! 8회 중 5회 성공하세요.'][j])
  start=time.monotonic();bite=random.uniform(1.5,4);target=random.randint(96,414)
  done=False;hits=set();prize=random.choice([7,8]);fish=random.choice([4,5])
  if j==0:obj=c.create_image(200,100,image=self.icon(3,140));catch=c.create_image(330,140)
  elif j==1:obj=c.create_image(55,54,image=self.icon(6,92));c.create_image(target,157,image=self.icon(prize,72))
  else:
   c.create_text(255,98,text='│',font=('Arial',46),fill=PINK)
   obj=c.create_text(0,100,text='★',font=('Arial',28),fill='#ffcb72')
  def finish(win):
   nonlocal done
   if done:return
   done=True
   if win:
    self.more['wins'][j]+=1;self.ex['bonus']+=2;self.trait(1)
    if j==1:
     name='리본 곰' if prize==7 else '보라 토끼'
     if name not in self.day['prizes']:self.day['prizes'].append(name)
    if min(self.more['wins']):self.award('별빛 챔피언')
    self.mood(0,0,4,1)
   info.configure(text=(f'{len(hits)} / 8   ' if j==2 else '')+('성공!  +2 코인' if win else '아쉬워요. 한 번 더 도전해 볼까요?'))
   play.configure(text='다시 시작')
  def act(e=None):
   sec=time.monotonic()-start
   if done:self.game(j)
   elif j==0:finish(bite<=sec<=bite+1.15)
   elif j==1:
    x=c.coords(obj)[0];c.coords(obj,x,113);finish(abs(x-target)<35)
   else:
    beat=int(sec/.8)
    if beat<8 and abs(sec/.8-beat-.5)<.18:hits.add(beat)
    info.configure(text=f'성공 {len(hits)}회   ·   목표 5회')
   return 'break'
  def tick():
   if done:return
   sec=time.monotonic()-start
   if j==0:
    if sec>=bite:c.itemconfigure(catch,image=self.icon(fish,76))
    if sec>bite+1.15:finish(False)
   elif j==1:c.coords(obj,255+205*math.sin(sec*2.3),54)
   else:
    c.coords(obj,510*((sec/.8)%1),100)
    if sec>=6.4:finish(len(hits)>=5)
   if not done:t.after(24,tick)
  f=row(t);play=button(f,['낚기','집기','박자 맞추기'][j],act);button(f,'돌아가기',self.hub)
  c.bind('<Button-1>',act);t.bind('<space>',act);t.after(80,c.focus_set);tick()
 def desktop(self):
  if self.mini and self.mini.winfo_exists():return
  root=self.g['root'];t=self.mini=tk.Toplevel(root)
  t.overrideredirect(True);t.attributes('-topmost',True);t.attributes('-transparentcolor','#010203')
  sw,sh=root.winfo_screenwidth(),root.winfo_screenheight()
  c=tk.Canvas(t,width=sw,height=230,bg='#010203',highlightthickness=0);c.pack()
  t.geometry(f'+0+{sh-285}');root.withdraw()
  objs=[c.create_image(0,0,anchor='s') for n in range(2)]
  def back(e=None):
   t.destroy();self.mini=None;root.deiconify();root.lift();self.last=time.monotonic()
  t.bind('<Button-3>',back);t.bind('<Double-Button-1>',back);t.bind('<Escape>',back);t.protocol('WM_DELETE_WINDOW',back)
  drag=[]
  def grab(e):drag[:]=[e.y_root-t.winfo_y()]
  def move(e):
   if drag:t.geometry('+0+'+str(max(0,min(sh-230,e.y_root-drag[0]))))
  c.bind('<Button-1>',grab);c.bind('<B1-Motion>',move)
  start=time.monotonic()
  def tick():
   sec=time.monotonic()-start
   for n,obj in enumerate(objs):
    s=sec+n*2;cycle=s%24
    walk=(int(s/24)*12+min(12,cycle))*68
    limit=max(1,sw-380);d=walk%(2*limit)
    c.coords(obj,100+n*175+min(d,2*limit-d),218)
    c.itemconfigure(obj,image=self.walk_sprite(n,s,d<limit,cycle>=12))
   t.after(90,tick)
  tick()

class Camera:
 def __init__(self,g):
  self.g=g;self.r=r=g['room'];r.camera=self
  self.root=g['root'];self.level=0;self.follow=False;self.cine=False
  self.width=r.W;self.height=r.H;self.last=(-1,-1)
  self.saved=[]
  self.root.bind('<F7>',lambda e:self.track())
  self.root.bind('<F8>',lambda e:self.cinema())
  self.root.bind('<Escape>',lambda e:self.cinema() if self.cine else g['set_screen'](False))
  r.c.bind('<Control-MouseWheel>',lambda e:self.zoom(1 if e.delta>0 else -1))
  self.root.bind('<Control-equal>',lambda e:self.zoom(1))
  self.root.bind('<Control-minus>',lambda e:self.zoom(-1))
  for event,callback in [('<Button-1>',r.press),('<B1-Motion>',r.motion),('<ButtonRelease-1>',r.release),('<Button-3>',r.rotate)]:
   r.c.bind(event,lambda e,fn=callback:fn(self.translate(e)))
  r.c.bind('<Motion>',self.motion)
 def translate(self,e):
  e.x=round(self.r.c.canvasx(e.x));e.y=round(self.r.c.canvasy(e.y));return e
 def motion(self,e):
  self.translate(e);self.r.door_hover(e);self.r.life.rub(e)
 def resize(self,w,h):
  if min(w,h)<160:return
  self.width=w;self.height=h;r=self.r
  factor=min((1,1.2,1.45,1.8,2.1)[self.level],max(1,math.sqrt(5200000/(w*h))))
  W,H=round(w*factor),round(h*factor)
  r.c.configure(scrollregion=(0,0,W,H))
  r.resize_view(W,H)
  r.c.place_configure(width=w,height=h)
  r.home.place_configure(y=h-35);r.tip.place_configure(y=h-28)
  self.center(True)
 def center(self,snap=False):
  r=self.r
  if r.hold or not self.level and not snap:return
  x,y=r.W/2,r.H/2
  if self.follow and not r.life.scene and r.life.lumi in r.bounds:
   l,t,u,b=r.bounds[r.life.lumi];x,y=(l+u)/2,(t+b)/2
  for v,span,whole,cur,move in [(x,self.width,r.W,r.c.canvasx(0),r.c.xview_moveto),(y,self.height,r.H,r.c.canvasy(0),r.c.yview_moveto)]:
   aim=max(0,min(whole-span,v-span/2))
   if snap or abs(aim-cur)>2:move((aim if snap else .78*cur+.22*aim)/whole)
 def zoom(self,step):
  if self.r.hold:return
  self.level=max(0,min(4,self.level+step))
  if not self.level:self.follow=False
  self.resize(self.width,self.height)
 def track(self):
  self.follow=not self.follow
  if self.follow and not self.level:self.zoom(2)
  self.center(True)
  self.r.life.say(self.r.life.lumi,'나를 따라와!' if self.follow else '카메라 고정!')
 def reset(self):
  self.follow=False;self.level=0;self.resize(self.width,self.height);self.r.reset()
 def cinema(self):
  if self.r.hold:return
  g=self.g;r=self.r
  self.cine=not self.cine
  if self.cine:
   self.was_full=g['fullscreen']
   g['set_screen'](True)
   widgets=[g['head'],r.timers,g['growth_bar'],g['row']]
   self.packs=[(w,w.pack_info()) for w in widgets]
   for w in widgets:w.pack_forget()
   self.saved=[(w,w.place_info()) for w in r.c.winfo_children() if w.winfo_manager()=='place']
   for w,_ in self.saved:w.place_forget()
  else:
   for w,opt in self.packs:
    if w==g['head']:opt['before']=g['scene']
    w.pack(**opt)
   for w,opt in self.saved:w.place(**opt)
   g['set_screen'](self.was_full)
  r.life.ui_clock=0;r.life.lastfx=-10

