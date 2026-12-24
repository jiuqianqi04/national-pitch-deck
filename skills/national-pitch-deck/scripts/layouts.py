"""Editable WPS layouts for a 960 x 540 pt Stage. Pictures stay uncoupled from labels."""
from dataclasses import dataclass
from math import isfinite
from pathlib import Path

@dataclass(frozen=True)
class Theme:
    bg: str
    ink: str
    secondary: str
    key: str
    accent: str
    title: str = '微软雅黑'
    body: str = '微软雅黑'
    digits: str = 'DIN Next LT Pro'

# The colours are starting values for design work, not colour samples or brand codes.
THEMES = {
    'night': Theme('061830','F6FAFF','CBDFEF','8ADBFF','FFD37D'),
    'steel': Theme('0E1925','FAFCFF','BCCAD4','58D9DA','FFB856'),
    'signal': Theme('F7F9FB','131E2C','36485B','095B9F','AC301D'),
    'orchard': Theme('073D32','FFFBEA','D4EDDC','A7F0C2','FFCF72'),
    'terra': Theme('421D1B','FFF5E8','EECFB5','FFD58F','FFDE9A','华文中宋'),
    'ink': Theme('FAF6EC','302B24','574F42','17665F','98422E','华文中宋'),
    'community': Theme('FCFAF5','112F2E','36584D','07634F','A94212'),
}

def crop_box(src_w,src_h,w,h,focus=(.5,.5)):
    """Largest window at destination aspect ratio, centred near a normalised focal point."""
    if any(not isfinite(x) or x<=0 for x in (src_w,src_h,w,h)):
        raise ValueError('图片与目标尺寸须为正数')
    fx,fy=focus
    if not (0<=fx<=1 and 0<=fy<=1):
        raise ValueError('焦点是原图内的比例坐标，范围 0 至 1')
    rw=min(1,w*src_h/(h*src_w))
    rh=min(1,h*src_w/(w*src_h))
    l=max(0,min(1-rw,fx-rw/2));t=max(0,min(1-rh,fy-rh/2))
    return (l,t,min(1,l+rw),min(1,t+rh))

def frame(a,name,file,rect,focus=(.5,.5),fit=False):
    """Fill a scene frame, or contain a complete screenshot / evidence photo with fit=True."""
    from PIL import Image
    x,y,w,h=rect
    with Image.open(Path(file)) as im:
        iw,ih=im.size
        if im.getexif().get(274,1)!=1:
            raise ValueError('先核对照片的 EXIF 方向并使用已转正副本')
    cr=crop_box(iw,ih,w,h,focus)
    if fit:
        k=min(w/iw,h/ih)
        return a.photo(name,file,x+(w-k*iw)/2,y+(h-k*ih)/2,k*iw,k*ih)
    return a.photo(name,file,x,y,w,h,crop=cr if cr!=(0,0,1,1) else None)

def _check(a):
    if (a.w,a.h)!=(960,540):raise ValueError('本组参数按 960 × 540 磅计算')

def caption(a,t,section,headline,*,focus='',left=42,width=876,size=31):
    from wps_stage import rgb
    a.line('题头标线',left,33,left+28,33,t.accent,3)
    a.text('章节名',section,left+39,33,width-39,14,t.key,True,font=t.body)
    q=a.text('主标题',headline,left,80,width,size,t.ink,True,font=t.title)
    if focus:
        if focus not in headline:raise ValueError('强调词必须在主标题中')
        q.TextFrame.TextRange.Characters(headline.index(focus)+1,len(focus)).Font.Color.RGB=rgb(t.accent)
    return q

def foot(a,t,source,page=None):
    if source:a.text('来源与边界',source,42,515,807,12,t.secondary,False,font=t.body)
    if page is not None:a.text('页码',str(page),850,515,68,12.5,t.secondary,True,3,latin=t.digits)

