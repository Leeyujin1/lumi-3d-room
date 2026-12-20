"""Simulated activity times in seconds. Walking is measured from the remaining path."""
import time,math,tkinter as tk
SECONDS=dict(bed=180,desk=120,mini=100,shelf=75,fridge=25,pot=18,rack=30,table=35,bath=25,wash=30,
 lounge=75,sofa=60,kitchen=55,keys=60,garden=25,tank=30,tea=45,tv=90,claw=24,tree=36,
 welcome=8,market=90,park=120,feast=55,sketch=65,board=75,cards=55,prank=15,comfort=25,
 jump=14,promise=18,sulk=14,envy=14,tag=38,hide=30,pillow=32,hug=18,nap=100,toy=40,follow=24,
 puzzle=65,sticker=50,reading=85,snacking=32,sync=7,clean=12,window=32,cook=75,hang=35,
 parcel=16,doze=75,pickup=10,dishes=45,yawn=4)
FOOD=45
PARCEL=60
WASH=150
DRY=300
def stamp(seconds):
 m,s=divmod(max(0,math.ceil(seconds)),60)
 return f'{m:02d}:{s:02d}'
def left(life,a):
 return stamp(a.get('until',life.clock)-life.clock)
def line(life,i):
 from studio import EVENTS
 a=life.people[i];state=a['state']
 k=life.pair if state in ('pair','waiting','chase') or a['target']=='meet' else a['target']
 title={'follow':'따라가기','yawn':'하품','bed':'잠자기','mini':'공부','desk':'컴퓨터','window':'창밖 보기'}.get(k,EVENTS.get(k,'산책'))
 if life.g['swing'] and life.g['swing'][0]==i:return '이동 중','',0
 if state=='waiting':return '친구 기다리기','',0
 if state in ('go','walk','enter','exit','carry_in','carry_out'):
  points=[(a['x'],a['z'])]+a['path']
  remain=sum(math.dist(u,v) for u,v in zip(points,points[1:]))/(2.8675 if life.pair=='welcome' else 1.85)
  return ('돌아오는 중' if state in ('exit','carry_out') else title+' 가는 중'),stamp(remain),0
 if state=='idle':
  if a.get('hover'):return '바라보는 중','',0
  if a['until']<=life.clock:return '준비 중','',0
  title='잠깐 쉬기'
 if state=='yawn':title='하품'
 duration=max(.01,a['until']-a.get('since',a['until']-3))
 return title,left(life,a),max(0,min(1,1-(a['until']-life.clock)/duration))
class Timers(tk.Canvas):
 def __init__(self,root,life):
  super().__init__(root,width=876,height=38,bg='#301f38',highlightthickness=0)
  self.life=life;self.prev=None
  self.bind('<Configure>',lambda e:self.refresh())
 def refresh(self):
  l=self.life
  entries=[line(l,i) for i in (l.lumi,l.cat)]
  d=l.day;e=l.ex;now=time.time()
  jobs=[]
  if d['order'] and d['arrival']>0:jobs.append((d['order']+' 배달',d['arrival'],FOOD))
  if e['parcel']=='ordered':jobs.append(('택배',e['eta'],PARCEL))
  if e['laundry']=='washing':jobs.append(('세탁',e['wash_end'],WASH))
  if e['laundry']=='drying':jobs.append(('건조',e['dry'],DRY))
  if jobs:
   name,end,total=jobs[int(now/4)%len(jobs)]
   extra=(name,stamp(end-now) if end>now else '완료',min(1,max(0,1-(end-now)/total)))
  else:extra=('자유 생활' if e['routine'] else '수동 생활','',0)
  if not l.g['moving']:entries=[('일시정지',v,f) for _,v,f in entries]
  extra_width=max(0,self.winfo_width()-876)//3
  key=extra_width,tuple((n,s,round(f*150)) for n,s,f in entries+[extra])
  if self.prev==key:return
  self.prev=key;self.delete('all')
  for (n,sec,f),title,x,w,c in zip(entries+[extra],('루미','고양이','우리 집'),(0,324,648),(316,316,228),('#ffafd6','#8de4dc','#ffda93')):
   x+=extra_width*(0 if x==0 else 1 if x==324 else 2)
   w+=extra_width
   self.create_rectangle(x,1,x+w,37,fill='#493153',outline='')
   self.create_rectangle(x,1,x+3,37,fill=c,outline='')
   self.create_text(x+12,17,text=title,anchor='w',font=('Malgun Gothic',10,'bold'),fill=c)
   self.create_text(x+69,17,text=n,anchor='w',font=('Malgun Gothic',10,'bold'),fill='#fff3ec')
   self.create_text(x+w-11,17,text=sec,anchor='e',font=('Consolas',12,'bold'),fill=c)
   if f:self.create_rectangle(x+4,34,x+4+(w-4)*f,37,fill=c,outline='')

