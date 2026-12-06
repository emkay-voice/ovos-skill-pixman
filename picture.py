# Copyright 2026 emkay-voice
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""The picture of the game as it is: the maze in neon, the dots, Pixman, the
ghosts and the score. One plain SVG, 800 x 500 - no scripts, no animation, no
filters - so it shows on every screen, the Mark II's too."""
import base64
import math

W, H = 800, 500
CELL = 34
GHOST_COLOURS = ["#ff4d6d", "#c77dff", "#38d9ff", "#7dff9b"]
BLUE = "#3550ff"


def _star(cx, cy, r, fill):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append(f"{cx + rr * math.cos(a):.1f},{cy + rr * math.sin(a):.1f}")
    return f'<polygon points="{" ".join(pts)}" fill="{fill}"/>'


def _pixman(cx, cy, facing, r=14):
    """Pixman: a round gold face with a mouth to where he goes, and a pixel eye."""
    angle = {"right": 0, "down": 90, "left": 180, "up": 270}[facing]
    m = 0.6                                   # half the mouth, in radians
    x1, y1 = r * math.cos(m), r * math.sin(m)
    body = (f'<path d="M0 0 L{x1:.1f} {-y1:.1f} A{r} {r} 0 1 0 {x1:.1f} {y1:.1f} Z" fill="url(#pix)"/>'
            f'<path d="M0 0 L{x1:.1f} {-y1:.1f} A{r} {r} 0 1 0 {x1:.1f} {y1:.1f} Z" fill="none" '
            f'stroke="#fff3b0" stroke-width="1.2" stroke-opacity="0.7"/>')
    eye_y = -r * 0.45 if facing != "left" else -r * 0.45
    eye = f'<rect x="{-1:.1f}" y="{eye_y - 2.5:.1f}" width="5" height="5" rx="1.2" fill="#14204a"/>'
    flip = ' scale(1 -1)' if facing == "left" else ''
    return (f'<circle cx="{cx}" cy="{cy}" r="{r + 7}" fill="#ffd23f" fill-opacity="0.16"/>'
            f'<g transform="translate({cx} {cy}) rotate({angle}){flip}">{body}{eye}</g>')


def _ghost(cx, cy, colour, facing, blue, r=13):
    fill = BLUE if blue else colour
    w = r
    d = (f"M{-w} {r * 0.9} L{-w} 0 A{w} {w} 0 0 1 {w} 0 L{w} {r * 0.9} "
         f"L{w * 0.6} {r * 0.55} L{w * 0.2} {r * 0.9} L{-w * 0.2} {r * 0.55} L{-w * 0.6} {r * 0.9} Z")
    dx, dy = {"up": (0, -2), "down": (0, 2), "left": (-2, 0), "right": (2, 0)}.get(facing, (0, 0))
    if blue:
        face = ('<rect x="-6" y="-4" width="3.5" height="3.5" fill="#fff"/><rect x="2.5" y="-4" width="3.5" height="3.5" fill="#fff"/>'
                '<path d="M-7 6 L-4.5 3.5 L-2 6 L0.5 3.5 L3 6 L5.5 3.5 L7 5" fill="none" stroke="#fff" stroke-width="1.4"/>')
    else:
        face = (f'<ellipse cx="-4.5" cy="-2" rx="3.6" ry="4.3" fill="#fff"/><ellipse cx="4.5" cy="-2" rx="3.6" ry="4.3" fill="#fff"/>'
                f'<circle cx="{-4.5 + dx}" cy="{-2 + dy}" r="2" fill="#1b2370"/><circle cx="{4.5 + dx}" cy="{-2 + dy}" r="2" fill="#1b2370"/>')
    return (f'<circle cx="{cx}" cy="{cy}" r="{r + 7}" fill="{fill}" fill-opacity="0.18"/>'
            f'<g transform="translate({cx} {cy})"><path d="{d}" fill="{fill}"/>'
            f'<path d="{d}" fill="none" stroke="#ffffff" stroke-opacity="0.35" stroke-width="1"/>{face}</g>')


TURN = {"up": "right", "right": "down", "down": "left", "left": "up"}
DEFS = ('<defs>'
        '<radialGradient id="bg" cx="0.35" cy="0.4" r="0.9"><stop offset="0" stop-color="#16205a"/>'
        '<stop offset="0.55" stop-color="#0a0f33"/><stop offset="1" stop-color="#04061a"/></radialGradient>'
        '<radialGradient id="pix" cx="0.35" cy="0.3" r="0.8"><stop offset="0" stop-color="#fff6b8"/>'
        '<stop offset="0.5" stop-color="#ffd23f"/><stop offset="1" stop-color="#ff9f1c"/></radialGradient>'
        '<linearGradient id="title" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffb347"/>'
        '<stop offset="0.5" stop-color="#ff5fa2"/><stop offset="1" stop-color="#b06bff"/></linearGradient>'
        '<linearGradient id="panel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#18215e"/>'
        '<stop offset="1" stop-color="#0b1038"/></linearGradient>'
        '</defs>')
