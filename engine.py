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

"""The game: a maze of golden dots, Pixman and the ghosts - turn by turn.

You say a way to go ("left"); Pixman walks that way, eating the dots, until
the corridor turns or forks, a wall stops him, or a ghost comes close. Every
step he takes, the ghosts take one too (a little slower, mostly). A golden
star turns the ghosts blue for a while: then they flee, and can be caught.
Eat every dot to clear the maze; three mazes and you have won.

The game is plain data (``g``), so it is saved as JSON and goes on later.
Nothing here speaks or draws: the texts come from the language's words."""
import random
import re
import unicodedata
from collections import deque

#: the mazes, one per level. # wall, . dot, o star, P Pixman's start, G the ghosts' home
MAZES = [
    ["###############",
     "#o.....#.....o#",
     "#.###.###.###.#",
     "#.............#",
     "#.#.##.#.##.#.#",
     "#...#..G..#...#",
     "###.#.###.#.###",
     "#......P......#",
     "#.###.#.#.###.#",
     "#o....#.#....o#",
     "###############"],
    ["###############",
     "#o...#...#...o#",
     "#.##.#.#.#.##.#",
     "#......#......#",
     "##.###.#.###.##",
     "#.....G.......#",
     "#.#.#######.#.#",
     "#.#....P....#.#",
     "#.###.###.###.#",
     "#o...........o#",
     "###############"],
    ["###############",
     "#o.....#.....o#",
     "#.##.#.#.#.##.#",
     "#....#...#....#",
     "####.##.##.####",
     "#......G......#",
     "#.####.#.####.#",
     "#...#..P..#...#",
     "###.#.###.#.###",
     "#o...........o#",
     "###############"],
]
GHOSTS = [2, 3, 4]               # how many ghosts in each maze
CHASE = [0.6, 0.5, 0.4, 0.3]    # how keen each ghost is to come your way
DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
BACK = {"up": "down", "down": "up", "left": "right", "right": "left"}
#: on a standing (portrait) screen the maze is drawn turned a quarter clockwise:
#: the maze's up is the screen's right, and so on. What is said is the screen's way.
TURNED = {"up": "right", "right": "down", "down": "left", "left": "up"}
UNTURNED = {v: k for k, v in TURNED.items()}
SCREEN_ORDER = ["up", "down", "left", "right"]
#: seen with Pixman's own eyes (3D): left and right are Pixman's, and up is ahead
LEFT_OF = {"up": "left", "left": "down", "down": "right", "right": "up"}
RIGHT_OF = {v: k for k, v in LEFT_OF.items()}
REL_ORDER = ["forward", "left", "right", "back"]
VIEWS = ("map", "3d")
POWER = 14                       # steps the ghosts stay blue
NEAR = 5                         # ghosts this close are told about
DOT, STAR, GHOST, CLEAR = 10, 50, 200, 500
LIVES = 3


def normalize(text):
    text = unicodedata.normalize("NFKC", str(text or "")).lower()
    return " ".join(re.sub(r"[^\w\s]", " ", text).split())


def find(maze, mark):
    for y, row in enumerate(maze):
        x = row.find(mark)
        if x >= 0:
            return [x, y]
    return None


def new_game(seed=None, view="map"):
    """A new game. ``view`` is how it is seen: "map" (from above) or "3d" (with Pixman's eyes)."""
    g = {"level": 0, "points": 0, "lives": LIVES, "won": False, "lost": False, "moves": 0,
         "seed": random.randrange(1 << 30) if seed is None else seed,
         "view": view if view in VIEWS else "map"}
    _new_maze(g)
    return g


def _new_maze(g):
    maze = MAZES[g["level"]]
    g["maze"] = [row.replace("P", " ").replace("G", " ") for row in maze]
    g["start"], g["home"] = find(maze, "P"), find(maze, "G")
    g["dots"] = sum(row.count(".") + row.count("o") for row in g["maze"])
    g["facing"] = "left"
    g["tick"] = 0
    _reset(g)


