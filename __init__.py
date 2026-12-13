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

"""Pixman: a maze game by voice.

"Play Pixman" - and you are Pixman, in a neon maze of golden dots. Say a way
to go ("left", "up"); Pixman walks until the corridor turns, eating dots, and
the ghosts take their steps too. Ask "where are the ghosts". A golden star
turns them blue, and then you can catch them. The maze is on the screen -
from above, or ("play Pixman 3D", "3D") with Pixman's own eyes - and the
jam band plays. The game is saved as you go - also for your other
devices with My Emkay. Made for Emkay, works on any OpenVoiceOS."""
import json
import random
import threading
from pathlib import Path

from ovos_bus_client.message import Message
from ovos_patient_listening import PatientListening
from ovos_utils import classproperty
from ovos_utils.ocp import MediaEntry, MediaType, PlaybackType, PlayerState, Playlist
from ovos_utils.process_utils import RuntimeRequirements
from ovos_workshop.decorators import intent_handler, ocp_featured_media, ocp_search
from ovos_workshop.skills.common_play import OVOSCommonPlaybackSkill
from ovos_workshop.skills.converse import ConversationalSkill

from .engine import Game, new_game, normalize
from .picture import compose, data_url
from .rules import rules_url

ICON = "https://raw.githubusercontent.com/emkay-voice/ovos-skill-pixman/main/icon.png"
DEFAULTS = {"music": True, "music_volume": 20, "pictures": True, "layout": "auto",
            "listen_during_music": True, "view": "map"}
#: the band, maze by maze - and faster while the ghosts are blue
MUSIC = [{"style": "funk", "tempo": 104, "parts": ["drums", "bass", "guitar", "organ"]},
         {"style": "disco", "tempo": 116, "parts": ["drums", "bass", "strings", "piano"]},
         {"style": "pop", "tempo": 120, "parts": ["drums", "bass", "guitar", "brass"]}]
POWER_MUSIC = {"style": "rock", "tempo": 150, "parts": ["drums", "bass", "guitar"]}
WON_MUSIC = {"style": "disco", "tempo": 124, "parts": ["drums", "bass", "strings", "brass", "piano"]}


