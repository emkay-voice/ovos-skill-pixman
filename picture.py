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
    """The SVG of the game as it is now: 800 x 500 lying, or 480 x 960 standing -
    the maze from above, or (``g["view"] == "3d"``) with Pixman's own eyes."""
    if g.get("view") == "3d":
        return _portrait_3d(g, words, title) if portrait else _landscape_3d(g, words, title)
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


# -- with Pixman's own eyes (3D) ---------------------------------------------------
#
# The corridor ahead, square by square, like the old 3D maze games: the side
# walls as trapezoids, a way to the side as the far wall of that corridor, and
# a wall ahead closing it. Drawn from the far end towards you, so the near
# walls cover the far ones. Dots, stars and ghosts stand in their squares, as
# big as they are near. A small map from above shows where you are.

STEP = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
LEFT_HAND = {"up": "left", "left": "down", "down": "right", "right": "up"}
DEPTH = 7                       # squares ahead that can be seen
DEFS_3D = ('<defs>'
           '<linearGradient id="ceiling" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0c1240"/>'
           '<stop offset="1" stop-color="#03040f"/></linearGradient>'
           '<linearGradient id="floor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#03040f"/>'
           '<stop offset="1" stop-color="#141d5c"/></linearGradient>'
           '<linearGradient id="wallL" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#1c2a7a"/>'
           '<stop offset="1" stop-color="#0a1040"/></linearGradient>'
           '<linearGradient id="wallR" x1="1" y1="0" x2="0" y2="0"><stop offset="0" stop-color="#1c2a7a"/>'
           '<stop offset="1" stop-color="#0a1040"/></linearGradient>'
           '<linearGradient id="front" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#16216a"/>'
           '<stop offset="1" stop-color="#0a1040"/></linearGradient>'
           '</defs>')


def _scale(z):
    return 1 / (1 + 0.8 * z)


def _frame(z, vx, vy, vw, vh):
    """The corridor's cross-section z squares ahead: (left, right, top, bottom) on the screen."""
    s = _scale(z)
    cx, cy = vx + vw / 2, vy + vh * 0.52
    return cx - vw / 2 * s, cx + vw / 2 * s, cy - vh * 0.52 * s, cy + vh * 0.48 * s


def _neon(points, fill, edge, k=1.0):
    """A filled shape with a glowing neon edge, as the maze's walls have."""
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    line = 'fill="none" stroke-linejoin="round"'
    return (f'<polygon points="{pts}" fill="{fill}"/>'
            f'<polygon points="{pts}" {line} stroke="{edge}" stroke-opacity="0.22" stroke-width="{8 * k:.1f}"/>'
            f'<polygon points="{pts}" {line} stroke="{edge}" stroke-opacity="0.45" stroke-width="{4 * k:.1f}"/>'
            f'<polygon points="{pts}" {line} stroke="#d6ecff" stroke-width="{1.4 * k:.1f}"/>')


def _things(g, x, y, z, frame):
    """What stands in the square z ahead: a dot or a star on the floor, and the ghosts."""
    l, r, t, b = frame(z)
    s, cx, h = _scale(z), (l + r) / 2, b - t
    floor = b - h * 0.16
    out = []
    c = g["maze"][y][x]
    if c == ".":
        out.append(f'<ellipse cx="{cx:.1f}" cy="{floor:.1f}" rx="{30 * s:.1f}" ry="{11 * s:.1f}" fill="#ffd75e" fill-opacity="0.2"/>'
                   f'<circle cx="{cx:.1f}" cy="{floor - 12 * s:.1f}" r="{24 * s:.1f}" fill="#ffd75e" fill-opacity="0.18"/>'
                   f'<circle cx="{cx:.1f}" cy="{floor - 12 * s:.1f}" r="{12 * s:.1f}" fill="#ffe28a"/>')
    elif c == "o":
        sy = floor - 46 * s
        out.append(f'<circle cx="{cx:.1f}" cy="{sy:.1f}" r="{58 * s:.1f}" fill="#ffd23f" fill-opacity="0.2"/>'
                   + _star(cx, sy, 44 * s, "#ffcf3a") + _star(cx, sy, 22 * s, "#fff6c8"))
    here = [(n, gh) for n, gh in enumerate(g["ghosts"]) if list(gh["pos"]) == [x, y]]
    k = 0.5 * h / 29                                   # a ghost is about 29 units tall
    for i, (n, ghost) in enumerate(here):
        gx = cx + (i - (len(here) - 1) / 2) * 26 * k
        gy = b - h * 0.4
        out.append(f'<g transform="translate({gx:.1f} {gy:.1f}) scale({k:.3f})">'
                   + _ghost(0, 0, GHOST_COLOURS[n % len(GHOST_COLOURS)], "ahead", ghost.get("blue")) + '</g>')
    return out