def _reset(g):
    """Everyone back where they start, the ghosts let out one by one."""
    g["pos"] = list(g["start"])
    g["ghosts"] = [{"pos": list(g["home"]), "dir": "up", "blue": False, "out": g["tick"] + 3 + 5 * n}
                   for n in range(GHOSTS[g["level"]])]
    g["power"] = 0


class Game:
    """One game, played with one language's words."""

    def __init__(self, g, words, turned=False):
        self.g = g
        self.words = words
        self.turned = turned        # drawn turned, on a standing screen

    def screen_way(self, way):
        """The maze's way -> the way on the screen."""
        return TURNED[way] if self.turned else way

    def maze_way(self, way):
        """The way on the screen -> the maze's way."""
        return UNTURNED[way] if self.turned else way

    @property
    def three_d(self):
        """Seen with Pixman's eyes: the ways are Pixman's own (ahead, left, right, back)."""
        return self.g.get("view") == "3d"

    def rel(self, way):
        """The maze's way -> Pixman's own: "forward", "back", "left" or "right"."""
        f = self.g["facing"]
        return {f: "forward", BACK[f]: "back", LEFT_OF[f]: "left", RIGHT_OF[f]: "right"}[way]

    def unrel(self, way):
        """Pixman's own way (or "up"/"down": ahead and back) -> the maze's way."""
        f = self.g["facing"]
        return {"forward": f, "up": f, "back": BACK[f], "down": BACK[f],
                "left": LEFT_OF[f], "right": RIGHT_OF[f]}[way]

    def set_view(self, view):
        self.g["view"] = view if view in VIEWS else "map"

    # -- the maze -------------------------------------------------------------

    def open(self, x, y):
        maze = self.g["maze"]
        return 0 <= y < len(maze) and 0 <= x < len(maze[y]) and maze[y][x] != "#"

    def ways(self, pos=None):
        x, y = pos or self.g["pos"]
        return [d for d, (dx, dy) in DIRS.items() if self.open(x + dx, y + dy)]

    def distances(self, start):
        """Steps from start to every open square, and the first step of the way there."""
        start = tuple(start)
        seen = {start: (0, None)}
        todo = deque([start])
        while todo:
            x, y = todo.popleft()
            n, first = seen[(x, y)]
            for d, (dx, dy) in DIRS.items():
                nxt = (x + dx, y + dy)
                if nxt not in seen and self.open(*nxt):
                    seen[nxt] = (n + 1, first or d)
                    todo.append(nxt)
        return seen

    def _eat(self):
        x, y = self.g["pos"]
        row = self.g["maze"][y]
        here = row[x]
        if here in ".o":
            self.g["maze"][y] = row[:x] + " " + row[x + 1:]
            self.g["dots"] -= 1
            self.g["points"] += DOT if here == "." else STAR
        return here

    # -- the ghosts -------------------------------------------------------------

    def _ghosts_move(self):
        g = self.g
        rng = random.Random(g["seed"] * 7919 + g["tick"])
        away = self.distances(g["pos"])
        for n, ghost in enumerate(g["ghosts"]):
            if g["tick"] < ghost["out"]:
                continue
            if ghost["blue"] and g["tick"] % 2:            # blue ghosts are slow
                continue
            if not ghost["blue"] and g["tick"] % 3 == 2:   # and the others a little
                continue
            x, y = ghost["pos"]
            ways = self.ways(ghost["pos"])
            if len(ways) > 1 and BACK[ghost["dir"]] in ways:
                ways.remove(BACK[ghost["dir"]])

            def dist(d):
                dx, dy = DIRS[d]
                return away.get((x + dx, y + dy), (99,))[0]
            if ghost["blue"]:
                way = max(ways, key=lambda d: (dist(d), rng.random()))
            elif rng.random() < CHASE[n % len(CHASE)]:
                way = min(ways, key=lambda d: (dist(d), rng.random()))
            else:
                way = rng.choice(ways)
            dx, dy = DIRS[way]
            ghost["prev"] = [x, y]
            ghost["pos"] = [x + dx, y + dy]
            ghost["dir"] = way

    def _meet(self, came_from):
        """Pixman and a ghost on the same square (or passing each other)."""
        g = self.g
        events = []
        for n, ghost in enumerate(g["ghosts"]):
            met = ghost["pos"] == g["pos"] or (ghost.get("prev") == g["pos"] and ghost["pos"] == came_from)
            if not met:
                continue
            if ghost["blue"]:
                ghost.update(pos=list(g["home"]), blue=False, out=g["tick"] + 4, dir="up")
                g["points"] += GHOST
                events.append(("eaten", n))
            else:
                g["lives"] -= 1
                events.append(("caught", n))
                if g["lives"] <= 0:
                    g["lost"] = True
                else:
                    _reset(g)
                break
        for ghost in g["ghosts"]:
            ghost.pop("prev", None)
        return events

    # -- a turn -------------------------------------------------------------------

    def near(self):
        """The ghosts that are out: (ghost number, steps, which way, blue), nearest first."""
        away = self.distances(self.g["pos"])
        out = []
        for n, ghost in enumerate(self.g["ghosts"]):
            if self.g["tick"] < ghost["out"]:
                continue
            steps, way = away.get(tuple(ghost["pos"]), (99, None))
            out.append((n, steps, way, ghost["blue"]))
        return sorted(out, key=lambda t: t[1])

    def walk(self, way):
        """Walk one way until something happens. Returns what happened."""
        g = self.g
        done = {"way": way, "steps": 0, "dots": 0, "events": []}
        if way not in self.ways():
            done["wall"] = True
            return done
        g["facing"] = way
        g["moves"] += 1
        close = {n for n, steps, _, blue in self.near() if steps <= 3 and not blue}
        dx, dy = DIRS[way]
        while self.open(g["pos"][0] + dx, g["pos"][1] + dy):
            came_from = list(g["pos"])
            g["pos"] = [g["pos"][0] + dx, g["pos"][1] + dy]
            done["steps"] += 1
            g["tick"] += 1
            eaten = self._eat()
            star = eaten == "o"
            if eaten == ".":
                done["dots"] += 1
            elif star:
                g["power"] = POWER + 1
                for ghost in g["ghosts"]:
                    ghost["blue"] = g["tick"] >= ghost["out"]
                done["events"].append(("star", None))
            events = self._meet(came_from)
            if not any(e[0] == "caught" for e in events):
                self._ghosts_move()
                events += self._meet(came_from)
            done["events"] += events
            caught = any(e[0] == "caught" for e in events)
            if g["power"] and not caught:
                g["power"] -= 1
                if g["power"] == 3 and any(gh["blue"] for gh in g["ghosts"]):
                    done["events"].append(("fading", None))
                if g["power"] == 0:
                    for ghost in g["ghosts"]:
                        ghost["blue"] = False
            if caught or star or g["lost"] or g["dots"] == 0:
                break
            if set(self.ways()) - {way, BACK[way]}:      # a corner or a fork
                break
            now = {n for n, steps, _, blue in self.near() if steps <= 3 and not blue}
            if now - close:                                 # a ghost came close
                break
        if g["dots"] == 0 and not g["lost"]:
            g["points"] += CLEAR
            done["events"].append(("cleared", g["level"] + 1))
            if g["level"] + 1 >= len(MAZES):
                g["won"] = True
            else:
                g["level"] += 1
                g["lives"] += 1                             # a life for every maze cleared
                _new_maze(g)
        return done

    # -- words ----------------------------------------------------------------------

    def _say(self, key, **values):
        text = self.words["say"][key]
        if isinstance(text, list):
            text = random.choice(text)
        return text.format(**values)

    def _join(self, names):
        word = self.words["say"]["and"]
        return names[0] if len(names) == 1 else ", ".join(names[:-1]) + f" {word} " + names[-1]

    def _way(self, way):
        if self.three_d:
            return self.words["rel_way"][self.rel(way)]
        return self.words["way"][self.screen_way(way)]

    def _ghost(self, n):
        names = self.words["ghosts"]
        return names[n % len(names)]

    def where(self):
        """Which ways you can go, and the ghosts close by."""
        if self.three_d:
            ways = sorted(self.ways(), key=lambda w: REL_ORDER.index(self.rel(w)))
        else:
            ways = sorted(self.ways(), key=lambda w: SCREEN_ORDER.index(self.screen_way(w)))
        parts = [self._say("ways", list=self._join([self._way(w) for w in ways]))]
        parts += self.ghost_news(NEAR)
        return " ".join(parts)

    def ghost_news(self, within):
        out = []
        for n, steps, way, blue in self.near():
            if steps > within or way is None:
                continue
            key = "ghost_blue" if blue else "ghost_near"
            out.append(self._say(key, name=self._ghost(n), steps=steps, way=self._way(way)))
        return out

    def all_ghosts(self):
        news = self.ghost_news(99)
        return " ".join(news) if news else self._say("ghosts_home")

    def dots_left(self):
        return self._say("dots_one") if self.g["dots"] == 1 else self._say("dots_left", dots=self.g["dots"])

    def describe(self):
        return self._say("level", level=self.g["level"] + 1, dots=self.g["dots"]) + " " + self.where()

    def says(self, utterance, key):
        said = f" {normalize(utterance)} "
        return any(f" {normalize(w)} " in said for w in self.words[key])

    def way_in(self, utterance):
        said = f" {normalize(utterance)} "
        found = []
        for way, names in self.words["ways"].items():
            for name in names:
                n = normalize(name)
                i = said.find(f" {n} ")
                if n and i >= 0:
                    found.append((i, -len(n), way))
        if not found:
            return None
        way = min(found)[2]
        if self.three_d:
            return self.unrel(way)
        if way == "forward":
            return self.g["facing"]
        if way == "back":
            return BACK[self.g["facing"]]
        return self.maze_way(way)

    def handle(self, utterance):
        """What was said -> what Pixman does, in words."""
        g = self.g
        if g["won"] or g["lost"]:
            return ""
        if self.says(utterance, "ghosts_q"):
            return self.all_ghosts()
        if self.says(utterance, "score"):
            return self._say("score", points=g["points"], lives=g["lives"], level=g["level"] + 1, dots=g["dots"])
        if self.says(utterance, "dots_q"):
            return self.dots_left()
        if self.says(utterance, "view_3d"):
            self.set_view("3d")
            return self._say("view_3d") + " " + self.where()
        if self.says(utterance, "view_map"):
            self.set_view("map")
            return self._say("view_map") + " " + self.where()
        if self.says(utterance, "help"):
            return self._say("help_3d" if self.three_d else "help") + " " + self.where()
        way = self.way_in(utterance)
        if way is None:
            if self.says(utterance, "where"):
                return self.where()
            return self._say("unknown_3d" if self.three_d else "unknown")
        level = g["level"]
        said_way = self._way(way)              # as said: in 3D Pixman then faces it, and it is "ahead"
        done = self.walk(way)
        if done.get("wall"):
            return self._say("wall", way=said_way) + " " + self.where()
        if done["dots"] == 1:
            parts = [self._say("walked_one", way=said_way, steps=done["steps"])]
        elif done["dots"]:
            parts = [self._say("walked_dots", way=said_way, steps=done["steps"], dots=done["dots"])]
        else:
            parts = [self._say("walked", way=said_way, steps=done["steps"])]
        for event, n in done["events"]:
            if event == "star":
                parts.append(self._say("star"))
            elif event == "fading":
                parts.append(self._say("fading"))
            elif event == "eaten":
                parts.append(self._say("eaten", name=self._ghost(n)))
            elif event == "caught":
                key = "caught_last" if g["lost"] else "caught"
                parts.append(self._say(key, name=self._ghost(n), lives=g["lives"]))
            elif event == "cleared":
                key = "won" if g["won"] else "cleared"
                parts.append(self._say(key, level=n, points=g["points"]))
        if g["won"] or g["lost"]:
            return " ".join(parts)
        if g["level"] != level:
            parts.append(self.describe())
            return " ".join(parts)
        if 0 < g["dots"] <= 10 and done["dots"]:
            parts.append(self.dots_left())
        parts.append(self.where())
        return " ".join(parts)
