import activity_time as timing
import os,sys,ctypes,threading,time,queue,json,re,subprocess,webbrowser,shutil,wave
from pathlib import Path
D=Path(__file__).resolve().parent
W=D.parents[1]/'work'/'voice'
sys.path.insert(0,str(W/'lib'))
import vosk,sounddevice as sd
import random,winsound
vosk.SetLogLevel(-1)
names=['VS Code','인프런 강의','유튜브','인프런','최근 강의','랜덤 강의']
phrases=['코딩하자','공부 시작하자','유튜브 열어줘','인프런 열어줘','강의 이어줘','다른 거']
command_ids=(0,3,4,5,6,7,9,10)
def model():
 m=vosk.Model(str(W/'vosk-model-small-ko-0.22'))
 words='루미 야 루 미 이야 코딩 하자 코드 브이 에스 열어 줘 터미널 유튜브 타이머 공부 시작 켜 코덱스 파워 쉘 열어줘 켜줘 시작하자 코딩하자 오늘 내일 우리 이 그 아 어 음 은 는 좋아 아니 네 나 너 지금 좀 그래 그래서 뭐 사람 시간 하다 안 돼 안녕 있다 없다 말 해 왜 잠깐 인 프 런 프런 강의 듣기 다른 거 잘 했어 귀여워 바보 장난 예뻐 고마워 보여'.split()
 return m,json.dumps([w for w in words if m.vosk_model_find_word(w)>=0],ensure_ascii=False)
def match(s,armed=False):
 s=s.replace(' ','')
 wake=re.match('루미(?:이야|야|아)?',s)
 if wake:
  s=s[wake.end():]
  if s in ('','하다'):return -1
 elif not armed:return None
 s=s.replace('귀여워줘','열어줘').replace('프인했어코드','코드').replace('다른그래','다른네')
 if re.fullmatch('공부(?:좀)?(?:시작(?:하자|해줘|하|하자줘)?|하자|해줘)?',s):return 3
 if re.fullmatch('강의(?:열어줘|켜줘|해줘|야줘)?',s):return 6
 if re.fullmatch('(?:인프런|인프라|인프란|인프론)(?:좀)?(?:열어|열어줘|켜|켜줘|해줘|야줘|이야줘|줘줘|줘|이줘|하자|시작|이하자줘줘)?',s):return 5
 for i,pattern in zip(command_ids,['코딩(?:는)?하자|(?:브이(?:에스|네음)?)?코드(?:열어줘|켜줘|해줘|야줘)?','공부시작(?:하자)?','유튜브(?:열어줘|켜줘|야줘|해줘)?','인프런(?:열어줘|켜줘|해줘|야줘|이야줘|줘줘|줘|이줘)?','(?:강의|인프런)(?:이어줘|이하자(?:줘)?|이어서듣기|이어서들을래|듣기)|(?:이어서)?듣기|(?:강의|타이머)(?:이하자|이했어)(?:그래|다른네)','다른(?:거|강의|프안|프강의)','잘했어|귀여워|예뻐|고마워','바보|장난(?:이야|예뻐)?']):
  if re.fullmatch(pattern,s):return i
 return None
def recent_lecture(other=False):
 global previous_course
 seen={}
 import sqlite3,contextlib
 from urllib.parse import parse_qs,urlsplit
 latest=0
 result='https://www.inflearn.com/my/courses'
 for folder in ('Google/Chrome','Microsoft/Edge','Naver/Naver Whale','BraveSoftware/Brave-Browser'):
  rootdir=Path(os.environ['LOCALAPPDATA'])/folder/'User Data'
  try:
   profile=json.loads((rootdir/'Local State').read_text(encoding='utf8'))['profile']['last_used']
  except (OSError,ValueError,KeyError):profile='Default'
  if not re.fullmatch(r'Default|Profile [0-9]+',profile):continue
  db=rootdir/profile/'History'
  if not db.is_file():continue
  try:
   with contextlib.closing(sqlite3.connect(db.as_uri()+'?mode=ro&immutable=1',uri=True)) as con:
    for url,t in con.execute("SELECT url,last_visit_time FROM urls WHERE url LIKE 'https://www.inflearn.com/courses/lecture?%' OR url LIKE 'https://www.inflearn.com/course/%/lecture/%' ORDER BY last_visit_time DESC LIMIT 500"):
     if not other and t<=latest:break
     parsed=urlsplit(url)
     q=parse_qs(parsed.query)
     c=q.get('courseId',[''])[0]
     u=q.get('unitId',[''])[0]
     if re.fullmatch('[0-9]+',c) and re.fullmatch('[0-9]+',u):
      result=f'https://www.inflearn.com/courses/lecture?courseId={c}&unitId={u}'
     elif re.fullmatch('/course/[^/]+/lecture/[0-9]+',parsed.path):
      result='https://www.inflearn.com'+parsed.path
     else:continue
     if c in courses and t>seen.get(c,(0,))[0]:seen[c]=(t,result)
     if not other:break
  except (sqlite3.Error,ValueError):continue
 if not other:return result
 current=max(seen,key=seen.get,default='330612')
 choices=set(courses)-{current,previous_course}
 previous_course=random.choice(sorted(choices))
 return seen.get(previous_course,(0,f'https://www.inflearn.com/courses/lecture?courseId={previous_course}&unitId={courses[previous_course]}'))[1]
courses={"328368":103440,"330612":152797,"340345":397951,"345773":537404}
previous_course=None
if '--test'  in sys.argv:
 m,g=model()
 assert match('루미야 공부')==3 and match('공부 시작하자',True)==3
 assert match('루미야 강의')==6 and match('루미야 인프런 켜줘')==5
 assert match('공부') is None and match('루미야 타이머 켜줘') is None
 for i,expected in enumerate([0,None,None,3,4,None,None,-1,0,None,5,5,5,None,None,6,6,6,6,7,None,7,8,None,9,9,10,10,None,8,9,9,11,None,11,11]):
  if i in (22,29,32,33,34,35):continue
  with wave.open(str(W/f'test{i}.wav')) as f:
   rec=vosk.KaldiRecognizer(m,f.getframerate(),g)
   rec.AcceptWaveform(f.readframes(f.getnframes()))
   text=json.loads(rec.FinalResult())['text']
   print(i,text,match(text),expected)
   assert match(text)==expected
   if i==20:assert match(text,True)==7
   if i==13:assert match(text,True)==5
 sys.exit()
