import math
from PIL import Image, ImageDraw, ImageFont, ImageTk
from functools import lru_cache

FURN={
 'tv':('TV와 게임기',28,1.13,.45,'TV 게임'),
 'claw':('인형 뽑기',22,.76,.61,'인형 뽑기'),
 'tree':('크리스마스트리',16,.88,.88,'트리 꾸미기'),
 'sofa':('살구 소파',45,.98,.48,'소파에서 쉬기'),
 'table':('원목 협탁',25,.45,.45,'책 읽기'),
 'keys':('라벤더 피아노',30,1.19,.58,'피아노 연주'),
 'garden':('꽃 화단',15,.88,.45,'꽃에 물 주기'),
 'tank':('바다 수족관',24,.96,.48,'물고기 돌보기'),
 'tea':('딸기 티 테이블',18,.71,.64,'다과 시간')}
ALIAS={'tv':'desk','claw':'rack','tree':'rack','keys':'desk','garden':'pot','tank':'table','tea':'fridge'}
def draw_object(n,x,z,box,dot,ring,front):
 if n=='tv':
  box(x,z,0,2.17,.79,.61,'#95596b');box(x,z,.61,2.26,.85,.1,'#fec695')
  box(x,z,.71,.43,.24,.24,'#544057');box(x,z, .92,2.04,.19,1.27,'#352843')
  if front:
   box(x,z+.11,1.01,1.86,.03,1.09,'#4a719d')
   for j in range(7):box(x-.78+j*.25,z+.14,1.12,.21,.04,.13+j%3*.15,'#9ce4c4')
   dot(x+.48,z+.14,1.84,.16,'#ffdc80')
   for j in (-1,1):
    box(x+j*.48,z+.41,.16,.76,.05,.31,'#472f50');dot(x+j*.47,z+.46,.3,.07,'#ffbb8f')
  return
 if n=='claw':
  box(x,z,0,1.43,1.03,.75,'#e58499');box(x,z-.4,.75,1.36,.15,1.52,'#835d91')
  for u in (-.64,.64):box(x+u,z,.74,.11,1,1.52,'#f7aec2')
  if front:
   for j,col in enumerate(('#efbb7b','#a6cbf3','#eb95a4')):
    u=x-.39+j*.39
    for side in (-1,1):dot(u+.11*side,z,1.12,.076,col)
    dot(u,z,.97,.185,col)
    for side in (-1,1):dot(u+.065*side,z+.08,.98,.028,'#43314d')
   box(x,z+.48,.65,1.42,.25,.19,'#ffe6b1')
   dot(x-.35,z+.51,.92,.098,'#f3638b');box(x,z+.52,.16,.62,.06,.32,'#58304b')
  box(x,z,2.23,1.51,1.12,.28,'#e7768f')
  for j in range(5):dot(x-.52+j*.26,z+.56,2.37,.066,'#ffedb8')
  return
 if n=='tree':
  box(x,z,.02,.56,.56,.5,'#b97256')
  for j in range(18):
   radius=.84-j*.035+.04*(j%5)
   ring(x,z,.5+j*.111,radius,radius,'#398475' if j%5!=4 else '#7eb994')
  dot(x,z,2.55,.19,'#ffcf54')
  for j in range(5):dot(x+.19*math.cos(j*1.257-1.57),z,2.55+.19*math.sin(j*1.257-1.57),.08,'#ffe28a')
  return

 if n=='keys':
  for u in (-1,1):box(x+u,z,.02,.19,.94,.94,'#76577f')
  box(x,z-.3,.35,2.34,.36,1.48,'#a385bd')
  box(x,z-.29,1.82,2.4,.46,.09,'#e4beeb')
  box(x,z+.14,.87,2.36,.78,.17,'#b995ce')
  if front:
   for j in range(16):box(x-.99+.132*j,z+.27,1.04,.129,.4,.06,'#fff7db')
   for j in (0,1,3,4,5,7,8,10,11,12,14):box(x-.924+.132*j,z+.2,1.1,.06,.19,.055,'#352c54')
   for u in (-.19,.19):box(x+u,z-.08,1.19,.37,.06,.47,'#fff2da')
 elif n=='garden':
  box(x,z,.05,1.73,.78,.52,'#b77654');box(x,z,.51,1.78,.85,.12,'#ffd1a1');box(x,z,.64,1.62,.68,.04,'#754550')
  for i in range(7):
   u=x-.69+i*.23;v=z+(-.14 if i%2 else .14);h=1.1+.14*(i%3)
   box(u,v,.66,.05,.05,h-.66,'#639569')
   dot(u+.075,v,h-.25,.105,'#86bb7c')
   for du,dh in ((-.11,0),(.11,0),(0,.11),(0,-.11)):dot(u+du,v,h+dh,.11,('#ff8f9a','#fff1b5','#c19cfc')[i%3])
   dot(u,v+.08,h,.08,'#ffd14a')
 elif n=='tank':
  box(x,z,.03,1.81,.83,.75,'#766888');box(x,z,.78,1.92,.96,.13,'#efbf92')
  box(x,z,.91,1.83,.84,1.04,'#78d8e1')
  side=1 if front else -1
  for j in range(3):
   u=x-.48+.48*j;v=z+side*.44;h=1.2+.23*(j%2)
   dot(u,v,h,.13,'#ffa969');dot(u+.16,v,h,.082,'#ffe7a6');dot(u-.05,v+side*.08,h,.03,'#422a44')
   for k in range(3):dot(u-.16,v,h+.13+.1*k,.025,'#d6fcff')
  box(x,z,1.95,1.93,.94,.14,'#625775')
 elif n=='tea':
  ring(x,z,.07,.41,.39,'#915667');box(x,z,.08,.23,.23,.66,'#b57664')
  ring(x,z,.72,.72,.64,'#b57874');ring(x,z,.79,.72,.64,'#ffe1c4')
  for u in (-.36,.36):
   ring(x+u,z+.09,.81,.2,.16,'#fff9ee');box(x+u,z+.09,.82,.22,.21,.19,'#ffadb7')
   ring(x+u,z+.09,1.02,.096,.09,'#984f41')
  dot(x,z-.2,1,.22,'#fff5da');dot(x,z-.2,1.22,.085,'#ff7179')

