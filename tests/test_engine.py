"""The game: the mazes, walking, the ghosts, the stars, losing and winning - in every language."""
import json

import pytest

from conftest import LANGS, ROOT, load, words_for
from ovos_skill_pixman import engine
from ovos_skill_pixman.picture import compose
import bot


def game(words, seed=1):
    return engine.Game(engine.new_game(seed), words)


@pytest.mark.parametrize("level", range(len(engine.MAZES)))
def test_every_maze_is_one_maze(level, words):
    g = engine.new_game(1)
    g["level"] = level
    engine._new_maze(g)
    gm = engine.Game(g, words)
    reach = gm.distances(g["start"])
    maze = engine.MAZES[level]
    assert len({len(row) for row in maze}) == 1
    assert len(reach) == sum(c != "#" for row in maze for c in row)       # no corner you can't get to
    assert tuple(g["home"]) in reach and g["dots"] > 50


def test_walk_until_the_corridor_turns(words):
    gm = game(words)
    assert gm.ways() == ["left", "right"] or set(gm.ways()) >= {"left", "right"}
    said = gm.handle("left")
    assert said.startswith("You go left and eat") and gm.g["pos"][0] < 7
    assert gm.g["points"] > 0 and gm.g["moves"] == 1


def test_a_wall_is_a_wall(words):
    gm = game(words)
    pos = list(gm.g["pos"])
    assert gm.handle("go up").startswith("There's a wall up.")
    assert gm.g["pos"] == pos and gm.g["moves"] == 0


def test_forward_and_back(words):
    gm = game(words)
    gm.handle("left")
    assert gm.way_in("go forward") == "left" and gm.way_in("turn around") == "right"


def test_questions(words):
    gm = game(words)
    assert gm.handle("where are the ghosts") == "The ghosts are all at home."
    assert gm.handle("how many dots are left") == f"{gm.g['dots']} dots left."
    assert gm.handle("what's my score").startswith("You have 0 points and 3 lives.")
    assert gm.handle("banana").startswith("Say a way to go")


def test_a_star_turns_the_ghosts_blue_and_they_can_be_caught(words):
    gm = game(words)
    g = gm.g
    for ghost in g["ghosts"]:
        ghost["out"] = 0
    x, y = 1, 2                                     # just below the star top left
    g["pos"] = [x, y]
    g["ghosts"][0]["pos"] = [3, 1]
    said = gm.handle("up")
    assert "A golden star!" in said and g["power"] > 0
    assert g["ghosts"][0]["blue"]
    g["ghosts"][0]["pos"] = [2, 1]
    g["ghosts"][0]["dir"] = "left"
    points = g["points"]
    said = gm.handle("right")
    assert "You catch Blinky Bob!" in said and g["points"] >= points + engine.GHOST
    assert g["ghosts"][0]["pos"] == g["home"] or g["ghosts"][0]["pos"] != [2, 1]


def test_caught_three_times_and_it_is_over(words):
    gm = game(words)
    g = gm.g
    for lives in (2, 1, 0):
        ghost = g["ghosts"][0]
        ghost.update(out=0, pos=[g["pos"][0] - 1, g["pos"][1]], dir="right", blue=False)
        said = gm.handle("left")
        assert "caught you" in said and g["lives"] == lives
    assert g["lost"] and said.endswith("that was your last life.")
    assert gm.handle("left") == ""
    assert "GAME OVER" in compose(g, words)


def test_clearing_a_maze_goes_on_to_the_next(words):
    gm = game(words)
    g = gm.g
    g["maze"] = [row.replace(".", " ").replace("o", " ") for row in g["maze"]]
    x, y = g["pos"]
    g["maze"][y] = g["maze"][y][:x - 1] + "." + g["maze"][y][x:]
    g["dots"] = 1
    said = gm.handle("left")
    assert "Maze 1 cleared!" in said and "Maze 2." in said
    assert g["level"] == 1 and g["lives"] == 4 and g["dots"] > 50


def test_the_last_maze_wins(words):
    gm = game(words)
    g = gm.g
    g["level"] = 2
    engine._new_maze(g)
    g["maze"] = [row.replace(".", " ").replace("o", " ") for row in g["maze"]]
    x, y = g["pos"]
    g["maze"][y] = g["maze"][y][:x - 1] + "." + g["maze"][y][x:]
    g["dots"] = 1
    said = gm.handle("left")
    assert g["won"] and "you have won" in said


def test_a_game_is_plain_json(words):
    gm = game(words)
    gm.handle("left")
    g = json.loads(json.dumps(gm.g))
    again = engine.Game(g, words)
    assert again.g["pos"] == gm.g["pos"] and again.ways() == gm.ways()


@pytest.mark.parametrize("lang", LANGS)
def test_every_language_has_every_text(lang):
    en, w = load(ROOT / "locale" / "en-US" / "pixman.json"), load(ROOT / "locale" / lang / "pixman.json")
    assert set(w) == set(en) and set(w["say"]) == set(en["say"]) and set(w["ways"]) == set(en["ways"])
    assert set(w["way"]) == set(en["way"]) and len(w["ghosts"]) == 4
    for key, text in en["say"].items():
        for slot in ("{name}", "{dots}", "{lives}", "{points}", "{level}", "{list}", "{way}"):
            if slot in text and not (key == "walked_dots" and slot == "{steps}"):
                assert slot in w["say"][key], (lang, key, slot)


@pytest.mark.parametrize("lang", LANGS)
def test_every_language_can_be_played_through(lang):
    """A bot that only says the language's own way words wins, more than once."""
    words = words_for(lang)
    wins = 0
    for seed in range(10):
        gm, said = bot.play(engine, words, seed)
        wins += gm.g["won"]
        assert all(answer for _, answer in said)
    assert wins >= 2


def test_turned_the_ways_are_the_screens(words):
    """Drawn a quarter turned (a standing screen): what is said and heard is the screen's way."""
    gm = engine.Game(engine.new_game(1), words, turned=True)
    assert gm.ways() == ["down", "left", "right"]             # the maze's ways at the start
    assert gm.where().startswith("You can go up, down and left.")   # the screen's
    said = gm.handle("up")
    assert said.startswith("You go up") and gm.g["facing"] == "left"
    assert "turned" not in gm.g                               # the game itself is the same either way


@pytest.mark.parametrize("portrait", [False, True])
def test_the_picture(words, portrait):
    gm = game(words)
    svg = compose(gm.g, words, "Pixman", portrait=portrait)
    assert svg.startswith("<svg") and ('viewBox="0 0 480 960"' in svg) == portrait
    assert svg.count("#ffe28a") == gm.g["dots"] - 4             # every dot drawn (and the 4 stars)
