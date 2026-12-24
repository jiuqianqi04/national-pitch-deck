# WPS 版式与动效调用

先按 [封面与动画](cover-motion.md) 完成题字。这里的 scene 只用于章节或明确要求简洁文字的页面。脚本均在同一技能的 scripts 子目录，使用 Windows Python、pywin32、fontTools、Pillow，封装修订另需 lxml。只向本次项目写生成物。给 Python 启动参数加 -B，避免在技能目录写缓存。

## 内页从参考到函数

在制作脚本起始处将实际技能目录下的 scripts 加入 sys.path。传入的文件来自本次项目。文件名替换为有授权的原图。以下片段可在已有 Stage 上组合，开稿、回读和导出见 [制作手册](production.md)。

| 画面 | 对象与参数 |
|---|---|
| 右侧主图、左侧标题的章节引导 | scene(a, title, subtitle, picture, theme='night', focus=(.7,.5))。图的焦点和文字区冲突时换镜头或重排。 |
| 三个连续动作或三类现场 | sequence 的 steps 每项是图片路径、焦点、动作标题、一句说明。contain=(3,) 表示第 3 张完整显示。照片可满裁，界面或证据用 contain。 |
| 主图与两三项发现 | comparison 的 rows 是标题与说明的二元组。keep_whole=True 用于含有信息的界面或材料。正文溢出优先减句、改宽或分到下一页。 |
| 自由定位与局部放大 | frame(a, 名称, 图片, (左,上,宽,高), focus=(.5,.5), fit=False)。焦点是原图内 0–1 比例；fit=True 不裁边。要框定精确局部，用 a.photo 的 crop=(左,上,右,下) 归一化源图边界。 |
| 硬件、人物、配饰的标注 | callout(a, 名称, 起点, 转折点, 终点, theme=...) 的三点均是页面磅坐标。起点落在对象上，末端旁另放可编辑文字。避免亮字覆盖物体亮边。 |
| 标题和页脚 | caption 在当前页放章节名和标题。focus 必须是标题中的原文。foot 放来源和页码。传入 THEMES 中的 Theme 对象。 |

~~~python
from layouts import THEMES, caption, foot, frame, callout, sequence, comparison
from wps_motion import cues, transition

def annotate(a, photo, label, note, source):
    t = THEMES['steel']
    s = a.slide(t.bg)
    caption(a, t, '结构设计', '从整机看关键部件')
    frame(a, '整机', photo, (40, 122, 560, 344), fit=True)
    # 在渲染图中核实实际部件位置，再换成该部件的坐标。
    callout(a, '部件引线', (448, 275), (570, 190), (642, 190), theme='steel')
    a.text('部件名称', label, 655, 190, 266, 21, t.accent)
    a.text('作用', note, 655, 231, 266, 16, t.secondary, False)
    foot(a, t, source)
    transition(s)
    cues(s, [('fade', .15, .38, ['部件引线','部件名称']),
             ('fade', .55, .4, ['作用'])])
    return s

def three_steps(a, steps, source):
    s = sequence(a, '体验流程', '从观察到复核', steps, theme='night',
                 contain=(3,), source=source)
    transition(s)
    cues(s, [('fade', .12+i*.39, .45,
              [n+str(i+1) for n in ('步骤图','序号','步骤','说明')])
             for i in range(3)])
    return s
~~~

## 如何按题材转换

night 深蓝白金、steel 石墨青、signal 浅底蓝红、orchard 深绿暖黄、terra 暗红铜金、ink 纸色青绿、community 暖白松绿。主题仅提供底色、主字、辅字、关键色、强调色和字体。要让它们真正不同，必须换主体、光照和图文关系。例如果树与土壤做前景、背光绿叶形成远景，适合 orchard；人物配饰适合 ink 浅底放大，实拍工艺可在 terra 底上排连续特写。每个项目的辅助色从自己的素材中选。

## 失败处理

- 页面尺寸、裁切框、焦点、字宽不满足脚本约束时改参数，禁止通过拉伸、截断和整页截图规避。无法拿到原始图时可保留完整截图，在旁边放可编辑解读。
- 仅有两步就用双图，只有一组数据就实画一组。不要为函数凑数。Stage.text 的纵坐标是中心，frame、shape 与 photo 的纵坐标是顶边。
- WPS 不能启动时确认 KWPP 注册和交互桌面。若用户指定 WPS，说明无法完成的实测环节。若允许其他工具，保留原生文字和对象，在可用软件重开验收；不要声称已在 WPS 验证。

