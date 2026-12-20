import ctypes,re,sys
from pathlib import Path
W=Path(__file__).resolve().parents[2]/'work'/'voice'
sys.path.insert(0,str(W.parent/'lib'))
def greeting(hour):
 return 18 if 5<=hour<12 else 21 if 12<=hour<18 else 24 if 18<=hour<22 else 27

class Study:
 def __init__(self,file):
  self.file=file
  self.total=int(file.read_text()) if file.exists() else 0
  self.last=None
  self.away=0
 def start(self):
  self.last=0
  self.away=0
 def tick(self,now):
  earned=0
  if self.last is not None:
   elapsed=int(now)-self.last
   if studying():
    if self.last and 0<elapsed<=5:earned=elapsed
    self.away=0
   else:self.away+=min(5,elapsed)
   self.last=None if self.away>=300 else int(now)
  if earned:
   self.total+=earned
   tmp=self.file.with_suffix('.tmp')
   tmp.write_text(str(self.total));tmp.replace(self.file)
  mins=self.total//60
  return f'Lv.{1+mins//60}   ·   {mins} XP   ·   ♥ {mins//5}   ·   집중 {mins}분'
def studying():
 user=ctypes.windll.user32
 user.GetForegroundWindow.restype=ctypes.c_void_p
 buf=ctypes.create_unicode_buffer(512)
 user.GetWindowTextW(ctypes.c_void_p(user.GetForegroundWindow()),buf,512)
 return bool(re.search(r'인프런|inflearn|[|] 학습 페이지|Visual Studio Code',buf.value,re.I))
