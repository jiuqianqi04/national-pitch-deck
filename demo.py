"""Build a two-page WPS deck with editable shapes, simulated counts and internal links."""

from datetime import datetime
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "skills/national-pitch-deck/scripts"))
from art_direction import dot, leader
from check_deck import inspect_deck
from native_finish import finish
from review_render import render
from wps_stage import Stage
from wps_motion import cues, gradient, transition

INK = "0B362E"
PAPER = "FEF7E9"
GOLD = "FFBC57"
ORANGE = "AD3C11"
COUNTS = (("轻握", 4, 1), ("中握", 2, 2), ("紧握", 1, 6))


def fruit(a):
    """A stylized persimmon and two soft fingers, built from native shapes."""
    parts = []

    def oval(label, x, y, w, h, fill, angle=0):
        q = a.shape(label, x, y, w, h, fill, kind=9, angle=angle)
        parts.append(q)
        return q

    # Gripper links sit behind the calyx.
    for sign, side in [(-1, "左"), (1, "右")]:
        x = 689 + sign * 122
        parts.extend(
            [
                a.line(side + "连杆", 689, 93, x, 161, "698C81", 18),
                a.line(side + "关节臂", x, 161, 689 + sign * 151, 238, "BED7C7", 17),
                dot(a, side + "轴", x, 161, 15, "D4E7DD", INK, 3),
                dot(a, side + "轴心", x, 161, 6, INK),
            ]
        )
    parts.extend(
        [
            a.shape("驱动座", 653, 41, 72, 63, "568371"),
            a.shape("驱动座亮面", 664, 41, 10, 63, "A8C9AC"),
            a.shape("驱动座下缘", 644, 93, 90, 15, "D5E3BF"),
            dot(a, "中央转轴", 689, 101, 13, INK, "C9DCBF", 4),
        ]
    )
    oval("阴影", 575, 425, 228, 15, "072C26")
    p = oval("果身", 541, 195, 296, 215, "EC621E")
    gradient(p, [(0, "FFCA58", 0), (0.37, "FF8D24", 0), (0.76, "EB5118", 0), (1, "BC3816", 0)], 75)
    oval("果皮亮斑", 584, 246, 46, 19, "FFD071", -31)
    oval("果皮小亮斑", 576, 276, 10, 9, "FFD071")
    parts.append(a.shape("果柄", 682, 156, 15, 60, "7D5527", angle=-7))
    # Leaf outlines share the same stem. Colour also separates the overlapping planes.
    for name, points, colour in [
        ("左侧萼片", [(690, 203), (656, 182), (611, 182), (633, 206), (662, 216)], "B1BF54"),
        ("右侧萼片", [(681, 204), (713, 179), (765, 182), (745, 207), (718, 218)], "809644"),
        ("左前萼片", [(692, 203), (660, 201), (629, 218), (612, 239), (648, 238), (673, 226)], "6B8A3A"),
        ("右前萼片", [(685, 205), (711, 198), (745, 213), (763, 239), (723, 231), (702, 220)], "546D33"),
    ]:
        parts.append(a.poly(name, points, colour))
    oval("萼心", 676, 194, 26, 14, "47572A")
    for sign, side in [(-1, "左"), (1, "右")]:
        center = 689 + sign * 146
        oval(side + "指垫", center - 23, 215, 46, 143, "E8EAD1", sign * 5)
        for j in range(6):
            y = 244 + j * 16
            x = center + sign * (286 - y) * 0.085
            parts.append(a.line(side + "柔性槽" + str(j), x - 15, y, x + 15, y + sign * 2, "9BB6A2", 2))
    a.group("软柿与夹具", parts)


