# WPS 构图工具

以下函数是构图手段，可按内容组合或另写。避免被函数数量决定内容。台面坐标为 960×540 磅，文字的 y 是中心，裁切框的 y 是顶边。正式稿要打开、重看、记录问题。

|需要|入口|注意|
|---|---|---|
|自由题名|art_direction.mark|按当前文字区决定字框与旋转；轮廓按字分组，换字需重生。|
|主体裁切、落点|art_direction.camera 与 leader|坐标来自原图，视觉落点按渲染复核，不能凭图片中心猜。|
|证据图保真|layouts.frame(..., fit=True)|需要全幅的凭据不用满裁。单独标出局部或高亮一行。|
|双条件下的变化|art_direction.slope|各系列同量程，数值无重合。遇到相同起点合用一个标记，拆开终点标签，或重画点阵。|
|等间隔读数|art_direction.follow|仅适用于等距有序输入，标出单位和范围。非等距需按时间位置计算横轴。|
|工作簿数据|wps_evidence.four_pair_chart|只处理四类两个非负系列。工作簿和缓存重开核对。|
|其他原生组件|layouts.caption、foot、scene、callout、sequence、comparison|有三步才用三联图。先确认焦点、图幅和讲述次序。透明蒙版避免遮挡证据。|

~~~python
from art_direction import camera, leader, mark
from wps_stage import Stage

def concept(a, photo, name, target):
    s = a.slide('123426')
    image, project = camera(a, '原图', photo, (0,0,960,540), focus=(.69,.48))
    mark(a, name, (36,112,416,120), accent=0, shadow='11271B')
    # target 是在原图实测的归一化横、纵坐标。折点和终点需按本图调整。
    leader(a, '工作点', project(*target), (540,345), (471,345),
           color='FFEDBD', spot='FFAE32')
    return s
~~~

三处最容易做错。其一，放大局部时，必须能从坐标回到同一证据。其二，表格的对比条件、分母和基线不能藏在被裁掉的行。其三，深色页的金色高光只用在最关键的一个关系上，别让每个子标题发亮。字体需要跨设备时优先可用的中文系统字体，替换后重新量宽。没有字体授权不要打包字体。
