"""Frame selection and sprite-local hair pin attachment for the 3D room."""
from PIL import Image,ImageTk,ImageOps
from functools import lru_cache
import math
import numpy as np

PINS=('없음','별 리본','루비 하트','벚꽃','초승달','나비','딸기')
BEATS={'desk':.51,'back':.51,'bed':5.8,'keys':.58,'pot':2.7,'garden':2.9,'mini':3,'rack':3.6,'sofa':4,'shelf':5,'wash':2.9,'bath':1.3,'fridge':2.8,'table':1.4,'tank':2.5,'tea':3.4,'kitchen':2.4}
@lru_cache(maxsize=10)
def atlas(path,cols,rows):
 with Image.open(path) as src:
  sheet=src.convert('RGBA')
 if path.name=='hang1.png':
  sheet.putalpha(sheet.getchannel('A').point(lambda a:max(0,min(255,(a-216)*9))))
 alpha=np.asarray(sheet.getchannel('A'))>115
 h,w=alpha.shape
 def divider(counts,i,total,num):
  mid=round(i*total/num)
  if i in (0,num):return mid
  radius=round(total*.044)
  return min(range(mid-radius,mid+radius),key=lambda v:counts[v]*5+abs(v-mid)*.12)
 result=[None]*(cols*rows)
 xs=[divider(alpha.sum(axis=0),i,w,cols) for i in range(cols+1)]
 for c in range(cols):
  band=alpha[:,xs[c]:xs[c+1]]
  counts=band.sum(axis=1)
  ys=[divider(counts,i,h,rows) for i in range(rows+1)]
  for row in range(rows):
   tile=sheet.crop((xs[c],ys[row],xs[c+1],ys[row+1]))
   rect=tile.getchannel('A').point(lambda v:255 if v>115 else 0).getbbox()
   result[row*cols+c]=tile.crop(rect)
 return result
def action(life,n,a,w,x,z,key):
 cat=n=='kitty';r=life.r;t=life.clock-a['since']
 cx,cz=r.pos(a['target'])
 dx,dz=cx-x,cz-z
 if key=='bed':dx,dz=r.offset('bed',1,0)
 if key=='sofa':dx,dz=(0,1) if a['target']=='lounge' else r.offset('sofa',0,1)
 if key=='bath':dx,dz=.20-x,5.55-z
 if key=='wash':dx,dz=1.98-x,5.89-z
 flip=dx*r.c0+dz*r.s0>0
 rear=dz*r.c0-dx*r.s0<-.22*math.hypot(dx,dz)
 if key=='shelf' and rear:return None
 if key=='desk' and rear:key='back'
 beat=BEATS[key]
 phase=int(t%beat>=beat*(.72 if key=='mini' else .47))
 if key=='shelf':phase=int(.96<t<a['until']-a['since']-1)
 if key=='rack':phase=int(1.35<t<4.85)
 if key=='bed':phase=int(t%8>5.8)
 token='action',key,w,cat,flip,phase
 if token not in life.outfits:
  atlas=frames(life.directory,key)
  base=4*(w-3)+2*int(cat)
  im=atlas[base+phase]
  if flip:im=ImageOps.mirror(im)
  seated=key in ('desk','back','mini','sofa','tea','garden','keys')
  target=(129 if cat else 166) if seated else (140 if cat else 193)
  if key=='bed':factor=(141 if cat else 186)/im.width
  else:factor=target/max(v.height for v in atlas[base:base+2])
  im=im.resize((round(im.width*factor),round(im.height*factor)),Image.Resampling.LANCZOS)
  pic=ImageTk.PhotoImage(im);life.outfits[token]=pic;life.dressed.add(str(pic))
 return life.outfits[token]
