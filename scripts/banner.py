"""Optional: rebuild animated header. pip install Pillow; requires DejaVu fonts."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math, random
ROOT = Path(__file__).resolve().parents[1]
W,H=900,260
F='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
B='/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'
def f(size,bold=False):return ImageFont.truetype(B if bold else F,size)
rng=random.Random(27)
cells=[(x,y,rng.random()) for x in range(25) for y in range(25)]
frames=[]
for i in range(48):
    im=Image.new('RGB',(W,H),'#000000')
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((1,1,W-2,H-2), radius=13, fill='#000000', outline='#45235b',width=2)
    for x in range(14,W-12,22):
        for y in range(12,H-12,22):d.point((x,y),fill='#1b1022')
    d.rounded_rectangle((14,14,245,246),radius=10,fill='#000000',outline='#372043')
    for x,y,r in cells:
        xx,yy=29+x*8,29+y*8
        dist=math.hypot(x-12,y-12)
        angle=math.atan2(y-12,x-12)
        ring=abs(dist-10)<.65 or abs(dist-7)<.48
        # A stylized orbital shield, not an actual contribution graph.
        shield=(7<=x<=17 and 5<=y<=12) or (13<=y<=19 and abs(x-12)<=(20-y)*.85)
        sweep=(angle-i*math.tau/48)%math.tau
        c='#130b1c'
        if ring:c='#4a256d' if sweep>0.6 else '#b57aff'
        if shield:c='#6328a0' if r<.4 else '#8b43d9'
        if shield and ((8<=x<=11 and y==x+3) or (11<=x<=16 and y==25-x)):c='#d9b4ff'
        if ring and sweep<.24:c='#e9d5ff'
        d.rounded_rectangle((xx,yy,xx+6,yy+6),radius=1,fill=c)
    d.text((32,220),'ORBITAL DEFENCE',font=f(12,True),fill='#b57aff')
    d.text((270,24),'PROFILE://AADI-27',font=f(13,True),fill='#ae91c3')
    d.text((270,54),'AADI ATTREY',font=f(50,True),fill='#b57aff',stroke_width=0)
    d.text((273,121),'SECURITY ANALYST / RESEARCHER',font=f(20,True),fill='#b57aff')
    d.text((273,154),'Hyderabad, IN  |  Cybersecurity',font=f(15),fill='#ab9ab9')
    d.line((273,185,865,185),fill='#372043',width=1)
    prompt=['detect --threats','investigate --signals','defend --systems'][i//16]
    d.text((273,205),'~ $ '+prompt,font=f(19),fill='#cca4ff')
    n=d.textlength('~ $ '+prompt,font=f(19))
    if i%8<5:d.rectangle((277+n,206,287+n,225),fill='#b57aff')
    for j in range(9):
        v=5+int(11*(math.sin(i*.4+j*.65)+1)/2)
        d.rounded_rectangle((806+j*7,226-v,809+j*7,226),radius=1,fill='#9333ea')
    frames.append(im.convert('P',palette=Image.Palette.ADAPTIVE,colors=64))
frames[0].save(ROOT/'assets/banner.gif',save_all=True,append_images=frames[1:],duration=110,loop=0,optimize=True)
