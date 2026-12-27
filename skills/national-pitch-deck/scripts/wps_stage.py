"""Native WPS Presentation (Windows, pywin32). Work only on a newly created deck.
All coordinates are points. Text y is its vertical centre, shape y its top.
Use the transparent/colour arguments to place editable labels over a clean photo.
"""

from pathlib import Path
import time
import win32com.client.dynamic as dispatch
import win32gui
import win32process


def rgb(s):
    return int.from_bytes(bytes.fromhex(s.lstrip("#")), "little")


def connect():
    for attempt in range(3):
        try:
            app = dispatch.Dispatch("KWPP.Application")
            app.Visible = -1
            _ = app.Presentations.Count
            return app
        except Exception:
            if attempt == 2:
                raise
            time.sleep(1.2)


def editor_window(filename):
    """Return only a visible WPS Presentation frame naming the given file."""
    for _ in range(15):
        hits = []

        def match(hwnd, extra):
            title = win32gui.GetWindowText(hwnd)
            if (
                win32gui.IsWindowVisible(hwnd)
                and win32gui.GetClassName(hwnd) == "PP12FrameClass"
                and "WPS" in title
                and filename in title
            ):
                hits.append((hwnd, win32process.GetWindowThreadProcessId(hwnd)[1], title))

        win32gui.EnumWindows(match, None)
        if len(hits) == 1:
            return hits[0]
        time.sleep(0.18)
    return None


def textstyle(
    tf, value, size, color, bold=True, italic=False, align=1, font="微软雅黑", latin="Arial", width=0
):
    tf.WordWrap = 0
    try:
        tf.AutoSize = 0
    except Exception:
        pass  # Table cells may not expose AutoSize.
    tf.MarginTop = 0
    tf.MarginLeft = 0
    tf.MarginBottom = 0
    tf.MarginRight = 0
    tf.VerticalAnchor = 3
    tr = tf.TextRange
    tr.Text = str(value)
    pf = tr.ParagraphFormat
    pf.Alignment = align
    pf.SpaceBefore = 0
    pf.SpaceAfter = 0
    f = tr.Font
    f.Name = latin
    f.NameFarEast = font
    f.Size = size
    f.Bold = -1 if bold else 0
    f.Italic = -1 if italic else 0
    f.Color.RGB = rgb(color)
    if width and tr.BoundWidth > width + 0.9:
        raise ValueError(f"文字超宽 {value!r}，需要 {tr.BoundWidth:.1f} pt，现有 {width:.1f} pt")
    return tr


def stroke(q, color=None, weight=1, trans=0):
    line = q.Line
    if not color:
        line.Visible = 0
        return
    line.Visible = -1
    line.ForeColor.RGB = rgb(color)
    line.Weight = weight
    if trans:
        line.Transparency = trans


def glow(obj, color, radius=4, trans=0.5):
    v = obj.Glow
    v.Color.RGB = rgb(color)
    v.Radius = radius
    v.Transparency = trans


def fill(q, color=None, trans=0):
    f = q.Fill
    if not color:
        f.Visible = 0
        return
    f.Visible = -1
    f.Solid()
    f.ForeColor.RGB = rgb(color)
    if trans:
        f.Transparency = trans