FONT = 'font-family="DejaVu Sans, Verdana, sans-serif"'


def _screen_maze(maze, portrait):
    """The maze as it is drawn, and where a square of the maze is on the screen."""
    if not portrait:
        return maze, (lambda x, y: (x, y)), (lambda way: way)
    rows = len(maze)
    turned = ["".join(maze[rows - 1 - c][r] for c in range(rows)) for r in range(len(maze[0]))]
    return turned, (lambda x, y: (rows - 1 - y, x)), (lambda way: TURN.get(way, way))


def _maze(g, x0, y0, cell, portrait):
    """The maze, the dots, the ghosts and Pixman, with its top left corner at x0, y0."""
    maze, at, way = _screen_maze(g["maze"], portrait)
    rows, cols = len(maze), len(maze[0])
    edge = "#b06bff" if g.get("power", 0) > 0 else "#4aa3ff"
    out = []
    for y, row in enumerate(maze):
        for x, c in enumerate(row):
            if c == "#":
                out.append(f'<rect x="{x0 + x * cell:.1f}" y="{y0 + y * cell:.1f}" width="{cell:.1f}" height="{cell:.1f}" fill="#0e1650"/>')
    lines = []
    for y, row in enumerate(maze):
        for x, c in enumerate(row):
            if c == "#":
                continue
            px, py = x0 + x * cell, y0 + y * cell
            if y == 0 or maze[y - 1][x] == "#":
                lines.append((px, py, px + cell, py))
            if y == rows - 1 or maze[y + 1][x] == "#":
                lines.append((px, py + cell, px + cell, py + cell))
            if x == 0 or row[x - 1] == "#":
                lines.append((px, py, px, py + cell))
            if x == cols - 1 or row[x + 1] == "#":
                lines.append((px + cell, py, px + cell, py + cell))
    path = " ".join(f"M{a:.1f} {b:.1f} L{c:.1f} {d:.1f}" for a, b, c, d in lines)
    k = cell / 34
    out.append(f'<path d="{path}" stroke="{edge}" stroke-opacity="0.22" stroke-width="{9 * k:.1f}" stroke-linecap="round" fill="none"/>')
    out.append(f'<path d="{path}" stroke="{edge}" stroke-opacity="0.45" stroke-width="{5 * k:.1f}" stroke-linecap="round" fill="none"/>')
    out.append(f'<path d="{path}" stroke="#d6ecff" stroke-width="{1.6 * k:.1f}" stroke-linecap="round" fill="none"/>')
    for y, row in enumerate(maze):
        for x, c in enumerate(row):
            cx, cy = x0 + x * cell + cell / 2, y0 + y * cell + cell / 2
            if c == ".":
                out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{6.5 * k:.1f}" fill="#ffd75e" fill-opacity="0.18"/>'
                           f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{3.4 * k:.1f}" fill="#ffe28a"/>')
            elif c == "o":
                out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{14 * k:.1f}" fill="#ffd23f" fill-opacity="0.2"/>'
                           + _star(cx, cy, 11 * k, "#ffcf3a") + _star(cx, cy, 5.5 * k, "#fff6c8"))
    for n, ghost in enumerate(g["ghosts"]):
        gx, gy = at(*ghost["pos"])
        out.append(_ghost(x0 + gx * cell + cell / 2, y0 + gy * cell + cell / 2,
                          GHOST_COLOURS[n % len(GHOST_COLOURS)], way(ghost.get("dir", "up")), ghost.get("blue"), r=13 * k))
    if not g.get("lost"):
        px, py = at(*g["pos"])
        out.append(_pixman(x0 + px * cell + cell / 2, y0 + py * cell + cell / 2, way(g.get("facing", "left")), r=14 * k))
    return out, cols * cell, rows * cell


def _stat(x, y, label, value, size=30, label_size=14):
    return (f'<text x="{x}" y="{y}" {FONT} font-size="{label_size}" fill="#5fe3ff" letter-spacing="2">{label}</text>'
            f'<text x="{x}" y="{y + size + 2}" {FONT} font-size="{size}" font-weight="bold" fill="#ffffff">{value}</text>')


def _end(g, x, y, w, h, size=48):
    if not (g.get("lost") or g.get("won")):
        return ""
    text, fill = ("GAME OVER", "#ff5f7a") if g.get("lost") else ("★ ★ ★", "#ffd23f")
    return (f'<rect x="{x}" y="{y + h / 2 - size}" width="{w}" height="{size * 2}" rx="20" '
            f'fill="#05071c" fill-opacity="0.82" stroke="{fill}" stroke-width="2"/>'
            f'<text x="{x + w / 2}" y="{y + h / 2 + size / 3}" {FONT} font-size="{size}" '
            f'font-weight="bold" fill="{fill}" text-anchor="middle">{text}</text>')


