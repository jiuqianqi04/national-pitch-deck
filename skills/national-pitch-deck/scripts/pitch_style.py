"""WPS 16:9 stage design: brush mark, light ribbons and navigation.
Use short_mark() on a blank Stage, or pass an unlettered 16:9 picture to cover().
No default personal data, logos, academic affiliation or competition titles.
"""
from pathlib import Path
import os,math
from fontTools.ttLib import TTFont
from wps_stage import rgb,glow
from wps_wordmark import letter_paths
from wps_motion import gradient,transition,cues

ICE=[(0,'91E1FF',0),(.16,'E9F6FF',0),(.31,'FFFFFF',0),(.54,'E4F5FF',0),(.64,'B4CEDF',0),(.76,'FFFFFF',0),(1,'BADEFF',0)]
GOLD=[(0,'FFB342',0),(.21,'FFDF7F',0),(.43,'FFFFDD',0),(.68,'FFCF59',0),(.92,'F59A25',0),(1,'FFE483',0)]
TITLE_FONT=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts/STXINGKA.TTF'

def beam(a,name,x,y,w,h=1.5):
    q=a.shape(name,x,y,w,h,'183A8E')
    return gradient(q,[(0,'0666BF',1),(.22,'1A82D9',.22),(.46,'6EECFF',.02),(.51,'EDFFFF',0),(.67,'39BCFD',.28),(1,'0271CD',1)])

def sparkle(a,name,x,y,scale=1,color='FFD274'):
    parts=[]
    for k,(dx,dy,d,angle) in enumerate([(32,-2.1,.92,0),(4,-16,1.05,90)]):
        pts=[(x+i*scale,y+j*scale) for i,j in [(-dx,-dy),(-d,d),(dx,dy),(d,-d)]]
        q=a.poly(name+str(k),pts,'FFFFFF')
        gradient(q,[(0,color,1),(.48,'FFFCE1',0),(.53,'FFFFFF',0),(1,color,1)],angle)
        parts.append(q)
    r=1.82*scale
    q=a.shape(name+'·点',x-r,y-r,2*r,2*r,'FFFFFF',0,None,1,9)
    glow(q,color,scale*7,.24)
    return a.group(name,parts+[q])

def short_mark(a,word,font=TITLE_FONT,accent=2,x=38,y=130,scale=.958):
    """Four-character composition. 0-based accent index. Each glyph remains a native freeform."""
    if len(word)!=4 or not 0<=accent<=3:raise ValueError('四字字标要求四个字，强调字下标从 0 开始')
    glyphs=[]
    with TTFont(str(font)) as tt:
        for j,(dx,dy,w,h,sl,angle) in enumerate([(0,11,140,135,.12,-7),(138,8,132,130,.11,-4),(264,5,138,132,.145,-4),(395,4,143,130,.09,-4)]):
            if j==accent:dy=-17;h=168
            pts=next(letter_paths(tt,word[j],x+dx*scale,y+dy*scale,w*scale,h*scale,0,sl))
            sp=a.poly(f'题字{j+1}·{word[j]}',pts,'ECF8FF')
            sp.Rotation=angle
            gradient(sp,GOLD if j==accent else ICE,82)
            sh=sp.Shadow;sh.Visible=-1;sh.ForeColor.RGB=rgb('000F2C')
            sh.OffsetX=1;sh.OffsetY=4;sh.Blur=6;sh.Transparency=.17
            if j==accent:glow(sp,'FF9D16',2,.84)
            glyphs.append(sp)
    return a.group('项目题字',glyphs)

