"""Opt-in media transport for Lumi. Browser login stays in the default browser."""
import subprocess,asyncio,io,queue,sys,threading,time,webbrowser
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import tkinter as tk
from PIL import Image,ImageTk,ImageOps
HOME='https://music.youtube.com/'
LIBRARY=HOME+'library/playlists'
LIKES=HOME+'playlist?list=LM'
BG='#141026'
PANEL='#211838'
PINK='#ff6088'
CREAM='#f6f0fb'
def safe_url(value):
 try:
  u=urlsplit(value.strip())
  if u.scheme!='https' or u.netloc.lower()!='music.youtube.com':return ''
  if u.path not in ('/playlist','/watch'):return ''
  args=parse_qs(u.query)
  if not args.get('list' if u.path=='/playlist' else 'v'):return ''
  return value.strip()
 except ValueError:return ''

async def artwork(ref):
 if ref is None:return None
 from winrt.windows.storage.streams import Buffer,InputStreamOptions
 with await ref.open_read_async() as stream:
  n=stream.size
  if not 0<n<=6*1024*1024:return None
  raw=await stream.read_async(Buffer(n),n,InputStreamOptions.NONE)
  with Image.open(io.BytesIO(bytes(raw))) as im:
   if im.width*im.height>16000000:return None
   return ImageOps.fit(im.convert('RGB'),(46,46),Image.Resampling.LANCZOS)

class Bridge:
 def __init__(self):
  self.inbox=queue.Queue();self.out=queue.Queue();self.thread=None
  self.stopping=threading.Event()
 def post(self,cmd,argument=None):
  self.inbox.put((cmd,argument))
  if not self.thread or not self.thread.is_alive():
   self.thread=threading.Thread(target=self.run,daemon=True);self.thread.start()
 def run(self):
  lib=str(Path(__file__).parent/'media_lib')
  if lib not in sys.path:sys.path.append(lib)
  try:
   from winrt.runtime import init_apartment,uninit_apartment,ApartmentType
   init_apartment(ApartmentType.MULTI_THREADED)
   try:asyncio.run(self.loop())
   finally:uninit_apartment()
  except Exception as exc:self.out.put(('error','Windows 미디어 연결 실패 · '+type(exc).__name__))
 async def loop(self):
  from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Manager
  manager=await asyncio.wait_for(Manager.request_async(),6)
  choices={};selected=None;last=None;last_art=None;art_retries=[];errs=0;generation=0;due=0;pending=None;retry=0
  while not self.stopping.is_set():
   try:cmd,arg=self.inbox.get_nowait()
   except queue.Empty:cmd=arg=None
   try:
    if cmd in ('clear','select'):pending=None
    if cmd=='match':pending=arg;deadline=time.monotonic()+15;retry=0
    if pending and time.monotonic()>=retry:
     retry=time.monotonic()+.7
     arg=pending
     matches=[]
     for session in manager.get_sessions():
      try:
       if int(session.get_playback_info().playback_status)!=4:continue
       meta=await asyncio.wait_for(session.try_get_media_properties_async(),2)
       import re
       def clean(t):return re.sub(r'\s*[\[(](?:feat\.?|ft\.?)\s+.*?[\])]','',t,flags=re.I).strip().casefold()
       if meta.title and clean(arg.split(' | YouTube Music')[0])==clean(meta.title):matches.append(session)
      except Exception:continue
     if len(matches)==1:selected=matches[0];last=None;due=0;pending=None
     elif time.monotonic()>deadline:pending=None
    if cmd=='list':
     generation+=1;choices={};rows=[]
     for j,s in enumerate(manager.get_sessions()):
      try:
       info=await asyncio.wait_for(s.try_get_media_properties_async(),2)
       if not info or not info.title:continue
       ident=(generation,j)
       choices[ident]=s
       rows.append((ident,info.title,info.artist or s.source_app_user_model_id))
      except Exception:continue
     self.out.put(('choices',rows))
    if cmd=='clear':
     selected=None;last=None;choices.clear();self.out.put(('clear',None))
    if cmd=='select':
     if arg not in choices:
      self.out.put(('error','목록을 새로고침해 주세요.'));continue
     selected=choices[arg];choices.clear();last=None;due=0
    if cmd in ('play','pause','prev','next','toggle'):
     if selected is None:
      self.out.put(('error','먼저 재생할 곡을 연결해 주세요.'));continue
     action={'play':selected.try_play_async,'pause':selected.try_pause_async,'prev':selected.try_skip_previous_async,'next':selected.try_skip_next_async,'toggle':selected.try_toggle_play_pause_async}[cmd]
     if not await asyncio.wait_for(action(),4):self.out.put(('error','브라우저에서 이 동작을 지원하지 않아요.'))
     due=time.monotonic()+(0.35 if cmd in ('next','prev') else 0.08)
     errs=0
    if selected is not None and time.monotonic()>=due:
     state=selected.get_playback_info()
     if not state or int(state.playback_status)==0:raise RuntimeError('closed')
     info=await asyncio.wait_for(selected.try_get_media_properties_async(),3)
     if not info:raise RuntimeError('closed')
     title=info.title or '제목 없음';artist=info.artist or info.album_artist or 'Windows 미디어'
     current=(title,artist,int(state.playback_status)==4)
     _now_t=time.monotonic()
     _changed=(current!=last)
     _track_changed=(not last or current[:2]!=last[:2])
     _retry_art=(art_retries and _now_t>=art_retries[0])
     if _changed or _retry_art:
      cover=None
      if _track_changed:
       last_art=None
       art_retries=[_now_t+0.55,_now_t+1.35,_now_t+2.4]
      if _retry_art:art_retries.pop(0)
      if _track_changed or _retry_art:
       try:
        cover=await asyncio.wait_for(artwork(info.thumbnail),2.5)
        if cover is not None:
         _sig=cover.tobytes()[::97]
         if _sig==last_art:cover=None
         else:last_art=_sig
       except Exception:pass
      if _changed or cover is not None:
       self.out.put(('now',(*current,cover)))
      last=current
     errs=0
     due=_now_t+0.25
   except Exception:
    errs+=1
    if errs>=4:
     selected=None;last=None;errs=0;self.out.put(('clear','연결이 끊겼어요. 재생 후 다시 연결해 주세요.'))
    else:
     due=time.monotonic()+0.35
   await asyncio.sleep(.09)