def _corridor(g, vx, vy, vw, vh):
    """The view ahead, inside the box vx, vy, vw, vh."""
    maze = g["maze"]
    edge = "#b06bff" if g.get("power", 0) > 0 else "#4aa3ff"
    facing = g.get("facing", "left")
    fx, fy = STEP[facing]
    lx, ly = STEP[LEFT_HAND[facing]]
    rx, ry = -lx, -ly

    def is_open(x, y):
        return 0 <= y < len(maze) and 0 <= x < len(maze[y]) and maze[y][x] != "#"

    def frame(z):
        return _frame(z, vx, vy, vw, vh)

    cells, (x, y), front = [], g["pos"], None
    for d in range(DEPTH):
        cells.append((x, y))
        if not is_open(x + fx, y + fy):
            front = d + 1
            break
        x, y = x + fx, y + fy
    out = [f'<clipPath id="view"><rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" rx="18"/></clipPath>',
           '<g clip-path="url(#view)">',
           f'<rect x="{vx}" y="{vy}" width="{vw}" height="{vh * 0.52:.1f}" fill="url(#ceiling)"/>',
           f'<rect x="{vx}" y="{vy + vh * 0.52:.1f}" width="{vw}" height="{vh * 0.48:.1f}" fill="url(#floor)"/>']
    for z in range(DEPTH + 1):                          # lines on the floor, for depth
        l, r, t, b = frame(z)
        out.append(f'<line x1="{vx}" y1="{b:.1f}" x2="{vx + vw}" y2="{b:.1f}" stroke="{edge}" '
                   f'stroke-opacity="{0.3 * _scale(z):.2f}" stroke-width="1.5"/>')
    l, r, t, b = frame(front if front else DEPTH)
    if front:                                           # a wall ahead
        out.append(_neon([(l, t), (r, t), (r, b), (l, b)], "url(#front)", edge, 0.4 + 0.6 * _scale(front)))
    else:                                               # further than can be seen
        out.append(f'<rect x="{l:.1f}" y="{t:.1f}" width="{r - l:.1f}" height="{b - t:.1f}" fill="#02030a"/>')
    for d in range(len(cells) - 1, -1, -1):
        x, y = cells[d]
        al, ar, at, ab = frame(d)
        bl, br, bt, bb = frame(d + 1)
        k = 0.4 + 0.6 * _scale(d)
        if is_open(x + lx, y + ly):                     # a way to the left: that corridor's far wall
            out.append(_neon([(al, bt), (bl, bt), (bl, bb), (al, bb)], "#0b1138", edge, k))
        else:
            out.append(_neon([(al, at), (bl, bt), (bl, bb), (al, ab)], "url(#wallL)", edge, k))
        if is_open(x + rx, y + ry):
            out.append(_neon([(br, bt), (ar, bt), (ar, bb), (br, bb)], "#0b1138", edge, k))
        else:
            out.append(_neon([(ar, at), (br, bt), (br, bb), (ar, ab)], "url(#wallR)", edge, k))
        if d:
            out += _things(g, x, y, d + 0.5, frame)
    out.append("</g>")
    out.append(f'<rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" rx="18" fill="none" '
               f'stroke="{edge}" stroke-opacity="0.8" stroke-width="2"/>')
    return out


