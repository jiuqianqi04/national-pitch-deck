"""Apply native PPTX text gradients + internal links to a WPS-created copy.
WPS COM on some versions reports success while dropping both settings.
This module retains existing text runs, chart workbooks and effect IDs.
Only apply to a new unsigned PPTX. Reopen in WPS and inspect its render.
"""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as E
import re,posixpath
A='{http://schemas.openxmlformats.org/drawingml/2006/main}'
P='{http://schemas.openxmlformats.org/presentationml/2006/main}'
R='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
PK='{http://schemas.openxmlformats.org/package/2006/relationships}'
palette={
 'pearl':[(0,'FFFFFF'),(.27,'F6FDFF'),(.50,'CDE8FF'),(.59,'FFFFFF'),(.99,'C9E4FF')],
 'gold':[(0,'FFD25D'),(.28,'FFF5BD'),(.46,'FFF4B0'),(.54,'FFD25A'),(.82,'FFBA39'),(1,'FFE881')],
 'aqua':[(0,'F5FFFF'),(.26,'BEFBFF'),(.58,'61E7FF'),(1,'249EFF')],
 'number':[(0,'FFF5B0'),(.36,'FFE59A'),(.52,'FFBF43'),(.81,'FFE682'),(1,'FFAC19')],
 'silver':[(0,'B9D9FF'),(.35,'FFFFFF'),(.52,'E9F2FF'),(.86,'B5E3FF'),(1,'EFFAFF')],
 'blue':[(0,'62E5FE'),(.25,'1FC8FE'),(1,'1263C8')],
 'bars':[(0,'FFF5B7'),(.32,'FFCD54'),(1,'FB8F20')]
}
def serialize(root):
    return E.tostring(root,encoding='UTF-8',xml_declaration=True,standalone=True)

def paint(el,preset,angle=88):
    choices=[k for k in el if k.tag in [A+x for x in ('noFill','solidFill','gradFill','blipFill','pattFill','grpFill')]]
    idx=el.index(choices[0]) if choices else (1 if el.find(A+'ln') is not None else 0)
    for q in choices:el.remove(q)
    g=E.Element(A+'gradFill',rotWithShape='1');gs=E.SubElement(g,A+'gsLst')
    for pos,c in palette[preset]:
        stop=E.SubElement(gs,A+'gs',pos=str(round(pos*100000)))
        E.SubElement(stop,A+'srgbClr',val=c)
    E.SubElement(g,A+'lin',ang=str(int((angle%360)*60000)),scaled='0')
    el.insert(idx,g)

def setrun(run,spec):
    pr=run.find(A+'rPr')
    if pr is None:pr=E.Element(A+'rPr');run.insert(0,pr)
    if 'palette' in spec:
        if ('Noto Sans SC' in [z.get('typeface') for z in pr] and not spec.get('ea')
            and re.search(r'[\u3400-\u9fff]',run.findtext(A+'t',''))):
            raise ValueError('本机 WPS 的可变中文字体使用渐变时会断笔。请改用实色，或改用验证过的静态字形。')
        paint(pr,spec['palette'],spec.get('angle',88))
    if 'solid' in spec:
        color=pr.find(A+'solidFill/'+A+'srgbClr')
        if color is None:raise ValueError('请选择带 RGB 实色填充的文字')
        color.set('val',spec['solid'])
    if 'weight' in spec:pr.set('b',str(int(spec['weight'])))
    if 'size' in spec:pr.set('sz',str(int(spec['size']*100)))
    if 'italic' in spec:pr.set('i',str(int(spec['italic'])))
    if 'spacing' in spec:pr.set('spc',str(round(spec['spacing']*100)))
    if 'offset' in spec:pr.set('baseline',str(round(spec['offset']*1000)))
    for key in ('ea','latin'):
        if key not in spec:continue
        f=pr.find(A+key)
        if f is not None:
            f.attrib.clear();f.set('typeface',spec[key])
        else:
            f=E.SubElement(pr,A+key,typeface=spec[key])

def finish(src,out,styles,nav=None,charts=None):
    """styles(slide_number, object_name, run_text, original_hex) -> dict of changes.
    nav maps shape name to destination slide, 1-based. charts maps 1-based chart
    numbers (as in chart1.xml) to a list of palette keys in series order.
    """
    src=Path(src).resolve(strict=True);out=Path(out).resolve()
    if out.exists():raise FileExistsError(out)
    if src.suffix.lower()!='.pptx' or out.suffix.lower()!='.pptx':raise ValueError('需使用 PPTX')
    nav=nav or {};charts=charts or {}
    with ZipFile(src) as zin:
        files=set(zin.namelist())
        if any(k.startswith('_xmlsignatures/') for k in files):raise ValueError('不更改签名文稿')
        slides=E.fromstring(zin.read('ppt/presentation.xml')).find(P+'sldIdLst')
        rels={x.get('Id'):posixpath.normpath(posixpath.join('ppt',x.get('Target'))).lstrip('/') for x in E.fromstring(zin.read('ppt/_rels/presentation.xml.rels'))}
        targets=[rels[e.get(R+'id')] for e in slides]
        if any(not 1<=j<=len(targets) for j in nav.values()):raise ValueError('目标页越界')
        changes={};nc=0;nl=0
        for n,path in enumerate(targets,1):
            q=E.fromstring(zin.read(path));dir_=posixpath.dirname(path)
            relfile=dir_+'/_rels/'+posixpath.basename(path)+'.rels'
            tree=E.fromstring(zin.read(relfile))
            for sh in q.iter(P+'sp'):
                mark=sh.find(P+'nvSpPr/'+P+'cNvPr');name=mark.get('name')
                if name in nav and n!=nav[name]:
                    if mark.find(A+'hlinkClick') is not None:raise ValueError('已有链接，请先核对目标 '+name)
                    rid='rJump'+str(nav[name])
                    target=posixpath.relpath(targets[nav[name]-1],dir_)
                    while any(r.get('Id')==rid and r.get('Target')!=target for r in tree):rid+='x'
                    if not any(r.get('Id')==rid for r in tree):
                        E.SubElement(tree,PK+'Relationship',Id=rid,Type=R[1:-1]+'/slide',Target=target)
                    h=E.Element(A+'hlinkClick',action='ppaction://hlinksldjump')
                    h.set(R+'id',rid);mark.insert(0,h);nl+=1
                for run in sh.iter(A+'r'):
                    color=run.find(A+'rPr/'+A+'solidFill/'+A+'srgbClr')
                    spec=styles(n,name,run.findtext(A+'t',''),color.get('val') if color is not None else None)
                    if spec:setrun(run,spec);nc+=1
            changes[path]=serialize(q);changes[relfile]=serialize(tree)
        for ix,spec in charts.items():
            path='ppt/charts/chart'+str(ix)+'.xml'
            q=E.fromstring(zin.read(path))
            series=q.findall('.//{*}ser')
            if len(series)!=len(spec):raise ValueError('系列数量不同')
            for z,style in zip(series,spec):
                sp=z.find('{*}spPr')
                if sp is None:raise ValueError('需要已有图表颜色')
                paint(sp,style,90)
            changes[path]=serialize(q)
        with ZipFile(out,'x',compression=ZIP_DEFLATED) as zout:
            for i in zin.infolist():
                zout.writestr(i,changes[i.filename] if i.filename in changes else zin.read(i.filename))
    return {'styled_runs':nc,'links':nl,'pages':len(targets)}
