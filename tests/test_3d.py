"""Pixman 3D: the same game, seen with Pixman's own eyes - left and right are Pixman's."""
import pytest
from ovos_bus_client.message import Message

from conftest import LANGS, words_for
from ovos_skill_pixman import engine
from ovos_skill_pixman.picture import compose
import bot


def game3d(words, seed=1):
    return engine.Game(engine.new_game(seed, view="3d"), words)


def test_a_new_game_is_seen_from_above_unless_asked():
    assert engine.new_game(1)["view"] == "map"
    assert engine.new_game(1, view="3d")["view"] == "3d"
    assert engine.new_game(1, view="sideways")["view"] == "map"


def test_the_ways_are_pixmans_own(words):
    gm = game3d(words)
    assert gm.g["facing"] == "left"                   # at the start Pixman looks left
    assert gm.where().startswith("You can go ahead")  # ahead (the maze's left) comes first
    assert gm.way_in("left") == "down" and gm.way_in("right") == "up"
    assert gm.way_in("forward") == "left" and gm.way_in("turn around") == "right"
    assert gm.way_in("up") == "left" and gm.way_in("down") == "right"


def test_walking_turns_pixman_and_says_the_way_as_said(words):
    gm = game3d(words)
    said = gm.handle("forward")
    assert said.startswith("You go ahead") and gm.g["facing"] == "left"
    way = [w for w in ("left", "right") if gm.unrel(w) in gm.ways()][0]
    said = gm.handle(way)
    assert said.startswith(f"You go {way}")
    assert gm.g["facing"] == gm.unrel("forward") and gm.rel(gm.g["facing"]) == "forward"


def test_a_wall_ahead(words):
    gm = game3d(words)
    gm.g["facing"] = "up"                             # a wall above the start
    assert gm.handle("forward").startswith("There's a wall ahead.")


def test_switching_view_while_playing(words):
    gm = engine.Game(engine.new_game(1), words)
    assert gm.handle("3d").startswith("Now you see with Pixman's own eyes.") and gm.three_d
    assert gm.handle("help").startswith("You see with Pixman's eyes.")
    assert gm.handle("banana") == "Say forward, left, right or turn around."
    assert gm.handle("show the map").startswith("Now you see the maze from above.") and not gm.three_d


@pytest.mark.parametrize("lang", LANGS)
def test_every_language_can_be_played_through_in_3d(lang):
    """A bot that says only Pixman's own ways (forward, left, right, back) wins, more than once."""
    words = words_for(lang)
    wins = 0
    for seed in range(10):
        gm, said = bot.play(engine, words, seed, view="3d")
        wins += gm.g["won"]
        assert all(answer for _, answer in said)
    assert wins >= 2


@pytest.mark.parametrize("portrait", [False, True])
def test_the_3d_picture(words, portrait):
    gm = game3d(words)
    gm.g["ghosts"][0].update(out=0, pos=[gm.g["pos"][0] - 3, gm.g["pos"][1]])
    svg = compose(gm.g, words, "Pixman", portrait=portrait)
    assert svg.startswith("<svg") and ('viewBox="0 0 480 960"' in svg) == portrait
    assert "PIXMAN 3D" in svg and 'clip-path="url(#view)"' in svg
    assert "#ff4d6d" in svg                           # the ghost ahead, in its colour
    assert svg.count("#ffe28a") >= gm.g["dots"] - 4   # the small map has every dot (and more ahead)


def say(text):
    return Message("test", {"utterance": text, "lang": "en-US"})


def test_play_pixman_3d(skill):
    skill.handle_play(say("play pixman 3d"))
    assert skill.game.three_d
    assert "Now you see with Pixman's own eyes." in skill.said[-1]
    import base64
    assert "PIXMAN 3D" in base64.b64decode(skill.gui["image"].split(",")[1]).decode()


def test_the_setting_decides_a_new_game(skill):
    skill.settings["view"] = "3d"
    skill.handle_play(say("play pixman"))
    assert skill.game.three_d
    skill.converse(Message("test", {"utterances": ["map"], "lang": "en-US"}))
    assert not skill.game.three_d and skill._load_game()["view"] == "map"


def test_ocp_play_pixman_3d(skill):
    from ovos_utils.ocp import MediaType
    found = skill.search_pixman("pixman 3d", MediaType.GAME)
    assert found[0].uri == "pixman:3d" and found[0].match_confidence == 100 and found[0].title == "Pixman 3D"
    assert skill.search_pixman("pixman", MediaType.GAME)[0].uri == "pixman:game"
    skill.bus.emit(Message(f"ovos.common_play.{skill.skill_id}.play", {"uri": "pixman:3d"}))
    assert skill.game is not None and skill.game.three_d
