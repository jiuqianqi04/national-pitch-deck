"""Read-only structural check for decks made by this skill. Visual review and playback remain necessary."""

from pathlib import Path
import argparse, json, posixpath
from zipfile import ZipFile
from xml.etree import ElementTree as ET


def inspect_deck(path, classic=False, word=None, motion=False):
    issues = []
    stats = []
    with ZipFile(path) as z:
        bad = z.testzip()
        if bad:
            raise ValueError("损坏文件 " + bad)
        pres = ET.fromstring(z.read("ppt/presentation.xml"))
        rels = {
            x.get("Id"): posixpath.normpath(posixpath.join("ppt", x.get("Target"))).lstrip("/")
            for x in ET.fromstring(z.read("ppt/_rels/presentation.xml.rels"))
        }
        files = [
            rels[x.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]]
            for x in pres.find("{*}sldIdLst")
        ]
        if not files:
            issues.append("没有页面")
        page_dest = {name: i for i, name in enumerate(files, 1)}
        for i, file in enumerate(files, 1):
            slide = ET.fromstring(z.read(file))
            names = {s.get("id"): s.get("name") for s in slide.findall(".//{*}cNvPr")}
            effects = []
            links = []
            rel_file = posixpath.join(
                posixpath.dirname(file), "_rels", posixpath.basename(file) + ".rels"
            )
            local_rels = (
                {r.get("Id"): r for r in ET.fromstring(z.read(rel_file))}
                if rel_file in z.namelist()
                else {}
            )
            for action in slide.findall(".//{*}hlinkClick"):
                if action.get("action") != "ppaction://hlinksldjump":
                    continue
                rid = action.get(
                    "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
                )
                rel = local_rels.get(rid)
                if (
                    rel is None
                    or rel.get("TargetMode") == "External"
                    or not rel.get("Type", "").endswith("/slide")
                ):
                    issues.append(f"{i} 页内导航缺少有效的幻灯片引用")
                    continue
                target = posixpath.normpath(
                    posixpath.join(posixpath.dirname(file), rel.get("Target", ""))
                ).lstrip("/")
                if target not in page_dest:
                    issues.append(f"{i} 跳转目标不在演示顺序内")
                else:
                    links.append(page_dest[target])
            for e in slide.findall(".//{*}cTn[@presetID]"):
                target = e.find(".//{*}spTgt")
                if target is None:
                    continue
                name = names.get(target.get("spid"))
                if name is None:
                    issues.append(f"{i} 动画对象缺失")
                delay = e.find(".//{*}cond")
                duration = e.find(".//{*}cTn")
                effects.append(
                    (
                        name,
                        e.get("presetID"),
                        e.get("presetSubtype"),
                        e.get("nodeType"),
                        delay.get("delay") if delay is not None else None,
                        duration.get("dur") if duration is not None else None,
                    )
                )
            texts = [e.text for e in slide.findall(".//{*}t") if e.text and e.text.strip()]
            if not texts:
                issues.append(f"{i} 未找到可编辑文本，核对是否为刻意的纯图页")
            if motion or classic:
                if (motion or i == 1) and not effects:
                    issues.append(f"{i} 未找到原生动画")
                for tr in slide.findall(".//{*}transition"):
                    if tr.get("advTm") is not None or tr.get("advClick") in ("0", "false"):
                        issues.append(f"{i} 检查翻页设置")
            if i == 1 and (word or classic):
                group = next(
                    (
                        x
                        for x in slide.findall(".//{*}grpSp")
                        if x.find("./{*}nvGrpSpPr/{*}cNvPr").get("name") == "项目题字"
                    ),
                    None,
                )
                parts = [] if group is None else group.findall("./{*}sp")
                count = 4 if classic or not word else len(word)
                if len(parts) != count or any(
                    p.find("./{*}spPr/{*}custGeom") is None or p.find("./{*}spPr/{*}gradFill") is None
                    for p in parts
                ):
                    issues.append(f"应有 {count} 个独立的渐变题字轮廓")
                if (
                    word
                    and "".join(p.find("./{*}nvSpPr/{*}cNvPr").get("name").split("·")[-1] for p in parts)
                    != word
                ):
                    issues.append("字标与项目名不一致")
                if (classic or motion) and not any(e[0] == "项目题字" for e in effects):
                    issues.append("题字没有入场效果")
                if classic:
                    expected = {}
                    for nameset, kind, sub, delay, dur in [
                        ("项目题字", 53, 16, 100, 830),
                        ("标题高光", 53, 16, 580, 420),
                        ("副题舷窗 风刃高光", 22, 2, 690, 650),
                        ("下沿闪点 副标题", 10, 0, 890, 430),
                        ("封面说明1", 22, 2, 1270, 520),
                        ("封面说明2", 22, 2, 1490, 570),
                        ("风线0 风线1 风线2", 22, 2, 510, 820),
                    ]:
                        for n in nameset.split():
                            expected[n] = (str(kind), str(sub), "withEffect", str(delay), str(dur))
                    if len(effects) != 11 or {e[0]: e[1:] for e in effects} != expected:
                        issues.append("经典双信息条封面与原版 11 项时序不符")
            stats.append(
                dict(
                    page=i,
                    runs=len(texts),
                    pictures=len(slide.findall(".//{*}pic")),
                    effects=len(effects),
                    links=links,
                )
            )
    return dict(pages=stats, review=issues)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pptx", type=Path)
    p.add_argument("--classic", action="store_true", help="检查双信息条的原版白金封面")
    p.add_argument("--word", help="检查名为项目题字的轮廓组及其字序")
    p.add_argument("--motion", action="store_true", help="期望每页有原生动画，手动翻页")
    args = p.parse_args()
    result = inspect_deck(args.pptx, args.classic, args.word, args.motion)
    print(json.dumps(result, ensure_ascii=False))
    raise SystemExit(bool(result["review"]))
