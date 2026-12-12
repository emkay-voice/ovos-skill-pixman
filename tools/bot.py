"""A bot that plays Pixman by voice: it says a way, as a child would - to the nearest dot,
away from the ghosts. Used by the tests to show every maze can be cleared, in every language."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))


def choose(game):
    g = game.g
    from_me = game.distances(g["pos"])
    danger = {tuple(gh["pos"]) for gh in g["ghosts"] if not gh["blue"] and g["tick"] >= gh["out"] - 1}
    best = None
    for way in game.ways():
        dx, dy = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}[way]
        nxt = (g["pos"][0] + dx, g["pos"][1] + dy)
        from_there = game.distances(nxt)
        threat = min([from_there.get(d, (99,))[0] for d in danger] or [99])
        dots = [from_there[(x, y)][0] for y, row in enumerate(g["maze"]) for x, c in enumerate(row)
                if c in ".o" and (x, y) in from_there]
        nearest = min(dots or [99])
        score = (threat <= 2, nearest - min(threat, 6) * 0.3)
        if best is None or score < best[0]:
            best = (score, way)
    return best[1]


def play(engine, words, seed, limit=600, view="map"):
    """Play a whole game. In 3D the bot says Pixman's own ways: forward, left, right, back."""
    game = engine.Game(engine.new_game(seed, view=view), words)
    said = []
    for _ in range(limit):
        if game.g["won"] or game.g["lost"]:
            break
        way = choose(game)
        line = words["ways"][game.rel(way) if view == "3d" else way][0]
        said.append((line, game.handle(line)))
    return game, said