def opening(a):
    slide = a.slide(INK)
    a.text("项目类型", "智慧农业    /    软柿采摘方案", 50, 61, 410, 16, "C4D8BD", False)
    a.text("题字", "柿到好处", 42, 174, 455, 88, PAPER, True, font="华文行楷")
    a.text("问题", "抓住了，就算采好了吗？", 51, 283, 463, 30, GOLD)
    a.text("追问", "果子没掉，第二天还要检查有没有压痕。", 52, 341, 448, 18, PAPER, False)
    fruit(a)
    leader(
        a, "定位", (808, 307), (854, 400), (900, 400), color="FBE6B0", spot="FFD65D", outline=INK, r=5
    )
    a.text("观察点", "次日复查接触处", 727, 465, 180, 17, "FCE3B0", True, 3)
    a.text("看计数", "查看模拟记录  →", 50, 448, 294, 18, PAPER)
    a.text("边界", "概念示意图，未进行果园试验。", 51, 499, 417, 12, "B6D0C0", False)
    a.note(
        "先看果实右边的接触点。采下的一刻没有滑落，并不能证明果皮完好。下一页用模拟计数演示两种验收办法为什么会得到不同判断。"
    )
    transition(slide)
    cues(
        slide,
        [
            ("fade", 0.05, 0.42, ["软柿与夹具", "题字"]),
            ("right", 0.54, 0.42, ["问题", "追问"]),
            ("fade", 1.04, 0.38, ["定位", "观察点"]),
        ],
    )


def evidence(a):
    slide = a.slide(PAPER)
    a.text("类型", "两种验收口径    /    模拟数据", 46, 48, 560, 16, ORANGE)
    a.text("回到问题", "←  回到问题", 744, 48, 169, 15, INK, True, 3)
    a.text("判断", "握得更紧，少掉一颗，却多出四颗压痕果", 43, 107, 887, 34, INK, True, font="华文中宋")
    a.text(
        "条件",
        "比较中握与紧握。每组 30 颗，已滑落的果实不再计入压痕组。",
        46,
        156,
        875,
        16,
        "355D50",
        False,
    )
    palette = ["7EA48A", "D49216", "C84314"]
    for idx, (label, x, ink) in enumerate(
        zip(("未见异常", "滑落", "次日新增压痕"), (151, 310, 448), palette)
    ):
        dot(a, f"图例{idx}", x, 204, 6, ink)
        a.text(f"图例文字{idx}", label, x + 14, 204, 140, 15, INK, False)
    a.text("合计栏目", "两类合计", 777, 204, 134, 15, INK, True, 3)
    for j, (label, fell, bruise) in enumerate(COUNTS):
        y = 256 + 58 * j
        if j == 1:
            a.shape("中握底色", 34, y - 25, 892, 50, "E7EBD8")
        a.text(f"组别{j}", label, 49, y, 76, 20, INK)
        row = []
        for i in range(30):
            kind = 0 if i < 30 - fell - bruise else 1 if i < 30 - bruise else 2
            row.append(dot(a, f"{label}果{i + 1}", 150 + 19.7 * i, y, 7, palette[kind]))
        row.append(a.text(f"分项{j}", f"{fell} + {bruise}", 758, y, 70, 17, INK, True, 2))
        row.append(
            a.text(f"合计{j}", f"{fell + bruise} 颗", 832, y, 78, 20, ORANGE if j == 1 else INK, True, 3)
        )
        a.group("记录" + str(j), row)
    a.text("解释", "只看滑落，紧握少一颗。两类失败一起算，中握 4 颗，紧握 7 颗。", 46, 441, 873, 20, INK)
    a.text(
        "边界",
        "教学用合成计数。两类结果互斥，每个点代表一颗假想果实，不能推断设备性能。",
        47,
        498,
        872,
        13,
        "48675D",
        False,
    )
    a.note(
        "每行 30 个点。先读中握这一行，滑落两颗，新增压痕两颗。紧握分别为一颗和六颗。真实试验还要固定光源、拍摄角度和果实编号，复查人员不应知道组别。"
    )
    transition(slide)
    cues(
        slide,
        [("fade", 0.1 + i * 0.32, 0.38, ["记录" + str(i)]) for i in range(3)]
        + [("fade", 1.15, 0.42, ["解释"])],
    )


def main():
    out = ROOT / "output" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    out.mkdir(parents=True)
    raw = out / "draft.pptx"
    deck = out / "demo.pptx"
    with Stage() as a:
        opening(a)
        evidence(a)
        a.save(raw)
    finish(raw, deck, lambda *args: None, {"看计数": 2, "回到问题": 1})
    report = inspect_deck(deck, motion=True)
    if report["review"] or [s["links"] for s in report["pages"]] != [[2], [1]]:
        raise RuntimeError(report)
    review = render(deck, out / "preview")
    print(deck)
    if review["review"]:
        raise RuntimeError(review["review"])


if __name__ == "__main__":
    main()
