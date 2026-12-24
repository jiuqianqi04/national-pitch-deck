"""Named WPS-native effects. Seconds are relative to the opening of each slide."""
from wps_stage import rgb

def gradient(shape,stops,angle=0):
    """Ordered list of (0..1 position, hex RGB, 0..1 transparency), first=0, last=1."""
    if not(len(stops)>=2 and stops[0][0]==0 and stops[-1][0]==1 and
           all(0<=s[2]<=1 for s in stops) and
           all(a[0]<b[0] for a,b in zip(stops,stops[1:]))):
        raise ValueError('渐变位置应从 0 到 1 严格递增，透明度范围 0 到 1')
    f=shape.Fill;f.Visible=-1;f.Solid()
    f.ForeColor.RGB=rgb(stops[0][1]);f.BackColor.RGB=rgb(stops[-1][1])
    f.TwoColorGradient(1,1);f.GradientAngle=angle%360
    gs=f.GradientStops
    gs.Item(1).Transparency=stops[0][2]
    gs.Item(2).Transparency=stops[-1][2]
    for i,(pos,c,tr) in enumerate(stops[1:-1],2):
        gs.Insert2(rgb(c),pos,tr,i,0.)
    if gs.Count!=len(stops):raise RuntimeError('WPS 未保留全部渐变色标')
    return shape

def transition(s,effect=3849):
    st=s.SlideShowTransition
    st.EntryEffect=effect;st.Speed=3;st.AdvanceOnClick=-1;st.AdvanceOnTime=0
    try:st.Duration=.52
    except Exception:pass

def reveal(s,shape,kind='fade',start=.0,duration=.5):
    """With-previous entrances, no automatic slide advance. Group complex marks first."""
    effects={'fade':(10,None),'right':(22,2),'up':(22,1),'left':(22,4),'down':(22,3),'focus':(48,None),'rise':(34,None),'wheel':(21,None)}
    k,d=effects[kind]
    fx=s.TimeLine.MainSequence.AddEffect(shape,k,0,2)
    if d:fx.EffectParameters.Direction=d
    fx.Timing.Duration=duration;fx.Timing.TriggerDelayTime=start
    return fx

def cues(s,plan):
    """plan = [(kind, start_s, duration_s, [unique shape names...]), ...]."""
    byname={s.Shapes.Item(i).Name:s.Shapes.Item(i) for i in range(1,s.Shapes.Count+1)}
    if len(byname)!=s.Shapes.Count:raise ValueError('请先为各顶层对象取唯一名称')
    used=set()
    for kind,delay,duration,names in plan:
        for name in names:
            if name in used:raise ValueError('同一对象重复入场 '+name)
            used.add(name)
            reveal(s,byname[name],kind,delay,duration)
    return len(used)

def trace(stage,shape,points,start=.0,duration=1.0):
    """Animate a dot along absolute slide coordinates. Its resting point is the last point.
    Keep the shape's design-time centre at the destination so PNG export remains meaningful.
    """
    cx=shape.Left+shape.Width/2;cy=shape.Top+shape.Height/2
    if len(points)<2 or abs(cx-points[-1][0])+abs(cy-points[-1][1])>1:
        raise ValueError('把轨迹末点放在对象中心，确保动画和静态预览一致')
    fx=stage.s.TimeLine.MainSequence.AddEffect(shape,149,0,2)
    fx.Timing.Duration=duration;fx.Timing.TriggerDelayTime=start
    path=' '.join(f'{"L" if i else "M"} {(x-cx)/stage.w:.6f} {(y-cy)/stage.h:.6f}' for i,(x,y) in enumerate(points))
    fx.Behaviors.Item(1).MotionEffect.Path=path+' E'
    return fx
