"""
umlkit: draws a diagram once and writes it as an editable draw.io page and an SVG.

Every node gets explicit geometry, so the draw.io file and the SVG/PNG previews
share one layout. Edges are attached to their nodes in draw.io (exit/entry points
match the SVG), so moving a box in draw.io keeps its arrows connected.

Only stock draw.io shapes and arrowheads are used, so everything stays editable.
"""

from __future__ import annotations

import html
import math
import re
from dataclasses import dataclass, field
from typing import Optional

FONT = "Helvetica"
CHAR_W = {12: 6.6, 11: 6.05, 10: 5.5, 13: 7.15, 14: 7.7}
LINE_H = {12: 15, 11: 14, 10: 13, 13: 16, 14: 18}
BLACK = "#000000"

# ---------------------------------------------------------------------------
# Text helpers
# ---------------------------------------------------------------------------


def text_width(s: str, size: int = 12, bold: bool = False) -> float:
    w = CHAR_W.get(size, size * 0.55)
    plain = re.sub(r"<[^>]+>", "", s)
    return len(plain) * w * (1.07 if bold else 1.0)


def wrap(s: str, width: float, size: int = 12, bold: bool = False) -> list[str]:
    """Greedy word wrap by estimated character width. Explicit '\n' forces breaks."""
    out: list[str] = []
    for para in s.split("\n"):
        words = para.split(" ")
        line = ""
        for w in words:
            cand = (line + " " + w).strip() if line else w
            if text_width(cand, size, bold) <= width or not line:
                line = cand
            else:
                out.append(line)
                line = w
        out.append(line)
    return out


def esc(s: str) -> str:
    return html.escape(s, quote=True)


# ---------------------------------------------------------------------------
# Model
# ---------------------------------------------------------------------------


@dataclass
class Node:
    id: str
    kind: str
    x: float
    y: float
    w: float
    h: float
    label: str = ""
    opt: dict = field(default_factory=dict)

    @property
    def cx(self):
        return self.x + self.w / 2

    @property
    def cy(self):
        return self.y + self.h / 2

    def side_point(self, side: str, t: float = 0.5) -> tuple[float, float]:
        """Point on a side: 'top', 'bottom', 'left', 'right', at fraction t along it."""
        if side == "top":
            return (self.x + self.w * t, self.y)
        if side == "bottom":
            return (self.x + self.w * t, self.y + self.h)
        if side == "left":
            return (self.x, self.y + self.h * t)
        if side == "right":
            return (self.x + self.w, self.y + self.h * t)
        raise ValueError(side)

    def border_toward(self, px: float, py: float) -> tuple[float, float]:
        """Where the line from the centre toward (px, py) leaves this node."""
        dx, dy = px - self.cx, py - self.cy
        if dx == 0 and dy == 0:
            return (self.cx, self.cy)
        if self.kind in ("ellipse", "initial", "final", "lollipop"):
            a, b = self.w / 2, self.h / 2
            k = 1 / math.sqrt((dx * dx) / (a * a) + (dy * dy) / (b * b))
            return (self.cx + dx * k, self.cy + dy * k)
        if self.kind == "diamond":
            k = 1 / (abs(dx) / (self.w / 2) + abs(dy) / (self.h / 2))
            return (self.cx + dx * k, self.cy + dy * k)
        sx = (self.w / 2) / abs(dx) if dx else math.inf
        sy = (self.h / 2) / abs(dy) if dy else math.inf
        k = min(sx, sy)
        return (self.cx + dx * k, self.cy + dy * k)


@dataclass
class Edge:
    id: str
    src: Node
    dst: Node
    label: str = ""
    points: list = field(default_factory=list)  # waypoints between the ends
    start: str = "none"  # arrowhead at source
    end: str = "open"  # arrowhead at target
    dashed: bool = False
    src_pt: Optional[tuple] = None
    dst_pt: Optional[tuple] = None
    src_label: str = ""
    dst_label: str = ""
    label_pos: Optional[tuple] = None  # explicit (x, y) for the middle label
    size: int = 11
    bold_label: bool = False


