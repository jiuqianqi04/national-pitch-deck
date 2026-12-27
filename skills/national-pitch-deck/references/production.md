# 在 WPS 制作、回读和录制

## 准备

使用 Windows 交互桌面的 Python 3.10+、pywin32、Pillow、fontTools 和 lxml。视频另需 FFmpeg，默认 libx264，确认显卡支持后可用 h264_nvenc。将本技能 scripts 的实际绝对路径加入当前制作脚本的 sys.path，不改用户全局环境。脚本、图片、临时文稿和录屏写入本次项目目录，技能目录只保存通用资源。建议使用 python -B -X utf8 运行，以免写入缓存。

确认 KWPP.Application 已注册。它的 Name 可能返回 Microsoft PowerPoint，应以 WPS 窗口标题、类名和实际渲染为准。不要结束现有 Office 进程，切换文稿时始终通过最初的对象引用工作。

## 仅在采用经典白金方案时使用的两页骨架

准备两张 16:9 的无字场景图，主物体放在右侧，左侧留出正文的暗区。将脚本与两张图片放在同一项目目录，在脚本开始处插入本技能的 scripts 路径。将示例内容换成项目证据。使用全新输出名。

~~~python
from pathlib import Path
from wps_stage import Stage, connect
from pitch_style import cover, chapter, style
from wps_motion import transition, cues
from native_finish import finish

root = Path(__file__).resolve().parent
raw = root / '初稿.pptx'
final = root / '演示.pptx'
with Stage() as a:
    cover(a, '星海智巡', '风电叶片缺陷复检与追踪系统',
          root/'windfarm.png', event='中国国际大学生创新大赛',
          highlight='复检与追踪', accent=2,
          details=[('参赛组别','高教主赛道 · 创意组'),('项目阶段','概念验证')],
          notes='概念项目。图片为场景示意。')
    s = a.slide()
    a.photo('场景示意', root/'field.png', 0,0,960,540)
    chapter(a,'试点计划',['项目介绍','验证方法'],'验证方法',2,2,
            '寻找首座试点风场','试点风场')
    a.text('验证目标','两轮巡检，能否更快找回同一处缺陷？',
           47,209,592,23,'FFFFFF',font='Noto Sans SC')
    a.text('重点数字','20',46,301,112,58,'FFFFFF',latin='DIN Next LT Pro')
    a.text('范围','台风机（拟议规模）',126,310,254,19,'DBEEFF')
    a.note('仅为试点邀请。具体机组数、数据权限和周期仍需协商。')
    transition(s)
    cues(s,[('right',.1,.55,['验证目标']),('focus',.7,.48,['重点数字','范围'])])
    a.save(raw)

finish(raw,final,style,{'导览·项目介绍':1,'导览·验证方法':2})
app = connect()
p = app.Presentations.Open(str(final),-1,0,-1)
try:
    for i in range(1,p.Slides.Count+1):
        s = p.Slides(i)
        s.Export(str(root/f'preview-{i:02}.png'),'PNG',1920,1080)
        print(i,s.Shapes.Count,s.TimeLine.MainSequence.Count)
finally:
    p.Close()
~~~

## 视觉与对象

- 画布以磅为单位。Stage.text 的 y 是文本框垂直中心，照片和形状的 y 是顶边。长句超宽会报错，先缩短句子或改布局。文字图层可读命名，动画通过唯一名称找对象。
- pitch_style.cover 默认使用本机 STXINGKA.TTF 的字形轮廓制作四字题名，不随技能分发字体。用 accent 选择强调字，0 代表首字。缺字体或缺字会报错，请先选择可用的授权字体；非四字标题按语义另排。缺少字体不能把整页栅格化。检查连笔相撞、内部空洞与错字。数字示例用 DIN Next LT Pro，正文 Noto Sans SC，章节华文行楷，换机前检查字体替代。
- stage.photo 的 crop 参数是原图归一化的左、上、右、下边界。避免将数据图或证据裁去来源。可用 stage.group 将圈、发光点和引线组合，动画只指向组合。如果光点单独运动，不要先把它合入组。
- wps_motion.gradient 的色标由位置、RGB 色值、透明度组成，0 为不透明。用 Insert2 写入中间色标。正文中文长句用实色，渐变给金色行楷、少量数字、底层蒙版或自由曲线。曾出现 WPS 交互界面正常而 PNG 笔画断裂，须核对重开后的导出和放映。
- wps_motion.cues 的每条记录依次给效果名、相对入场秒数、时长和顶层对象名列表。可选 fade、right、left、up、down、focus、rise、wheel。trace 的点坐标以页面左上角为原点，对象设计时的中心需落在终点。位置、原图和引线按动作依次入场。不要为每个文字碎片增加一次翻页点击。
- wps_evidence.four_pair_chart 只适用于四类、两条数列的非负比较。第一行三列为表头，后面四行各为类别和两个数值。其他数据维度应重设区域，不得为了画图补造实验。finish 的 charts={1:['blue','bars']} 给 chart1.xml 中的两个系列分别设定渐变。验证默认空系列已移除，工作簿和缓存一致。
- native_finish.finish 在 WPS 生成的未签名新稿中补上原生字效和内部链接，保留原文件。回读后核对导航目标、动画数和字体。可为特定项目定义自有样式回调。部分图表系列和文字渐变的 WPS COM 方法返回成功但保存丢失，勿以接口返回值代替效果。

## 录制制作过程与放映

只在用户需要时录制。先将独立文稿在 WPS 中保存为唯一名称，最大化并确认是专属窗口。先试录几秒，检查标签、账号、通知、空白帧和纵横比。Recorder 对标题、句柄和尺寸做校验，条件改变时停止，不自动切换到桌面录制。

~~~python
from record_wps import Recorder
from wps_stage import Stage
from time import sleep
with Stage() as a:
    a.slide()
    a.app.WindowState=3
    a.save(raw)
    sleep(1)
    # 示例窗口为 2560×1528。其他分辨率请重测上下边缘。
    with Recorder(raw,root/'编辑窗口.mp4',top=56,bottom=32,fps=12) as rec:
        a.photo('首图',root/'windfarm.png',0,0,960,540)
        a.text('副标题','风电叶片缺陷复检与追踪系统',52,318,530,27)
        # 在这里逐页添加真实的文字、形状、图表、标注和动画。
        a.p.Save()
        sleep(.5)
    print(rec.shots,rec.frames)
~~~

- 若要录到封面从空白到成稿的所有步骤，将 cover 的内容放到当前空白页中执行。避免重复新增空白页。录制中可真实选中、调整和分组对象，完成后取消选择。不要合成假 WPS 界面或假鼠标。
- 需要录放映时，先从当前演示的 SlideShowSettings 启动，ShowWithAnimation=-1。若 Run 没有返回窗口，按 Presentation.FullName 筛选 SlideShowWindows。用 Recorder(final,root/'放映.mp4',mode='show',fps=24) 包裹播放与翻页。按 View.CurrentShowPosition 核对进度，结束时只退出这份放映。
- 剪辑时先呈现成品，再交替给出真实编辑和对应页的放映。可把 16:9 编辑画面置于 1920×1080 的深蓝画布上，下方留出步骤字幕区，放映时全屏。剪去窗口切换、加载和账号横幅。原生图表填数、字标各字变化和标注组合要留足镜头。原速录像和加速剪辑应讲清区别。
- 成片以 ffprobe 核实分辨率、时长、视频和音频流，以 ffmpeg -v error -xerror -i <文件> -f null - 全片解码。对实际 MP4 抽帧检查字幕不挡内容、最后一页笔画连续，另核对关键动画中间态。