def cover(a,word,subtitle,photo=None,*,event='',details=(),font=TITLE_FONT,accent=2,highlight='',notes='',motion=True,editable_title=False):
    if (a.w,a.h)!=(960,540):raise ValueError('此版式以 960 × 540 磅为基准')
    if len(details)>2:raise ValueError('封面信息带最多两行，更多信息放备注')
    if not word.strip() or not subtitle.strip():raise ValueError('封面需项目名和定位句')
    outlined=not editable_title and len(word)==4 and all(0x3400<=ord(t)<=0x9fff for t in word)
    if outlined:
        if not Path(font).is_file():raise FileNotFoundError('缺少题字字体，不能静默切换普通文本。请指定已授权字体，或明确采用 editable_title=True')
        if accent not in range(4):raise ValueError('强调字下标需为 0–3')
        with TTFont(str(font)) as tt:
            if any(ord(c) not in tt.getBestCmap() for c in word):raise ValueError('字体缺字，请换字体或采用可编辑文字')
    s=a.slide('041B3C')
    if photo:a.photo('首图',photo,0,0,960,540)
    gradient(a.shape('封面光影',0,0,960,540,'092555'),[(0,'000E32',.03),(.33,'001743',.22),(.49,'053A83',.49),(.7,'0D2948',1),(1,'345681',1)],11)
    gradient(a.shape('底部景深',0,370,960,170,'031B46'),[(0,'031A48',1),(.78,'032773',.47),(1,'031847',.12)],90)
    if event:
        a.text('赛事名称',event,61,48,596,17.5,'F5FAFF',font='Noto Sans SC')
        a.poly('光标甲',[(34,57),(41,38),(50,38),(43,57)],'FFDC7F')
        a.poly('光标乙',[(46,57),(53,38),(56,38),(49,57)],'DDF1FF')
        beam(a,'赛事分界',8,71,376,1)
    if outlined:
        short_mark(a,word,font=font,accent=accent)
        sparkle(a,'标题高光',[111,240,369,497][accent],125,1.15)
    else:
        a.text('项目题字',word,45,193,512,min(89,472/max(1,len(word))),'FFF4CA',True,1,False,font='微软雅黑')
        sparkle(a,'标题高光',498,151,.87)
    band=a.poly('副题舷窗',[(0,295),(548,295),(503,347),(0,347)],'0B3377')
    gradient(band,[(0,'0A3879',1),(.29,'1B66C8',.54),(.61,'18569E',.40),(.99,'126ED8',1),(1,'196DD7',1)])
    beam(a,'风刃高光',20,346,507,1.55)
    sparkle(a,'下沿闪点',274,346,.76,'66CFFC')
    q=a.text('副标题',subtitle,51,319,529,29,'FCFFFF',font='Noto Sans SC')
    if highlight and highlight in subtitle:q.TextFrame.TextRange.Characters(subtitle.index(highlight)+1,len(highlight)).Font.Color.RGB=rgb('FFE597')
    plan=[('focus',.1,.83,['项目题字']),('focus',.58,.42,['标题高光']),('right',.69,.65,['副题舷窗','风刃高光']),('fade',.89,.43,['下沿闪点','副标题'])]
    for i,(label,value) in enumerate(details):
        y=383+i*44;w=284 if not i else 222;name=f'封面说明{i+1}'
        f=a.poly(name+'底色',[(49,y),(49+w,y),(31+w,y+32),(49,y+32)],'2264AC')
        gradient(f,[(0,'107DEF',.88),(.4,'189CF4',.68),(1,'2279DE',.47)])
        ln=a.line(name+'边缘',48+w,y+1,32+w,y+30,'7ED8FF',1)
        dot=a.shape(name+'外环',57.8,y+10.8,10.4,10.4,None,0,'FFDC7F',.9,9)
        d=a.shape(name+'内点',60.3,y+13.3,5.4,5.4,'FFDC7F',0,None,1,9)
        glow(d,'FFB132',3,.4)
        tx=a.text(name+'文字',label+'    '+value,78,y+15.7,w-45,14.4,'DCEDFF',font='Noto Sans SC')
        a.group(name,[f,ln,dot,d,tx]);plan.append(('right',1.27+i*.22,.57 if i else .52,[name]))
    for j,(y,h,c) in enumerate([(486,26,'1284F8'),(473,28,'70DBFF'),(463,21,'F5C260')]):
        q=a.poly('风线'+str(j),[(294+j*52,540),(960,y),(960,y+h),(434+j*43,540)],c)
        gradient(q,[(0,c,1),(.53,c,.4 if j!=2 else .78),(.75,'E3F7FF',.14 if j!=2 else .49),(1,c,1)],-7)
    if notes:a.note(notes)
    if motion:
        transition(s)
        cues(s,plan+[('right',.51,.82,['风线0','风线1','风线2'])])
    return s

def chapter(a,section,menu,active,current,total,headline,keyword=''):
    """Add a section bar to the current slide. Link names use the 导览· prefix."""
    if not 1<=len(menu)<=6 or active not in menu or len(set(menu))!=len(menu):raise ValueError('请检查导航数量和当前章节')
    gradient(a.shape('页眉光幕',0,0,960,54,'062263'),[(0,'00122E',.05),(.6,'0053BE',.43),(1,'0685D6',1)],90)
    panel=a.poly('题头切面',[(0,0),(213,0),(168,44),(0,44)],'194B7B')
    gradient(panel,[(0,'043578',0),(.7,'066ABB',.26),(1,'6BF0FF',.68)],-8)
    beam(a,'上沿光带',0,43,960,1.38)
    gradient(a.poly('倾斜切面',[(160,44),(205,.1),(220,.1),(174,44)],'82E5FF'),[(0,'35B9F5',1),(.42,'C4F4FF',.18),(.67,'1BB3FF',0),(1,'3567E8',1)],120)
    a.text('章节',section,30,21.5,147,28.4,'FFDC7F',False,font='华文行楷')
    step=585/len(menu)
    for i,m in enumerate(menu):
        x=252+step*i;w=step-22
        if active==m:
            hi=a.poly('进度高亮',[(x-8,41.6),(x+w+12,41.6),(x+w+25,2.8),(x+5,2.8)],'062C72')
            gradient(hi,[(0,'008CFE',1),(.7,'0399FF',.61),(1,'42B7FE',.26)],90)
            glow(a.line('当前环节',x+9,43,x+w-10,43,'FFE498',1.75),'FFBF2A',4,.53)
        a.text('导览·'+m,m,x,21.5,w,14.2,'FFDC7F' if active==m else 'C6E1F6',active==m,2,font='Noto Sans SC')
    a.text('页序',f'{current:02} / {total:02}',854,22,75,13,'B5E3FF',True,3,latin='DIN Next LT Pro')
    q=a.text('核心论点',headline,44,92,872,28.5,'FAFCFF',True,2,font='Noto Sans SC')
    if keyword and keyword in headline:
        run=q.TextFrame.TextRange.Characters(headline.index(keyword)+1,len(keyword))
        run.Font.Color.RGB=rgb('FFDC7F')
    return q

def style(page,name,text,hex_color):
    """Default callback for native_finish.finish. Apply to the named shapes only."""
    if name=='章节':return dict(ea='华文行楷',weight=False,size=28.4,palette='gold',spacing=1)
    if name=='核心论点':
        if hex_color=='FFDC7F':return dict(ea='华文行楷',size=42.4,palette='gold',weight=False,spacing=.6)
        return dict(size=28.5,weight=True,solid='FAFCFF',spacing=.25)
    if name in ('重点数字','青色数字') and all(ord(ch)<128 for ch in text):
        return dict(palette='aqua' if name=='青色数字' else 'number',italic=True,weight=True)
    if name=='验证目标':return dict(solid='FFFFFF',weight=True)