class PixmanSkill(PatientListening, ConversationalSkill, OVOSCommonPlaybackSkill):
    """A common play skill too: OCP takes every "play ...", so "play Pixman"
    comes here through OCP's search, as a game (MediaType.GAME)."""

    @classproperty
    def runtime_requirements(self):
        return RuntimeRequirements(
            internet_before_load=False, network_before_load=False,
            requires_internet=False, requires_network=False,
            no_internet_fallback=True, no_network_fallback=True)

    def __init__(self, *args, **kwargs):
        self.game = None               # the Game while one is on
        self._music = None
        self._orientation = None       # "portrait" or "landscape", as the screen says
        kwargs.setdefault("supported_media", list(MediaType))
        kwargs.setdefault("skill_voc_filename", "pixman_skill")
        kwargs.setdefault("skill_icon", ICON)
        super().__init__(*args, playback_handler=self._ocp_play, pause_handler=self._ocp_pause,
                         resume_handler=self._ocp_resume, **kwargs)

    def initialize(self):
        self.add_event(f"{self.skill_id}.turn", self.handle_turn)
        # the control panel's page (controlpanel.json)
        for msg_type, handler in (("status", self.handle_panel_status), ("start", self.handle_panel_start),
                                  ("reset", self.handle_panel_reset), ("stop", self.handle_panel_stop)):
            self.add_event("ovos.pixman." + msg_type, handler)
        self.add_event("ovos.phal.sensor", self.handle_sensor)
        threading.Thread(target=self._ask_orientation, daemon=True).start()
        try:
            self.register_ocp_keyword(MediaType.GAME, "game_name", self._words()["names"] + [self._words()["title"]])
        except Exception as e:                      # an older OCP, or none
            self.log.debug(f"no OCP keywords: {e}")

    # -- the screen: standing or lying -----------------------------------------

    def _ask_orientation(self):
        """Emkay's browser tells which way the screen stands (ovos-phal-plugin-browser)."""
        answer = self.bus.wait_for_response(
            Message("ovos.phal.sensor.get", {"sensor_ids": ["screen_orientation"]}),
            "ovos.phal.sensor.get.response", timeout=3)
        reading = ((answer.data.get("sensors") or {}).get("screen_orientation") or {}) if answer else {}
        if reading.get("state") in ("portrait", "landscape"):
            self._orientation = reading["state"]

    def handle_sensor(self, message):
        data = message.data or {}
        if data.get("sensor_id") == "screen_orientation" and data.get("state") in ("portrait", "landscape"):
            changed = data["state"] != self._orientation
            self._orientation = data["state"]
            if changed and self.game:
                self.game.turned = self._portrait()
                self._show()

    def _portrait(self):
        """A standing screen: set so, or (auto) the screen says it stands."""
        layout = self._setting("layout")
        if layout in ("portrait", "landscape"):
            return layout == "portrait"
        return self._orientation == "portrait"

    # -- settings and texts --------------------------------------------------

    def _setting(self, key):
        return self.settings.get(key, DEFAULTS[key])

    def _words(self):
        return self.resources.load_json_file("pixman.json")

    def _say(self, key, **values):
        text = self._words()["say"][key]
        return (random.choice(text) if isinstance(text, list) else text).format(**values)

    def _match(self, utterance, key):
        said = f" {normalize(utterance)} "
        return any(f" {normalize(w)} " in said for w in self._words()[key])

    # -- saving --------------------------------------------------------------------

    def _save_path(self):
        folder = Path(self.file_system.path)
        folder.mkdir(parents=True, exist_ok=True)
        return folder / "game.json"

    def _load_game(self):
        try:
            return json.loads(self._save_path().read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def _save(self):
        if self.game:
            self._save_path().write_text(json.dumps(self.game.g), encoding="utf-8")
            self.bus.emit(Message("ovos.sync.set", {"ns": self.skill_id, "key": "game", "value": self.game.g}))

    def _forget_save(self):
        self._save_path().unlink(missing_ok=True)
        self.bus.emit(Message("ovos.sync.set", {"ns": self.skill_id, "key": "game", "value": None}))

    def _synced_game(self):
        """A game saved on another of your devices (My Emkay)."""
        answer = self.bus.wait_for_response(Message("ovos.sync.get", {"ns": self.skill_id, "key": "game"}),
                                            "ovos.sync.get.response", timeout=1.5)
        value = answer.data.get("value") if answer else None
        return value if isinstance(value, dict) and value.get("maze") else None

    # -- playing ---------------------------------------------------------------------

    @intent_handler("play.intent")
    def handle_play(self, message):
        """"Play Pixman", "start Pixman over", "play Pixman 3D"."""
        utterance = message.data.get("utterance", "")
        self.start(fresh=self._match(utterance, "restart"), view=self._view_in(utterance))

    def _view_in(self, utterance):
        """"3D" or "map" in what was said, else None."""
        if self._match(utterance, "view_3d"):
            return "3d"
        if self._match(utterance, "view_map"):
            return "map"
        return None

    def start(self, fresh=False, view=None):
        saved = None if fresh else (self._load_game() or self._synced_game())
        words = self._words()
        if saved and not saved.get("won") and not saved.get("lost"):
            self.game = Game(saved, words, turned=self._portrait())
            if view:
                self.game.set_view(view)
            opening = self._say("welcome_back") + " " + self.game.describe()
        else:
            self.game = Game(new_game(view=view or self._setting("view")), words, turned=self._portrait())
            seen = (" " + self._say("view_3d")) if self.game.three_d else ""
            opening = self._say("intro") + seen + " " + self.game.describe()
        self._show()
        self._play_music()
        self.speak(opening, expect_response=True)
        self._save()
        self.wait_patiently(listen=self._hears_over_music())

    def _leave(self):
        """Out of the active skills: what is said is everybody's again."""
        try:
            self.deactivate()
        except Exception:
            pass

    def _hears_over_music(self):
        """Your next move is heard without the wake word (ovos-patient-listening) -
        unless the music plays and listen_during_music is off: on a device
        without echo cancellation the listener would hear the music as words."""
        return not self._music or bool(self._setting("listen_during_music"))

    def can_converse(self, message=None):
        return self.game is not None

    def converse(self, message=None):
        """While a game is on, what is said goes to the game - before any other
        skill's intents ("down" is the game's, not the screen brightness'). The
        answer to ovos-core is quick; the turn is played on the skill's own event."""
        if not self.game or message is None:
            return False
        utterance = (message.data.get("utterances") or [""])[0]
        self.answered()
        self.bus.emit(message.forward(f"{self.skill_id}.turn", {"utterance": utterance}))
        return True

    def handle_turn(self, message):
        if self.game:
            self.play_turn(message.data.get("utterance", ""))

    def play_turn(self, utterance):
        turn = self.break_turn(utterance)      # "I need a break" ... "ready" (ovos-patient-listening)
        if turn == "break":
            self._save()
            self._stop_music()
            return
        if turn == "back":
            self._ocp_resume()
            return
        if turn:                               # on a break: only "ready" goes on
            return
        if self._match(utterance, "quit"):
            self._save()
            self.end()
            self.speak(self._say("bye"))
            return
        if self._match(utterance, "restart"):
            self.start(fresh=True)
            return
        if self._match(utterance, "rules_q"):
            self._show_rules()
            return
        game = self.game
        game.words = self._words()
        game.turned = self._portrait()
        answer = game.handle(utterance)
        self._show()
        if game.g["won"]:
            self._forget_save()
            self._play_music()
            self.speak(answer)
            self.game = None
            self.done_waiting()
            self._leave()
            self._ocp_stopped()
            return
        if game.g["lost"]:
            self._forget_save()
            self.speak(answer + " " + self._say("lost"))
            self.end()
            return
        self._save()
        self._play_music()
        self.speak(answer, expect_response=True)
        self.wait_patiently(listen=self._hears_over_music())

    def _show_rules(self):
        """The rules on the screen as a page of their own, and read aloud, like
        the board games' - the next turn shows the game again."""
        words = self._words()
        rules = words.get("rules_page", [])
        if self._setting("pictures"):
            self.gui["image"] = rules_url(words["title"], rules, self._portrait(), "#04061a")
            self.gui["title"] = words["title"]
            self.gui["caption"] = ""
            self.gui["fill"] = "PreserveAspectFit"
            self.gui["background_color"] = "#04061a"
            self.gui.show_page("SYSTEM_ImageFrame", override_idle=True)
        self.speak(" ".join(rules), expect_response=True)
        self.wait_patiently(listen=self._hears_over_music())

    def end(self):
        self.game = None
        self.done_waiting()
        self._leave()
        self._stop_music()
        self._ocp_stopped()
        try:
            self.gui.release()
        except Exception:
            pass

    def can_stop(self, message=None):
        """The stop pipeline asks first: "stop" ends a game that is on."""
        return bool(self.game)

    def stop(self):
        """"Stop": the game is saved and ends - "play ..." goes on with it."""
        if self.game:
            self._save()
            bye = self._say("bye")
            self.end()
            self.speak(bye)
            return True
        return False

    # -- OCP: "play ..." -------------------------------------------------------------------

    def _entry(self, confidence, view=None):
        uri = "pixman:3d" if view == "3d" else "pixman:map" if view == "map" else "pixman:game"
        title = self._words()["title"] + (" 3D" if view == "3d" else "")
        return MediaEntry(uri=uri, title=title, image=ICON, skill_icon=ICON,
                          playback=PlaybackType.SKILL, media_type=MediaType.GAME, match_confidence=confidence)

    @ocp_search()
    def search_pixman(self, phrase, media_type=MediaType.GENERIC):
        """"play Pixman" -> the game ("play Pixman 3D" -> seen with Pixman's eyes)."""
        said = normalize(phrase)
        view = self._view_in(phrase)
        if view:                                       # "pixman 3d": the 3d isn't part of the name
            for w in self._words()["view_3d" if view == "3d" else "view_map"]:
                said = f" {said} ".replace(f" {normalize(w)} ", " ").strip()
        names = sorted((normalize(n) for n in self._words()["names"]), key=len, reverse=True)
        for n in names:
            if n and f" {n} " in f" {said} ":
                whole = len(n) >= len(said) - 4
                game = media_type in (MediaType.GAME, MediaType.GENERIC)
                confidence = (100 if whole else 90) if game else (80 if whole else 0)
                return [self._entry(confidence, view)] if confidence else []
        return []

    @ocp_featured_media()
    def featured_pixman(self):
        playlist = Playlist(title=self._words()["title"], image=ICON, skill_icon=ICON,
                            playback=PlaybackType.SKILL, media_type=MediaType.GAME, match_confidence=100)
        playlist.add_entry(self._entry(100))
        return playlist

    def _ocp_play(self, message=None):
        uri = ((message.data or {}).get("uri") or "") if message is not None else ""
        self.start(view={"pixman:3d": "3d", "pixman:map": "map"}.get(uri))

    def _ocp_pause(self, message=None):
        self._save()
        self._stop_music()
        self.done_waiting()            # paused: the wake word again until it goes on
        return True

    def _ocp_resume(self, message=None):
        if self.game:
            self._music = None
            self._play_music()
            self.speak(self.game.describe(), expect_response=True)
            self.wait_patiently(listen=self._hears_over_music())
        return True

    def _ocp_stopped(self):
        """Tell OCP the game is over, so "next", "pause" and "play" are its own again."""
        playing = getattr(self, "_playing", None)
        if playing is not None and playing.is_set():
            playing.clear()
            self.bus.emit(Message("ovos.common_play.player.state", {"state": PlayerState.STOPPED}))

    # -- the screen and the music --------------------------------------------------------

    def _show(self):
        if not self.game or not self._setting("pictures"):
            return
        words = self.game.words
        self.gui["image"] = data_url(compose(self.game.g, words, words["title"], portrait=self._portrait()))
        self.gui["title"] = words["title"]
        self.gui["caption"] = ""
        self.gui["fill"] = "PreserveAspectFit"
        self.gui["background_color"] = "#04061a"
        self.gui.show_page("SYSTEM_ImageFrame", override_idle=True)

    def _tune(self):
        g = self.game.g
        if g["won"]:
            return WON_MUSIC
        if g.get("power"):
            return POWER_MUSIC
        return MUSIC[g["level"] % len(MUSIC)]

    def _play_music(self):
        if not self._setting("music") or not self.game:
            return
        music = self._tune()
        if music == self._music:
            return
        self._stop_music()
        # background music: low, and never turned down while Emkay speaks (steady)
        volume = min(1.0, 0.18 * self._setting("music_volume") / 30)
        data = dict(music, volume=round(volume, 2), lang=self.lang, steady=True)
        threading.Thread(target=self._band, args=(data,), daemon=True).start()
        self._music = music

    def _band(self, data):
        self.bus.wait_for_response(Message("ovos.jamband.background.start", data),
                                   "ovos.jamband.background.start.response", timeout=5)

    def _stop_music(self):
        if self._music:
            self.bus.emit(Message("ovos.jamband.background.stop", {"finish": True}))
            self._music = None

    # -- the control panel ----------------------------------------------------------------

    def handle_panel_status(self, message):
        """The game on now, or the saved one: for the page's status block."""
        g = self.game.g if self.game else self._load_game()
        saved = bool(g and not g.get("won") and not g.get("lost"))
        data = {"saved": saved, "playing": self.game is not None}
        if saved:
            data.update({"level": f'{g["level"] + 1} / 3', "points": g["points"], "lives": g["lives"]})
        self.bus.emit(message.response(data))

    def handle_panel_start(self, message):
        self.start()
        self.bus.emit(message.response({"started": True}))

    def handle_panel_reset(self, message):
        if self.game:
            self.end()
        self._forget_save()
        self.bus.emit(message.response({"reset": True}))

    def handle_panel_stop(self, message):
        self.bus.emit(message.response({"stopped": self.stop()}))