class Player:
 def __init__(self,g):
  self.g=g;self.room=g['room'];self.root=g['root'];self.cfg=self.room.cfg
  self.bridge=Bridge();self.connected=False;self.playing=False;self.current=None
  self.window=None;self.local=False;self.icon=None;self.seen=None
  self.frame=tk.Frame(self.room.c,bg=BG,highlightthickness=1,highlightbackground='#4c3566',padx=10,pady=9)
  self.cover=tk.Label(self.frame,bg='#211838',fg=PINK,text='♫',font=('Segoe UI Symbol',18))
  self.cover.place(x=0,y=0,width=46,height=46)
  self.title=tk.Label(self.frame,bg=BG,fg=CREAM,font=('Pretendard',10,'bold'),anchor='w')
  self.title.place(x=55,y=0,width=213,height=23)
  self.sub=tk.Label(self.frame,bg=BG,fg='#c8badb',font=('Pretendard',9),anchor='w')
  self.sub.place(x=55,y=23,width=232,height=22)
  self.button(self.frame,'×',self.hide).place(x=278,y=0,width=24,height=23)
  f=tk.Frame(self.frame,bg=BG);f.place(x=0,y=52,width=302,height=30)
  for text,fn in [('◀│',lambda:self.command('prev')),('▶',lambda:self.command('toggle')),('│▶',lambda:self.command('next')),('YouTube Music',lambda:self.open(HOME)),('연결 · 설정',self.settings)]:
   b=self.button(f,text,fn);b.pack(side='left',fill='both',expand=True,padx=1)
   if text=='▶':self.playbtn=b;b.configure(bg='#ff6088',activebackground='#ff7aa2',fg='white')
  self.busy=False
  q=tk.Frame(self.frame,bg=BG);q.place(x=0,y=87,width=302,height=30)
  tk.Label(q,text='24.12.31',fg=PINK,bg=BG,font=('Pretendard',10,'bold')).pack(side='left',padx=6)
  self.quickbuttons=[]
  for label,mode in [('▶ 순서대로','play'),('셔플 재생','shuffle')]:
   btn=self.button(q,label,lambda m=mode:self.quick(m))
   btn.configure(bg='#322352')
   btn.pack(side='left',fill='both',expand=True,padx=1)
   self.quickbuttons.append(btn)
  self.reset()
  if self.cfg.get('music_panel'):self.show()
  self.root.after(100,self.poll)
 def button(self,f,title,fn):
  return tk.Button(f,text=title,command=fn,relief='flat',bd=0,padx=3,pady=3,cursor='hand2',bg=PANEL,fg=CREAM,activebackground='#362659',activeforeground='white',font=('Pretendard',9,'bold'))
 def show(self):
  self.frame.place(x=12,y=52,width=324,height=139);self.frame.lift()
  self.cfg['music_panel']=True
 def hide(self):
  self.frame.place_forget();self.cfg['music_panel']=False;self.g['persist']()
 def toggle(self):
  if self.frame.winfo_manager():self.hide();return
  self.show();self.g['persist']()
 def quick(self,mode):
  if self.busy:return
  if self.window and self.window.winfo_exists():self.window.destroy()
  if self.local:self.stop_local()
  if self.bridge.thread:self.bridge.post('clear')
  self.busy=True
  for btn in self.quickbuttons:btn.configure(state='disabled')
  self.reset('Chrome에서 재생목록을 여는 중…')
  self.title.configure(text='24.12.31')
  def launch():
   try:
    result=subprocess.run([str(Path(__file__).with_name('LumiPlaylist.exe')),mode],
     creationflags=subprocess.CREATE_NO_WINDOW,timeout=28,capture_output=True,encoding='utf8',errors='replace')
    data=result.returncode,result.stdout.strip()
   except (OSError,subprocess.TimeoutExpired):data=8,''
   self.bridge.out.put(('quick',(mode,*data)))
  threading.Thread(target=launch,daemon=True).start()
 def reset(self,msg=None):
  self.current=None;self.connected=False;self.playing=False;self.icon=None
  self.cover.configure(image='',text='♫')
  self.title.configure(text='루미의 음악방')
  self.sub.configure(text=msg or '브라우저에서 음악을 틀고 연결해 주세요.')
  self.playbtn.configure(text='▶')
  self.room.life.music_on=False
 def open(self,url):
  if self.local:self.stop_local()
  if not webbrowser.open(url):self.sub.configure(text='기본 브라우저를 확인해 주세요.')
 def stop_local(self):
  if self.g['stream_out'] is not None:self.g['music']()
  self.local=False;self.reset()
 def random_music(self):
  if self.connected and self.playing:self.bridge.post('pause')
  if self.bridge.thread:self.bridge.post('clear')
  if self.local:self.stop_local()
  else:
   self.reset();self.g['music']();self.local=self.g['stream_out'] is not None
   if self.local:self.render_local()
  self.window.destroy()
 def render_local(self):
  self.playing=True;self.room.life.music_on=True
  self.title.configure(text='루미의 랜덤 음악')
  self.sub.configure(text='방 음악  ·  '+str(list(self.g['tracks']).index(self.g['last_song'])+1)+' / 4')
  self.playbtn.configure(text='Ⅱ')
 def command(self,action):
  if self.local:
   if action=='toggle':self.stop_local()
   elif action=='next':self.g['choose_track']();self.render_local()
   else:self.g['play_pos']=0
  elif self.connected:self.bridge.post(action)
  else:self.settings()
 def study(self):
  if not self.cfg.get('music_study'):return
  self.show()
  if self.local:return
  if self.connected:
   if not self.playing:self.bridge.post('play')
  else:self.open(safe_url(self.cfg.get('music_link','')) or LIBRARY)
 def settings(self):
  self.show()
  if self.window and self.window.winfo_exists():self.window.lift();return
  t=self.g['panel']('루미의 음악방');self.window=t;t.configure(bg=BG,padx=16,pady=14)
  def text(s,col=CREAM,size=10):
   b=tk.Label(t,text=s,bg=BG,fg=col,font=('Pretendard',size,'bold'));b.pack(anchor='w',pady=4);return b
  def row(*items):
   f=tk.Frame(t,bg=BG);f.pack(fill='x',pady=4)
   for title,fn in items:self.button(f,title,fn).pack(side='left',expand=True,fill='both',padx=2)
  text('♫  YouTube Music',PINK,14)
  row(('24.12.31  ▶ 순서대로',lambda:self.quick('play')),('24.12.31  셔플 재생',lambda:self.quick('shuffle')))
  text('① 기본 브라우저에서 로그인하고 원하는 곡을 재생하세요.')
  row(*[(name,lambda url=url:self.open(url)) for name,url in [('홈',HOME),('내 재생목록',LIBRARY),('좋아요 표시한 음악',LIKES)]])
  text('② 새로고침한 뒤 연결할 곡을 선택하세요.')
  text('브라우저가 같은 재생 창을 다른 탭과 공유할 수 있어요.','#d6b9d9',9)
  self.status=text('재생 중인 미디어 확인 중…','#ffdf9d')
  self.rows=tk.Frame(t,bg=BG);self.rows.pack(fill='x')
  def clear():
   if self.local:self.stop_local()
   else:self.bridge.post('clear')
   self.status.configure(text='연결을 해제했어요.')
  row(('새로고침',self.scan),('연결 해제',clear),('방 음악 끄기' if self.local else '방 음악 랜덤 재생',self.random_music))
  text('공부할 때 열 곡 또는 재생목록',PINK,11)
  link=tk.Entry(t,width=51,bg='#fff0f4',fg=BG,relief='flat',font=('Pretendard',10))
  link.insert(0,self.cfg.get('music_link',''));link.pack(fill='x',ipady=5,pady=3)
  study=tk.BooleanVar(t,value=self.cfg.get('music_study',False))
  tk.Checkbutton(t,text='공부 시작 시 연결한 음악 재생 · 미연결 시 링크 열기',variable=study,bg=BG,fg=CREAM,activebackground=BG,activeforeground=CREAM,selectcolor=PANEL,font=('Pretendard',9,'bold')).pack(anchor='w',pady=5)
  def save(start=False):
   raw=link.get().strip();url=safe_url(raw)
   if raw and not url:self.status.configure(text='music.youtube.com 곡 또는 재생목록 주소를 넣어 주세요.');return
   self.cfg.update(music_link=url,music_study=study.get(),music_panel=True)
   self.g['persist']();self.status.configure(text='저장했어요.')
   if start:self.open(url or LIBRARY)
  row(('저장',save),('저장하고 열기',lambda:save(True)),('닫기',t.destroy))
  self.scan()
 def scan(self):
  self.status.configure(text='재생 목록을 찾고 있어요…')
  self.bridge.post('list')
 def select(self,key):
  if self.local:self.stop_local()
  self.bridge.post('select',key);self.window.destroy()
 def poll(self):
  if self.local:self.render_local()
  while not self.bridge.out.empty():
   event,data=self.bridge.out.get()
   window=self.window and self.window.winfo_exists()
   if self.busy and event in ('clear','now'):continue
   if event=='quick':
    self.busy=False
    for btn in self.quickbuttons:btn.configure(state='normal')
    if self.local:continue
    mode,code,name=data
    message={0:('셔플' if mode=='shuffle' else '순서대로')+' 재생 중 · 연결은 설정에서',
             2:'Chrome에서 재생 여부를 확인해 주세요.',
             4:'Chrome에서 첫 곡을 열었어요.',
             8:'Chrome과 재생 도구를 확인해 주세요.'}
    self.sub.configure(text=message.get(code,'Chrome 로그인과 보관함을 확인해 주세요.'))
    if code==0 and name:self.bridge.post('match',name)
   elif event=='choices' and window:
    for child in self.rows.winfo_children():child.destroy()
    self.status.configure(text='제목을 눌러 연결하세요.' if data else '재생 중인 곡이 없어요. 재생 후 새로고침해 주세요.')
    for key,title,artist in data[:6]:
     self.button(self.rows,title[:29]+'  ·  '+artist[:16],lambda key=key:self.select(key)).pack(fill='x',pady=2)
   elif event=='error':
    if window:self.status.configure(text=data)
    if not self.local:self.sub.configure(text=data)
   elif event=='clear' and not self.local:self.reset(data)
   elif event=='now' and not self.local:
    title,artist,self.playing,art=data
    self.connected=True
    if art is not None or self.current!=(title,artist):
     if art is not None:
      self.icon=ImageTk.PhotoImage(art)
     elif self.current!=(title,artist):
      self.icon=None
     self.cover.configure(image=self.icon or '',text='' if self.icon else '♫')
    self.current=title,artist
    self.title.configure(text=title)
    self.sub.configure(text=('재생 중' if self.playing else '일시정지')+'  ·  '+artist)
    self.playbtn.configure(text='Ⅱ' if self.playing else '▶')
    self.room.life.music_on=self.playing
  self.root.after(200,self.poll)

