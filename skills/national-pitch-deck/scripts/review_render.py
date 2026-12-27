"""Read-only visual evidence, Windows WPS. Export to a new, empty folder."""

from pathlib import Path
import argparse, json, os, sys
from PIL import Image
from check_deck import inspect_deck
from select_refs import corpus, compare


def geometry(page, width, height):
    items = []
    findings = []
    for j in range(1, page.Shapes.Count + 1):
        shape = page.Shapes.Item(j)
        x, y, w, h = [round(float(z), 2) for z in (shape.Left, shape.Top, shape.Width, shape.Height)]
        row = dict(name=shape.Name, type=int(shape.Type), box=[x, y, w, h])
        if x < -0.9 or y < -0.9 or x + w > width + 0.9 or y + h > height + 0.9:
            findings.append([shape.Name, "对象边界超出页面，核对是否刻意出血"])
        if shape.HasTextFrame and shape.TextFrame.HasText:
            tr = shape.TextFrame.TextRange
            u, v, a, b = [
                round(float(z), 2) for z in (tr.BoundLeft, tr.BoundTop, tr.BoundWidth, tr.BoundHeight)
            ]
            row["textBox"] = [u, v, a, b]
            if not shape.Rotation and (
                a > w + 2
                or b > h + 2
                or u < -0.8
                or v < -0.8
                or u + a > width + 0.8
                or v + b > height + 0.8
            ):
                findings.append([shape.Name, "文字宽高或位置需复核"])
        items.append(row)
    for i, p in enumerate(items):
        if "textBox" not in p:
            continue
        x, y, w, h = p["textBox"]
        for other in items[i + 1 :]:
            if "textBox" not in other:
                continue
            u, v, a, b = other["textBox"]
            area = max(0, min(x + w, u + a) - max(x, u)) * max(0, min(y + h, v + b) - max(y, v))
            if area > 0.09 * max(1, min(w * h, a * b)):
                findings.append([p["name"], other["name"], "文字边界重叠，核对字形"])
    return items, findings


def render(path, out):
    from wps_stage import connect, editor_window

    path = path.resolve(strict=True)
    out = out.resolve()
    if path.suffix.lower() != ".pptx":
        raise ValueError("只检查本次生成的 PPTX")
    if out.exists() and any(out.iterdir()):
        raise FileExistsError("请指定新的验收目录")
    out.mkdir(exist_ok=True, parents=True)
    review = inspect_deck(path)
    rows, _ = corpus()
    app = connect()
    for i in range(1, app.Presentations.Count + 1):
        if os.path.normcase(str(app.Presentations.Item(i).FullName)) == os.path.normcase(str(path)):
            raise ValueError("文稿已打开，为避免关闭用户文稿，请另存检查副本")
    doc = app.Presentations.Open(str(path), -1, 0, -1)
    try:
        window = editor_window(path.stem)
        review["window"] = str(window[-1]) if window else None
        if not window:
            review["review"].append("未能唯一确认 WPS 编辑窗口")
        review["software"] = str(app.Version)
        w, h = doc.PageSetup.SlideWidth, doc.PageSetup.SlideHeight
        if doc.Slides.Count != len(review["pages"]):
            raise ValueError("回读页数变化")
        for i, info in enumerate(review["pages"], 1):
            s = doc.Slides.Item(i)
            dest = out / f"{i:02}.png"
            s.Export(str(dest), "PNG", 1600, round(1600 * h / w))
            with Image.open(dest) as im:
                im.load()
            info["objects"], info["geometry"] = geometry(s, w, h)
            info["similarity"] = compare(rows, dest)
            try:
                info["notesLength"] = len(
                    s.NotesPage.Shapes.Placeholders(2).TextFrame.TextRange.Text.strip()
                )
            except Exception:
                info["notesLength"] = None
            if not info["notesLength"]:
                review["review"].append(f"{i} 未检出备注，请核实是否需要讲稿")
            if info["similarity"]["status"] != "未见近重复":
                review["review"].append(f"{i} " + info["similarity"]["status"])
            for finding in info["geometry"]:
                review["review"].append(f"{i} " + " · ".join(finding))
        review["scope"] = "几何只读顶层对象，旋转、组合内部、字形、图例、遮挡和播放仍需目视检查。"
    finally:
        doc.Close()
    (out / "review.json").write_text(json.dumps(review, ensure_ascii=False, indent=2), encoding="utf8")
    return review


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("pptx", type=Path)
    cli.add_argument("--out", type=Path, required=True)
    ns = cli.parse_args()
    r = render(ns.pptx, ns.out)
    print(
        json.dumps(
            dict(pages=len(r["pages"]), window=r.get("window"), review=r["review"]), ensure_ascii=False
        )
    )
    sys.exit(2 if r["review"] else 0)
