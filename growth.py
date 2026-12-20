from PIL import Image,ImageDraw,ImageFont,ImageTk
from math import sin,cos,pi

def card(minutes,failed=False):
    level,xp=divmod(minutes,60)
    im=Image.new('RGB',(1080,366),'#fff5f8')
    d=ImageDraw.Draw(im)
    def box(x,y,w,h,r,c):
        d.rounded_rectangle((3*x,3*y,3*(x+w),3*(y+h)),3*r,c)
    def label(x,y,s,size,color='#512b50',anchor='lm'):
        d.text((3*x,3*y),s,font=ImageFont.truetype('malgunbd.ttf',3*size),fill=color,anchor=anchor)
    def star(x,y,r,color):
        d.polygon([(3*(x+cos(i*pi/2)*r),3*(y+sin(i*pi/2)*r)) if i%1==0 else (3*(x+cos(i*pi/2)*r*.38),3*(y+sin(i*pi/2)*r*.38)) for i in [j/2 for j in range(8)]],color)
    box(1,3,358,118,20,'#f3dbe9')
    box(1,1,358,118,20,'#ffffff')
    box(14,12,68,68,34,'#f7eeff')
    box(18,16,60,60,30,'#8052ba')
    box(19,16,58,57,29,'#9566cf')
    label(48,31,'LV',11,'#fff0bf','mm')
    label(48,51,str(level+1),26 if level<99 else 19,'white','mm')
    star(75,24,10,'#ffbc50')
    star(19,63,7,'#ff94bb')
    label(98,25,'루미',17)
    label(340,26,f'{xp} / 60 XP',14,'#ad366e','rm')
    box(98,42,242,11,6,'#f3eaf5')
    if xp:
        width=round(242*xp/60)
        for i in range(width*3):
            t=i/(width*3)
            c=tuple(round(a+(b-a)*t) for a,b in zip((156,102,220),(255,112,163)))
            d.line((294+i,142,294+i,142),fill=c)
            d.line((294+i,126,294+i,159),fill=c)
        mask=Image.new('L',(width*3,34))
        ImageDraw.Draw(mask).rounded_rectangle((0,0,width*3-1,33),16,255)
        im.paste('#f3eaf5',(294,126,294+width*3,160),mask.point(lambda p:255-p))
    label(98,68,'공부 기록 저장 실패' if failed else f'다음 레벨까지 {60-xp} XP',12,'#805580')
    box(14,86,332,25,12,'#fff2f7')
    label(31,98,f'♥ {minutes//5}',13,'#c43470')
    label(170,98,f'집중 {minutes}분',12,'#72435f','mm')
    label(329,98,f'누적 {minutes} XP',12,'#72435f','rm')
    return im.resize((360,122),Image.Resampling.LANCZOS)

def refresh(widget,seconds,failed=False):
    key=(seconds//60,failed)
    if getattr(widget,'current',None)!=key:
        widget.photo=ImageTk.PhotoImage(card(*key))
        widget.configure(image=widget.photo)
        widget.current=key