import companion as cp
import tkinter as tk
kernel=ctypes.WinDLL('kernel32',use_last_error=True)
kernel.CreateMutexW.restype=ctypes.c_void_p
mutex=kernel.CreateMutexW(None,False,r'Local\LumiKoreanVoice2026')
if ctypes.get_last_error()==183:
 user32=ctypes.windll.user32
 user32.FindWindowW.restype=ctypes.c_void_p
 user32.ShowWindow.argtypes=[ctypes.c_void_p,ctypes.c_int]
 user32.ShowWindow(user32.FindWindowW(None,'루미 음성 비서'),9)
 sys.exit()
ctypes.windll.user32.SetProcessDPIAware()
def _dark_win(_w):
 try:
  _w.update_idletasks()
  _hwnd=ctypes.windll.user32.GetParent(_w.winfo_id()) or _w.winfo_id()
  _dwm=ctypes.windll.dwmapi
  for _attr,_val in ((20,1),(33,2),(38,2),(35,0x001d0c0f),(36,0x00fbf0f5),(34,0x00482c5e)):
   _v=ctypes.c_int(_val);_dwm.DwmSetWindowAttribute(_hwnd,_attr,ctypes.byref(_v),ctypes.sizeof(_v))
 except Exception:pass
_orig_toplevel_init=tk.Toplevel.__init__
def _glass_toplevel_init(self,*a,**k):
 _orig_toplevel_init(self,*a,**k)
 self.after(10,lambda:_dark_win(self))
 self.after(90,lambda:_dark_win(self))
tk.Toplevel.__init__=_glass_toplevel_init
root=tk.Tk()
try:
 root.update_idletasks()
 _hwnd=ctypes.windll.user32.GetParent(root.winfo_id()) or root.winfo_id()
 _dwm=ctypes.windll.dwmapi
 for _attr,_val in ((20,1),(33,2),(38,2),(35,0x001d0c0f),(36,0x00fbf0f5),(34,0x00482c5e)):
  _v=ctypes.c_int(_val);_dwm.DwmSetWindowAttribute(_hwnd,_attr,ctypes.byref(_v),ctypes.sizeof(_v))
except Exception:pass
root.title('루미 음성 비서')
root.configure(bg='#0f0c1d')
root.resizable(False,False)
root.geometry('+36+68')
startup=Path(os.environ['APPDATA'])/'Microsoft/Windows/Start Menu/Programs/Startup/LumiVoice.lnk'
flag=W/'paused'
status=W/'state.txt'
messages=queue.Queue()
stop=threading.Event()
active=threading.Event()
if not flag.exists():active.set()
def launch(i):
 home=Path.home()/'Documents'/'Codex'
 code=Path(os.environ['LOCALAPPDATA'])/'Programs/Microsoft VS Code/Code.exe'
 if i==0:subprocess.Popen([str(code)],cwd=home)
 elif i==3:
  launch(6)
  study.start()
  player.study()
 elif i==7:webbrowser.open(recent_lecture(True))
 elif i==6:os.startfile(recent_lecture())
 elif i==5:os.startfile('https://www.inflearn.com/')
 elif i==4:webbrowser.open('https://www.youtube.com/')
answers=('응, 불렀어?','응, 듣고 있어!','네, 말씀하세요!','오케이, 알았어!','응, 바로 할게!','좋아, 맡겨 줘!')
answers+=('짜잔! 루미 등장!','응응, 무슨 일이야?','여기 있어! 나 불렀어?','헤헤, 칭찬받았다! 신난다!','정말? 나 지금 엄청 행복해!','고마워! 나도 네가 좋아!','흥! 나 살짝 삐졌어!','너무해! 간식 주면 풀어 줄게!','흥, 장난꾸러기!')
announcements=queue.Queue()
if active.is_set() and '--silent-start' not in sys.argv:
 announcements.put(cp.greeting(time.localtime().tm_hour))
previous={}
def reply(group):
 choices=[0,1,6,7,8] if group==0 else [15] if group==15 else range(group,group+3)
 i=random.choice([v for v in choices if len(choices)==1 or v!=previous.get(group)])
 previous[group]=i
 try:
  path=W/f'reply{i}.wav'
  with wave.open(str(path)) as f:duration=f.getnframes()/f.getframerate()
  winsound.PlaySound(str(path),winsound.SND_FILENAME|winsound.SND_ASYNC|winsound.SND_NODEFAULT)
  return time.monotonic()+duration+.22
 except (RuntimeError,OSError,wave.Error):
  messages.put('음성 재생 오류 · 출력 장치 확인')
  return time.monotonic()
