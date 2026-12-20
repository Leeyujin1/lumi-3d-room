import tkinter as tk
from PIL import Image,ImageTk,ImageDraw,ImageOps
import math
class GrowthCard(tk.Canvas):
 def __init__(self,root,life):
  super().__init__(root,height=82,width=865,bg=root.cget('bg'),highlightthickness=0)
  self.life=life;self.last=None
  self.bind('<Configure>',lambda e:self.refresh(getattr(self,'minutes',0)))
 def warning(self,s):
  self.delete('warning')
  self.create_rectangle(458,6,self.winfo_width()-10,76,fill='#452d51',outline='',tags='warning')
  self.create_text(635,41,text=s,fill='#ffdfa5',tags='warning')
 def refresh(self,minutes):
  self.minutes=minutes
  life=self.life;w=life.data['wear'];W=max(865,self.winfo_width())
  key=(minutes,w,W,life.ex['pin'])
  if key==self.last:self.delete('warning');return
  self.last=key;self.delete('all')
  level,xp=divmod(int(minutes),60)
  def rounded(x,y,r,b,radius,color):
   self.create_polygon(x+radius,y,r-radius,y,r,y,r,y+radius,r,b-radius,r,b,r-radius,b,x+radius,b,x,b,x,b-radius,x,y+radius,x,y,fill=color,smooth=True,splinesteps=20)
  def label(x,y,s,size,color,anchor='w'):
   self.create_text(x,y,anchor=anchor,text=s,font=('Malgun Gothic',size,'bold'),fill=color)
  def star(x,y,r,color):
   self.create_polygon(*[v for j in range(8) for v in (x+r*(.32 if j%2 else 1)*math.cos(j*math.pi/4),y+r*(.32 if j%2 else 1)*math.sin(j*math.pi/4))],fill=color)
  rounded(0,2,W,82,19,'#72476b')
  rounded(0,0,W,79,18,'#372741')
  rounded(2,2,W-2,77,16,'#493252')
  rounded(5,5,445,74,14,'#3a2947')
  self.create_oval(17,8,81,72,fill='#ffd993',outline='')
  self.create_oval(20,11,78,69,fill='#ffbed4',outline='')
  pic=life.frame(w,0,0) if w>=3 else life.clothes[w-1] if w else life.g['pictures']['friend']
  raw=ImageTk.getimage(pic);raw=raw.crop(raw.getbbox())
  if life.ex['pin']:
   import posebook
   raw=posebook.pin_sprite(life,raw,life.ex['pin'],False)
  raw=raw.crop((0,0,raw.width,int(raw.height*.62)))
  raw=ImageOps.fit(raw,(112,112),Image.Resampling.LANCZOS,centering=(.5,.28))
  mask=Image.new('L',raw.size);ImageDraw.Draw(mask).ellipse((0,0,111,111),fill=255)
  tile=Image.new('RGBA',raw.size);tile.paste(raw,(0,0),mask)
  self.portrait=ImageTk.PhotoImage(tile.resize((56,56),Image.Resampling.LANCZOS))
  self.create_image(49,40,image=self.portrait)
  for x,y,r in ((19,16,6),(78,60,7),(85,51,3),(12,26,3)):star(x,y,r,'#fff1af')
  label(97,22,'루미 성장 기록',12,'#fff1f5')
  rounded(223,11,294,34,11,'#ffdf99')
  label(258,22,'Lv. '+str(level+1),10,'#61304f','center')
  label(426,23,f'{xp} / 60 XP',10,'#ffd5e9','e')
  rounded(98,40,425,50,5,'#715472')
  if xp:
   end=98+327*xp/60
   rounded(98,40,end,50,min(5,(end-98)/2),'#ff87bb')
   self.create_line(101,42,end-2,42,fill='#ffc4df',width=2)
   star(end,45,7,'#fff3ba')
  label(98,62,f'다음 레벨까지 {60-xp} XP',9,'#e8cde4')
  for j in range(6):star(336+j*16,62,5,'#ffe1a0' if xp>=(j+1)*10 else '#785b80')
  for j,(title,value,c) in enumerate((('하트',str(minutes//5),'#ff97bf'),('집중 시간',str(minutes)+'분','#9ce3d3'),('누적 XP',str(minutes),'#ffda8a'))):
   x=455+j*(W-461)/3
   if j:self.create_line(x,19,x,60,fill='#725273')
   x+=14;y=39
   if not j:label(x,y,'♥',18,c)
   elif j==1:
    self.create_oval(x,y-10,x+20,y+10,outline=c,width=2)
    self.create_line(x+10,y-6,x+10,y,x+15,y+3,fill=c,width=2)
   else:star(x+10,y,12,c);star(x+20,y-10,4,c)
   label(x+32,25,title,9,'#e2c8e5')
   label(x+32,49,value,14 if len(value)<7 else 11,'#fff8ed')

