# National Pitch Deck · 竞赛路演设计

用 AI 助手在 Windows 桌面版 WPS 演示中制作可编辑的竞赛 PPT。适合中国国际大学生创新大赛、挑战杯和三创赛等路演场景。

从一张产品图、一份项目说明和可核实的数据开始。助手可以把主标题、正文、标注线、图表和讲稿分别写入文稿，制作页内动画与章节跳转，再用 WPS 重开导出预览。

只需安装 [national-pitch-deck](skills/national-pitch-deck/SKILL.md) 一个技能。

## 安装

1. 在 GitHub 仓库页面选择 **Code → Download ZIP**，解压后进入包含本文件的目录。也可使用 Git 克隆。
2. 准备 Windows 交互桌面、安装并首次打开 WPS 演示。需要支持 KWPP.Application 的版本。使用 Python 3.10 或更新版本，建议先在 PowerShell 运行以下检查。

~~~powershell
python -m pip install -r requirements.txt
python -B -X utf8 -c "import win32com.client, PIL, fontTools, lxml; print('Python OK')"
Test-Path 'Registry::HKEY_CLASSES_ROOT\KWPP.Application\CLSID'
~~~

3. 将 `skills/national-pitch-deck` 整个文件夹导入 CC Switch，或在仓库根目录运行以下 PowerShell 命令安装到 Codex 用户技能目录。已有同名目录时会跳过。

~~~powershell
$root = Join-Path $HOME '.codex\skills'
New-Item -ItemType Directory -Force -Path $root | Out-Null
$target = Join-Path $root 'national-pitch-deck'
if (Test-Path -LiteralPath $target) { Write-Warning "已存在，跳过 $target" }
else { Copy-Item -LiteralPath 'skills\national-pitch-deck' -Destination $target -Recurse }
~~~

4. 重新打开助手，在技能列表中确认 `national-pitch-deck` 可见。让助手使用刚才安装依赖的 Python，并允许它在本地交互桌面操作新建的 WPS 文稿。

## 第一次使用

在项目目录放入项目说明、已有成果与有权使用的图片。将下面的文字发给能执行本机脚本的助手。

~~~text
请使用 $national-pitch-deck。
读取当前文件夹中的项目说明和图片，为挑战杯现代农业方向做一套 12 页、16:9 的路演 PPT。
用麦田远景和作物特写讲清问题，在地块图上标明取样位置。
使用真实 WPS 制作，保留独立文字、引线、原生图表和可点击章节导航。
每页写中文演讲备注，页内自动入场，手动翻页。
未验证的结论写为计划，模拟数字标明假设与分母，不虚构合作或订单。
另存到 output，重开导出逐页 PNG，检查完再交付。
~~~

需要 AI 图片时另配生图工具或提供授权素材。

## 不通过助手试跑

在仓库根目录执行下面的命令。示例将启动 WPS，生成两页小样并重开导出 PNG。它不需要图片、字体文件下载或外部模型。

~~~powershell
python -B -X utf8 demo.py
~~~

正式稿可用以下命令检查动画、题字曲线和对象引用。文件名和四字标题换成自己的内容。没有四字曲线时省略 --word，没有逐页动画时省略 --motion。

~~~powershell
python -B -X utf8 skills/national-pitch-deck/scripts/check_deck.py "项目.pptx" --word 星海智巡 --motion
~~~

结构检查不判断美观。还要看导出图、点击导航、实际放映并核对数据源。

## 设计与故障排查

- [构图与审美](skills/national-pitch-deck/references/visual.md) · [参考来源](skills/national-pitch-deck/references/selection.md) · [叙事与证据](skills/national-pitch-deck/references/story.md)
- [题字与动画](skills/national-pitch-deck/references/cover-motion.md) · [原生布局](skills/national-pitch-deck/references/layouts.md) · [制作手册](skills/national-pitch-deck/references/production.md)
- 注册检查返回 False 时，确认安装的是支持 COM 的 Windows 桌面版 WPS 演示，并检查安装修复选项。网页版、手机端和 Linux 无法直接运行这套 COM 脚本。
- 四字封面默认读取本机 STXINGKA.TTF。缺少授权字体时，可改用有权使用的字体文件或可键入标题。自由曲线可以拆组修形，换字需重新生成。正文还应检查微软雅黑、Noto Sans SC 等字体的替换情况。
- 图表编辑另需可用的 WPS 表格组件。
- 本仓库不分发字体、第三方参考样图或项目文件。参考索引仅列出处，部分外部链接可能变更。使用前请确认素材权利、赛事模板及当届要求。

## 许可

本项目采用 [MIT License](LICENSE)。再分发时请保留版权与许可声明。外部作品、WPS、字体及商标不随本仓库授权。