class Stage:
    def __init__(self, width=960, height=540):
        self.app = connect()
        self.p = self.app.Presentations.Add(-1)
        self.w = width
        self.h = height
        self.page = 0
        self.p.PageSetup.SlideWidth = width
        self.p.PageSetup.SlideHeight = height
        self.measures = []

    def slide(self, bg="071D3F"):
        self.page += 1
        self.s = self.p.Slides.Add(self.page, 12)
        self.s.Select()
        self.s.FollowMasterBackground = 0
        self.s.Background.Fill.Solid()
        self.s.Background.Fill.ForeColor.RGB = rgb(bg)
        self.sh = self.s.Shapes
        return self.s

    def text(
        self,
        name,
        value,
        x,
        y,
        w,
        size,
        color="FFFFFF",
        bold=True,
        align=1,
        italic=False,
        font="微软雅黑",
        latin="Arial",
        height=None,
    ):
        h = height or size * 1.45
        q = self.sh.AddTextbox(1, x, y - h / 2, w, h)
        q.Name = name
        tr = textstyle(q.TextFrame, value, size, color, bold, italic, align, font, latin, w)
        # WPS can reset geometry when it first sees content. Set the box again.
        q.Width = w
        q.Height = h
        q.Left = x
        q.Top = y - h / 2
        bounds = [round(a, 2) for a in (tr.BoundLeft, tr.BoundTop, tr.BoundWidth, tr.BoundHeight)]
        self.measures.append([self.page, name, *bounds])
        return q

    def line(self, name, x, y, xx, yy, color="87DFFF", weight=1, trans=0, dash=None, arrow=None):
        q = self.sh.AddLine(x, y, xx, yy)
        q.Name = name
        stroke(q, color, weight, trans)
        if dash:
            q.Line.DashStyle = dash
        if arrow:
            q.Line.EndArrowheadStyle = arrow
        return q

    def shape(self, name, x, y, w, h, color=None, trans=0, outline=None, weight=1, kind=1, angle=0):
        q = self.sh.AddShape(kind, x, y, w, h)
        q.Name = name
        fill(q, color, trans)
        stroke(q, outline, weight)
        if angle:
            q.Rotation = angle
        return q

    def poly(self, name, points, color, trans=0):
        # This WPS build inserts a (0,0) segment before the first point, and
        # extra zeroes for omitted control points. Work in local coordinates.
        x0, y0 = points[0]
        cmd = self.sh.BuildFreeform(1, 0.0, 0.0)
        last = (0.0, 0.0)
        for x, y in [*points[1:], points[0]]:
            dx, dy = x - x0, y - y0
            if (dx, dy) == last:
                continue
            cmd.AddNodes(0, 1, dx, dy, dx, dy, dx, dy)
            last = dx, dy
        q = cmd.ConvertToShape()
        q.Name = name
        q.Left = min(x for x, y in points)
        q.Top = min(y for x, y in points)
        fill(q, color, trans)
        stroke(q)
        return q

    def group(self, name, items):
        if len(items) < 2:
            raise ValueError("组合至少需要两个独立对象")
        q = self.sh.Range([s.Name for s in items]).Group()
        q.Name = name
        return q

    def photo(self, name, file, x, y, w, h=None, crop=None):
        """crop is (left, top, right, bottom) edge coordinates in 0..1 source space."""
        f = Path(file).resolve(strict=True)
        q = self.sh.AddPicture(str(f), 0, -1, 0, 0, -1, -1)
        q.Name = name
        q.LockAspectRatio = 0
        if crop:
            l, t, r, b = crop
            if not (0 <= l < r <= 1 and 0 <= t < b <= 1):
                raise ValueError("裁切框越界")
            # AddPicture can auto-fit a large source to the slide. Crop uses original dimensions.
            q.ScaleWidth(1, -1)
            q.ScaleHeight(1, -1)
            a, bh = q.Width, q.Height
            pf = q.PictureFormat
            pf.CropLeft = l * a
            pf.CropTop = t * bh
            pf.CropRight = (1 - r) * a
            pf.CropBottom = (1 - b) * bh
        natural_h = w * q.Height / q.Width
        if h and abs(h / natural_h - 1) > 0.013:
            raise ValueError(f"{name} 会拉伸，建议高度 {natural_h:.1f}")
        q.Width = w
        q.Height = h or natural_h
        q.Left = x
        q.Top = y
        q.LockAspectRatio = -1
        return q

    def table(self, name, values, widths, x, y, rh=40, sz=16, highlight=None):
        if any(len(row) != len(widths) for row in values):
            raise ValueError("表格列数不一致")
        shape = self.sh.AddTable(len(values), len(widths), x, y, sum(widths), rh * len(values))
        shape.Name = name
        tab = shape.Table
        for j, w in enumerate(widths, 1):
            tab.Columns(j).Width = w
        for i, row in enumerate(values):
            for j, v in enumerate(row):
                cell = tab.Cell(i + 1, j + 1)
                q = cell.Shape
                fill(q, "164C7D" if i == 0 else ("0C385C" if i == highlight else "092447"))
                for n in range(1, 5):
                    edge = cell.Borders(n)
                    edge.ForeColor.RGB = rgb("31618A")
                    edge.Weight = 0.7
                textstyle(
                    q.TextFrame,
                    v,
                    sz,
                    "FFD079" if i == highlight else "F0F9FF",
                    i in (0, highlight),
                    False,
                    2,
                    width=widths[j] - 5,
                )
            tab.Rows(i + 1).Height = rh
        shape.Top = y
        shape.Left = x
        return shape

    def note(self, script):
        self.s.NotesPage.Shapes.Placeholders(2).TextFrame.TextRange.Text = script

    def save(self, path):
        file = Path(path).resolve()
        file.parent.mkdir(parents=True, exist_ok=True)
        if file.exists():
            raise FileExistsError(file)
        self.p.Slides(1).Select()
        self.p.SaveAs(str(file), 24)
        return file

    def close(self):
        # The object is always THIS class's new document. Never use ActivePresentation or Quit.
        if self.p is not None:
            self.p.Saved = -1
            self.p.Close()
            self.p = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
