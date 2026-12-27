"""按原票检索同类中文竞赛参考，或检查渲染图与已知作品的近似程度。无需联网。"""

from pathlib import Path
import sys, json, re, hashlib, argparse, html, os
from functools import lru_cache

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / "references" / "preferences.json"


def corpus():
    data = json.loads(BOOK.read_text(encoding="utf8"))
    rows = [dict(zip(data["fields"], r, strict=True)) for r in data["records"]]
    if len(rows) != len(set(row["id"] for row in rows)) or any(
        row["vote"] not in ("good", "bad") or not re.fullmatch(r"[a-zA-Z0-9_-]+", row["id"])
        for row in rows
    ):
        raise ValueError("偏好库格式异常")
    tips = annotated()
    for row in rows:
        if row["id"] in tips:
            row["topic"] = tips[row["id"]]["topic"]
    return rows, data


def library(folder=None):
    """Only use a named library or one beside this working copy. Never scan home."""
    supplied = folder or os.environ.get("NATIONAL_PITCH_LIBRARY")
    pointer = ROOT / "references" / "local-library.txt"
    if supplied:
        base = Path(supplied).expanduser().resolve()
        if not (base / "screen").is_dir():
            raise ValueError("指定目录中没有 screen，请检查图库位置")
        return base
    if pointer.is_file():
        target = pointer.read_text(encoding="utf-8-sig").strip()
        if target and Path(target).is_absolute() and (Path(target) / "screen").is_dir():
            return Path(target).resolve()
    base = ROOT.parent / "_work/pitch-v2"
    return base.resolve() if (base / "screen").is_dir() else None


@lru_cache(maxsize=4)
def local_keys(base):
    link = base / "learn" / "keymap.json"
    if not link.is_file():
        return {}
    mapping = json.loads(link.read_text(encoding="utf-8-sig"))
    if not isinstance(mapping, dict) or not all(
        isinstance(v, str) and re.fullmatch(r"[A-Za-z0-9_-]+", v) for v in mapping.values()
    ):
        raise ValueError("本地编号表异常，停止读取原图")
    return mapping


@lru_cache(maxsize=1)
def annotated():
    return json.loads((ROOT / "references" / "decisions.json").read_text(encoding="utf8"))


def seedhash(id, seed):
    return int(hashlib.sha256((str(seed) + id).encode()).hexdigest()[:12], 16) / 16**12


CONNECTIONS = [
    "触点 接触 抓取 采摘 夹爪 夹持 机械指 指尖 贴合 受力 接缝 拾取 抓握",
    "工序 原料 材料 纹样 织机 剪纸 工艺 手艺 非遗 经线 编织 器物",
    "用户 服务 陪伴 人物 人像 使用者 志愿 老人 师生 动作 互动",
    "作物 果实 水果 农业 叶片 果蔬 土壤 田地 植物 采摘 农田 农产品",
    "结构 拆解 机构 部件 总成 装备 图纸 机器 设备 机械",
    "数据 数值 基线 对照 分母 图表 绩效 评测 实验 误差 对比",
    "界面 操作 截图 输入 软件 输出 路径 原型 流程 决策",
    "证据 验证 凭证 凭据 证书 成果 支撑 依据",
    "岗位 职业 职责 资格 就业 分工 成长 职涯",
    "课堂 学生 教学 教师 课程 作业 操练",
    "检测 传感 故障 判读 图像 诊断 复检 定位 复查",
    "地图 区域 地区 分布 位置 路网 轨迹",
    "标记 对齐 编号 原图 放大 局部 边界 落点",
]


def clues(text):
    return {s.split()[0] for s in CONNECTIONS if any(k in text for k in s.split())}


