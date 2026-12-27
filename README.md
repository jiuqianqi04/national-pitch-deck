# National Pitch Deck · 中文竞赛路演设计 2.0

用一个项目里的实物、一次操作或一条原始记录，讲清评委要判断的问题。适用于中国国际大学生创新大赛、挑战杯、三创赛、技能赛、教学与职规展示。支持整稿设计、局部改稿与答辩准备。

[安装 Skill](#安装) · [试跑](#先试两页) · [正反例检索](skills/national-pitch-deck/references/selection.md) · [WPS 制作手册](skills/national-pitch-deck/references/production.md)

## 同一个项目，先试三种讲法

软柿采摘的验收时间会改变评委看到的结果。抓取瞬间可以查滑落，隔日复查才能看见新压痕。由此可以从夹具、交货验收或结构取舍三个角度开场。下面是每条路线的封面与关键内页。

![三条路线各两页，分别从抓取瞬间、果园交货和夹爪结构开始](docs/three-directions.jpg)

最后保留第一种开场，把第三种的结构页接进去。再将同一个接触点从封面带到复查、模拟计数和试验计划。[查看完整八页的 WPS 导出预览](docs/field-study.jpg)。

以上为原创概念样稿，场景图由 AI 生成。每组 30 颗的计数是为解释评价口径构造的模拟数据，未开展果园试验。图片不代表已经交付的产品。

## 新版会做什么

- 从项目材料中提取能核实的事实、限制、对照和反例。未给证据的内容标明是方案、模拟或待验证。
- 在需要完整创作时安排三条有实质差异的试排。比较开场、主体动作、证据表达和讲述顺序。单页小修按实际范围处理。
- 在本地按题材、赛道、页面用途和具体动作查找正例与禁用示例。有权使用的本机图库可另行连接。在无图模式下阅读构图关系与测量摘要。
- 用 Windows 桌面版 WPS 创建可编辑文字、图形、题字轮廓、标注、备注、原生动效与内部跳转。保存后回读并检查文字边界和相似画面。

本次研究按整套选择核对 1,082 份记录。排除 406 套国际来源和 2 套中文来源中的英文演示后，保留 **498 套中文正例、176 套中文反例**。其中 90 套有单独的画面观察与设计建议，其余提供测量摘要。整套选择来自人工筛选，具体原因属于对画面的分析。样本含公开设计案例、教学案例和项目稿，不能据此认定获奖或推断评分权重。详见[视觉观察及限制](skills/national-pitch-deck/references/visual.md)。

## 安装

1. 在 GitHub 选择 **Code → Download ZIP**，解压后进入含本文件的仓库根目录。也可直接克隆仓库。仅使用 [national-pitch-deck](skills/national-pitch-deck/SKILL.md) 一个技能。
2. 仅检索摘要需要 Python 3.10+。制作演示需要 Windows 交互桌面和支持 KWPP.Application 的 WPS 演示。先安装并首次打开 WPS，再运行以下 PowerShell 命令。

~~~powershell
python -m pip install -r requirements.txt
python -B -X utf8 -c "import win32com.client, PIL, fontTools, lxml; print('Python OK')"
Test-Path 'Registry::HKEY_CLASSES_ROOT\KWPP.Application\CLSID'
~~~

3. 在 CC Switch 导入 `skills/national-pitch-deck` 整个文件夹。直接使用 Codex 目录时，也可以运行下面的首次安装命令。已有同名 Skill 的用户请先备份，在管理工具中更新实际存储位置，保留原有链接与私人图库配置。

~~~powershell
$root = Join-Path $HOME '.codex\skills'
New-Item -ItemType Directory -Force -Path $root | Out-Null
$target = Join-Path $root 'national-pitch-deck'
if (Test-Path -LiteralPath $target) { Write-Warning "目录已存在，已跳过 $target" }
else { Copy-Item -LiteralPath 'skills\national-pitch-deck' -Destination $target -Recurse }
~~~

4. 打开新会话，确认技能列表中有 `national-pitch-deck`。把项目说明、赛制、已有成果和有权使用的图片放在项目目录。

~~~text
使用 $national-pitch-deck，读取当前目录的项目材料。
为挑战杯路演做一份 16:9 的中文演示。先比较三种讲法，各试排封面和一张关键页。
围绕最能改变评委判断的证据选方案，保留对照、分母和失败条件。
用 WPS 实际制作，每页有讲稿，页内自动入场，手动翻页。
只用有依据的成绩。另存到 output，重开导出预览，检查后交付。
~~~

## 先试两页

在仓库根目录执行。无需外部模型、下载图片或私人图库。脚本用 WPS 原生形状绘制夹具、柿子和 90 个计数点，并写入备注、动画和双向跳转。该示例用于检查制作环境，八页图像版另见上方预览。

~~~powershell
python -B -X utf8 demo.py
~~~

在 `output/本次时间/` 中查看 `demo.pptx` 和 `preview/review.json`，放映时用“查看模拟记录”和“回到问题”切换页面。每次输出到新目录。

## 查找参考与复核

~~~powershell
python -B -X utf8 skills/national-pitch-deck/scripts/select_refs.py --portable --topic 农业与生态 --track 路演 --goal 技术 --brief "指尖夹持果实，松开后复查接触处" --seed 7
python -B -X utf8 -m unittest discover -s tests -v
~~~

将下方文件名和输出目录替换为本次项目实际路径。仅在需要逐页动画时指定 `--motion`。要核对默认题字轮廓组可加 `--word 柿到好处`。

~~~powershell
python -B -X utf8 skills/national-pitch-deck/scripts/check_deck.py "项目.pptx" --motion
python -B -X utf8 skills/national-pitch-deck/scripts/review_render.py "项目.pptx" --out "output/本次验收"
~~~

检查会给出结构、顶层几何、备注和近重复提醒。仍须目视检查组合内的小字、遮挡、字形、动画与跳转。低分辨率图像指纹只用于提醒复核。检测通过并不表示评委或用户认可。

## 进一步使用

- [叙事与证据](skills/national-pitch-deck/references/story.md) · [创意试排](skills/national-pitch-deck/references/explore.md) · [原生布局](skills/national-pitch-deck/references/layouts.md) · [题字与动画](skills/national-pitch-deck/references/cover-motion.md)
- 注册检查返回 False 时，请核对 Windows 桌面版 WPS 演示的 COM 支持。工作簿图表另需表格组件。录制另需 FFmpeg，仅在明确需要时使用。
- 轮廓题字使用本机已授权字体。默认读取 STXINGKA.TTF。缺字体时可以改成可键入的标题。轮廓可分组编辑，换字需重新生成。
- 公开索引只收录重新编号后的抽象特征、选择方向与设计观察。原始投票、编号映射、第三方作品、参考图片和本机图库位置不随仓库分发。请勿提交私人图库及含本机路径的对读页。

## 许可

代码按 [MIT License](LICENSE) 发布。再分发时请保留版权与许可声明。外部作品、WPS、字体及商标不随本项目授权。