@lru_cache(maxsize=48)
def code_frame(phase):
 tex=Image.new('RGBA',(320,188),'#141529');d=ImageDraw.Draw(tex)
 d.rectangle((0,0,319,25),fill='#343149');d.rectangle((0,26,29,187),fill='#25223b')
 for j,c in enumerate(('#ff797b','#ffde89','#83e6b5')):d.ellipse((10+j*14,8,18+j*14,16),fill=c)
 try:font=ImageFont.truetype('consolab.ttf',19)
 except OSError:font=ImageFont.load_default()
 d.text((66,0),'lumi.py',font=font,fill='#ffdca0')
 lines=[('def play(cat):','#ec8aff'),('  for i in range(3):','#6cdaff'),('    cat.jump()','#ffe089'),('    cat.purr()','#89e3c6'),('play(kitty)','#d6b4ff'),('print("Lumi!")','#ff9ba9')]
 for j,(s,col) in enumerate(lines):
  y=30+j*25;count=phase*3+12-sum(len(q[0]) for q in lines[:j])
  if count<0:break
  d.text((8,y),str(j+1),font=font,fill='#9288b4')
  d.text((39,y),s[:count],font=font,fill=col)
  if (count<len(s) or j==5) and phase%4<2:
   x=40+d.textlength(s[:count],font=font);d.rectangle((x,y,x+5,y+20),fill='white')
 return tex

