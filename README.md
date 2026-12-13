# <img src='https://raw.githubusercontent.com/emkay-voice/ovos-skill-pixman/main/icon.png' card_color='#2E1065' width='50' height='50' style='vertical-align:bottom'/> Pixman

**A maze game by voice.** You are Pixman, in a neon maze full of golden dots. Eat them all – and
watch out for the ghosts. It goes turn by turn: you say a way to go, Pixman walks, and then the
ghosts take their steps. The maze is on the screen and the jam band plays along. Made for
[Emkay](https://emkay.ai), works on any OpenVoiceOS.

<img src='https://raw.githubusercontent.com/emkay-voice/ovos-skill-pixman/main/screenshot.png' alt='Pixman on a lying screen' height='300'/> <img src='https://raw.githubusercontent.com/emkay-voice/ovos-skill-pixman/main/screenshot-portrait.png' alt='Pixman on a standing screen' height='300'/>

**Pixman 3D:** say *play Pixman 3D* – or *3D* while you play – and you see the maze with Pixman's
own eyes: the neon corridor ahead, the dots on the floor, the ghosts coming at you, and a small
map from above in the corner. Still turn by turn.

<img src='https://raw.githubusercontent.com/emkay-voice/ovos-skill-pixman/main/screenshot-3d.png' alt='Pixman 3D on a lying screen' height='300'/> <img src='https://raw.githubusercontent.com/emkay-voice/ovos-skill-pixman/main/screenshot-3d-portrait.png' alt='Pixman 3D on a standing screen' height='300'/>

## Examples

```
"play Pixman"                     "start Pixman over"
"play Pixman 3D"                  "3D"  "map"   (switch while you play)
"left"  "up"  "go right"          "forward"  "turn around"
"where are the ghosts?"           "how many dots are left?"
"what's my score?"  "where can I go?"  "help"  "show the rules"
"stop playing"

"spil Pixman", "venstre", "op", "hvor er spøgelserne", "hvor mange prikker er der tilbage",
"stop spillet"                                                           (Danish)
```

While you play, everything you say goes to the game first – before any other skill, so *down* is
Pixman's and not the screen brightness' – until you say *stop* or *stop playing* (the game is saved),
or a few minutes pass in silence.

## How it plays

- Say **up**, **down**, **left** or **right** (or **forward** and **back**). Pixman walks that way,
  eating the dots, until the corridor turns or forks, a wall stops him, or a ghost comes close. Then
  he tells you which ways you can go, and which ghosts are near: *"Misty is 3 steps left."*
- For every step Pixman takes, the ghosts take one too – a little slower. Some of them come
  straight for you, some wander.
- A **golden star** in each corner turns the ghosts blue for a while. Blue ghosts flee, and you can
  catch them: off home they fly, and you get 200 points.
- Caught by a ghost, you lose a life and start the maze again (the dots you ate stay eaten). Three
  lives, and one more for every maze you clear.
- Three mazes. Eat the last dot of the last one and you have won.

Points: 10 a dot, 50 a star, 200 a ghost, 500 a maze.

## With Pixman's own eyes (3D)

The same game, the same mazes, turn by turn – seen from inside the maze, like the old 3D maze
games:

- **Left and right are Pixman's own.** *Forward* (or *up*) goes on the way Pixman looks, *left* and
  *right* turn and walk, *turn around* (or *down*) walks back. Pixman then looks the way he went.
- Pixman tells the ways and the ghosts the same way: *"You can go ahead and left. Misty is 3 steps ahead."*
- The picture is the corridor ahead, up to seven squares: neon walls, side corridors where you
  can turn, the dots and stars on the floor and the ghosts in their colours, as big as they are
  near. A small map from above shows where you are.
- *3D* and *map* switch while you play, and the game remembers which. In the control panel,
  **View** sets how a new game starts. *Play Pixman 3D* through OCP works too.

## "Play ..." and OCP

OpenVoiceOS lets its media player (OCP) answer every *play ...*. So Pixman is a common play skill
too: when OCP searches for "Pixman", the skill answers with the game (`MediaType.GAME`), and OCP
hands it over. When the game ends, OCP is told, so *pause*, *next* and *play* are the music's again.
Without OCP, the skill's own *play* intent does the same.

## Saved as you go

After every turn the game is saved – on the device, and with My Emkay for your other devices too.
*Stop playing*, and *play Pixman* goes on where you were. *Start Pixman over* starts again.

## Pictures and music

The maze is drawn as you play: glowing neon walls on deep space blue, golden dots and stars, the
ghosts in their colours (blue when they flee), Pixman with his pixel eye, and a panel with your
points, the maze, the dots left and your lives. It is one plain SVG, so it shows on every screen,
the Mark II's too.

On a standing screen – Emkay on a phone – the picture stands too: the score on top, the maze turned
a quarter so it fills the screen, and your lives under it. The ways you say and hear are always the
screen's: *up* is up on the screen, whichever way the maze is drawn. Emkay's browser tells the
skill which way the screen stands, and when you turn the phone, the picture turns with it.

The [jam band](https://github.com/emkay-voice/ovos-skill-jamband) plays funk in the first maze,
disco in the second and pop in the third – and rock while the ghosts are blue.

## Settings

In the control panel (*Pixman*, under Everyday): the game on now or the saved one, start it on the device, start over, stop – and:

- **Show pictures** – on.
- **Music from the jam band** – on, at **20 %**. It is background music: low, and never turned down while Emkay speaks.
- **View** – `map` (from above) or `3d` (with Pixman's eyes), for a new game.
- **Layout** – `auto` (as the screen stands), `portrait` or `landscape`.

**Time to think** (`answer_seconds`, 60 seconds): your move is heard without the wake word,
however long you think – the listener's hybrid mode, through [ovos-patient-listening](https://github.com/emkay-voice/ovos-patient-listening). After a quiet while it says "take your time", then "are you
still there?", and then the game waits, saved, for the wake word.

**Listen without the wake word while the music plays** (`listen_during_music`, on): turn it off on a
device that hears its own music as words (one without echo cancellation).

## For developers

The game (`engine.py`) is plain Python with no OVOS in it: `Game(new_game(), words).handle("left")`.
The game is a small dict that is saved as JSON. The words of each language are in
`locale/<lang>/pixman.json`. `tools/bot.py` is a bot that plays by voice; the tests use it to show
that every language can be played through.

## Languages

Catalan, Danish, Dutch, English, French, Galician, German, Italian, Norwegian (bokmål), Portuguese
(Brazil and Portugal), Spanish, Swedish and Basque. Everything except English and Danish is machine
translated and only loosely read through by a native Dane – corrections are very welcome.

## Category

**Entertainment**

## Tags

#game #maze #arcade #kids #emkay

## Questions and ideas

Ask, share an idea or show what you made in [Store & Skills](https://github.com/orgs/emkay-voice/discussions/categories/store-skills) in Emkay's discussions – reading needs no account. Something that doesn't work goes in this repo's [issues](https://github.com/emkay-voice/ovos-skill-pixman/issues).

## License

Apache-2.0. Made by [emkay-voice](https://github.com/emkay-voice), maintained by Andreas Lorensen.