def pick(rows, topic, track="路演", goal="开场", seed=0, skip=(), limit=3, brief=""):
    tips = annotated()
    wanted = clues(brief)

    def evidence(r):
        tip = tips.get(r["id"], {})
        return wanted & clues(tip.get("observation", "") + tip.get("decision", ""))

    def rank(r):
        return (
            (8 if r["topic"] == topic else 0)
            + (5 if (r["source"] == "教学案例") == (track == "教学") else 0)
            + (1 if r["source"] in ("学生案例", "技能案例") and track != "教学" else 0)
            + (2.8 if goal in tips.get(r["id"], {}).get("uses", []) else 0)
            + min(5, 2.3 * len(evidence(r)))
            + seedhash(r["id"], seed) * 2.6
        )

    available = [r for r in rows if r["id"] not in skip]
    positive = [r for r in available if r["vote"] == "good"]
    negative = [r for r in available if r["vote"] == "bad"]
    # First two slots stay in the topic and track whenever both are available.
    picked = []
    base = {r["id"]: rank(r) for r in available}
    while positive and len(picked) < limit:

        def gain(r):
            cost = 0
            for s in picked:
                cost += (
                    1.6 * (r["position"] == s["position"])
                    + 0.85 * (r["tone"] == s["tone"])
                    + 1.3 * (r["hue"] == s["hue"])
                    + 0.6 * (r["midTone"] == s["midTone"])
                )
            return base[r["id"]] - cost

        on_topic = [r for r in positive if r["topic"] == topic]
        same_track = [r for r in on_topic if (r["source"] == "教学案例") == (track == "教学")]
        pool = (same_track or on_topic or positive) if len(picked) < 2 else positive
        if len(picked) == 2 and wanted:
            # A close match to the specific action can beat a generic topical match.
            concrete = wanted & {"触点", "工序", "界面", "岗位", "课堂", "地图"}
            aligned = [
                r
                for r in pool
                if concrete & evidence(r) and (r["source"] == "教学案例") == (track == "教学")
            ]
            if aligned:
                pool = aligned
        best = max(pool, key=gain)
        picked.append(best)
        positive.remove(best)

    # A matched counterexample is only a warning, never an alternative design.
    def warn(r):
        bonus = max(
            (
                3 * (s["source"] == r["source"])
                + 1.5 * (s["hue"] == r["hue"])
                + 1.4 * (s["position"] == r["position"])
                for s in picked
            ),
            default=0,
        )
        return base[r["id"]] + bonus

    matched = [r for r in negative if r["topic"] == topic]
    negatives = sorted(matched or negative, key=warn, reverse=True)[:2]
    return [dict(r, matched=sorted(evidence(r))) for r in picked], [
        dict(r, matched=sorted(evidence(r))) for r in negatives
    ]


def disclose(row, base, tips):
    item = {k: v for k, v in row.items() if k != "fingerprints"}
    item["usage"] = "可借鉴处理方式" if row["vote"] == "good" else "仅检查禁用组合，禁止借鉴"
    tip = tips.get(row["id"])
    if tip:
        item.update(observation=tip["observation"], decision=tip["decision"], uses=tip["uses"])
    else:
        height = f"{row['h'] * 100:.0f}%" if row["h"] else "待看图"
        item["observation"] = (
            f"封面主行在{row['position']}，估测框高占页高 {height}。内页偏{row['midTone']}，检测到 {row['middleBoxes']} 个文字区域。"
        )
        item["decision"] = (
            "仅测量值。先找文字和主体的空间关系，再决定是否适合当前项目。"
            if row["vote"] == "good"
            else "整套列为反例，缺少单项理由，禁止照搬。不能单凭测量值断言淘汰原因。"
        )
    item["samplePages"] = [p for p, _ in row["fingerprints"]]
    if base:
        key = local_keys(base).get(row["id"], row["id"])
        img = base / "ratings/pairs" / (key + ".webp")
        if img.is_file():
            item["preview"] = str(img)
        paths = [base / "screen" / key / ("%03d.jpg" % i) for i, _ in row["fingerprints"]]
        if all(p.is_file() for p in paths):
            item["pages"] = [str(p) for p in paths]
    return item


def dhash(file):
    from PIL import Image

    with Image.open(file) as im:
        v = list(im.convert("L").resize((17, 12), Image.Resampling.LANCZOS).getdata())
    bits = "".join(
        "1" if v[r * 17 + c + 1] > v[r * 17 + c] else "0" for r in range(12) for c in range(16)
    )
    return f"{int(bits, 2):048x}"


def compare(rows, file):
    query = dhash(file)

    def near(v):
        options = [
            ((int(query, 16) ^ int(value, 16)).bit_count(), r["id"], p)
            for r in rows
            if r["vote"] == v
            for p, value in r["fingerprints"]
        ]
        distance, id, p = min(options)
        return dict(id=id, page=p, bits=distance)

    c = near("good")
    d = near("bad")
    state = "未见近重复"
    if d["bits"] <= 14:
        state = "反例相似预警，暂停并逐项复核"
    elif c["bits"] <= 14:
        state = "正例过近，请改造画面"
    return dict(file=Path(file).name, positive=c, negative=d, status=state)


