"""Window-only WPS recorder. No desktop or microphone capture. Windows + pywin32 + FFmpeg.
Pass the output path for a NEW file. Use nonzero top and bottom to exclude editor chrome.
"""

import ctypes, shutil, subprocess, threading, time
from pathlib import Path
import win32gui as g
import win32ui
from wps_stage import editor_window


def show_handle(filename):
    wins = []

    def visit(h, _):
        if (
            g.IsWindowVisible(h)
            and filename in g.GetWindowText(h)
            and g.GetClassName(h) in ("Qt5QWindowIcon", "Qt6QWindowIcon", "screenClass")
            and ("WPS Presentation Slide Show" in g.GetWindowText(h) or "WPS 演示" in g.GetWindowText(h))
        ):
            wins.append(h)

    g.EnumWindows(visit, None)
    if len(wins) != 1:
        raise RuntimeError("未找到唯一的放映窗口")
    return wins[0]


def _snap(h, w, ht):
    dc = g.GetWindowDC(h)
    src = win32ui.CreateDCFromHandle(dc)
    mem = src.CreateCompatibleDC()
    bm = win32ui.CreateBitmap()
    bm.CreateCompatibleBitmap(src, w, ht)
    mem.SelectObject(bm)
    try:
        if not ctypes.windll.user32.PrintWindow(h, mem.GetSafeHdc(), 2):
            raise RuntimeError("PrintWindow 失败")
        return bm.GetBitmapBits(True)
    finally:
        mem.DeleteDC()
        src.DeleteDC()
        g.ReleaseDC(h, dc)
        g.DeleteObject(bm.GetHandle())


class Recorder:
    def __init__(
        self,
        pptx,
        output,
        *,
        mode="editor",
        top=None,
        bottom=None,
        fps=12,
        encoder="libx264",
        max_seconds=900,
    ):
        self.name = Path(pptx).resolve(strict=True).name
        self.out = Path(output).resolve()
        if self.out.exists():
            raise FileExistsError(self.out)
        if self.out.suffix.lower() != ".mp4":
            raise ValueError("输出需为新 MP4")
        if mode not in ("editor", "show") or encoder not in ("libx264", "h264_nvenc"):
            raise ValueError("请检查模式或编码器")
        if not 1 <= fps <= 60 or max_seconds <= 0:
            raise ValueError("请检查采样速率或时间上限")
        if not shutil.which("ffmpeg"):
            raise RuntimeError("请先提供本机 FFmpeg")
        self.mode = mode
        self.fps = fps
        self.limit = max_seconds
        self.encoder = encoder
        self.top = top
        self.bottom = bottom
        self.stop = threading.Event()
        self.ready = threading.Event()
        self.err = None
        self.frames = 0
        self.shots = 0

    def __enter__(self):
        self.out.parent.mkdir(exist_ok=True, parents=True)
        self.worker = threading.Thread(target=self.run, daemon=True)
        self.worker.start()
        if not self.ready.wait(12):
            self.stop.set()
            self.worker.join(timeout=10)
            raise TimeoutError("WPS 录屏启动超时")
        if self.err:
            raise self.err
        return self

    def __exit__(self, ex, *details):
        self.stop.set()
        self.worker.join(timeout=40)
        if not ex:
            if self.worker.is_alive():
                raise TimeoutError("录制器未结束")
            if self.err:
                raise self.err
            if not self.frames or not self.out.is_file() or self.out.stat().st_size < 1000:
                raise RuntimeError("未录到有效视频")

    def run(self):
        proc = None
        try:
            ctypes.windll.user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
            if self.mode == "editor":
                win = editor_window(self.name)
                if not win:
                    raise RuntimeError("未找到与当前文稿匹配的 WPS 独立窗口")
                h = win[0]
            else:
                h = show_handle(self.name)
            rect = g.GetWindowRect(h)
            w = rect[2] - rect[0]
            ht = rect[3] - rect[1]
            if w < 640 or ht < 360 or w % 2:
                raise ValueError("窗口过小或宽度为奇数")
            if self.mode == "show" and self.top is None:
                self.top = max(0, (ht - (w * 9 // 16)) // 2)
                self.bottom = ht - min(ht, w * 9 // 16) - self.top
            if self.top is None or self.bottom is None:
                raise ValueError("录制编辑窗口须按实测尺寸设置 top 和 bottom，避开私人标签页")
            out_h = ht - self.top - self.bottom
            if out_h <= 0 or out_h % 2 or self.top < 0 or self.bottom < 0:
                raise ValueError("请检查裁切范围，成片高度须为偶数")
            caption = g.GetWindowText(h)
            cls = g.GetClassName(h)

            def safe():
                return (
                    g.IsWindow(h)
                    and g.IsWindowVisible(h)
                    and not g.IsIconic(h)
                    and g.GetWindowRect(h) == rect
                    and g.GetClassName(h) == cls
                    and g.GetWindowText(h) == caption
                    and self.name in caption
                )

            vf = (
                ["-preset", "p4", "-rc", "constqp", "-qp", "18"]
                if self.encoder == "h264_nvenc"
                else ["-preset", "veryfast", "-crf", "17"]
            )
            cmd = [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-n",
                "-f",
                "rawvideo",
                "-pixel_format",
                "bgra",
                "-video_size",
                f"{w}x{out_h}",
                "-framerate",
                str(self.fps),
                "-i",
                "pipe:0",
                "-an",
                "-c:v",
                self.encoder,
                *vf,
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(self.out),
            ]
            proc = subprocess.Popen(
                cmd, stdin=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW
            )
            t0 = time.monotonic()
            start = None
            while not self.stop.is_set():
                if time.monotonic() - t0 >= self.limit:
                    raise TimeoutError("已达录制上限")
                if not safe():
                    raise RuntimeError("窗口已切换、最小化或改变尺寸，停止本次录制")
                raw = _snap(h, w, ht)
                if not safe():
                    raise RuntimeError("窗口身份在取帧时变化，已丢弃这帧")
                frame = memoryview(raw)[self.top * w * 4 : (ht - self.bottom) * w * 4]
                if start is None:
                    start = time.monotonic()
                self.shots += 1
                due = round((time.monotonic() - start) * self.fps) + 1
                if due - self.frames > self.fps * 4:
                    raise TimeoutError("编码速度不足")
                while self.frames < due:
                    proc.stdin.write(frame)
                    self.frames += 1
                self.ready.set()
                self.stop.wait(max(0, start + self.frames / self.fps - time.monotonic()))
        except Exception as err:
            self.err = err
        finally:
            if proc:
                try:
                    proc.stdin.close()
                    if proc.wait(timeout=30) != 0 and self.err is None:
                        self.err = RuntimeError("FFmpeg 编码失败")
                except Exception as err:
                    if self.err is None:
                        self.err = err
            self.ready.set()
