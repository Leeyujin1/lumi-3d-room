import activity_time as timing
import tkinter as tk
import furnish
import floorplan
FIXED={'kitchen':'주방 조리대','lounge':'거실 소파','wash':'세탁기와 건조대','bath':'욕실 가구'}
DECOR={'wallShelf':'벽 선반','upper':'주방 상부장','lights':'거실 조명','rug':'방 러그','kRug':'주방 러그','lRug':'거실 러그'}
LABELS={**DECOR,**furnish.BASIC,**FIXED,**{k:v[0] for k,v in furnish.FURN.items()}}
def setup(r):
 l=r.life
 r.stock_sizes=r.sizes.copy()
 l.stored=l.data.setdefault('stored',[])
 for k in list(l.stored):
  if k in r.sizes and k not in ('bath','wash'):r.sizes.pop(k)
 for k in furnish.FURN:
  if k in l.data['owned'] and l.data.get(k) and k not in l.stored:l.toggle_item(k,True)
def sync_lamp(r):
 if 'mini' in r.sizes:r.switches['lamp'][0].place(x=124,y=12)
 else:r.switches['lamp'][0].place_forget()
def toggle(l,k,on,install):
 r=l.r
 if k not in LABELS or (k in furnish.FURN and k not in l.data['owned']):return False
 if k in DECOR:
  if on and k in l.stored:l.stored.remove(k)
  if not on and k not in l.stored:l.stored.append(k)
  r.last=None
  return True
 if on:
  if k in furnish.FURN:
   if k not in r.sizes and not install(k,True):return False
  else:r.sizes[k]=r.stock_sizes[k]
  if k in l.stored:l.stored.remove(k)
  for a in l.people.values():
   if k not in a['bag']:a['bag'].append(k)
 else:
  if k not in l.stored:l.stored.append(k)
  related={k}
  if k=='wash':related.update(('hang',));l.wash_request=False
  if k=='kitchen':related.update(('cook','dishes'));l.cooking=None
  if l.request in related:l.request=None
  l.tasks[:]=[v for v in l.tasks if v not in related]
  l.todo[:]=[v for v in l.todo if v not in related]
  for i,a in list(l.people.items()):
   if k in a['bag']:a['bag'].remove(k)
   if a['target'] in related:
    x,z={'bath':(-2.72,4.46),'wash':(3.53,4.46)}.get(k,(a['x'],a['z']))
    l.idle(i,x,z,1)
   flag=l.g['items'][i]+'_place'
   if r.cfg.get(flag)==k:r.cfg.pop(flag,None)
  if k not in ('bath','wash'):r.sizes.pop(k,None)
  if k in furnish.FURN:l.data[k]=False
  if r.hold and r.hold[0]==k:r.hold=None
 if r.life.people:sync_lamp(r)
 r.last=None;l.geometry=None
 return True
def open_panel(l,outing=False,msg=''):
 if l.ui and l.ui.winfo_exists():l.ui.destroy()
 t=l.g['panel']('외출과 배달' if outing else '가구 보관함');l.ui=t
 t.configure(bg='#302039')
 def line(s,c='#ffe6ef',size=10):
  tk.Label(t,text=s,bg='#302039',fg=c,font=('Malgun Gothic',size,'bold')).pack(padx=14,pady=5)
 def btn(frame,title,cmd,accent=False):
  b=l.g['button'](frame,title,cmd)
  b.configure(pady=7,padx=10,bg='#865679' if accent else '#503854')
  return b
 if outing:
  line('어디로 나갈까요?', '#ffdc98',14)
  line('산책 2분   ·   장보기 1분 30초')
  def go(key):
   t.destroy()
   if key not in l.todo and l.pair!=key:
    l.queue_fun(key)
    if key in l.todo:l.todo.remove(key);l.todo.insert(0,key)
  for k,title in [('park','공원 산책     기분 전환하기'),('market','장보기     냉장고 재료 채우기')]:
   btn(t,title,lambda k=k:go(k),True).pack(fill='x',padx=14,pady=4)
  line('하던 일을 마친 뒤 출발해요.', '#e1bcd9')
  line('배달 음식', '#ffdc98',13)
  if msg:line(msg,'#a7ebd9')
  if l.day['order']:line(l.day['order']+' · '+(timing.stamp(l.day['arrival']-__import__('time').time())+' 후 도착' if l.day['arrival']>__import__('time').time() else '배달 완료'))
  else:
   f=tk.Frame(t,bg='#302039');f.pack(fill='x',padx=12)
   for food in ('피자','치킨'):
    btn(f,food+' · 3코인',lambda food=food:open_panel(l,True,l.order_food(food))).pack(side='left',expand=True,fill='x',padx=2)
  line('자동 주문은 코인을 쓰지 않아요.', '#e1bcd9')
  def switch(k):
   l.day[k]=not l.day[k];l.savehome();open_panel(l,True)
  for k,title in [('auto_trip','자유 외출'),('auto_food','자유 배달')]:
   btn(t,title+('   켜짐' if l.day[k] else '   꺼짐'),lambda k=k:switch(k),l.day[k]).pack(fill='x',padx=14,pady=3)
  if not l.ex['routine']:
   def activate():
    l.ex['routine']=True;l.savehome();open_panel(l,True)
   btn(t,'자동 생활 켜기',activate).pack(pady=4)
  if not l.g['moving']:btn(t,'모션 켜기',lambda:(l.g['toggle_motion'](),open_panel(l,True))).pack(pady=4)
  return
 keys=[k for k in LABELS if k not in furnish.FURN or k in l.data['owned']]
 def placed(k):return (k in l.r.sizes or k in DECOR) and k not in l.stored
 count=sum(map(placed,keys))
 line('가구 보관함','#ffdc98',14)
 line('배치 중 %d개   ·   보관 중 %d개   ·   꺼낼 때 비용 없음'%(count,len(keys)-count))
 if msg:line(msg,'#a7ebd9')
 def change(k):
  on=not placed(k)
  if l.toggle_item(k,on):
   l.savehome();l.r.save();l.r.update()
   open_panel(l,msg=LABELS[k]+(' 꺼냈어요.' if on else ' 보관했어요.'))
  else:open_panel(l,msg='배치할 자리를 비워 주세요.')
 grid=tk.Frame(t,bg='#302039');grid.pack(padx=12,pady=6)
 for j,k in enumerate(keys):
  state=placed(k)
  label=LABELS[k]+'   ·   '+('보관' if state else '꺼내기')
  btn(grid,label,lambda k=k:change(k),not state).grid(row=j//3,column=j%3,padx=3,pady=3,sticky='ew')
 line('현재 테마와 위치를 기억해요. 방과 문은 그대로 남아요.','#dfbddc',9)
 btn(t,'가구 상점으로',lambda:l.menu('shop')).pack(pady=8)

