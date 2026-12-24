from datetime import datetime
from pathlib import Path
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root / "skills/national-pitch-deck/scripts"))
from wps_stage import Stage, connect
from wps_motion import transition, cues
from check_deck import inspect_deck

def main():
    out = root / "output" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    out.mkdir(parents=True)
    deck = out / "demo.pptx"
    with Stage() as a:
        for i, (title, text) in enumerate([
            ("麦田巡查", "先找出长势变化，再到田间核实原因。"),
            ("怎样验证选点策略？", "固定巡查名额，比较两种方法找到的异常地块数。")
        ], 1):
            slide = a.slide("073D32")
            a.text("页序", "0" + str(i), 56, 102, 100, 25, "FDDA88")
            a.text("主题", title, 56, 219, 850, 42)
            a.line("强调线", 56, 273, 322, 273, "FDDA88", 3)
            a.text("说明", text, 56, 328, 845, 23, "DEEFDD", False)
            a.note("本页是演示方案，未进行实际试验。" + text)
            transition(slide)
            cues(slide, [("fade", 0.1, 0.45, ["主题"]), ("right", 0.45, 0.6, ["强调线", "说明"])])
        a.save(deck)
    result = inspect_deck(deck, motion=True)
    if result["review"]:
        raise RuntimeError(result["review"])
    app = connect()
    doc = app.Presentations.Open(str(deck), -1, 0, -1)
    try:
        for i in (1, 2):
            doc.Slides(i).Export(str(out / f"{i}.png"), "PNG", 1920, 1080)
    finally:
        doc.Close()
    print(deck)

if __name__ == "__main__":
    main()