def pin_sprite(life,im,pin,cat,bed=False,side=1):
 if not pin:return im
 # Find the head in the opaque rows rather than the rectangular image padding.
 alpha=np.asarray(im.getchannel('A'))>150
 occupied=np.flatnonzero(alpha.sum(axis=1)>4)
 if not len(occupied):return im
 start,end=occupied[0],occupied[-1];h=end-start
 y=round(start+h*(.16 if cat else .145))
 if bed:
  y=round(start+h*.28)
 row=np.flatnonzero(alpha[y])
 if not len(row):return im
 if bed:
  x=int(row[0]+(row[-1]-row[0])*(.24 if side<0 else .76))
 else:
  # Ignore small loose props near the hair by selecting the largest contiguous run.
  pieces=np.split(row,np.where(np.diff(row)>3)[0]+1)
  chunk=max(pieces,key=len)
  x=round(chunk[0]+(chunk[-1]-chunk[0])*(.77 if side>0 else .23))
 s=max(12,round(min(h*(.235 if cat else .205),44))) if not bed else max(13,round(h*.32))
 art=ImageOps.contain(life.pins[pin-1],(s,s),method=Image.Resampling.LANCZOS)
 if side<0:art=ImageOps.mirror(art)
 result=im.copy()
 result.alpha_composite(art,(min(im.width-art.width,max(0,x-art.width//2)),max(0,y-art.height//2)))
 return result
def pin_side(life,i):
 a=life.people[i];r=life.r
 if a['state']=='use':
  if a['target']=='bed':
   dx,dz=r.offset('bed',1,0)
   return 1 if dx*r.c0+dz*r.s0>0 else -1
  x,z=r.pos(a['target'])
  return -1 if (x-a['x'])*r.c0+(z-a['z'])*r.s0>0 else 1
 if a['state']=='idle':
  k=life.g['hovered'].get(i,(0,None))[1]
  return -1 if k in (0,1,2,3,13,14,15) else 1
 return -a.get('face',-1)

def frames(root,key):
 return atlas(root/('action_'+key+'.png'),4,4)
PAIRED=('hug','nap','toy','sync','pillow')
def together(life):
 return life.pair in ('hug','nap','toy','groom','nurse','festival') or (life.data['wear'] and life.pair in PAIRED)
def extra(life,n,a,w,job,t):
 if not w:return
 cat=int(n=='kitty')
 if a['state']=='pair' and job in PAIRED:
  name=('feather' if job=='toy' else job)+str((w-1)//3)
  cols=rows=3;base=3*((w-1)%3)
  beat={'toy':.32,'hug':.72,'nap':1.35,'sync':.67,'pillow':.37}[job]
  phase=(0,1,2,1)[int(t/beat)%4]
  height=186
 elif a['state']=='doing' and job=='hang':
  name='hang'+str((w-1)//3);cols=4;rows=3
  base=4*((w-1)%3)+2*cat;phase=int(t%2.5>1.05)
  height=163 if cat else 216
 elif w>=3 and job in ('clean','puzzle','sticker','snacking') and a['state'] in ('doing','pair'):
  name='action_'+('cookplay' if job=='snacking' else job);cols=rows=4
  base=4*(w-3)+2*cat;phase=int(t/.73)%2
  height=131 if cat else 165
 else:return
 token=('play',name,base,phase)
 if token not in life.outfits:
  tiles=atlas(life.directory/(name+'.png'),cols,rows)
  group=tiles[base:base+(3 if cols==3 else 2)]
  ratio=height/max(pic.height for pic in group)
  if cols==3:ratio=min(ratio,325/max(pic.width for pic in group))
  im=group[phase]
  pic=ImageTk.PhotoImage(im.resize((round(im.width*ratio),round(im.height*ratio)),Image.Resampling.LANCZOS))
  life.outfits[token]=pic;life.dressed.add(str(pic))
 return life.outfits[token]

def cooking(life,n,x,z,t):
 cat=int(n=='kitty')
 dx,dz=life.r.pos('kitchen')
 flip=(dx-x)*life.r.c0+(dz-z)*life.r.s0>0
 phase=int(t%3.2>2.05)
 token=('cook_default',cat,flip,phase)
 if token not in life.outfits:
  tiles=atlas(life.directory/'cook_default.png',2,2)
  im=tiles[2*cat+phase]
  if flip:im=ImageOps.mirror(im)
  h=140 if cat else 193
  pic=ImageTk.PhotoImage(im.resize((round(h*im.width/im.height),h),Image.Resampling.LANCZOS))
  life.outfits[token]=pic
 return life.outfits[token]

def look(life,w,cat,k):
 token=('look',w,cat,k)
 if token not in life.outfits:
  flip=k<4 or k>12
  direction=(8-k)%16 if flip else k
  sheet,col=((3,0),(1,1),(1,0),(4,0),(0,0),(4,1),(2,0),(2,1),(3,1))[direction-4]
  tile=atlas(life.directory/f'lookset{sheet}.png',4,4)[4*(w-3)+cat*2+col]
  if flip:tile=ImageOps.mirror(tile)
  height=140 if cat else 193
  pic=ImageTk.PhotoImage(tile.resize((round(height*tile.width/tile.height),height),Image.Resampling.LANCZOS))
  life.outfits[token]=pic;life.dressed.add(str(pic))
 return life.outfits[token]