def screen(room,typing):
 c=room.c
 if not typing or room.desk_near:
  c.itemconfigure(room.ide,state='hidden');room.last_code=None;return
 a=room.life.people[typing[0]]
 phase=int((room.life.clock-a['since'])*5)%32
 key=(phase,room.pos('desk'),room.rot('desk'),room.pitch,room.yaw)
 if key!=room.last_code:
  x,z=room.pos('desk')
  def pt(u,h):
   dx,dz=room.offset('desk',u,-.215)
   return tuple(round(v*2) for v in room.project(x+dx,z+dz,h))
  A,B,C=pt(-.786,2.67),pt(.786,2.67),pt(-.786,1.74)
  if B[0]-A[0]<4:c.itemconfigure(room.ide,state='hidden');return
  ox,oy=A[0],min(A[1],B[1])
  layer=Image.new('RGBA',(B[0]-A[0]+2,abs(A[1]-B[1])+C[1]-A[1]+2))
  room.texture(layer,code_frame(phase),*((u-ox,v-oy) for u,v in (A,B,C)))
  pic=ImageTk.PhotoImage(layer.resize((layer.width//2,layer.height//2),Image.Resampling.LANCZOS))
  c.itemconfigure(room.ide,image=pic,state='normal');room.code_photo=pic;room.last_code=key
  c.coords(room.ide,ox/2,oy/2)
 c.tag_raise(room.ide,room.bg)
THEMES=('기본','숲속 정원','별밤 극장','딸기 카페')
BASIC={'bed':'침대','desk':'컴퓨터 책상','mini':'미니 책상','shelf':'책장','pot':'화분','fridge':'냉장고','rack':'행거'}
NAMES={**{k:v[0] for k,v in FURN.items()},**BASIC}
# Body, trim, highlights and ornament.
PALETTES=(None,('#447b65','#78b696','#cef1c1','#fff2a7'),('#363365','#7463b2','#b5aaed','#ffda7d'),('#ae475c','#f38d9e','#ffe0d4','#fff7e2'))
def finish(col,t):
 if not t:return col
 rgb=tuple(int(col[k:k+2],16) for k in (1,3,5))
 lum=sum(rgb)/3
 target=PALETTES[t][0 if lum<119 else 1 if lum<184 else 2]
 return '#'+''.join('%02x'%round(.14*u+.86*int(target[k:k+2],16)) for k,u in zip((1,3,5),rgb))
def decorate(n,x,z,t,box,dot,ring):
 if not t:return
 w,v,h={'tree':(.44,0,1.2),'tv':(.8,0,2.19),'claw':(.5,0,2.51),'bed':(1.67,0,1.48),'desk':(1.48,-.46,1.41),'mini':(.81,-.3,.78),'shelf':(.78,0,2.57),'fridge':(.46,0,2.59),'rack':(.88,0,2.37),'pot':(.32,0,1.25),'sofa':(.73,-.32,1.13),'table':(.31,0,.99),'tank':(.78,0,2.09),'tea':(.49,-.26,.81),'keys':(.99,-.26,1.92),'garden':(.72,0,1.42)}[n]
 color=PALETTES[t][3]
 for sign in (-1,1):
  u=x+sign*w;b=z+v
  if n=='bed':u=x+1.81;b=z+sign*.94
  if n=='mini' and sign==1:continue
  if t==1:
   box(u,b,h,.13,.13,.23,'#679963')
   for dx,dy in ((-.09,0),(.09,0),(0,.11)):dot(u+dx,b,h+.25+dy,.09,'#8bd385')
   dot(u,b+.045,h+.26,.072,color)
  elif t==2:
   dot(u,b,h+.13,.122,color)
   for dx,dy in ((-.13,0),(.13,0),(0,.14)):dot(u+dx,b,h+.13+dy,.043,'#fff3c9')
  else:
   dot(u,b,h+.085,.16,color);dot(u,b,h+.235,.096,'#f44d66')
   dot(u+.04,b,h+.32,.048,'#72b471')
 if n in ('sofa','desk','shelf','keys','rack','fridge'):
  for j in range(-2,3):dot(x+j*w*.28,z+v,h+.035+.05*(j%2),.052,color)
@lru_cache(maxsize=64)
def preview(n,t):
 im=Image.new('RGB',(456,270),('#ffeada','#def2df','#e7e0ff','#ffe2e8')[t]);pen=ImageDraw.Draw(im)
 size={'tree':83,'tv':89,'claw':83,'bed':75,'desk':72,'shelf':82,'fridge':82,'rack':84,'keys':95,'tank':95,'garden':106,'mini':107}.get(n,119)
 center={'tree':1.31,'tv':1.1,'claw':1.28,'bed':.67,'desk':1.07,'shelf':1.21,'fridge':1.23,'rack':1.2,'keys':.95,'tank':1,'mini':.87}.get(n,.63)
 def P(x,z,y):return 228+size*(x*.87-z*.49),135+size*((x*.49+z*.87)*.42-(y-center)*.9)
 def box(x,z,y,w,l,h,c):
  c=finish(c,t);a=x-w/2;b=x+w/2;q=z-l/2;r=z+l/2
  def face(pts,f):
   col='#'+''.join('%02x'%int(int(c[k:k+2],16)*f) for k in (1,3,5))
   pen.polygon([P(*p) for p in pts],fill=col,outline='#62374d',width=2)
  face([(a,r,y),(b,r,y),(b,r,y+h),(a,r,y+h)],.85)
  face([(b,q,y),(b,r,y),(b,r,y+h),(b,q,y+h)],.68)
  face([(a,q,y+h),(b,q,y+h),(b,r,y+h),(a,r,y+h)],1)
 def ring(x,z,y,w,l,c):
  u,v=P(x,z,y);pen.ellipse((u-w*size,v-l*.43*size,u+w*size,v+l*.43*size),finish(c,t),'#63384d',2)
 def dot(x,z,y,r,c):
  u,v=P(x,z,y);r*=size;pen.ellipse((u-r,v-r,u+r,v+r),c,'#643d54',1)
 if n in ALIAS:draw_object(n,0,0,box,dot,ring,True)
 elif n=='sofa':
  box(0,0,.06,1.94,.94,.4,'#c36565');box(0,-.35,.46,1.94,.24,.67,'#f7987e')
  for u in (-.38,.38):box(u,.12,.46,.75,.69,.16,'#ffbe90')
  for u in (-.87,.87):box(u,.12,.46,.2,.7,.38,'#ef9178')
 elif n=='table':
  box(0,0,.03,.79,.76,.87,'#c07863')
  for y in (.12,.51):box(0,.4,y,.71,.05,.32,'#f6b97f');dot(0,.46,y+.16,.045,'#ffeaac')
  box(0,0,.9,.9,.9,.08,'#ffd2a0')
 elif n=='bed':
  box(0,0,0,3.85,2.26,.46,'#b96361');box(1.81,0,.4,.21,2.3,1.04,'#ffa682')
  box(-.09,0,.46,3.59,2.17,.37,'#fff2d4');box(1.11,0,.83,.85,1.6,.21,'#fff9ed')
  box(-.62,0,.58,2.59,2.28,.34,'#ff91a2')
 elif n in ('desk','mini'):
  w,h=(3.8,1.3) if n=='desk' else (2.12,.68)
  for x in (-w*.43,w*.43):
   for z in (-.48,.48):box(x,z,0,.14,.14,h,'#b26356')
  box(0,0,h,w,1.35,.13,'#ffc58c')
  if n=='desk':
   box(0,-.2,1.43,.17,.24,.6,'#604665');box(0,-.2,1.65,1.75,.14,1.09,'#744a74');box(0,.36,1.43,1.18,.39,.07,'#f8bdd0')
  else:box(0,0,.81,1,.48,.05,'#fff2d4');box(.67,-.2,.81,.08,.08,.66,'#ecab6a');dot(.67,-.2,1.49,.22,'#ffdc98')
 elif n=='shelf':
  for x in (-.9,.9):box(x,0,0,.12,.72,2.46,'#de865c')
  for j in range(4):
   box(0,0,j*.81,1.92,.74,.12,'#ffc584')
   if j<3:
    for k in range(8):box(-.69+.19*k,.04,.12+j*.81,.17,.49,.49+.05*(k%3),('#ff9582','#78beb1','#fed397')[k%3])
 elif n=='fridge':
  box(0,0,0,1.28,1,2.58,'#aadbd2')
  for y,h in ((.1,1.5),(1.66,.84)):box(0,.54,y,1.16,.1,h,'#bcefe8');box(.4,.62,y+.14,.09,.08,.4,'#ffbd78')
 elif n=='pot':
  box(0,0,0,.69,.69,.62,'#f6806e')
  for x,y in ((-.22,.84),(.22,.84),(0,1.12)):dot(x,0,y,.29,'#66bd88')
 elif n=='rack':
  for x in (-.98,.98):box(x,0,0,.08,.08,2.3,'#df9277')
  box(0,0,2.27,2.1,.09,.09,'#ffcf99');box(0,0,.14,2,.68,.09,'#d18a67')
 decorate(n,0,0,t,box,dot,ring)
 return im.resize((152,90),Image.Resampling.LANCZOS)