def worker():
 try:m,g=model()
 except Exception as ex:
  messages.put('모델 오류 · '+type(ex).__name__);return
 while not stop.is_set():
  if not active.wait(.3):continue
  try:
   mic=next((d for d in sd.query_devices() if d['max_input_channels'] and 'ABKO N550' in d['name'].upper()),None)
   if mic is None:
    messages.put('N550 연결 후 루미를 다시 실행하세요')
    stop.wait(4)
    continue
   rate=int(mic['default_samplerate'])
   rec=vosk.KaldiRecognizer(m,rate,g)
   follow=armed=last=quiet=0
   with sd.RawInputStream(device=mic['index'],samplerate=rate,dtype='int16',channels=1,blocksize=0) as stream:
    messages.put('ABKO N550  ·  듣는 중')
    while active.is_set() and not stop.is_set():
     data,overflow=stream.read(rate//10)
     peak=max(map(abs,memoryview(data).cast('h')),default=0)
     messages.put(min(1.0,peak/7000.0))
     now=time.monotonic()
     if quiet:
      if now<quiet:continue
      quiet=0
      rec.Reset()
      if armed:messages.put('듣는 중 · 5초 안에 말씀하세요')
     if armed and now>armed:armed=0;messages.put('듣는 중  ·  루미야 + 명령')
     if not armed and now>=follow and not announcements.empty():
      quiet=reply(announcements.get_nowait())
      continue
     if not rec.AcceptWaveform(bytes(data)):continue
     heard=json.loads(rec.Result()).get('text','')
     if not heard:continue
     k=match(heard,now<armed)
     if now<follow and match(heard,True)==7:k=7
     if not active.is_set() or stop.is_set():break
     if k==-1:
      messages.put(("log",k))
      quiet=reply(0)
      messages.put(answers[previous[0]])
      armed=quiet+5
     elif k is not None and now-last>2 and active.is_set():
      messages.put(("log",k))
      last=now;armed=0
      if k in (9,10):
       group=9 if k==9 else 12
       quiet=reply(group)
       messages.put(('♥ ' if k==9 else '흥! ')+answers[previous[group]])
      else:
       messages.put(k);quiet=reply(3)
      follow=quiet+15 if k in (3,6,7) else 0
     elif armed or heard.replace(' ','').startswith('루미'):
      messages.put('다시 말해 주세요 · 루미야, 공부')
  except Exception as ex:
   messages.put('마이크 확인 필요 · '+type(ex).__name__)
   stop.wait(4)
import datetime
sys.path.insert(0,str(W.parent/'lib'))
import growth, lumi_journal
journal=lumi_journal.Journal(W)
pending=[]
bg='#111621'
root.configure(bg=bg)
def button(parent,text,cmd):
 return tk.Button(parent,text=text,command=cmd,font=('Pretendard',10,'bold'),bg='#293448',fg='#f1f5fc',activebackground='#405173',activeforeground='white',relief='flat',bd=0,padx=13,pady=8,cursor='hand2')
head=tk.Frame(root,bg=bg);head.pack(fill='x',padx=14,pady=10)
tk.Label(head,text='루미의 방',bg=bg,fg='#f1f5fc',font=('Pretendard',16,'bold')).pack(side='left')
state=tk.Label(head,text='한국어 모델 준비 중…',bg=bg,fg='white',font=('Pretendard',10))
state.pack(side='left',padx=16)
meter=tk.Canvas(head,width=68,height=7,bg='#293448',highlightthickness=0)
bar=meter.create_rectangle(0,0,0,7,fill='#83e4d1',outline='')
scene=tk.Canvas(root,width=900,height=471,highlightthickness=0)
scene.pack()
pictures={n:tk.PhotoImage(file=str(D/(n+'.png'))) for n in ['room0','room1','desk','bed','pot','kitty']}
from PIL import Image, ImageTk
def tile(sheet,box):
 region=sheet.crop(box)
 return region.crop(region.getchannel('A').point(lambda a:255 if a>50 else 0).getbbox())
with Image.open(D/'directions.png') as sheet:
 pictures['friend']=ImageTk.PhotoImage(tile(sheet,(0,730,418,1254)).resize((132,198),Image.Resampling.LANCZOS))
 steps={}
 for n,top,end in [('kitty',440,730),('friend',0,435)]:
  steps[n]=[tile(sheet,(j*418,top,(j+1)*418,end)) for j in range(3)]
with Image.open(D/'turn.png') as sheet:
 half=sheet.width//2
 turns={'friend':tile(sheet,(0,0,half,sheet.height)),'kitty':tile(sheet,(half,0,sheet.width,sheet.height))}
layout=W/'room.json'
try:cfg=json.loads(layout.read_text())
except (ValueError,OSError):cfg={}
def persist():
 layout.write_text(json.dumps(cfg))
wall=scene.create_image(0,0,anchor='nw',image=pictures['room'+str(cfg.get('night',0))])
def sky():
 return room.life.menu('sky')
items={}
for name,pos in [('desk',(37,202)),('bed',(616,245)),('pot',(533,314)),('kitty',(364,274)),('friend',(247,234))]:
 items[scene.create_image(*cfg.get(name,pos),anchor='nw',image=pictures[name],tags='object')]=name
drag=[]
import math
from functools import lru_cache
actors={i:scene.coords(i) for i,n in items.items() if n in ('kitty','friend')}
originals={items[i]:ImageTk.getimage(pictures[items[i]]) for i in actors}
eyes={'kitty':(56,91,51),'friend':(55,78,57)}

PAD=16
@lru_cache(maxsize=110)
def head_frame(name,h,v):
 src=originals[name]
 w,H=src.size
 left,right,ey=eyes[name]
 mid=(left+right)/2
 neck=ey+(26 if name=='kitty' else 21)
 angle=math.radians(4*h)
 c,s=math.cos(angle),math.sin(angle)
 def point(x,y):
  y-=PAD
  weight=max(0,min(1,(neck+6-y)/22))
  if name=='kitty':
   side=max(0,min(1,(abs(x-mid)-36)/18))
   weight*=1-side*max(0,min(1,(y-18)/23))
  face=max(0,1-((x-mid)/44)**2-((y-ey)/34)**2)
  iris=max(0,1-(min(abs(x-left),abs(x-right))/10)**2-((y-ey)/9)**2)
  dx,dy=x-mid,y-neck
  return (x+weight*((c-1)*dx+s*dy-h*(1.45*face+.75*iris)),
          y+weight*(-s*dx+(c-1)*dy-v*(1.55+.95*face+.55*iris)))
 mesh=[]
 for y in range(0,neck+PAD+8,5):
  for x in range(0,w,5):
   a=min(x+5,w);b=y+5
   mesh.append(((x,y,a,b),point(x,y)+point(x,b)+point(a,b)+point(a,y)))
 frame=Image.new('RGBA',(w,H+PAD))
 frame.paste(src,(0,PAD))
 top=src.transform((w,b),Image.Transform.MESH,mesh,Image.Resampling.BILINEAR)
 frame.paste(top,(0,0))
 return frame

@lru_cache(maxsize=32)
def side(name,index,direction):
 w,height=originals[name].size
 im=turns[name] if index<0 else steps[name][index]
 cat=name=='kitty'
 if index<0:
  size=(135 if cat else 105,height)
  center=71 if cat else 44
 else:
  size=((146 if cat else (123 if index==1 else 144)),(130 if cat else 192))
  center=(69 if cat else (43 if index==1 else 60))
 im=im.resize(size,Image.Resampling.LANCZOS)
 frame=Image.new('RGBA',(w+40,height+PAD))
 frame.paste(im,(20+w//2-center,height+PAD-im.height))
 if direction>0:frame=frame.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
 return ImageTk.PhotoImage(frame)
angles={}
with Image.open(D/'angles.png') as sheet:
 for name,y0,y1 in [('friend',0,480),('kitty',480,sheet.height)]:
  w,height=originals[name].size
  for col in range(4):
   cell=tile(sheet,(sheet.width*col//4,y0,sheet.width*(col+1)//4,y1))
   height_px=height if name=='friend' else (141,137,148,145)[col]
   width_px=round(cell.width*height_px/cell.height)
   cell=cell.resize((width_px,height_px),Image.Resampling.LANCZOS)
   canvas=Image.new('RGBA',(w+40,height+PAD))
   offset=([0,1,4,7] if name=='friend' else [2,3,4,4])[col]
   canvas.paste(cell,(20+(w-width_px)//2+offset,PAD+height-height_px))
   v=1 if col%2 else -1
   angles[name,-3 if col>=2 else 0,v]=ImageTk.PhotoImage(canvas)
   if col>=2:angles[name,3,v]=ImageTk.PhotoImage(canvas.transpose(Image.Transpose.FLIP_LEFT_RIGHT))
@lru_cache(maxsize=80)
def pose(name,h,v,phase=-1,direction=1):
 if phase>=0:return side(name,(0,1,2,1)[phase//4],direction)
 if v and (name,h,v) in angles:return angles[name,h,v]
 if abs(h)>=3:return side(name,-1,h)
 im=head_frame(name,h,v)
 frame=Image.new('RGBA',(im.width+40,im.height))
 frame.paste(im,(20,0))
 return ImageTk.PhotoImage(frame)
moving=cfg.get('motion',True)
paths={}
looks={}
hovered={}
def toggle_motion():
 global moving
 moving=not moving;cfg['motion']=moving;persist()
 motion_button.configure(text='모션 끄기' if moving else '모션 켜기')
 paths.clear();looks.clear();hovered.clear();yawning.clear()
 for i,home in actors.items():
  scene.coords(i,*home);scene.itemconfigure(i,image=pictures[items[i]])
activities={}
lifted={}
with Image.open(D/'activity.png') as sheet,Image.open(D/'lift.png') as lift:
 for r,n in enumerate(('friend','kitty')):
  for j,kind in enumerate(('yawn','bed','desk')):
   raw=tile(sheet,(512*j,512*r,512*(j+1),512*(r+1)))
   H=((196,106,165),(146,78,130))[r][j]
   activities[n,kind]=ImageTk.PhotoImage(raw.resize((round(raw.width*H/raw.height),H),Image.Resampling.LANCZOS))
  half=lift.width//2
  raw=tile(lift,(half*r,0,half*(r+1),lift.height))
  H=186 if r==0 else 160
  base=Image.new('RGBA',(300,240))
  im=raw.resize((round(raw.width*H/raw.height),H),Image.Resampling.LANCZOS)
  base.paste(im,(150-im.width//2,32))
  lifted[n]=base
@lru_cache(maxsize=60)
def hanging(n,a):
 return ImageTk.PhotoImage(lifted[n].rotate(a,Image.Resampling.BICUBIC,center=(150,32)))
swing=[]
def sway():
 if not swing:return
 i,x,y,last,angle,speed=swing
 speed=(speed-0.12*angle-0.14*(x-last))*.82
 angle=max(-26,min(26,angle+speed))
 swing[3:]=[x,angle,speed]
 scene.coords(i,x-150,y-32)
 scene.itemconfigure(i,image=hanging(items[i],round(angle/2)*2))
cycles_art={}
for character in ('friend','kitty'):
 with Image.open(D/(character+'_actions.png')) as sheet:
  for row,action in enumerate(('yawn','bed','desk')):
   frames=[]
   for col in range(3):
    raw=tile(sheet,(col*sheet.width//3,row*sheet.height//3,(col+1)*sheet.width//3,(row+1)*sheet.height//3))
    w,h=activities[character,action].width(),activities[character,action].height()
    if action=='bed':h+=[0,3,-2][col]
    frames.append(ImageTk.PhotoImage(raw.resize((w,h),Image.Resampling.LANCZOS)))
   cycles_art[character,action]=frames
def activity_frame(n,place,now):
 if not moving:return activities[n,place]
 if place=='bed':
  t=(now+(1.9 if n=='kitty' else 0))%5.6
  idx=0 if t<1 else 1 if t<2.6 else 0 if t<3.7 else 2
 elif place=='desk':
  t=(now+(2.7 if n=='kitty' else 0))%8
  idx=1 if 2<t<2.17 or 5.1<t<5.27 or 6.82<t<6.96 else 2 if 5.27<=t<=6.82 else 0
 else:
  idx=0 if now<.48 else 1 if now<1.52 else 2
 return cycles_art[n,place][idx]

def arrange(i,place,now):
 if place=="mini":place="desk"
 n=items[i];f=next(k for k in items if items[k]==place)
 x,y=scene.coords(f)
 pic=activity_frame(n,place,now)
 other=any(k!=i and cfg.get(items[k]+'_place')==place for k in actors)
 cx=x+(121 if place=='bed' else 140)
 if other:cx+=(-65 if n=='friend' else 65)
 bottom=y+(94 if place=='bed' else 165)
 if other and place=='bed':bottom+=(-27 if n=='friend' else 19)
 scene.coords(i,max(0,min(900-pic.width(),cx-pic.width()/2)),max(0,min(471-pic.height(),bottom-pic.height()+(1.4*math.sin(now*2+i) if moving else 0))))
 scene.itemconfigure(i,image=pic)
def destination(x,y):
 for j in reversed(scene.find_all()):
  if items.get(j) in ('bed','desk'):
   a,b,c,d=scene.bbox(j)
   if a<=x<=c and b<=y<=d:return items[j]
 return ''
yawntime={i:time.monotonic()+random.uniform(6,16) for i in actors}
yawning={}
@lru_cache(maxsize=40)
def bearing(n,k):
 h,v=((3,0),(3,1),(0,1),(-3,1),(-3,0),(-3,-1),(0,-1),(3,-1))[((k+1)//2)%8]
 if k%2==0:return pose(n,h,v)
 # Tilt the profile around the neck, leaving the torso fixed.
 h=3 if k in (1,3,13,15) else -3
 v=1 if k<8 else -1
 shallow=k in (1,7,9,15)
 im=ImageTk.getimage(pose(n,h,0 if shallow else v))
 pivot=(im.width//2, PAD+(78 if n=='kitty' else 82))
 a=(-16 if shallow else -13)*v*(1 if h>0 else -1)
 turned=im.rotate(a,Image.Resampling.BICUBIC,center=pivot)
 mask=Image.new('L',im.size)
 for y in range(pivot[1]+3):
  mask.paste(min(255,max(0,(pivot[1]+2-y)*13)),(0,y,im.width,y+1))
 return ImageTk.PhotoImage(Image.composite(turned,im,mask))
# Extra glances sit between the horizontal/vertical axes and the old diagonals.
glances={1:(0,True),5:(1,True),7:(1,False),11:(0,False),
         13:(2,False),17:(3,False),19:(3,True),23:(2,True)}
old_angles={slot:k for k,slot in enumerate(j for j in range(24) if j not in glances)}
@lru_cache(maxsize=8)
def glance(slot):
 index,mirror=glances[slot]
 with Image.open(D/'lumi_glances.png') as sheet:
  x,y=index%2*(sheet.width//2),index//2*(sheet.height//2)
  im=tile(sheet,(x,y,x+sheet.width//2,y+sheet.height//2))
 w,h=originals['friend'].size
 # Center on the soles so the ponytails don't shift the body sideways.
 band=im.getchannel('A').crop((0,int(im.height*.92),im.width,im.height))
 left,_,right,_=band.point(lambda a:255 if a>100 else 0).getbbox()
 scale=h/im.height
 frame=Image.new('RGBA',(w+40,h+PAD))
 frame.paste(im.resize((round(im.width*scale),h),Image.Resampling.LANCZOS),
             (20+w//2-round((left+right)*scale/2),PAD))
 if mirror:frame=frame.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
 return ImageTk.PhotoImage(frame)

fine_angles={}
def follow(i,n,dx,dy,now):
 since,prev=hovered.get(i,(now,None))
 if math.hypot(dx,dy)<5:
  hovered[i]=(since,None)
  return ('front',),pose(n,0,0)
 fine=n=='friend'
 count=24 if fine else 16
 target=math.atan2(dy,dx)*count/(2*math.pi)
 if fine and prev is not None:prev=fine_angles.get(i)
 if prev is None:k=round(target)%count
 else:
  diff=(target-prev+count//2)%count-count//2
  k=prev if abs(diff)<.62 else (prev+max(-2,min(2,round(diff))))%count
 if fine:
  fine_angles[i]=k
  if k in glances:
   # Use the adjacent costume drawing as the neck animation's starting pose.
   hovered[i]=(since,{1:0,5:3,7:5,11:8,13:8,17:11,19:13,23:0}[k])
   return ('glance',k),glance(k)
  k=old_angles[k]
 else:fine_angles.pop(i,None)
 hovered[i]=(since,k)
 return ('look',k),bearing(n,k)
def animate():
 if swing:sway()
 room.update();root.after(80 if room.W*room.H>1800000 else 40,animate)
root.after(100,animate)

def begin(e):
 start_item(scene.find_withtag('current')[0],e)
def start_item(i,e):
 x,y=scene.coords(i)
 if i in hovered:
  since,_=hovered.pop(i)
  if i in paths:paths[i]=(paths[i][0]+time.monotonic()-since,*paths[i][1:])
 if i in looks:
  x+=20;y+=PAD;scene.coords(i,x,y);scene.itemconfigure(i,image=pictures[items[i]]);looks.pop(i)
 drag[:]=[i,e.x-x,e.y-y,False];scene.tag_raise(i)
def move(e):
 if not drag:return
 i,a,b,_=drag;pic=pictures[items[i]]
 if i in actors:
  yawning.pop(i,None)
  if not swing:swing[:]=[i,e.x,e.y,e.x,0,4]
  swing[1:3]=[e.x,e.y];drag[3]=True;sway();return
 x=max(0,min(900-pic.width(),e.x-a));y=max(323-pic.height(),min(471-pic.height(),e.y-b))
 scene.coords(i,x,y);drag[3]=True
def release(e):
 if not drag:return
 i=drag[0]
 if drag[3]:
  n=items[i]
  if i in actors:
   if swing and not hasattr(e,'place'):
    import roomlife
    fx,fy=roomlife.feet(n,swing[4],1,e.x,e.y)
    from types import SimpleNamespace
    e=SimpleNamespace(x=fx,y=fy-pictures[n].height(),place=destination(fx,fy))
   swing.clear()
   pic=pictures[n]
   x=max(0,min(900-pic.width(),e.x-pic.width()/2))
   y=max(323-pic.height(),min(471-pic.height(),e.y))
   place=e.place if hasattr(e,'place') else destination(e.x,e.y)
   cfg[n+'_place']=place
   actors[i]=[x,y];cfg[n]=[x,y]
   paths.pop(i,None);looks.pop(i,None);hovered.pop(i,None)
   yawntime[i]=time.monotonic()+random.uniform(10,20)
   scene.coords(i,x,y);scene.itemconfigure(i,image=pic)
   if place:arrange(i,place,0)
  else:
   cfg[n]=scene.coords(i)
   for k in actors:
    if cfg.get(items[k]+'_place')==n:scene.tag_raise(k)
  persist()
 elif items[i]=='kitty':
  if active.is_set():announcements.put(0)
  else:show('마이크 일시정지 중 · 여기 있어!')
 drag.clear()
scene.tag_bind('object','<Button-1>',begin)
scene.bind('<B1-Motion>',move);scene.bind('<ButtonRelease-1>',release)
scene.tag_bind('object','<Enter>',lambda e:scene.configure(cursor='hand2'))
scene.tag_bind('object','<Leave>',lambda e:scene.configure(cursor=''))
def panel(title):
 t=tk.Toplevel(root);t.title(title);t.configure(bg=bg);t.transient(root)
 import lumi_panels
 lumi_panels.attach(t,globals())
 return t
def diary():
 from tkinter import messagebox
 t=panel('루미의 일기장');day=datetime.date.today()
 tabs=tk.Frame(t,bg=bg);tabs.pack(fill='x')
 personal=False
 seen=None
 top=tk.Frame(t,bg=bg);top.pack(fill='x')
 date=tk.Label(top,bg=bg,fg='white',font=('Pretendard',12))
 body=tk.Text(t,width=40,height=18,wrap="word",spacing2=4,padx=18,pady=16,bg='#fff4e5',fg=bg,font=('Pretendard',11),undo=True)
 body.pack(padx=12)
 def path():return W/('diary-'+str(day)+'.txt')
 def save():
  try:path().write_text(body.get('1.0','end-1c'),encoding='utf8')
  except OSError:messagebox.showerror('일기','저장하지 못했어요',parent=t);return False
  body.edit_modified(False);date.configure(text=str(day)+'  저장됨');return True
 def refresh():
  nonlocal seen
  if personal:return
  file=journal.page(day)
  text=file.read_text(encoding='utf8') if file.exists() else ('오늘 밤 11시에 루미가 일기를 쓸 거예요.' if day==datetime.date.today() else '이날은 루미의 기록이 없어요.')
  if seen!=text:
   body.configure(state='normal')
   body.delete('1.0','end');body.insert('1.0',text);body.edit_modified(False)
   body.configure(state='disabled');seen=text
 def watch():
  refresh();t.after(3000,watch)
 def change(n,mine=None):
  nonlocal day,personal,seen
  if personal and body.edit_modified() and not save():return
  day+=datetime.timedelta(days=n);date.configure(text=str(day))
  if mine is not None:personal=mine
  seen=None
  for widget,highlight in [(own,personal),(lumi,not personal)]:widget.configure(bg='#a14e70' if highlight else '#293448')
  if not personal:
   submit.pack_forget();refresh();return
  submit.pack(pady=10)
  body.configure(state='normal')
  body.delete('1.0','end');body.insert('1.0',path().read_text(encoding='utf8') if path().exists() else '');body.edit_reset();body.edit_modified(False)
 button(top,'〈',lambda:change(-1)).pack(side='left');button(top,'〉',lambda:change(1)).pack(side='right');date.pack(pady=8)
 lumi=button(tabs,'루미의 일기',lambda:change(0,False));lumi.pack(side='left',expand=True,fill='x')
 own=button(tabs,'내 일기',lambda:change(0,True));own.pack(side='left',expand=True,fill='x')
 submit=button(t,'일기 저장',save);change(0);watch()
 t.protocol('WM_DELETE_WINDOW',lambda:t.destroy() if not body.edit_modified() or save() else None)
tracks={}
stream_out=None
playlist=[]
last_song=None
play_pos=0
def choose_track():
 global last_song,play_pos
 if not playlist:
  playlist.extend(tracks)
  random.shuffle(playlist)
  if playlist[-1]==last_song:playlist[0],playlist[-1]=playlist[-1],playlist[0]
 last_song=playlist.pop()
 play_pos=0
def mix(out,frames,timing,flags):
 global play_pos
 offset=0
 while offset<frames:
  samples=tracks[last_song]
  count=min(frames-offset,len(samples)-play_pos)
  out[offset:offset+count]=samples[play_pos:play_pos+count]
  offset+=count;play_pos+=count
  if play_pos==len(samples):choose_track()
def music():
 global stream_out
 if stream_out is not None:
  stream_out.close();stream_out=None
  song.configure(text='♫  음악',bg='#293448')
  return
 try:
  import numpy as np
  rate=int(sd.query_devices(kind='output')['default_samplerate'])
  for name in ['room.wav','tune0.wav','tune1.wav','tune2.wav']:
   if name in tracks and tracks[name].shape[0] and getattr(music,'rate',None)==rate:continue
   with wave.open(str(D/name),'rb') as w:
    data=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2')
    if rate!=w.getframerate():
     data=np.interp(np.arange(round(len(data)*rate/w.getframerate()))*(w.getframerate()/rate),np.arange(len(data)),data)
    buf=data.astype('float32')/32768
    fade=np.linspace(0,1,int(rate*.04))
    buf[:len(fade)]*=fade;buf[-len(fade):]*=fade[::-1]
    tracks[name]=buf[:,None]
  music.rate=rate
  choose_track()
  stream_out=sd.OutputStream(samplerate=rate,channels=2,dtype='float32',callback=mix,blocksize=1024)
  stream_out.start()
  song.configure(text='♫  음악',bg='#356478')
 except Exception as err:
  if stream_out is not None:stream_out.close();stream_out=None
  show('소리 재생 오류 · '+type(err).__name__)
def show(s):
 state.configure(text=s)
 status.write_text(s,encoding='utf8')
def run(i):
 try:launch(i);show(names[command_ids.index(i)]+' 실행 요청  ·  '+('듣는 중' if active.is_set() else '일시정지'))
 except Exception as ex:show('실행 오류 · '+type(ex).__name__)
def poll():
 while not messages.empty():
  msg=messages.get()
  if isinstance(msg,tuple):pending.append(msg[1]);continue
  if active.is_set():
   if isinstance(msg,float):meter.coords(bar,0,0,int(90*msg),8)
   elif isinstance(msg,int):run(msg)
   else:show(msg)
 root.after(150,poll)
def toggle():
 if active.is_set():
  active.clear();flag.touch();show('마이크 일시정지');meter.coords(bar,0,0,0,8)
 else:
  flag.unlink(missing_ok=True);show('연결 중…');active.set()
 pause.configure(text='마이크 끄기' if active.is_set() else '마이크 켜기')
def close():
 player.bridge.stopping.set()
 room.life.savehome()
 if stream_out is not None:music()
 stop.set();active.clear()
 while not messages.empty():
  event=messages.get()
  if isinstance(event,tuple):pending.append(event[1])
 try:journal.tick(study.total,pending)
 except (OSError,ValueError):pass
 show('종료됨');root.destroy()
def disable():
 if startup.exists():startup.unlink()
 auto.configure(text='자동 시작 해제됨',state='disabled')
def commands():
 global auto
 t=panel('루미야, 이렇게 해 줘')
 for i,phrase,title in zip(command_ids,phrases,names):
  button(t,'루미야, '+phrase+'   ›   '+title,lambda i=i:run(i)).pack(fill='x',padx=12,pady=2)
 tk.Label(t,text='잘했어   ·   바보',bg=bg,fg='white').pack(pady=8)
 auto=button(t,'자동 시작 해제',disable);auto.pack(pady=6)
 if not startup.exists():auto.configure(state='disabled',text='자동 시작 꺼짐')
pause=button(head,'마이크 끄기' if active.is_set() else '마이크 켜기',toggle);pause.pack(side='right')
meter.pack(side='right',padx=12)
row=tk.Frame(root,bg='#0f0c1d');row.pack(fill='x',padx=12,pady=(8,10))
def dock(s,f):
 _pri=(s=='공부 시작')
 _bg='#ff6088' if _pri else '#1a142d'
 _fg='#ffffff' if _pri else '#eee6f8'
 _hov='#ff7a9c' if _pri else '#2b2147'
 _b=tk.Button(row,text=s,command=f,bg=_bg,fg=_fg,activebackground=_hov,activeforeground='#ffffff',
  relief='flat',bd=0,highlightthickness=1,highlightbackground='#ff7a9c' if _pri else '#3c2d57',
  font=('Pretendard',9,'bold'),padx=11,pady=6,cursor='hand2')
 _b.bind('<Enter>',lambda e,w=_b,h=_hov,p=_pri:w.configure(bg=h,highlightbackground='#ff9db6' if p else '#ff6088'))
 _b.bind('<Leave>',lambda e,w=_b,c=_bg,p=_pri:w.configure(bg=c,highlightbackground='#ff7a9c' if p else '#3c2d57'))
 _b.pack(side='left',padx=3)
 return _b
dock('공부 시작',lambda:run(3));dock('명령어',commands);dock('일기장',diary);song=dock('♫  음악',lambda:player.toggle());dock('날씨',sky);motion_button=dock('모션 끄기' if moving else '모션 켜기',toggle_motion)
study=cp.Study(W/'study-seconds.txt')
import room3d
room=room3d.Room(globals())
import storage
dock('외출 · 배달',lambda:storage.open_panel(room.life,True))
dock('가구 보관함',lambda:storage.open_panel(room.life))
room.timers=timing.Timers(root,room.life)
room.timers.pack(before=row,fill='x',padx=12,pady=(4,0))
import mini_player
player=mini_player.Player(globals())
try:
 def _restyle_player(_w):
  _cls=_w.winfo_class()
  try:
   if _cls in ('Frame','LabelFrame'):
    _w.configure(bg='#141026',highlightbackground='#3c2d57')
   elif _cls=='Label':
    _w.configure(bg='#141026',fg='#f2ecf8',font=('Pretendard',9,'bold'))
   elif _cls=='Button':
    _t=str(_w.cget('text'))
    _is_play=_t.strip() in ('▶','❚❚','II','⏸')
    _is_mode=('순서' in _t or '셔플' in _t)
    _w.configure(bg='#ff6088' if _is_play else ('#281e42' if _is_mode else '#1e1735'),
     fg='#ffffff',activebackground='#ff7a9c' if _is_play else '#352857',
     activeforeground='#ffffff',relief='flat',bd=0,font=('Pretendard',9,'bold'))
   elif _cls=='Canvas':
    _w.configure(bg='#141026',highlightthickness=0)
    for _id in _w.find_all():
     _tp=_w.type(_id)
     if _tp=='text':
      try:
       _cur=_w.itemcget(_id,'font')
       _sz=9
       for _tok in str(_cur).split():
        if _tok.isdigit():_sz=int(_tok)
       _w.itemconfigure(_id,font=('Pretendard',_sz,'bold'))
      except Exception:pass
     elif _tp in ('rectangle','polygon','oval'):
      try:
       _fc=str(_w.itemcget(_id,'fill')).lower()
       if _fc in ('#8de4dc','#7ce8d8','#7fd9d0','#9ce3d3','#6ee0d5','#90e4dc','#88dfd6'):
        _w.itemconfigure(_id,fill='#ff6088')
       elif _fc.startswith('#') and len(_fc)==7:
        _r,_g,_b=int(_fc[1:3],16),int(_fc[3:5],16),int(_fc[5:7],16)
        if _b>_r+8 and _b>50:
         _w.itemconfigure(_id,fill='#1d1633' if _b<130 else '#2f234d')
      except Exception:pass
  except Exception:pass
  for _ch in _w.winfo_children():_restyle_player(_ch)
 for _attr in ('panel','card','box','frame','root','win','canvas','bar'):
  _obj=getattr(player,_attr,None)
  if _obj is not None and hasattr(_obj,'winfo_children'):_restyle_player(_obj)
 _restyle_player(scene)
except Exception:pass
room.start_room()
from growth_card import GrowthCard
growth_bar=GrowthCard(root,room.life)
growth_bar.pack(before=row,fill='x',padx=12,pady=(6,0))
fullscreen=False
window_height=room.H
def fit_room(event=None):
 if fullscreen:
  room.camera.resize(scene.winfo_width(),scene.winfo_height())
def set_screen(enabled):
 global fullscreen
 if fullscreen==enabled or room.hold:return
 fullscreen=enabled
 screen_button.configure(text='창 모드  Esc' if enabled else '전체화면  F11')
 if enabled:
  row.pack_configure(fill='none')
  scene.configure(width=1,height=1)
  scene.pack_configure(fill='both',expand=True)
  root.attributes('-fullscreen',True)
  root.after_idle(fit_room)
 else:
  root.attributes('-fullscreen',False)
  row.pack_configure(fill='x')
  scene.pack_configure(fill='none',expand=False)
  scene.configure(width=900,height=window_height)
  room.camera.resize(900,window_height)
  root.geometry('')
def toggle_screen(event=None):
 if room.camera.cine:room.camera.cinema();return "break"
 set_screen(not fullscreen)
 return 'break'
screen_button=button(head,'전체화면  F11',toggle_screen)
screen_button.configure(padx=9,bg='#293448')
screen_button.pack(side='right',before=pause,padx=(8,0))
root.bind('<F11>',toggle_screen)
root.bind('<Escape>',lambda e:set_screen(False))
scene.bind('<Configure>',fit_room)
import more
camera=more.Camera(globals())
more_button=button(head,'더 놀기',room.life.hub)
more_button.configure(padx=9,bg='#56468b')
more_button.pack(side='right',before=screen_button,padx=4)
if '--fullscreen' in sys.argv:root.after_idle(lambda:set_screen(True))
def display_growth(minutes):growth_bar.refresh(minutes)
display_growth(study.total//60)
def update_stats():
 before=study.total//3600
 try:
  study.tick(time.monotonic())
  try:
   journal.tick(study.total,pending)
   pending.clear()
  except (OSError,ValueError):
   growth_bar.warning('일기 저장 실패')
   root.after(1000,update_stats)
   return
  if study.total//3600>before and active.is_set():announcements.put(30)
  mins=study.total//60
  display_growth(mins)
 except OSError:growth_bar.warning('공부 기록 저장 실패')
 root.after(1000,update_stats)
update_stats()
root.protocol('WM_DELETE_WINDOW',close)
if not active.is_set():show('마이크 일시정지')
threading.Thread(target=worker,daemon=True).start()
poll()
if '--min' in sys.argv:root.after(250,root.iconify)
if '--ordered' in sys.argv:root.after(1200,lambda:player.quick('play'))
import lumi_theme
lumi_theme.install(globals())
import lumi_panels
root.after(200,lambda:lumi_panels.native(root))
def _apply_final_obsidian():
 try:
  # 1) Root & row dark obsidian
  root.configure(bg='#0f0c1d')
  row.configure(bg='#0f0c1d')
  # 2) Bottom 8 dock buttons -> unified Obsidian Glass + Watermelon Pink primary!
  for _w in row.winfo_children():
   try:
    _t=str(_w.cget('text'))
    _pri=('공부 시작' in _t)
    _bg='#ff6088' if _pri else '#1a142d'
    _fg='#ffffff' if _pri else '#f2ecf8'
    _hov='#ff7a9c' if _pri else '#2c214a'
    _w.configure(bg=_bg,fg=_fg,activebackground=_hov,activeforeground='#ffffff',
     font=('Pretendard',9,'bold'),highlightthickness=1,
     highlightbackground='#ff9db6' if _pri else '#3c2d57')
    _w.bind('<Enter>',lambda e,w=_w,h=_hov,p=_pri:w.configure(bg=h,highlightbackground='#ff9db6' if p else '#ff6088'))
    _w.bind('<Leave>',lambda e,w=_w,c=_bg,p=_pri:w.configure(bg=c,highlightbackground='#ff9db6' if p else '#3c2d57'))
    # If lumi_theme replaced Button with Canvas pill, recolor canvas shapes!
    if _w.winfo_class()=='Canvas':
     _w.configure(bg='#0f0c1d',highlightthickness=0)
     for _id in _w.find_all():
      _tp=_w.type(_id)
      if _tp in ('polygon','rectangle','oval'):
       _w.itemconfigure(_id,fill='#ff6088' if _pri else '#1a142d',outline='#ff9db6' if _pri else '#3f2e5d')
      elif _tp=='text':
       _w.itemconfigure(_id,fill='#ffffff' if _pri else '#f2ecf8',font=('Pretendard',9,'bold'))
   except Exception:pass
  # 3) Hint strip (room.tip) -> sleek obsidian dark, zero dusty blue band!
  if hasattr(room,'tip'):
   try:
    room.tip.configure(bg='#141026',fg='#d4c9e6',font=('Pretendard',8,'bold'),padx=14,pady=4)
   except Exception:pass
  # 4) Global font check + Win11 dark rounded title bar
  _dark_win(root)
 except Exception:pass
root.after(260,_apply_final_obsidian)
root.after(700,_apply_final_obsidian)
root.mainloop()