def makeboard(res, out):
    """Small offline page. Open source images only when a local library was selected."""
    if out.exists():
        raise FileExistsError("已存在同名页面，请另取文件名")

    def safe(t):
        return html.escape(str(t), quote=True)

    def draw(x):
        if x.get("preview"):
            url = safe(Path(x["preview"]).as_uri())
            pic = f'<a href="{url}" target="_blank" rel="noopener"><img alt="封面与内页并排预览，点开看大图" src="{url}"></a>'
        else:
            pic = ""
        links = []
        for i, (p, file) in enumerate(zip(x["samplePages"], x.get("pages", []))):
            label = "封面" if i == 0 else f"第 {int(p)} 页"
            links.append(
                f'<a href="{safe(Path(file).as_uri())}" target="_blank" rel="noopener">{label} ↗</a>'
            )
        tag = "跨题材 · " if res.get("topic") and res["topic"] != x["topic"] else ""
        matched = "、".join(x.get("matched", []))
        clue = '<p class="match">动作线索　' + safe(matched) + "</p>" if matched else ""
        audit = "观察与推断" if "uses" in x else "按测量值概述"
        detail = " · ".join(
            (x["tone"] + "底", x["hue"] + "调", "主行" + x["position"], "内页" + x["midTone"] + "底")
        )
        return (
            f"<article><header><b>{safe(x['id'])}</b>　{tag}{safe(x['topic'])}　{safe(x['source'])}</header>"
            f'{pic}{clue}<p>{safe(x["observation"])}</p><p class="action">{safe(x["decision"])}</p>'
            f"<small>{safe(detail)}　·　{audit}</small><footer>{'　'.join(links)}</footer></article>"
        )

    def section(lane, title):
        body = "".join(draw(x) for x in res[lane]) or "<p>当前没有可用的对照样本。</p>"
        return f'<div class="{lane}"><h2>{title} <span>{len(res[lane])}</span></h2><section>{body}</section></div>'

    style = """*{box-sizing:border-box}body{margin:0 auto;background:#f3f5f3;color:#1d3030;padding:32px clamp(16px,3.2vw,70px) 45px;
    font:15px/1.65 'Microsoft YaHei UI','PingFang SC',sans-serif;max-width:1900px}
    h1{margin:0 0 6px;font-size:30px;letter-spacing:.04em}h2{font-size:19px;margin:26px 0 10px;color:var(--ink)}
    h2 span{font-size:14px;padding-left:8px}section{display:grid;grid-template-columns:minmax(0,1fr);gap:16px}
    .learn{--ink:#105b4d}.avoid{--ink:#903822}article{background:#fff;border-top:3px solid var(--ink);padding:16px;display:flex;flex-direction:column}
    img{display:block;width:100%;margin:12px 0 10px;cursor:zoom-in}a{color:var(--ink);text-underline-offset:3px}
    header,.match{font-size:14px;color:var(--ink)}article b{font:700 14px Consolas,monospace}p{margin:4px 0}
    .action{font-weight:600;margin-bottom:12px}small{margin-top:auto;color:#53626c}footer{margin-top:4px;font-size:14px}
    @media(min-width:860px){section{grid-template-columns:repeat(2,minmax(0,1fr))}}
    @media(min-width:1190px){.learn section{grid-template-columns:repeat(3,minmax(0,1fr))}}
    @media(prefers-color-scheme:dark){body{background:#151e20;color:#ecf3ed}article{background:#212d30}
    .learn{--ink:#8edfc6}.avoid{--ink:#ffac91}small{color:#c3cfd2}}"""
    label = " · ".join(safe(res[k]) for k in ("topic", "track", "goal") if res.get(k))
    mode = (
        "可点开封面和内页复核。"
        if any(x.get("preview") for x in res["learn"] + res["avoid"])
        else "此页只含抽象说明。"
    )
    page = (
        '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>正反例对读</title><style>" + style + "</style><h1>正反例对读</h1>"
        f"<p>{label}</p><p>好坏按整套投票。单项意见是对画面的分析，未经投票人逐条确认。{mode}</p>"
        + section("learn", "正例 · 找到能借鉴的关系")
        + section("avoid", "反例 · 仅作禁用检查")
        + "</html>"
    )
    out.parent.mkdir(exist_ok=True, parents=True)
    with out.open("x", encoding="utf8") as target:
        target.write(page)


def main():
    rows, book = corpus()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--topic", default="综合项目", choices=sorted(set(x["topic"] for x in rows)))
    ap.add_argument("--track", choices=["路演", "教学"], default="路演")
    ap.add_argument(
        "--goal", default="开场", choices=["开场", "技术", "场景", "数据", "成果", "人物", "收尾"]
    )
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--brief", default="", help="本次项目的一句中文动作描述，只在本机匹配")
    modes = ap.add_mutually_exclusive_group()
    modes.add_argument("--portable", action="store_true", help="纯离线摘要，忽略本机原图路径")
    ap.add_argument("--skip", nargs="*", default=[])
    modes.add_argument("--library", type=Path)
    ap.add_argument("--board", type=Path)
    ap.add_argument("--check", type=Path, nargs="+", help="检查新稿导出的独立 PNG/JPG 页面")
    args = ap.parse_args()
    if args.check:
        res = [compare(rows, p) for p in args.check]
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 2 if any(r["status"] != "未见近重复" for r in res) else 0
    try:
        base = None if args.portable else library(args.library)
    except ValueError as exc:
        ap.error(str(exc))
    tips = annotated()
    good, bad = pick(rows, args.topic, args.track, args.goal, args.seed, args.skip, brief=args.brief)
    res = {
        "topic": args.topic,
        "track": args.track,
        "goal": args.goal,
        "crossTopicWarning": any(r["topic"] != args.topic for r in bad),
        "adjacentExamples": [r["id"] for r in good if r["topic"] != args.topic],
        "learn": [disclose(r, base, tips) for r in good],
        "avoid": [disclose(r, base, tips) for r in bad],
    }
    if not good:
        res["warning"] = "没有可用正例，重新构思或调整筛选条件。禁止以反例补位。"
    if not bad:
        res["avoidWarning"] = "没有剩余反例，无法做本轮对读。"
    if args.board:
        makeboard(res, args.board)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
