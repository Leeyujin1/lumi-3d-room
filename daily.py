import activity_time as timing
"""Shared household activities and their persistent outcomes."""
import math,time,random
from PIL import Image,ImageDraw,ImageTk,ImageFont
from studio import Studio,EVENTS,TALK
import furnish
from home import TASKS
from datetime import datetime,timezone,timedelta

ACTIONS={
 'welcome':('마중 나가기','어서 와! 보고 싶었어!'),
 'park':('공원 산책','산책하고 올게!'),'market':('장보기','과일을 사 올게!'),
 'feast':('배달 음식 나눠 먹기','같이 먹으니 더 맛있다!'),
 'sketch':('바닥에 그림 그리기','무지개를 그려 볼까?'),
 'board':('주사위 보드게임','먼저 도착하면 승리!'),
 'cards':('카드 대결','하나, 둘, 뒤집어!'),
 'prank':('고양이의 장난','앗, 내 컵!'),
 'comfort':('서로 위로하기','괜찮아, 내가 옆에 있어.'),
 'jump':('신나게 뛰기','같이 뛰자!'),
 'promise':('단짝 하트','언제나 네 편이야 ♥'),
 'sulk':('토라지기','흥… 조금 서운해.'),
 'envy':('질투하기','나도 쓰다듬어 줘!')}
for key,(title,speech) in ACTIONS.items():
 EVENTS[key]=title;TALK[key]=speech;TASKS[key]=title+'를 함께 즐겼다.' if key in ('cards','board') else '둘이 함께한 순간 · '+title