class Diagram:
    def __init__(self, did: str, name: str, width: int, height: int, title: str = ""):
        self.did = did
        self.name = name
        self.width = width
        self.height = height
        self.title = title
        self.nodes: list[Node] = []
        self.edges: list[Edge] = []
        self._n = 0

    # -- building -----------------------------------------------------------
    def _id(self, prefix="n"):
        self._n += 1
        return f"{prefix}{self._n}"

    def add(self, kind, x, y, w, h, label="", nid=None, **opt) -> Node:
        n = Node(nid or self._id(), kind, x, y, w, h, label, opt)
        self.nodes.append(n)
        return n

    def connect(self, a: Node, b: Node, label="", *, points=None, start="none", end="open", dashed=False,
                a_side=None, b_side=None, a_t=0.5, b_t=0.5, src_label="", dst_label="", label_pos=None,
                size=11, bold_label=False, a_pt=None, b_pt=None) -> Edge:
        pts = [tuple(p) for p in (points or [])]
        first_target = pts[0] if pts else (b.cx, b.cy)
        last_source = pts[-1] if pts else (a.cx, a.cy)
        sp = a_pt or (a.side_point(a_side, a_t) if a_side else a.border_toward(*first_target))
        dp = b_pt or (b.side_point(b_side, b_t) if b_side else b.border_toward(*last_source))
        e = Edge(self._id("e"), a, b, label, pts, start, end, dashed, sp, dp, src_label, dst_label, label_pos,
                 size, bold_label)
        self.edges.append(e)
        return e

    # -- convenience shapes ---------------------------------------------------
    def box(self, x, y, w, h, label, **opt):
        return self.add("rect", x, y, w, h, label, **opt)

    def rbox(self, x, y, w, h, label, **opt):
        return self.add("rounded", x, y, w, h, label, **opt)

    def usecase(self, x, y, w, h, label, **opt):
        return self.add("ellipse", x, y, w, h, label, **opt)

    def actor(self, x, y, label, **opt):
        return self.add("actor", x, y, 36, 70, label, **opt)

    def note(self, x, y, w, h, label, **opt):
        return self.add("note", x, y, w, h, label, **opt)

    def diamond(self, x, y, w=36, h=36, label="", **opt):
        return self.add("diamond", x, y, w, h, label, **opt)

    def initial(self, x, y, d=22):
        return self.add("initial", x, y, d, d)

    def final(self, x, y, d=26):
        return self.add("final", x, y, d, d)

    def bar(self, x, y, w, h=6, **opt):
        return self.add("bar", x, y, w, h, **opt)

    def classbox(self, x, y, name, attrs=(), ops=(), w=None, stereo="", italic=False, underline=False,
                 size=12, fill="#FFFFFF", hide_empty=False):
        """UML class (or object) box sized from its content."""
        name_lines = ([f"«{stereo}»"] if stereo else []) + [name]
        attrs, ops = list(attrs), list(ops)
        longest = max([text_width(s, size) for s in attrs + ops] + [text_width(name, size, True) + 10] + [60])
        w = w or int(longest + 18)
        lh = LINE_H.get(size, 15)
        h_name = len(name_lines) * lh + 10
        h_attr = (len(attrs) * lh + 8) if (attrs or not hide_empty) else 0
        h_ops = (len(ops) * lh + 8) if (ops or (not hide_empty and ops is not None and not underline)) else 0
        if hide_empty and not ops:
            h_ops = 0
        h = h_name + max(h_attr, 0 if hide_empty else 12) + h_ops
        return self.add("class", x, y, w, h, name, stereo=stereo, attrs=attrs, ops=ops, italic=italic,
                        underline=underline, size=size, fill=fill, h_name=h_name,
                        h_attr=max(h_attr, 0 if hide_empty else 12), h_ops=h_ops)

    def frame(self, x, y, w, h, tag, guard="", **opt):
        return self.add("frame", x, y, w, h, tag, guard=guard, **opt)

    def package(self, x, y, w, h, label, body="", **opt):
        return self.add("package", x, y, w, h, label, body=body, **opt)

    def component(self, x, y, w, h, label, **opt):
        return self.add("component", x, y, w, h, label, **opt)

    def cube(self, x, y, w, h, label, **opt):
        return self.add("cube", x, y, w, h, label, **opt)

    def cylinder(self, x, y, w, h, label, **opt):
        return self.add("cylinder", x, y, w, h, label, **opt)

    def lane(self, x, y, w, h, label, **opt):
        return self.add("lane", x, y, w, h, label, **opt)

    def hline(self, x, y, w, **opt):
        return self.add("hline", x, y, w, 1, **opt)

    def lollipop(self, x, y, d=14):
        return self.add("lollipop", x, y, d, d)

    def port(self, x, y, s=12):
        return self.add("port", x, y, s, s)

    def text(self, x, y, w, h, label, **opt):
        return self.add("text", x, y, w, h, label, **opt)

    def lifeline(self, x, y, w, head_h, length, label, **opt):
        return self.add("lifeline", x, y, w, length, label, head_h=head_h, **opt)

    def crc(self, x, y, w, name, resp, collab, size=11):
        lh = LINE_H.get(size, 14)
        col_w = (w - 10) / 2
        rlines = sum(len(wrap(r, col_w - 8, size)) for r in resp)
        clines = sum(len(wrap(c, col_w - 8, size)) for c in collab)
        h = 30 + 22 + max(rlines, clines) * lh + 12
        return self.add("crc", x, y, w, h, name, resp=resp, collab=collab, size=size)

    # -- output: draw.io ------------------------------------------------------
    def _label_html(self, n: Node) -> str:
        o = n.opt
        lines = n.label.split("\n") if n.label else []
        parts = []
        stereo = o.get("stereo")
        if stereo and n.kind not in ("class",):
            parts.append(f"«{esc(stereo)}»")
        for i, ln in enumerate(lines):
            t = esc(ln)
            if o.get("bold") and i == 0:
                t = f"<b>{t}</b>"
            if o.get("italic"):
                t = f"<i>{t}</i>"
            if o.get("underline") and i == 0:
                t = f"<u>{t}</u>"
            parts.append(t)
        if o.get("tags"):
            parts.append(esc(o["tags"]))
        return "<br>".join(parts)

    def _class_html(self, n: Node) -> str:
        o = n.opt
        name = esc(n.label)
        if o.get("italic"):
            name = f"<i>{name}</i>"
        name = f"<b>{name}</b>"
        if o.get("underline"):
            name = f"<u>{name}</u>"
        head = (f"«{esc(o['stereo'])}»<br>" if o.get("stereo") else "") + name
        h = f'<p style="margin:0;margin-top:5px;text-align:center;line-height:1.2;">{head}</p>'
        if o["h_attr"]:
            h += '<hr style="border-style:solid;margin:4px 0 4px 0;">'
            h += '<p style="margin:0 0 0 6px;text-align:left;line-height:1.2;">' + "<br>".join(esc(a) for a in o["attrs"]) + "</p>"
        if o["h_ops"]:
            h += '<hr style="border-style:solid;margin:4px 0 4px 0;">'
            h += '<p style="margin:0 0 0 6px;text-align:left;line-height:1.2;">' + "<br>".join(esc(a) for a in o["ops"]) + "</p>"
        return h

    def _style(self, n: Node) -> str:
        o = n.opt
        size = o.get("size", 12)
        base = f"html=1;whiteSpace=wrap;fontFamily={FONT};fontSize={size};fontColor={BLACK};strokeColor={BLACK};"
        fill = o.get("fill", "#FFFFFF")
        dashed = "dashed=1;" if o.get("dashed") else ""
        align = o.get("align", "center")
        valign = o.get("valign", "middle")
        k = n.kind
        if k == "rect":
            return base + f"rounded=0;fillColor={fill};align={align};verticalAlign={valign};{dashed}" + (
                "fontStyle=1;" if o.get("bold") and not o.get("stereo") else "")
        if k == "rounded":
            return base + f"rounded=1;arcSize={o.get('arc', 20)};fillColor={fill};align={align};verticalAlign={valign};{dashed}"
        if k == "ellipse":
            return base + f"ellipse;fillColor={fill};"
        if k == "actor":
            return base + "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;fillColor=#FFFFFF;"
        if k == "note":
            return base + f"shape=note;size=14;align=left;spacingLeft=6;spacingRight=6;fillColor=#FFF8DC;"
        if k == "diamond":
            return base + f"rhombus;fillColor={fill};"
        if k == "initial":
            return base + "ellipse;fillColor=#000000;"
        if k == "final":
            return base + "ellipse;shape=doubleEllipse;fillColor=#000000;"
        if k == "bar":
            return base + "rounded=0;fillColor=#000000;"
        if k == "class":
            return base + f"rounded=0;verticalAlign=top;align=left;overflow=fill;fillColor={o.get('fill', '#FFFFFF')};spacing=0;"
        if k == "frame":
            return base + "shape=umlFrame;whiteSpace=wrap;width=70;height=24;align=left;spacingLeft=6;verticalAlign=top;fillColor=none;"
        if k == "package":
            return base + "shape=folder;tabWidth=110;tabHeight=22;tabPosition=left;align=left;verticalAlign=top;spacingLeft=8;spacingTop=22;fillColor=#FFFFFF;"
        if k == "component":
            return base + f"shape=component;align=center;verticalAlign=middle;fillColor={fill};"
        if k == "cube":
            return base + "shape=cube;size=12;darkOpacity=0;darkOpacity2=0;verticalAlign=top;align=left;spacingLeft=8;spacingTop=14;fillColor=#FFFFFF;"
        if k == "cylinder":
            return base + "shape=cylinder3;size=10;fillColor=#FFFFFF;"
        if k == "lane":
            return base + "swimlane;startSize=26;fillColor=#F2F2F2;swimlaneFillColor=none;fontStyle=1;"
        if k == "lollipop":
            return base + "ellipse;fillColor=#FFFFFF;"
        if k == "hline":
            return base + "line;strokeWidth=1;dashed=1;fillColor=none;"
        if k == "port":
            return base + "rounded=0;fillColor=#FFFFFF;"
        if k == "text":
            return base + f"text;strokeColor=none;fillColor=none;align={align};verticalAlign={valign};" + (
                "fontStyle=1;" if o.get("bold") else "") + ("fontStyle=2;" if o.get("italic") else "")
        if k == "lifeline":
            return base + f"shape=umlLifeline;perimeter=lifelinePerimeter;container=0;collapsible=0;size={o['head_h']};fillColor=#FFFFFF;"
        if k == "crc":
            return base + "rounded=0;verticalAlign=top;align=left;overflow=fill;fillColor=#FFFFFF;spacing=0;"
        return base

    def _crc_html(self, n: Node) -> str:
        o = n.opt
        rows = max(len(o["resp"]), len(o["collab"]))
        trs = "".join(
            f'<tr><td style="vertical-align:top;padding:1px 4px;border-right:1px solid #000;">{esc(o["resp"][i]) if i < len(o["resp"]) else ""}</td>'
            f'<td style="vertical-align:top;padding:1px 4px;">{esc(o["collab"][i]) if i < len(o["collab"]) else ""}</td></tr>'
            for i in range(rows))
        return (f'<p style="margin:0;margin-top:5px;text-align:center;"><b>{esc(n.label)}</b></p>'
                '<hr style="border-style:solid;margin:4px 0 0 0;">'
                '<table style="width:100%;border-collapse:collapse;font-size:11px;">'
                '<tr><td style="width:50%;padding:2px 4px;border-right:1px solid #000;border-bottom:1px solid #000;"><i>Responsibilities</i></td>'
                '<td style="padding:2px 4px;border-bottom:1px solid #000;"><i>Collaborators</i></td></tr>'
                f"{trs}</table>")

    def _value(self, n: Node) -> str:
        if n.kind == "class":
            return self._class_html(n)
        if n.kind == "crc":
            return self._crc_html(n)
        if n.kind == "frame":
            g = f" [{esc(n.opt['guard'])}]" if n.opt.get("guard") else ""
            return f"<b>{esc(n.label)}</b>{g}"
        if n.kind == "package":
            body = n.opt.get("body", "")
            return f"<b>{esc(n.label)}</b>" + ("<br><br>" + "<br>".join(esc(b) for b in body.split("\n")) if body else "")
        if n.kind == "cube":
            return self._label_html(n)
        return self._label_html(n)

    @staticmethod
    def _arrow(kind: str) -> str:
        return {
            "none": "none;", "open": "open;endFill=0;", "filled": "block;endFill=1;", "triangle": "block;endFill=0;",
            "filled_triangle": "block;endFill=1;", "diamond": "diamond;endFill=0;", "filled_diamond": "diamond;endFill=1;",
            "one": "ERmandOne;endFill=0;", "many": "ERmany;endFill=0;", "zero_many": "ERzeroToMany;endFill=0;",
            "one_many": "ERoneToMany;endFill=0;", "zero_one": "ERzeroToOne;endFill=0;",
        }[kind]

    def to_drawio_diagram(self) -> str:
        cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
        for n in self.nodes:
            cells.append(
                f'<mxCell id="{n.id}" value="{esc(self._value(n))}" style="{self._style(n)}" vertex="1" parent="1">'
                f'<mxGeometry x="{n.x:.1f}" y="{n.y:.1f}" width="{n.w:.1f}" height="{n.h:.1f}" as="geometry"/></mxCell>')
        for e in self.edges:
            s, d = e.src, e.dst
            ex, ey = (e.src_pt[0] - s.x) / s.w, (e.src_pt[1] - s.y) / s.h
            nx, ny = (e.dst_pt[0] - d.x) / d.w, (e.dst_pt[1] - d.y) / d.h
            start = self._arrow(e.start).replace("endFill", "startFill")
            style = (f"html=1;rounded=0;fontFamily={FONT};fontSize={e.size};fontColor={BLACK};strokeColor={BLACK};"
                     f"endSize=10;startSize=10;labelBackgroundColor=#FFFFFF;"
                     f"endArrow={self._arrow(e.end)}startArrow={start}"
                     f"exitX={ex:.4f};exitY={ey:.4f};exitDx=0;exitDy=0;entryX={nx:.4f};entryY={ny:.4f};entryDx=0;entryDy=0;"
                     + ("dashed=1;" if e.dashed else ""))
            pts = "".join(f'<mxPoint x="{p[0]:.1f}" y="{p[1]:.1f}"/>' for p in e.points)
            geo = f'<mxGeometry relative="1" as="geometry">' + (f'<Array as="points">{pts}</Array>' if pts else "") + "</mxGeometry>"
            inner = esc(e.label).replace("\n", "<br>")
            lbl = esc(f"<b>{inner}</b>" if e.bold_label else inner)
            cells.append(f'<mxCell id="{e.id}" value="{lbl}" style="{style}" edge="1" parent="1" source="{s.id}" target="{d.id}">{geo}</mxCell>')
            # end labels (multiplicities, role names) as child labels of the edge
            for k, (txt, pos) in enumerate([(e.src_label, -0.85), (e.dst_label, 0.85)]):
                if txt:
                    cells.append(
                        f'<mxCell id="{e.id}l{k}" value="{esc(txt)}" style="edgeLabel;html=1;align=center;verticalAlign=middle;'
                        f'fontFamily={FONT};fontSize={e.size};labelBackgroundColor=#FFFFFF;" vertex="1" connectable="0" parent="{e.id}">'
                        f'<mxGeometry x="{pos}" y="-10" relative="1" as="geometry"><mxPoint as="offset"/></mxGeometry></mxCell>')
        return (f'<diagram id="{self.did}" name="{esc(self.name)}"><mxGraphModel dx="{self.width}" dy="{self.height}" grid="1" gridSize="10" '
                f'guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{self.width}" '
                f'pageHeight="{self.height}" math="0" shadow="0"><root>{"".join(cells)}</root></mxGraphModel></diagram>')

    def to_drawio(self) -> str:
        return (f'<mxfile host="Electron" agent="GIKI Nexus diagram generator" version="24.7.17">'
                f"{self.to_drawio_diagram()}</mxfile>")

    # -- output: SVG ------------------------------------------------------------
    def _svg_text_lines(self, lines, x, y, w, h, size=12, align="middle", valign="middle", bold_first=False,
                        italic=False, underline_first=False, color=BLACK, bold_all=False):
        lh = LINE_H.get(size, 15)
        total = len(lines) * lh
        if valign == "top":
            ty = y + lh - 3
        elif valign == "bottom":
            ty = y + h - total + lh - 3
        else:
            ty = y + (h - total) / 2 + lh - 3
        anchor = {"middle": "middle", "center": "middle", "left": "start", "right": "end"}[align]
        tx = x + w / 2 if anchor == "middle" else (x + 6 if anchor == "start" else x + w - 6)
        out = []
        for i, ln in enumerate(lines):
            weight = "bold" if (bold_all or (bold_first and i == 0)) else "normal"
            style = "italic" if italic else "normal"
            deco = ' text-decoration="underline"' if (underline_first and i == 0) else ""
            out.append(f'<text x="{tx:.1f}" y="{ty + i * lh:.1f}" font-family="{FONT}, Arial, sans-serif" font-size="{size}" '
                       f'font-weight="{weight}" font-style="{style}" text-anchor="{anchor}" fill="{color}"{deco}>{esc(ln)}</text>')
        return out

    def _node_lines(self, n: Node, inner_w: float):
        o = n.opt
        size = o.get("size", 12)
        lines = []
        if o.get("stereo"):
            lines.append(("«" + o["stereo"] + "»", False))
        for i, ln in enumerate(n.label.split("\n") if n.label else []):
            for j, piece in enumerate(wrap(ln, inner_w, size, bool(o.get("bold")) and i == 0)):
                lines.append((piece, bool(o.get("bold")) and i == 0))
        if o.get("tags"):
            for piece in wrap(o["tags"], inner_w, size):
                lines.append((piece, False))
        return lines

    def _svg_node(self, n: Node) -> list[str]:
        o = n.opt
        k = n.kind
        size = o.get("size", 12)
        fill = o.get("fill", "#FFFFFF")
        sw = 1.2
        dash = ' stroke-dasharray="6 4"' if o.get("dashed") else ""
        out = []

        def labelled(x, y, w, h, valign=o.get("valign", "middle"), align=o.get("align", "center"), pad=6):
            lines = self._node_lines(n, w - 2 * pad)
            lh = LINE_H.get(size, 15)
            total = len(lines) * lh
            if valign == "top":
                ty = y + pad + lh - 3
            elif valign == "bottom":
                ty = y + h - pad - total + lh - 3
            else:
                ty = y + (h - total) / 2 + lh - 3
            anchor = {"center": "middle", "middle": "middle", "left": "start", "right": "end"}[align]
            tx = x + w / 2 if anchor == "middle" else (x + pad if anchor == "start" else x + w - pad)
            for i, (txt, b) in enumerate(lines):
                st = "italic" if o.get("italic") else "normal"
                deco = ' text-decoration="underline"' if (o.get("underline") and i == (1 if o.get("stereo") else 0)) else ""
                out.append(f'<text x="{tx:.1f}" y="{ty + i * lh:.1f}" font-family="{FONT}, Arial, sans-serif" font-size="{size}" '
                           f'font-weight="{"bold" if b else "normal"}" font-style="{st}" text-anchor="{anchor}"{deco}>{esc(txt)}</text>')

        if k in ("rect", "port"):
            out.append(f'<rect x="{n.x}" y="{n.y}" width="{n.w}" height="{n.h}" fill="{fill if fill != "none" else "none"}" stroke="#000" stroke-width="{sw}"{dash}/>')
            if n.label or o.get("stereo"):
                labelled(n.x, n.y, n.w, n.h)
        elif k == "rounded":
            r = min(n.h, n.w) * o.get("arc", 20) / 100
            out.append(f'<rect x="{n.x}" y="{n.y}" width="{n.w}" height="{n.h}" rx="{r:.1f}" fill="{fill}" stroke="#000" stroke-width="{sw}"{dash}/>')
            labelled(n.x, n.y, n.w, n.h)
        elif k == "ellipse":
            out.append(f'<ellipse cx="{n.cx}" cy="{n.cy}" rx="{n.w / 2}" ry="{n.h / 2}" fill="{fill}" stroke="#000" stroke-width="{sw}"/>')
            labelled(n.x + n.w * 0.08, n.y, n.w * 0.84, n.h)
        elif k == "actor":
            cx, y = n.cx, n.y
            hr = n.w * 0.22
            out += [f'<circle cx="{cx}" cy="{y + hr + 1}" r="{hr}" fill="#fff" stroke="#000" stroke-width="{sw}"/>',
                    f'<line x1="{cx}" y1="{y + 2 * hr + 1}" x2="{cx}" y2="{y + n.h * 0.62}" stroke="#000" stroke-width="{sw}"/>',
                    f'<line x1="{n.x}" y1="{y + n.h * 0.38}" x2="{n.x + n.w}" y2="{y + n.h * 0.38}" stroke="#000" stroke-width="{sw}"/>',
                    f'<line x1="{cx}" y1="{y + n.h * 0.62}" x2="{n.x + 2}" y2="{y + n.h}" stroke="#000" stroke-width="{sw}"/>',
                    f'<line x1="{cx}" y1="{y + n.h * 0.62}" x2="{n.x + n.w - 2}" y2="{y + n.h}" stroke="#000" stroke-width="{sw}"/>']
            lines = []
            if o.get("stereo"):
                lines.append("«" + o["stereo"] + "»")
            for ln in n.label.split("\n"):
                lines += wrap(ln, 120, size)
            out += self._svg_text_lines(lines, n.cx - 70, n.y + n.h + 2, 140, len(lines) * 15, size, valign="top",
                                        italic=bool(o.get("italic")))
        elif k == "note":
            f = 14
            out.append(f'<path d="M{n.x},{n.y} L{n.x + n.w - f},{n.y} L{n.x + n.w},{n.y + f} L{n.x + n.w},{n.y + n.h} L{n.x},{n.y + n.h} Z" fill="#FFF8DC" stroke="#000" stroke-width="{sw}"/>')
            out.append(f'<path d="M{n.x + n.w - f},{n.y} L{n.x + n.w - f},{n.y + f} L{n.x + n.w},{n.y + f}" fill="none" stroke="#000" stroke-width="{sw}"/>')
            o.setdefault("align", "left")
            labelled(n.x, n.y, n.w, n.h, align="left")
        elif k == "diamond":
            out.append(f'<polygon points="{n.cx},{n.y} {n.x + n.w},{n.cy} {n.cx},{n.y + n.h} {n.x},{n.cy}" fill="{fill}" stroke="#000" stroke-width="{sw}"/>')
            if n.label:
                labelled(n.x, n.y, n.w, n.h)
        elif k == "initial":
            out.append(f'<circle cx="{n.cx}" cy="{n.cy}" r="{n.w / 2}" fill="#000"/>')
        elif k == "final":
            out.append(f'<circle cx="{n.cx}" cy="{n.cy}" r="{n.w / 2}" fill="#fff" stroke="#000" stroke-width="{sw}"/>')
            out.append(f'<circle cx="{n.cx}" cy="{n.cy}" r="{n.w / 2 - 5}" fill="#000"/>')
        elif k == "bar":
            out.append(f'<rect x="{n.x}" y="{n.y}" width="{n.w}" height="{n.h}" fill="#000"/>')
        elif k == "lollipop":
            out.append(f'<circle cx="{n.cx}" cy="{n.cy}" r="{n.w / 2}" fill="#fff" stroke="#000" stroke-width="{sw}"/>')
        elif k == "hline":
            out.append(f'<line x1="{n.x}" y1="{n.y}" x2="{n.x + n.w}" y2="{n.y}" stroke="#000" stroke-width="1" stroke-dasharray="6 4"/>')
        elif k == "class":
            out.append(f'<rect x="{n.x}" y="{n.y}" width="{n.w}" height="{n.h}" fill="{o["fill"]}" stroke="#000" stroke-width="{sw}"/>')
            lh = LINE_H.get(o["size"], 15)
            head = ([f"«{o['stereo']}»"] if o["stereo"] else []) + [n.label]
            ty = n.y + 5 + lh - 3
            for i, ln in enumerate(head):
                is_name = i == len(head) - 1
                st = "italic" if (o["italic"] and is_name) else "normal"
                deco = ' text-decoration="underline"' if (o["underline"] and is_name) else ""
                out.append(f'<text x="{n.cx:.1f}" y="{ty + i * lh:.1f}" font-family="{FONT}, Arial, sans-serif" font-size="{o["size"]}" '
                           f'font-weight="{"bold" if is_name else "normal"}" font-style="{st}" text-anchor="middle"{deco}>{esc(ln)}</text>')
            y = n.y + o["h_name"]
            if o["h_attr"]:
                out.append(f'<line x1="{n.x}" y1="{y}" x2="{n.x + n.w}" y2="{y}" stroke="#000" stroke-width="{sw}"/>')
                for i, a in enumerate(o["attrs"]):
                    out.append(f'<text x="{n.x + 6}" y="{y + 4 + lh - 3 + i * lh:.1f}" font-family="{FONT}, Arial, sans-serif" font-size="{o["size"]}">{esc(a)}</text>')
                y += o["h_attr"]
            if o["h_ops"]:
                out.append(f'<line x1="{n.x}" y1="{y}" x2="{n.x + n.w}" y2="{y}" stroke="#000" stroke-width="{sw}"/>')
                for i, a in enumerate(o["ops"]):
                    out.append(f'<text x="{n.x + 6}" y="{y + 4 + lh - 3 + i * lh:.1f}" font-family="{FONT}, Arial, sans-serif" font-size="{o["size"]}">{esc(a)}</text>')
        elif k == "crc":
            sz = o["size"]
            lh = LINE_H.get(sz, 14)
            out.append(f'<rect x="{n.x}" y="{n.y}" width="{n.w}" height="{n.h}" fill="#fff" stroke="#000" stroke-width="{sw}"/>')
            out += self._svg_text_lines([n.label], n.x, n.y + 4, n.w, 22, 12, bold_all=True)
            y0 = n.y + 30
            out.append(f'<line x1="{n.x}" y1="{y0}" x2="{n.x + n.w}" y2="{y0}" stroke="#000" stroke-width="{sw}"/>')
            mid = n.x + n.w / 2
            out.append(f'<line x1="{mid}" y1="{y0}" x2="{mid}" y2="{n.y + n.h}" stroke="#000" stroke-width="{sw}"/>')
            out += self._svg_text_lines(["Responsibilities"], n.x, y0, n.w / 2, 22, sz, italic=True)
            out += self._svg_text_lines(["Collaborators"], mid, y0, n.w / 2, 22, sz, italic=True)
            out.append(f'<line x1="{n.x}" y1="{y0 + 22}" x2="{n.x + n.w}" y2="{y0 + 22}" stroke="#000" stroke-width="{sw}"/>')
            col_w = n.w / 2 - 10
            for colx, items in ((n.x, o["resp"]), (mid, o["collab"])):
                y = y0 + 22 + lh
                for it in items:
                    for piece in wrap(it, col_w - 4, sz):
                        out.append(f'<text x="{colx + 5}" y="{y:.1f}" font-family="{FONT}, Arial, sans-serif" font-size="{sz}">{esc(piece)}</text>')
                        y += lh
        elif k == "frame":
            out.append(f'<rect x="{n.x}" y="{n.y}" width="{n.w}" height="{n.h}" fill="none" stroke="#000" stroke-width="{sw}"/>')
            tag = n.label
            tw = text_width(tag, 12, True) + 16
            out.append(f'<path d="M{n.x},{n.y + 22} L{n.x + tw},{n.y + 22} L{n.x + tw + 8},{n.y + 14} L{n.x + tw + 8},{n.y}" fill="#fff" stroke="#000" stroke-width="{sw}"/>')
            out.append(f'<text x="{n.x + 6}" y="{n.y + 15}" font-family="{FONT}, Arial, sans-serif" font-size="12" font-weight="bold">{esc(tag)}</text>')
            if o.get("guard"):
                out.append(f'<text x="{n.x + tw + 16}" y="{n.y + 15}" font-family="{FONT}, Arial, sans-serif" font-size="12">[{esc(o["guard"])}]</text>')
        elif k == "package":
            tab_w, tab_h = 110, 22
            out.append(f'<path d="M{n.x},{n.y} L{n.x + tab_w},{n.y} L{n.x + tab_w},{n.y + tab_h} L{n.x + n.w},{n.y + tab_h} L{n.x + n.w},{n.y + n.h} L{n.x},{n.y + n.h} Z" fill="#fff" stroke="#000" stroke-width="{sw}"/>')
            out.append(f'<line x1="{n.x}" y1="{n.y + tab_h}" x2="{n.x + tab_w}" y2="{n.y + tab_h}" stroke="#000" stroke-width="{sw}"/>')
            lines = [n.label] + ([""] + o["body"].split("\n") if o.get("body") else [])
            out += self._svg_text_lines(lines, n.x + 2, n.y + tab_h + 4, n.w - 4, n.h - tab_h - 4, 12, align="left", valign="top", bold_first=True)
        elif k == "component":
            out.append(f'<rect x="{n.x}" y="{n.y}" width="{n.w}" height="{n.h}" fill="{fill}" stroke="#000" stroke-width="{sw}"/>')
            ix, iy = n.x + n.w - 26, n.y + 8
            out += [f'<rect x="{ix}" y="{iy}" width="16" height="20" fill="#fff" stroke="#000" stroke-width="1"/>',
                    f'<rect x="{ix - 5}" y="{iy + 4}" width="10" height="4" fill="#fff" stroke="#000" stroke-width="1"/>',
                    f'<rect x="{ix - 5}" y="{iy + 12}" width="10" height="4" fill="#fff" stroke="#000" stroke-width="1"/>']
            labelled(n.x, n.y, n.w - 20, n.h)
        elif k == "cube":
            s = 12
            out += [f'<path d="M{n.x},{n.y + s} L{n.x + s},{n.y} L{n.x + n.w},{n.y} L{n.x + n.w},{n.y + n.h - s} L{n.x + n.w - s},{n.y + n.h} L{n.x},{n.y + n.h} Z" fill="#fff" stroke="#000" stroke-width="{sw}"/>',
                    f'<path d="M{n.x},{n.y + s} L{n.x + n.w - s},{n.y + s} L{n.x + n.w},{n.y} M{n.x + n.w - s},{n.y + s} L{n.x + n.w - s},{n.y + n.h}" fill="none" stroke="#000" stroke-width="{sw}"/>']
            labelled(n.x, n.y + s + 2, n.w - s, n.h - s - 2, valign="top", align="left")
        elif k == "cylinder":
            ry = 8
            out += [f'<path d="M{n.x},{n.y + ry} A{n.w / 2},{ry} 0 0 1 {n.x + n.w},{n.y + ry} L{n.x + n.w},{n.y + n.h - ry} A{n.w / 2},{ry} 0 0 1 {n.x},{n.y + n.h - ry} Z" fill="#fff" stroke="#000" stroke-width="{sw}"/>',
                    f'<path d="M{n.x},{n.y + ry} A{n.w / 2},{ry} 0 0 0 {n.x + n.w},{n.y + ry}" fill="none" stroke="#000" stroke-width="{sw}"/>']
            labelled(n.x, n.y + 2 * ry, n.w, n.h - 2 * ry)
        elif k == "lane":
            out.append(f'<rect x="{n.x}" y="{n.y}" width="{n.w}" height="{n.h}" fill="none" stroke="#000" stroke-width="{sw}"/>')
            out.append(f'<rect x="{n.x}" y="{n.y}" width="{n.w}" height="26" fill="#F2F2F2" stroke="#000" stroke-width="{sw}"/>')
            out += self._svg_text_lines([n.label], n.x, n.y, n.w, 26, 12, bold_all=True)
        elif k == "text":
            labelled(n.x, n.y, n.w, n.h, pad=2)
        elif k == "lifeline":
            hh = o["head_h"]
            out.append(f'<rect x="{n.x}" y="{n.y}" width="{n.w}" height="{hh}" fill="#fff" stroke="#000" stroke-width="{sw}"/>')
            lines = []
            for ln in n.label.split("\n"):
                lines += wrap(ln, n.w - 10, 12)
            out += self._svg_text_lines(lines, n.x, n.y, n.w, hh, 12, underline_first=bool(o.get("underline")))
            out.append(f'<line x1="{n.cx}" y1="{n.y + hh}" x2="{n.cx}" y2="{n.y + n.h}" stroke="#000" stroke-width="1" stroke-dasharray="6 4"/>')
        return out

    @staticmethod
    def _head(kind, tip, prev, size=10):
        """Arrowhead/end marker polygon(s) at `tip`, pointing away from `prev`."""
        tx, ty = tip
        px, py = prev
        ang = math.atan2(ty - py, tx - px)
        ux, uy = math.cos(ang), math.sin(ang)
        nx, ny = -uy, ux

        def pt(back, side):
            return (tx - ux * back + nx * side, ty - uy * back + ny * side)

        s = []
        if kind == "open":
            a, b = pt(size, size * 0.5), pt(size, -size * 0.5)
            s.append(f'<polyline points="{a[0]:.1f},{a[1]:.1f} {tx:.1f},{ty:.1f} {b[0]:.1f},{b[1]:.1f}" fill="none" stroke="#000" stroke-width="1.2"/>')
        elif kind in ("filled", "filled_triangle"):
            a, b = pt(size, size * 0.45), pt(size, -size * 0.45)
            s.append(f'<polygon points="{tx:.1f},{ty:.1f} {a[0]:.1f},{a[1]:.1f} {b[0]:.1f},{b[1]:.1f}" fill="#000" stroke="#000"/>')
        elif kind == "triangle":
            a, b = pt(size * 1.3, size * 0.65), pt(size * 1.3, -size * 0.65)
            s.append(f'<polygon points="{tx:.1f},{ty:.1f} {a[0]:.1f},{a[1]:.1f} {b[0]:.1f},{b[1]:.1f}" fill="#fff" stroke="#000" stroke-width="1.2"/>')
        elif kind in ("diamond", "filled_diamond"):
            a, m, b = pt(size * 0.9, size * 0.5), pt(size * 1.8, 0), pt(size * 0.9, -size * 0.5)
            fill = "#000" if kind == "filled_diamond" else "#fff"
            s.append(f'<polygon points="{tx:.1f},{ty:.1f} {a[0]:.1f},{a[1]:.1f} {m[0]:.1f},{m[1]:.1f} {b[0]:.1f},{b[1]:.1f}" fill="{fill}" stroke="#000" stroke-width="1.2"/>')
        else:  # crow's foot family
            def bar(back):
                a, b = pt(back, 7), pt(back, -7)
                return f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="#000" stroke-width="1.2"/>'

            def foot():
                base = pt(12, 0)
                a, b = (tx + nx * 8, ty + ny * 8), (tx - nx * 8, ty - ny * 8)
                return (f'<polyline points="{a[0]:.1f},{a[1]:.1f} {base[0]:.1f},{base[1]:.1f} {b[0]:.1f},{b[1]:.1f}" fill="none" stroke="#000" stroke-width="1.2"/>'
                        f'<line x1="{tx:.1f}" y1="{ty:.1f}" x2="{base[0]:.1f}" y2="{base[1]:.1f}" stroke="#000" stroke-width="1.2"/>')

            def ring(back):
                c = pt(back, 0)
                return f'<circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="4.5" fill="#fff" stroke="#000" stroke-width="1.2"/>'

            if kind == "one":
                s += [bar(6), bar(11)]
            elif kind == "many":
                s += [foot()]
            elif kind == "zero_many":
                s += [foot(), ring(18)]
            elif kind == "one_many":
                s += [foot(), bar(16)]
            elif kind == "zero_one":
                s += [bar(6), ring(15)]
        return s

    def _svg_edge(self, e: Edge) -> list[str]:
        pts = [e.src_pt] + list(e.points) + [e.dst_pt]
        d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        dash = ' stroke-dasharray="6 4"' if e.dashed else ""
        out = [f'<polyline points="{d}" fill="none" stroke="#000" stroke-width="1.2"{dash}/>']
        if e.end != "none":
            out += self._head(e.end, pts[-1], pts[-2])
        if e.start != "none":
            out += self._head(e.start, pts[0], pts[1])
        if e.label:
            if e.label_pos:
                lx, ly = e.label_pos
            else:
                # middle of the longest segment
                best, segs = -1, list(zip(pts, pts[1:]))
                for (a, b) in segs:
                    L = math.dist(a, b)
                    if L > best:
                        best, mid = L, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                lx, ly = mid
            lines = e.label.split("\n")
            lh = LINE_H.get(e.size, 14)
            w = max(text_width(l, e.size, e.bold_label) for l in lines) + 8
            h = len(lines) * lh + 2
            out.append(f'<rect x="{lx - w / 2:.1f}" y="{ly - h / 2:.1f}" width="{w:.1f}" height="{h:.1f}" fill="#fff" stroke="none"/>')
            out += self._svg_text_lines(lines, lx - w / 2, ly - h / 2, w, h, e.size, bold_all=e.bold_label)
        for txt, (a, b) in ((e.src_label, (pts[0], pts[1])), (e.dst_label, (pts[-1], pts[-2]))):
            if txt:
                ang = math.atan2(b[1] - a[1], b[0] - a[0])
                ox, oy = a[0] + math.cos(ang) * 22, a[1] + math.sin(ang) * 22
                # offset to the side of the line
                ox += -math.sin(ang) * 10
                oy += math.cos(ang) * 10
                w = text_width(txt, e.size) + 4
                out.append(f'<rect x="{ox - w / 2:.1f}" y="{oy - 8:.1f}" width="{w:.1f}" height="15" fill="#fff" stroke="none"/>')
                out += self._svg_text_lines([txt], ox - w / 2, oy - 8, w, 15, e.size)
        return out

    def to_svg(self) -> str:
        body = []
        # containers first (frames, lanes, packages, system boundaries), then edges, then the rest
        back = [n for n in self.nodes if n.opt.get("back") or n.kind in ("lane", "frame", "lifeline", "hline")]
        front = [n for n in self.nodes if n not in back]
        for n in back:
            body += self._svg_node(n)
        for e in self.edges:
            body += self._svg_edge(e)
        for n in front:
            body += self._svg_node(n)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{self.height}" '
                f'viewBox="0 0 {self.width} {self.height}"><rect width="100%" height="100%" fill="#ffffff"/>'
                + "".join(body) + "</svg>")


def write_all(diagrams: list[Diagram], out_dir, combined_name: str):
    from pathlib import Path

    out = Path(out_dir)
    (out / "svg").mkdir(parents=True, exist_ok=True)
    for d in diagrams:
        (out / f"{d.name_file}.drawio").write_text(d.to_drawio())
        (out / "svg" / f"{d.name_file}.svg").write_text(d.to_svg())
    combined = ('<mxfile host="Electron" agent="GIKI Nexus diagram generator" version="24.7.17">'
                + "".join(d.to_drawio_diagram() for d in diagrams) + "</mxfile>")
    (out / combined_name).write_text(combined)