def _background(w, h):
    out = [f'<rect width="{w}" height="{h}" fill="url(#bg)"/>']
    for i in range(int(46 * w * h / (W * H))):
        sx, sy = (i * 157) % w, (i * 89 + (i * i) % 37) % h
        out.append(f'<circle cx="{sx}" cy="{sy}" r="{0.6 + (i % 3) * 0.4}" fill="#9fb6ff" fill-opacity="{0.15 + (i % 4) * 0.08}"/>')
    return out


def compose(g, words, title="PIXMAN", portrait=False):
    """The SVG of the game as it is now: 800 x 500 lying, or 480 x 960 standing."""
    return _portrait(g, words, title) if portrait else _landscape(g, words, title)


def _landscape(g, words, title):
    say = words["say"]
    power = g.get("power", 0) > 0
    edge = "#b06bff" if power else "#4aa3ff"
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">', DEFS]
    out += _background(W, H)
    rows = len(g["maze"])
    x0, y0 = 26, (H - rows * CELL) // 2
    maze, mw, mh = _maze(g, x0, y0, CELL, False)
    out += maze
    hx, hy, hw, hh = 560, 40, 214, 420
    out.append(f'<rect x="{hx}" y="{hy}" width="{hw}" height="{hh}" rx="22" fill="url(#panel)" '
               f'stroke="{edge}" stroke-opacity="0.8" stroke-width="2"/>')
    out.append(f'<text x="{hx + hw / 2}" y="{hy + 54}" {FONT} font-size="34" font-weight="bold" '
               f'fill="url(#title)" text-anchor="middle" letter-spacing="3">{title.upper()}</text>')
    for i, (label, value) in enumerate([(say["hud_points"], str(g["points"])), (say["hud_maze"], f'{g["level"] + 1} / 3'),
                                        (say["hud_dots"], str(g["dots"]))]):
        out.append(_stat(hx + 26, hy + 100 + i * 74, label, value))
    ty = hy + 100 + 3 * 74
    out.append(f'<text x="{hx + 26}" y="{ty}" {FONT} font-size="14" fill="#5fe3ff" letter-spacing="2">{say["hud_lives"]}</text>')
    for i in range(min(g["lives"], 6)):
        out.append(_pixman(hx + 40 + i * 30, ty + 24, "right", r=10))
    if power:
        out.append(_star(hx + hw - 40, hy + 96, 16, "#ffcf3a") + _star(hx + hw - 40, hy + 96, 8, "#fff6c8"))
    out.append(_end(g, x0, y0, mw, mh))
    out.append("</svg>")
    return "".join(out)


PW, PH = 480, 960


def _portrait(g, words, title):
    """Standing: the score on top, the maze turned a quarter to fill the screen, the lives under it."""
    say = words["say"]
    power = g.get("power", 0) > 0
    edge = "#b06bff" if power else "#4aa3ff"
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {PW} {PH}" width="{PW}" height="{PH}">', DEFS]
    out += _background(PW, PH)
    # the panel on top
    out.append(f'<rect x="14" y="14" width="{PW - 28}" height="178" rx="26" fill="url(#panel)" '
               f'stroke="{edge}" stroke-opacity="0.8" stroke-width="2"/>')
    out.append(f'<text x="{PW / 2}" y="62" {FONT} font-size="38" font-weight="bold" fill="url(#title)" '
               f'text-anchor="middle" letter-spacing="4">{title.upper()}</text>')
    for i, (label, value) in enumerate([(say["hud_points"], str(g["points"])), (say["hud_maze"], f'{g["level"] + 1}/3'),
                                        (say["hud_dots"], str(g["dots"]))]):
        out.append(_stat(38 + i * 146, 104, label, value, size=34, label_size=15))
    if power:
        out.append(_star(PW - 44, 46, 18, "#ffcf3a") + _star(PW - 44, 46, 9, "#fff6c8"))
    # the maze, turned
    rows, cols = len(g["maze"][0]), len(g["maze"])        # turned: 15 rows of 11
    cell = min((PW - 24) / cols, 640 / rows)
    x0 = (PW - cols * cell) / 2
    y0 = 208
    maze, mw, mh = _maze(g, x0, y0, cell, True)
    out += maze
    # the lives under it
    ly = y0 + mh + 22
    out.append(f'<rect x="14" y="{ly}" width="{PW - 28}" height="{PH - ly - 14}" rx="26" fill="url(#panel)" '
               f'stroke="{edge}" stroke-opacity="0.5" stroke-width="2"/>')
    out.append(f'<text x="38" y="{ly + (PH - ly - 14) / 2 + 6}" {FONT} font-size="17" fill="#5fe3ff" letter-spacing="2">{say["hud_lives"]}</text>')
    for i in range(min(g["lives"], 6)):
        out.append(_pixman(170 + i * 46, ly + (PH - ly - 14) / 2, "right", r=15))
    out.append(_end(g, x0, y0, mw, mh, size=44))
    out.append("</svg>")
    return "".join(out)


def data_url(svg):
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")