TALK.update(dishes='뽀득뽀득, 거품이 가득해!',pickup='주문한 음식이 왔어!')
EVENTS.update(dishes='설거지',pickup='음식 받기')
TALK.update(tv='이번엔 내 차례!',claw='잡았다… 조심조심!',tree='반짝이는 별도 달자!')
class Daily(Studio):
 def __init__(self,r):
  super().__init__(r)
  self.day=self.ex.setdefault('daily',{})
  for k,v in dict(auto_food=True,auto_trip=True,order='',arrival=0,plates=0,plant=0,fruit=0,ornaments=0,prizes=[],curtain=False,trips=0,wins=[0,0],drawings=0).items():self.day.setdefault(k,v)
  self.trip_due=random.randint(42,70);self.food_due=random.randint(85,125)
  self.nextfun=36;self.greeting=True;self.todo=[];self.scene=None;self.rounds=[];self.nextwater=0;self.petted=[]
  self.fx=r.c.create_image(0,0,anchor='nw',state='hidden')
  self.fxpic=None;self.lastfx=-1;self.emote='';self.emote_end=0
 def order_food(self,food,automatic=False):
  if self.day['order']:return '배달 음식을 먼저 먹어 주세요.'
  if not automatic:
   if self.coins()<3:return '3코인이 필요해요.'
   self.data['spent']+=3
   if not self.g['moving']:self.g['toggle_motion']()
  self.food_due=self.clock+random.randint(240,390)
  self.day.update(order=food,arrival=time.time()+timing.FOOD)
  self.note(food+' 주문');self.savehome()
  return food+' 주문 완료! 약 45초 뒤 도착해요.'
 def queue_fun(self,key):
  if key=='dishes' and 'kitchen' in self.stored:return '주방 조리대를 먼저 꺼내 주세요.'
  if key=='dishes' and not self.day['plates']:return '설거지가 모두 끝났어요.'
  if key=='promise' and self.data['meters'][3]<60:return '친밀도 60부터 함께 할 수 있어요.'
  for a in self.people.values():
   if a['state']=='idle':a['until']=self.clock
  if key not in self.todo:self.todo.append(key)
  self.greeting=False
  if not self.g['moving']:self.g['toggle_motion']()
  self.say(self.lumi,'곧 시작할게!')
  return ''
 def pet(self,i):
  prev=self.lastpet.get(i)
  super().pet(i)
  if prev!=self.lastpet.get(i):
   self.petted=(self.petted+[i])[-3:]
   if self.petted==[i]*3:
    self.petted=[];other=self.cat if i==self.lumi else self.lumi
    self.say(other,TALK['envy']);self.emote='envy';self.emote_end=self.clock+5
    if not self.pair and self.ex['routine']:self.todo.append('comfort')
 def complete(self,key):
  if key=='cook' and self.cooking is not None:self.day['plates']+=2
  super().complete(key)
 def use(self,i,key):
  super().use(i,key)
  d=self.day
  if key=='pot' and self.clock>=self.nextwater:
   self.nextwater=self.clock+10
   d['plant']=min(4,d['plant']+1)
   if d['plant']==4:
    d['fruit']+=1;self.data['food'][0]+=1
    self.say(i,'열매가 익었어! 냉장고에 넣었어.')
   elif d['plant']==3:self.say(i,'꽃이 피었어!')
   self.r.last=None;self.savehome()
  if key in ('claw','tv','tree'):
   if not self.sharing(key):
    self.prize=random.choice(['딸기 곰','별 토끼','구름 고양이','복숭아 병아리'])
    self.score=random.randrange(2)
   self.people[i]['until']=self.clock+timing.SECONDS[key]
   if self.sharing(key):
    for b in self.people.values():b['until']=self.clock+timing.SECONDS[key]
 def join(self,kind):
  if kind not in ('park','market','welcome'):return super().join(kind)
  points=sorted(self.free,key=lambda p:math.dist(p,(0,12)))
  goals=[]
  for i in (self.lumi,self.cat):
   for u,v in points:
    q=(u/3,v/3)
    if goals and math.dist(q,goals[0])<1.35:continue
    if self.path_to(i,q):goals.append(q);break
  if len(goals)!=2:return False
  self.pair=kind
  for i,q in zip((self.lumi,self.cat),goals):self.send(i,q,'meet',0)
  return True
 def schedule(self):
  if self.pair or self.request or self.manual or not self.free:return super().schedule()
  d=self.day
  if self.greeting and self.clock>.4:
   self.greeting=False
   if self.ex['routine'] and not self.tasks:self.todo.insert(0,'welcome')
  def pending(job):return job in self.todo or any(a['target']==job for a in self.people.values())
  if d['order'] and d['arrival']<=time.time():
   job='feast' if d['arrival']==0 else 'pickup'
   if not pending(job):self.todo.insert(0,job)
  if self.ex['routine'] and not self.todo and not self.tasks and not d['order'] and self.cooking is None:
   if d['auto_food'] and self.clock>=self.food_due:
    food=random.choice(('피자','치킨'))
    self.order_food(food,True);self.say(self.lumi,food+' 시켰어! 같이 먹자.')
   elif d['auto_trip'] and self.clock>=self.trip_due:
    self.todo.append('market' if min(self.data['food'])<2 else random.choice(('market','park')))
    self.trip_due=self.clock+random.randint(150,270)
  if not self.todo and not self.tasks and not d['order'] and self.ex['routine'] and self.clock>=self.nextfun:
   choices=['sketch','board','cards','prank','jump','sulk','comfort']
   if self.data['meters'][3]>=60:choices+=['promise']
   self.todo.append('dishes' if d['plates'] and 'kitchen' not in self.stored else random.choice(choices))
   self.nextfun=self.clock+random.randint(46,82)
  if self.todo:
   job=self.todo[0]
   if job=='dishes' and not d['plates']:self.todo.pop(0);return
   if job in ('pickup','dishes'):
    if any(a['target']==job for a in self.people.values()):return
    point=(-2.6,4.1) if job=='pickup' else (-6.86,-1.02)
    for i in self.people:
     if not self.available(i):continue
     dest=min(self.free,key=lambda q:math.dist(point,(q[0]/3,q[1]/3)))
     if self.send(i,(dest[0]/3,dest[1]/3),job,3 if job=='pickup' else 7):
      self.todo.pop(0);return
   elif all(self.available(i) for i in self.people):
    if self.join(job):self.todo.pop(0);return
    self.say(self.lumi,'같이 놀 자리가 필요해!');self.todo.pop(0)
   return
  super().schedule()
 def plan(self,i):
  if self.todo and not self.manual and not self.request:return
  super().plan(i)
 def arrival(self,i,a):
  super().arrival(i,a)
  if a['state']=='pair' and self.pair in ACTIONS:
   kind=self.pair
   for b in self.people.values():b['until']=self.clock+timing.SECONDS[kind]
   self.rounds=[random.sample(range(1,7),2) for _ in range(5)]
   self.ex['plays']+=1
   if self.data['meters'][3]>=60:self.say(self.cat,'우리 단짝이잖아 ♥')
 def finishpair(self):
  k=self.pair;d=self.day
  if k=='feast':
   d.update(order='',arrival=0,plates=d['plates']+2);self.mood(-35,0,8,2)
  if k in ('market','park'):
   self.trip_due=self.clock+random.randint(150,270)
   d['trips']+=1
   if k=='market':self.data['food']=[x+1 for x in self.data['food']]
   self.say(self.lumi,'장 봐 왔어!' if k=='market' else '바람이 시원했어!');self.mood(-2,2,6,2)
  if k=='prank':
   a=self.people[self.cat];self.scatter('fridge',a['x'],a['z']);self.manual=bool(self.mess);self.nextclean=self.clock
   if self.mess:
    self.mess.insert(0,self.mess.pop())
  if k=='sketch':
   d['drawings']+=1;a=self.people[self.lumi];self.scatter('sticker',a['x'],a['z'])
  if k in ('board','cards'):
   score=self.scores(k,5);winner=int(score[1]>score[0])
   if score[0]!=score[1]:d['wins'][winner]+=1
   result='무승부!' if score[0]==score[1] else ('고양이' if winner else '루미')+' 승리!'
   self.say(self.lumi,result);self.note(EVENTS[k]+' · '+result)
  if k in ('sulk','envy'):self.todo.insert(0,'comfort')
  if k=='comfort':self.mood(0,-3,12,3)
  if k in ACTIONS:self.savehome()
  super().finishpair()
  if k=='prank' and self.mess:self.send(self.lumi,self.mess[0][:2],'clean',2.7,self.mess[0])
 def scores(self,k,count):
  return [sum(row[j] if k=='board' else int(row[j]>row[1-j]) for row in self.rounds[:count]) for j in (0,1)]
 def special(self,i,a,dt):
  k=a['target']
  if a['state']=='go' and self.pair=='welcome':dt*=1.55
  if a['state']=='doing' and k in ('pickup','dishes') and self.clock>=a['until']:
   if k=='pickup':self.day['arrival']=0;self.say(i,'다 같이 먹자!')
   else:self.day['plates']=0;self.ex['chores']+=1;self.say(i,'그릇이 반짝반짝!')
   self.note(EVENTS[k]);self.savehome()
  if a['state']=='use' and self.clock>=a['until'] and k in ('tv','tree','claw'):
   if not self.sharing(k):
    if k=='tree':self.day['ornaments']=min(12,self.day['ornaments']+3);self.r.last=None
    if k=='claw':
     if self.prize not in self.day['prizes']:self.day['prizes'].append(self.prize)
     self.say(i,self.prize+' 뽑았다!')
    if k=='tv':self.say(i,('루미' if not self.score else '고양이')+' 최고 점수!' if self.sharing(k) else '스테이지 클리어!')
    self.savehome()
  return super().special(i,a,dt)
 def draw(self,i):
  pic,u,v,key=super().draw(i);a=self.people[i]
  t=self.clock-a.get('since',self.clock)
  if a['state']=='use' and key=='bed':
   v-=self.r.k*.09*abs(math.sin(t*3)) if 5<t%22<8 or 12<t%22<15 else 0
   u+=self.r.k*.14*math.sin(t*3) if 5<t%22<8 or 12<t%22<15 else 0
  if a['state']=='pair' and self.pair in ACTIONS:
   if self.pair in ('welcome','jump','promise'):v-=self.r.k*.35*abs(math.sin(t*5))
   if self.pair in ('sulk','envy'):u+=(-1 if i==self.lumi else 1)*min(t,1)*14
   if self.pair=='comfort':u+=(1 if i==self.lumi else -1)*min(12,max(0,t*6))
  return pic,u,v,key
 def specialpic(self,i,a,n):
  if self.job(a):return self.daily_pic(i,n,a,self.data['wear'])
  return super().specialpic(i,a,n)
 def job(self,a):
  if a['state']=='pair' and self.pair in ACTIONS:return self.pair
  if a['state']=='doing' and a['target'] in ('pickup','dishes'):return a['target']
 def daily_pic(self,i,n,a,w):
  job=self.job(a);t=self.clock-a['since'];cat=n=='kitty'
  if job in ('park','market'):
   if w:return super().outfit(i,n,dict(a,state='walk',dist=t*2,face=1),w,a['x'],a['z'])
   return self.g['pose'](n,0,0,int(t*15)%16,1)
  if job in ('board','cards','sketch','feast','prank','pickup','dishes'):
   key='bath' if job=='dishes' else 'fridge' if job=='feast' else 'table' if job=='pickup' else 'mini'
   if w:
    if key=='table' and key not in self.r.sizes:key='rack'
    pic=super().outfit(i,n,dict(a,state='use',target=key),w,a['x'],a['z'])
    if pic:return pic
   if key=='mini':return self.g['activity_frame'](n,'desk',self.clock)
   return self.art[n,'rack' if key=='table' else key][int(t*1.8)%2]
  return self.frame(w,int(cat),0) if w>=3 else self.clothes[w-1+2*cat] if w else self.g['pictures'][n]
 def outfit(self,i,n,a,wear,x,z):
  if self.job(a):return self.daily_pic(i,n,a,wear)
  if a['state']=='use' and a['target'] in ('tv','claw','tree'):
   if not wear:return None
   key={'tv':'mini','claw':'rack','tree':'rack'}[a['target']]
   dx,dz=self.r.pos(a['target']);px,pz=self.r.pos(key)
   return super().outfit(i,n,dict(a,target=key),wear,x-dx+px,z-dz+pz)
  return super().outfit(i,n,a,wear,x,z)
 def overlay(self):
  r=self.r;c=r.c;d=self.day
  if self.fxpic is not None:c.tag_raise(self.fx)
  outing=self.pair in ('park','market') and all(a['state']=='pair' for a in self.people.values())
  if self.clock-self.lastfx<.10 and outing==self.scene and self.clock>=self.lastfx:
   if outing:
    for obj in r.ids.values():c.itemconfigure(obj,state='hidden')
   return super().overlay()
  self.scene=outing
  self.lastfx=self.clock
  # Reuse the backing surface and clear only the previously painted region.
  if getattr(self,'fx_size',None)!=(r.W,r.H):
   self.fx_size=(r.W,r.H);self.fx_surface=Image.new('RGBA',self.fx_size);self.fx_bounds=None
  im=self.fx_surface
  if self.fx_bounds:im.paste((0,0,0,0),self.fx_bounds)
  pen=ImageDraw.Draw(im)
  def prop(index,x,y,width):
   if not hasattr(self,'prop_tiles'):
    import posebook
    self.prop_tiles=posebook.atlas(self.directory/'action_props.png',4,4)
    self.prop_sizes={}
   w=max(10,round(width*r.k/42))
   if (index,w) not in self.prop_sizes:
    tile=self.prop_tiles[index]
    self.prop_sizes[index,w]=tile.resize((w,round(w*tile.height/tile.width)),Image.Resampling.LANCZOS)
   tile=self.prop_sizes[index,w]
   im.alpha_composite(tile,(round(x-tile.width/2),round(y-tile.height/2)))
  def text(x,y,s):
   pen.text((x,y),s,font=font(),anchor='mm',fill='#fff3db',stroke_width=2,stroke_fill='#532e4e')
  outside(self,pen)
  if self.ex['parcel']=='arrived':
   x,y=r.project(-2.6,4.1,.2);prop(4,x,y,30);text(x,y-25,'택배')
  if d['order'] and 0<d['arrival']<=time.time():
   x,y=r.project(-2.6,4.1,.15);prop(8 if d['order']=='피자' else 9,x,y,33);text(x,y-25,d['order'])
  if d['plates'] and 'kitchen' not in self.stored and not any(self.job(a)=='dishes' for a in self.people.values()):
   x,y=r.project(-6.85,-1.94,1.55);prop(14,x,y,24)
  actors={}
  for i,a in self.people.items():
   if i not in r.bounds:continue
   l,top,right,b=r.bounds[i];x=(l+right)/2;actors[i]=(x,b)
   t=self.clock-a.get('since',self.clock);job=self.job(a);k=a['target']
   if getattr(self,'music_on',False) and self.g['moving'] and a['state']=='idle' and not a.get('hover'):
    text(x+18,top-6-7*abs(math.sin(self.clock*3)),'♫')
   unit=r.k/102
   hands=b-unit*(48 if i==self.cat else 75)
   if job=='dishes':
    frame=3 if a['until']-self.clock<1.5 else (0,1,2,1)[int(t*3)%4]
    prop(frame,x,hands,20 if i==self.cat else 24)
   elif job=='pickup' or (a['state']=='doing' and k=='parcel'):prop(4,x,hands,24)
   elif a['state']=='doing' and k=='cook' and self.data['wear'] in (1,2):prop(6,x,hands,24)
   elif a['state']=='pair' and self.pair=='pillow' and not self.data['wear']:
    prop(5,x+(1 if i==self.lumi else -1)*(12+12*math.sin(t*6)),hands,30)
   elif a['state']=='use' and k=='tv':prop(7,x,hands,21)
   elif a['state']=='use' and k=='bed':text(x+16,top-5+math.sin(t*2)*3,'Z z')
   if self.emote_end>self.clock and not self.pair and not a.get('hover'):text(x,top-5,'…' if i==self.cat else '?!')
  k=self.pair
  if k in ACTIONS and len(actors)==2 and all(a['state']=='pair' for a in self.people.values()):
   t=self.clock-self.people[self.lumi]['since']
   x,y=actors[self.lumi];u,v=actors[self.cat];mx=(x+u)/2;my=max(y,v)+6
   if k in ('park','market'):self.excursion(im,pen,k,t)
   elif k in ('envy','sulk'):
    for xx,yy in actors.values():text(xx,yy-61,'흥!' if k=='sulk' else '나도!')
   elif k=='prank':prop(11,u-18*min(1,t/3),v-8,26)
   elif k=='feast':prop(8 if d['order']=='피자' else 9,mx,my,48)
   elif k=='sketch':prop(10,mx,my,56)
   elif k in ('board','cards'):
    count=min(5,1+int(t*5/timing.SECONDS[k]))
    prop(12 if k=='board' else 13,mx,my,55)
    text(mx,my+29,'루미 %d  ·  고양이 %d'%tuple(self.scores(k,count)))
  # Keep transparent pixels outside the effect off the Tk display list.
  bounds=self.fx_bounds=im.getbbox()
  if bounds:
   self.fxpic=ImageTk.PhotoImage(im.crop(bounds))
   c.coords(self.fx,*bounds[:2]);c.itemconfigure(self.fx,image=self.fxpic,state='normal');c.tag_raise(self.fx)
  elif self.fxpic is not None:
   c.itemconfigure(self.fx,image='',state='hidden');self.fxpic=None
  super().overlay()
  if outing:c.tag_raise(self.fx)
 def excursion(self,im,pen,k,t):
  r=self.r
  x,y=r.W//2,r.H//2
  if not hasattr(self,'landscapes'):
   with Image.open(self.directory/'outing.png') as src:
    self.landscapes=[src.crop((0,j*src.height//2+4,src.width,(j+1)*src.height//2-4)).convert('RGBA').resize((610,300),Image.Resampling.LANCZOS) for j in (0,1)]
  pen.rounded_rectangle((x-251,y-160,x+251,y+190),18,fill='#fff2d9',outline='#743e5a',width=3)
  progress=min(1,t/timing.SECONDS[k])
  offset=int(progress*130)
  im.alpha_composite(self.landscapes[int(k=='market')].crop((offset,0,offset+480,300)),(x-240,y-150))
  for j,i in enumerate((self.lumi,self.cat)):
   name=r.c.itemcget(r.ids[i],'image')
   pic=next((v for v in r.images.values() if str(v)==name),None)
   if pic:
    raw=ImageTk.getimage(pic);h=102 if not j else 76
    raw=raw.resize((round(raw.width*h/raw.height),h),Image.Resampling.LANCZOS)
    cx=x-153+round(progress*216)+j*86
    pen.ellipse((cx-25,y+113,cx+25,y+125),fill='#bd8278')
    im.alpha_composite(raw,(cx-raw.width//2,y+119-raw.height-round(3*abs(math.sin(t*9)))))
   r.c.itemconfigure(r.ids[i],state='hidden')
  pen.text((x,y+166),EVENTS[k]+'   ·   '+timing.stamp(timing.SECONDS[k]-t)+' 후 귀가',fill='#69344c',anchor='mm',font=font())
 def menu(self,page='life',note=''):
  if page!='daily':return super().menu(page,note)
  if self.ui and self.ui.winfo_exists():self.ui.destroy()
  t=self.g['panel']('둘의 하루');self.ui=t;t.configure(bg='#34233e')
  d=self.day
  def label(s,col='#ffde9a'):
   import tkinter as tk
   tk.Label(t,text=s,fg=col,bg='#34233e',font=('Malgun Gothic',10,'bold'),pady=5).pack()
  def row(*items):
   import tkinter as tk
   f=tk.Frame(t,bg='#34233e');f.pack(fill='x',padx=16,pady=3)
   for title,fn in items:self.g['button'](f,title,fn).pack(side='left',expand=True,fill='x',padx=2)
  def run(k):
   msg=self.queue_fun(k)
   if msg:self.menu('daily',msg)
   else:t.destroy()
  def cmd(title,k):return title,lambda:run(k)
  def curtains():
   d['curtain']=not d['curtain'];self.r.last=None;self.savehome();self.menu('daily')
  def go(k):
   if k not in self.r.sizes:return self.menu('daily','가구 상점에서 먼저 배치해 주세요.')
   t.destroy();self.invite(k)
  def reset():
   d['ornaments']=0;self.r.last=None;self.savehome();self.menu('daily')
  label('둘의 하루   ·   친밀도 %d   ·   %d 코인'%(self.data['meters'][3],self.coins()))
  if note:label(note,'#a8edd5')
  label('식사와 외출   ·   '+(d['order']+' 배달 중' if d['order'] else '배달 3코인')+'   ·   그릇 %d개'%d['plates'])
  row(*[(s+' 주문',lambda s=s:self.menu('daily',self.order_food(s))) for s in ('피자','치킨')],cmd('설거지','dishes'))
  row(cmd('공원 산책','park'),cmd('장보기','market'),('화분 돌보기',lambda:go('pot')))
  label('열매 %d개   ·   그림 %d장   ·   외출 %d회'%(d['fruit'],d['drawings'],d['trips']),'#a8edd5')
  label('같이 놀기   ·   루미 %d승   고양이 %d승'%tuple(d['wins']))
  row(cmd('그림 그리기','sketch'),cmd('보드게임','board'),cmd('카드 대결','cards'))
  row(cmd('장난치기','prank'),cmd('위로하기','comfort'),cmd('함께 뛰기','jump'))
  row(cmd('삐지기','sulk'),cmd('질투하기','envy'),cmd('단짝 하트 · 60','promise'))
  label('가구 놀이   ·   트리 장식 %d/12'%d['ornaments'])
  row(*[(title,lambda key=key:go(key)) for key,title in [('tv','TV 게임'),('claw','인형 뽑기'),('tree','트리 꾸미기')]])
  label('인형   '+(' · '.join(d['prizes']) or '아직 모은 인형이 없어요.'),'#ffd5df')
  row(('커튼 열기' if d['curtain'] else '커튼 닫기',curtains),('트리 장식 정리',reset))
  row(('가구 상점',lambda:self.menu('shop')),('우리 집',lambda:self.menu('hub')))
  label('자동 생활 '+('켜짐' if self.ex['routine'] else '꺼짐')+'   ·   변경은 일과 메뉴에서')
from functools import lru_cache
@lru_cache(None)
def font():return ImageFont.truetype('malgunbd.ttf',13)
def outside(life,pen):
 r=life.r;t=life.clock
 if life.day['curtain']:return
 def pt(x,h):return r.project(x,-10.875,h)
 def clear(x,h):
  u,v=pt(x,h)
  return not r.hit(u,v) and not r.arch_mask.getpixel((int(u),int(v)))
 if life.lastsky=='밤':
  f=t%22
  if f<1.15:
   x=-1.45+f*2.4;y=3.51-f*.81
   if clear(x,y):pen.line((pt(x-.45,y+.16),pt(x,y)),fill='#fffadc',width=2)
 elif life.weather() not in ('비','눈','번개'):
  for j in range(3):
   x=(t*.43+j*.39)%6-3;h=3.07+.15*math.sin(j*4+t)
   if abs(x)<1.47 and clear(x,h):
    u,v=pt(x,h);wing=3*math.sin(7*t+j)
    pen.line((u-4,v-wing,u,v,u+4,v-wing),fill='#463751',width=2)
 x=t*.64%7-3.5
 if abs(x)<1.38 and clear(x,1.92):
  u,v=pt(x,1.92)
  pen.rounded_rectangle((u-7,v-3,u+7,v+2),2,fill='#fa866b')
  pen.rectangle((u-4,v-5,u+3,v-3),fill='#ffdfaf')
  for j in (-4,4):pen.ellipse((u+j-2,v,u+j+1,v+3),fill='#43314a')
def panes(tex,life):
 p=ImageDraw.Draw(tex)
 if life.day['curtain']:
  for j in range(16):
   x=54+j*23
   p.rectangle((x,25,x+23,274),fill=('#a04869','#b44e70','#da748a','#ec8e9e')[j%4])
   p.line((x,26,x,274),fill='#883f5c',width=2)
   p.ellipse((x-2,252,x+24,278),fill='#ffb299')
  p.rectangle((55,27,422,43),fill='#923959')
  return
 if life.lastsky=='밤' and life.weather() in ('맑음','구름 조금','대체로 맑음'):
  # Mean lunar phase from a known new moon, in UTC.
  angle=2*math.pi*((time.time()-947182440)/86400/29.530588853%1)
  for y in range(-22,23):
   half=math.sqrt(max(0,484-y*y))
   x0,x1=sorted((math.cos(angle)*half,half)) if angle<=math.pi else sorted((-half,-math.cos(angle)*half))
   p.line((263-half,75+y,263+half,75+y),fill='#343760')
   if x1-x0>=1:p.line((263+x0,75+y,263+x1,75+y),fill='#ffefae')
 if life.season()=='겨울' or life.weather()=='눈':
  frost=life.weather()=='눈' or life.data.get('chungju',{}).get('temp',0)<3
  if frost:
   for l,r in ((69,174),(184,309),(319,408)):
    for j in range(16):
     x=l+6+(j*29)%(r-l-10);y=266-j%5*2
     p.ellipse((x-7,y-6,x+7,y+6),fill='#effaff')
     if j%3:continue
     p.line((x,y,x,y-28),fill='#d5f2ff',width=2)
     for k in range(3):
      yy=y-6-k*6;p.line((x-5,yy-6,x,yy,x+5,yy-6),fill='#eefaff',width=2)
def shadows(r,im,P,locations,back):
 if r.life.day['curtain'] or r.life.lastsky=='밤':return
 pen=ImageDraw.Draw(im,'RGBA')
 dx={'아침':.57,'낮':0,'오후':-.65}.get(r.life.lastsky,0)
 strength=41 if r.life.weather() in ('맑음','구름 조금','대체로 맑음') else 18
 for n,(x,z) in locations.items():
  if n in ('bath','wash') or (n in back[0])!=back[1]:continue
  w,d=r.extent(n);length=.46+abs(dx)
  pts=[]
  for a,b in ((-w,-d),(w,-d),(w,d),(-w,d)):
   for q in (0,1):
    u=x+a+q*dx;v=z+b+q*length
    if x<-5:u=min(-5,u)
    else:u=max(-5,min(5,u))
    v=min(-5 if z<-5 else 4.5 if x<-5 else 5,v)
    pts.append(P(u,v,.025))
  cx=sum(u for u,v in pts)/8;cy=sum(v for u,v in pts)/8
  pen.polygon(sorted(pts,key=lambda q:math.atan2(q[1]-cy,q[0]-cx)),fill=(57,27,70,strength))

