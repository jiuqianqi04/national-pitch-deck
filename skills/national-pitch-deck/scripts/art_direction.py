"""自由构图用的 WPS 原生组件。无整页模板。坐标均为磅，矩形由左上角和宽高定义。"""

from pathlib import Path
import os, math
from fontTools.ttLib import TTFont
from wps_stage import rgb
from wps_wordmark import letter_paths
from wps_motion import gradient
from layouts import crop_box
from PIL import Image


def box_ok(a, box):
    x, y, w, h = box
    if (
        not all(math.isfinite(v) for v in box)
        or w <= 0
        or h <= 0
        or x < 0
        or y < 0
        or x + w > a.w + 0.01
        or y + h > a.h + 0.01
    ):
        raise ValueError("请把目标区域放在画布内")
    return box


def mark(
    a,
    word,
    box,
    *,
    name="项目题字",
    font=None,
    accent=0,
    body=("FFFCEF", "FFF3CA", "EAC691"),
    key=("FFEBA6", "FFAF36", "EE631B"),
    tilts=None,
    slant=0.08,
    shadow=None,
):
    """Return a named group of editable glyph paths. No bitmap, no font redistribution."""
    x, y, w, h = box_ok(a, box)
    n = len(word)
    if not 2 <= n <= 9 or (accent is not None and not 0 <= accent < n) or not word.strip():
        raise ValueError("题字需 2–9 个有效字符，强调字下标从 0 起")
    if tilts is None:
        tilts = [0] * n
    if len(tilts) != n:
        raise ValueError("倾角数量须与字数一致")
    font = Path(font or Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts/STXINGKA.TTF")
    cell = w / (n + (0.14 if accent != None else 0))
    cursor = x
    result = []
    with TTFont(str(font)) as tt:
        for i, ch in enumerate(word):
            strong = accent == i
            gw = cell * (1.14 if strong else 1)
            gh = h * (1 if strong or accent == None else 0.83)
            top = y + (h - gh) * 0.67
            pts = next(letter_paths(tt, ch, cursor, top, gw * 0.977, gh, 0, slant))
            colors = key if strong else body
            if len(colors) < 2:
                raise ValueError("至少需要两个色标")
            obj = a.poly(f"题字{i + 1}·{ch}", pts, colors[0])
            gradient(obj, [(k / (len(colors) - 1), c, 0.0) for k, c in enumerate(colors)], 85)
            obj.Rotation = tilts[i]
            if shadow:
                sh = obj.Shadow
                sh.Visible = -1
                sh.ForeColor.RGB = rgb(shadow)
                sh.OffsetX = 0.7
                sh.OffsetY = 2.5
                sh.Blur = 4
                sh.Transparency = 0.42
            result.append(obj)
            cursor += gw
    return a.group(name, result)


def camera(a, name, file, box, focus=(0.5, 0.5)):
    """Place one source using a non-destructive crop. Return a transform for true source coordinates."""
    x, y, w, h = box_ok(a, box)
    with Image.open(file) as im:
        if im.getexif().get(274, 1) != 1:
            raise ValueError("先核对照片方向")
        cr = crop_box(*im.size, w, h, focus)
    obj = a.photo(name, file, x, y, w, h, crop=cr)

    def pin(u, v):
        l, t, r, b = cr
        if not l <= u <= r or not t <= v <= b:
            raise ValueError("标注点在裁切范围外，应调整焦点")
        return (x + w * (u - l) / (r - l), y + h * (v - t) / (b - t))

    return obj, pin


def dot(a, name, x, y, r, ink, border=None, weight=1):
    box_ok(a, (x - r, y - r, 2 * r, 2 * r))
    return a.shape(name, x - r, y - r, 2 * r, 2 * r, ink, 0, border, weight, 9)


def leader(a, name, anchor, elbow, end, *, color="0A5840", spot="E87428", r=4, outline="FFFFFF"):
    """Use with camera's pin() so the visual endpoint cannot drift after cropping."""
    if anchor == elbow or elbow == end:
        raise ValueError("折线的三个连续点须互异")
    for x, y in [anchor, elbow, end]:
        if not (0 <= x <= a.w and 0 <= y <= a.h):
            raise ValueError("引线越界")
    parts = [
        a.line(name + "引线", *anchor, *elbow, color, 1.35),
        a.line(name + "水平段", *elbow, *end, color, 1.35),
        dot(a, name + "落点", *anchor, r, spot, outline, 1.2),
    ]
    return a.group(name, parts)


def slope(
    a,
    name,
    box,
    labels,
    series,
    *,
    lo,
    hi,
    unit="",
    text="173B31",
    grid="98B3A7",
    digits="Arial",
    line=3.1,
):
    """Two conditions, two or more distinct series. Native shape chart, common numerical scale.
    box is the plot area. Reserve the 95pt outside left/right edges and 42pt above for labels.
    """
    x, y, w, h = box_ok(a, box)
    if len(labels) != 2 or len(series) < 2 or hi <= lo:
        raise ValueError("需要两个条件、至少两组数据和有效量程")
    if x < 95 or x + w + 95 > a.w or y < 42:
        raise ValueError("为左右数据及上方标签保留空间")
    yy = lambda v: y + h * (hi - v) / (hi - lo)
    if not all(math.isfinite(v) and lo <= v <= hi for _, l, r, _ in series for v in [l, r]):
        raise ValueError("含缺值或超出量程")
    for j in (1, 2):
        points = sorted(yy(t[j]) for t in series)
        if any(b - a < 26 for a, b in zip(points, points[1:])):
            raise ValueError("数据过近，换点图或加大纵向绘图区")
    out = []
    for j, label in enumerate(labels):
        u = x + j * w
        out.append(a.line(name + "轴" + str(j), u, y, u, y + h, grid, 0.9, 0.35))
        out.append(a.text(name + "类" + str(j), label, u - 87, y - 25, 174, 17, text, True, 2))
    a.group(name + "·两端", out)
    names = []
    for label, l, r, c in series:
        key = name + "·" + label
        items = [a.line(key + "线", x, yy(l), x + w, yy(r), c, line)]
        for j, v in enumerate((l, r)):
            u = x + j * w
            items.append(dot(a, key + "点" + str(j), u, yy(v), 5, c, "FFFFFF", 1.2))
            items.append(
                a.text(
                    key + "值" + str(j),
                    f"{v:g}" + unit,
                    u + 11 if j else u - 94,
                    yy(v),
                    83,
                    20,
                    c,
                    True,
                    1 if j else 3,
                    latin=digits,
                )
            )
        a.group(key, items)
        names.append(key)
    return [name + "·两端"] + names


def follow(a, name, box, labels, values, *, lo, hi, ink="163D31", focus="EA7324", pad=28):
    """Equal physical step sizes or explicitly categorical order only. No invented interpolation."""
    x, y, w, h = box_ok(a, box)
    if (
        len(labels) != len(values)
        or len(values) < 2
        or hi <= lo
        or any(not lo <= v <= hi for v in values)
    ):
        raise ValueError("标签、量程和数值不相符")
    pts = [(x + i * w / (len(values) - 1), y + h * (hi - v) / (hi - lo)) for i, v in enumerate(values)]
    pieces = []
    for i, (u, v) in enumerate(pts):
        if i:
            pieces.append(a.line(name + "路径" + str(i), *pts[i - 1], u, v, ink, 2.4))
    for i, (u, v) in enumerate(pts):
        pieces.extend(
            [
                dot(a, name + "点" + str(i), u, v, 4.5, focus),
                a.text(name + "读数" + str(i), str(values[i]), u - 30, v - pad, 60, 17, ink, True, 2),
                a.text(name + "刻度" + str(i), labels[i], u - 35, y + h + 25, 70, 14, ink, False, 2),
            ]
        )
    return a.group(name, pieces)