def _lives(g, x, y, r=10, gap=30, per_row=6):
    return [_pixman(x + (i % per_row) * gap, y + (i // per_row) * gap, "right", r=r) for i in range(min(g["lives"], 6))]


def _landscape_3d(g, words, title):
    say = words["say"]
    power = g.get("power", 0) > 0
    edge = "#b06bff" if power else "#4aa3ff"
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">', DEFS, DEFS_3D]
    out += _background(W, H)
    vx, vy, vw, vh = 26, 40, 520, 420
    out += _corridor(g, vx, vy, vw, vh)
    hx, hy, hw, hh = 560, 40, 214, 420
    out.append(f'<rect x="{hx}" y="{hy}" width="{hw}" height="{hh}" rx="22" fill="url(#panel)" '
               f'stroke="{edge}" stroke-opacity="0.8" stroke-width="2"/>')
    out.append(f'<text x="{hx + hw / 2}" y="{hy + 46}" {FONT} font-size="30" font-weight="bold" '
               f'fill="url(#title)" text-anchor="middle" letter-spacing="3">{title.upper()} 3D</text>')
    out.append(_stat(hx + 22, hy + 82, say["hud_points"], str(g["points"]), size=26, label_size=13))
    out.append(_stat(hx + 124, hy + 82, say["hud_dots"], str(g["dots"]), size=26, label_size=13))
    out.append(f'<text x="{hx + 22}" y="{hy + 148}" {FONT} font-size="13" fill="#5fe3ff" letter-spacing="2">'
               f'{say["hud_lives"]}</text>')
    out += _lives(g, hx + 34, hy + 170, r=9, gap=26)
    out.append(f'<text x="{hx + 22}" y="{hy + 214}" {FONT} font-size="13" fill="#5fe3ff" letter-spacing="2">'
               f'{say["hud_maze"]} {g["level"] + 1} / 3</text>')
    cell = 12
    rows, cols = len(g["maze"]), len(g["maze"][0])
    maze, mw, mh = _maze(g, hx + (hw - cols * cell) / 2, hy + 228, cell, False)
    out += maze
    if power:
        out.append(_star(hx + hw - 30, hy + 150, 13, "#ffcf3a") + _star(hx + hw - 30, hy + 150, 6.5, "#fff6c8"))
    out.append(_end(g, vx, vy, vw, vh))
    out.append("</svg>")
    return "".join(out)


def _portrait_3d(g, words, title):
    """Standing: the score on top, the view ahead in the middle, the small map and the lives under it."""
    say = words["say"]
    power = g.get("power", 0) > 0
    edge = "#b06bff" if power else "#4aa3ff"
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {PW} {PH}" width="{PW}" height="{PH}">', DEFS, DEFS_3D]
    out += _background(PW, PH)
    out.append(f'<rect x="14" y="14" width="{PW - 28}" height="178" rx="26" fill="url(#panel)" '
               f'stroke="{edge}" stroke-opacity="0.8" stroke-width="2"/>')
    out.append(f'<text x="{PW / 2}" y="62" {FONT} font-size="38" font-weight="bold" fill="url(#title)" '
               f'text-anchor="middle" letter-spacing="4">{title.upper()} 3D</text>')
    for i, (label, value) in enumerate([(say["hud_points"], str(g["points"])), (say["hud_maze"], f'{g["level"] + 1}/3'),
                                        (say["hud_dots"], str(g["dots"]))]):
        out.append(_stat(38 + i * 146, 104, label, value, size=34, label_size=15))
    if power:
        out.append(_star(PW - 44, 46, 18, "#ffcf3a") + _star(PW - 44, 46, 9, "#fff6c8"))
    vx, vy, vw, vh = 14, 208, PW - 28, 470
    out += _corridor(g, vx, vy, vw, vh)
    ly = vy + vh + 16
    lh = PH - ly - 14
    out.append(f'<rect x="14" y="{ly}" width="{PW - 28}" height="{lh}" rx="26" fill="url(#panel)" '
               f'stroke="{edge}" stroke-opacity="0.5" stroke-width="2"/>')
    cell = 14
    rows, cols = len(g["maze"]), len(g["maze"][0])
    maze, mw, mh = _maze(g, 30, ly + (lh - rows * cell) / 2, cell, False)
    out += maze
    out.append(f'<text x="{60 + mw}" y="{ly + 58}" {FONT} font-size="15" fill="#5fe3ff" letter-spacing="2">'
               f'{say["hud_lives"]}</text>')
    out += _lives(g, 76 + mw, ly + 96, r=13, gap=38, per_row=3)
    out.append(_end(g, vx, vy, vw, vh, size=44))
    out.append("</svg>")
    return "".join(out)


def data_url(svg):
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")
