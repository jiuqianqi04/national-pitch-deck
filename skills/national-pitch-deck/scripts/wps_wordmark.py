"""Turn a few licensed display glyphs into WPS freeform outlines.
Requires fontTools. Use only for short decorative marks; body copy stays native text.
"""
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from wps_stage import rgb,fill,stroke
from wps_motion import gradient

class PathPen(BasePen):
    def __init__(self,gs):
        super().__init__(gs);self.contours=[]
    def _moveTo(self,p): self.contours.append([p])
    def _lineTo(self,p): self.contours[-1].append(p)
    def _curveToOne(self,b,c,d):
        a=self._getCurrentPoint()
        # Densify curves for WPS builds that insert an extra node for cubic segments.
        n=6 if max(abs(a[0]-d[0]),abs(a[1]-d[1]))>90 else 3
        for i in range(1,n+1):
            t=i/n;u=1-t
            self._lineTo(tuple(u*u*u*a[j]+3*u*u*t*b[j]+3*u*t*t*c[j]+t*t*t*d[j] for j in (0,1)))
    def _closePath(self): pass
    def _endPath(self): pass

def letter_paths(tt,word,x,y,width,height,gap=3,slant=.06):
    if not word:raise ValueError('缺少字标文本')
    glyphs=tt.getGlyphSet()
    paths=[]
    for s in word:
        glyph=tt.getBestCmap().get(ord(s))
        if not glyph:raise ValueError('字体没有汉字 '+s)
        pen=PathPen(glyphs);glyphs[glyph].draw(pen)
        paths.append(pen.contours)
    top=max(v for rings in paths for ring in rings for _,v in ring)
    bot=min(v for rings in paths for ring in rings for _,v in ring)
    w=(width-gap*(len(word)-1))/len(word)
    def shift(u,v):return u+slant*(v-bot)
    for i,rings in enumerate(paths):
        l=min(shift(*p) for ring in rings for p in ring);r=max(shift(*p) for ring in rings for p in ring)
        def cv(u,v):return (x+i*(w+gap)+(shift(u,v)-l)*w/(r-l),y+(top-v)*height/(top-bot))
        anchor=cv(*rings[0][0])
        result=[anchor]
        for ring in rings:
            vec=[cv(*p) for p in ring]
            result.extend([*vec,vec[0],anchor])
        yield result

def wordmark(stage,word,file,x,y,w,h,gap=3,slant=.06):
    with TTFont(file) as tt: paths=list(letter_paths(tt,word,x,y,w,h,gap,slant))
    front=[];back=[]
    for i,(s,pts) in enumerate(zip(word,paths)):
        shadow=stage.poly('字标金属侧面 '+str(i+1)+s,[(x-1.15,y+2.9) for x,y in pts],'347FC2')
        gradient(shadow,[(0,'4F86C8',0),(.5,'31557A',0),(.75,'9AC7E3',0),(1,'477799',0)],90)
        sh=stage.poly('字标正面 '+str(i+1)+s,pts,'FFFFFF')
        gradient(sh,[(0,'FBFEFF',0),(.16,'BEDFF8',0),(.425,'FFFFFF',0),(.48,'F0FAFF',0),(.51,'92BEE8',0),(.67,'C7E1FA',0),(.91,'FFFFFF',0),(1,'FFDEA6',0)],82)
        front.append(sh);back.append(shadow)
    return stage.group('项目字标 · '+word,back+front)