def scene(a,title,subtitle,picture,*,theme='night',eyebrow='',credit='',page=None,focus=(.71,.5),
          font='华文行楷',size=86,notes='',title_width=550):
    """Full-bleed section divider. Use pitch_style.cover for the white/gold competition opening."""
    from wps_motion import gradient
    _check(a)
    t=THEMES[theme]
    if not 0<title_width<=876:raise ValueError('请检查题名可用宽度')
    s=a.slide(t.bg)
    frame(a,'主场景',picture,(0,0,960,540),focus)
    gradient(a.shape('文字区渐隐',0,0,960,540,t.bg),
             [(0,t.bg,.04),(.32,t.bg,.23),(.61,t.bg,.85),(.85,t.bg,1),(1,t.bg,1)],0)
    if eyebrow:
        a.line('引题标线',46,60,75,60,t.accent,3)
        a.text('引题',eyebrow,86,60,title_width-40,15,t.ink,True,font=t.body)
    a.text('项目名',title,40,219,title_width,size,t.ink,font!='华文行楷',font=font)
    a.text('定位句',subtitle,48,305,title_width,23,t.ink,True,font=t.body)
    if credit:a.text('场景说明',credit,48,474,680,14,t.secondary,False,font=t.body)
    if page is not None:a.text('页码',str(page),850,512,68,12,t.ink,True,3,latin=t.digits)
    if notes:a.note(notes)
    return s

def sequence(a,section,headline,steps,*,theme='night',focus='',source='',page=None,notes='',contain=()):
    """Three narrative beats. steps are (photo, focal point, short heading, one line of explanation)."""
    _check(a)
    if len(steps)!=3:raise ValueError('此构图只用于三个真实步骤，其他情况按内容改版')
    t=THEMES[theme];s=a.slide(t.bg)
    caption(a,t,section,headline,focus=focus)
    for i,(file,fp,label,detail) in enumerate(steps):
        x=42+294*i
        frame(a,'步骤图'+str(i+1),file,(x,132,288,228),fp,fit=i+1 in contain)
        a.text('序号'+str(i+1),f'{i+1:02}',x,398,34,20,t.accent,True,latin=t.digits)
        a.text('步骤'+str(i+1),label,x+39,397,249,21,t.ink,True,font=t.title)
        a.text('说明'+str(i+1),detail,x,443,288,15,t.secondary,False,font=t.body)
    foot(a,t,source,page)
    if notes:a.note(notes)
    return s

def callout(a,name,start,elbow,end,*,theme='night',radius=6):
    """A numbered point and two leader segments, all native. Add the text in the adjacent free area."""
    t=THEMES[theme]
    x,y=start
    if radius<=0 or any(not (0<=u<=a.w and 0<=v<=a.h) for u,v in (start,elbow,end)):
        raise ValueError('标注点或引线已越出画布')
    if x<radius or x>a.w-radius or y<radius or y>a.h-radius:
        raise ValueError('标注圆点已越出画布')
    if start==elbow or elbow==end:raise ValueError('请为引线选择两个不同的端点')
    parts=[a.line(name+'折线',*start,*elbow,t.accent,1.6),
           a.line(name+'横线',*elbow,*end,t.accent,1.6),
           a.shape(name+'锚点',x-radius,y-radius,2*radius,2*radius,t.accent,0,t.bg,1.4,9)]
    return a.group(name,parts)

def comparison(a,section,headline,picture,rows,*,theme='signal',focus='',source='',page=None,
               image_focus=(.5,.5),keep_whole=False,notes=''):
    """Two or three short findings alongside one photo. Each item has a title and one supporting line."""
    _check(a)
    if len(rows) not in (2,3):raise ValueError('需要两到三条真实发现')
    t=THEMES[theme]
    s=a.slide(t.bg)
    caption(a,t,section,headline,focus=focus)
    frame(a,'主体图',picture,(42,134,493,330),image_focus,fit=keep_whole)
    pitch=330/len(rows)
    for i,(label,detail) in enumerate(rows):
        y=134+i*pitch
        a.line(f'分隔{i}',572,y,918,y,t.key,.85,.5)
        a.text(f'发现{i}',label,572,y+pitch*.33,346,21,t.ink,True,font=t.title)
        a.text(f'依据{i}',detail,572,y+pitch*.69,346,16,t.secondary,False,font=t.body)
    foot(a,t,source,page)
    if notes:a.note(notes)
    return s

