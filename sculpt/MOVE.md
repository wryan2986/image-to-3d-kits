# Bones, poses, movements, files for games
Start only when the figure in `work/NAME` looks right. One command at a time, in this order. Every command prints what to look at.

1. `./move new NAME`      copies the figure to `work/rig_NAME`. Again later: takes the newest shape and keeps your bones.
2. `./move mesh NAME`     light and full mesh with their pictures (5 to 15 minutes, run it in the background). `quick` at the end: no pictures, one or two minutes.
3. `./move bones NAME`    look at `work/rig_NAME/bones.jpg`. A dot must sit in the middle of its joint.
4. `./move pose NAME "t pose,a pose" front,left,back,quarter`   look at `pose.jpg`.
5. `./move film NAME walk,jump left,quarter`   look at `film.jpg`. `./move check NAME` gives the feet in numbers.
6. `./move review NAME`   checks every move. Do it as described below. Every character needs this step.
7. `./move finish NAME`   writes `viewer/out/NAME/light.glb` and `full.glb` with all moves.
8. `./move compare NAME`  the finished files beside the pictures.

Viewer: `python3 -m http.server 8127 --bind 127.0.0.1 --directory viewer`, then http://localhost:8127/

## Step 6: review the moves
At most three rounds. Each round is the same:
1. Run `./move review NAME`. It takes 1 to 8 minutes: run it in the background and wait.
2. Read what it prints under `TRIED OUT`. These changes were tested and help. You take them over in point 5 with the word `yes`; it replaces the old value of that setting. The lines under `MEASURED` need no work from you.
3. Open every picture it lists. Answer the eight questions it prints, yes or no, for every picture. Side view = first two rows. The measurement sees feet, holes and pieces inside each other better than you do. You are there for what it cannot see: does this body move like that? For moves without steps (wave, attack, roar, jump) answer questions 2, 3 and 4 with no.
4. Every yes: write the change that stands behind the question into `work/rig_NAME/moves.json`, for that move only. Change one or two settings of a move in a round, not more. `8 more` means: added to the value that stands there now, or to the normal value if none does. Do not write the changes from `TRIED OUT` yourself, and leave a setting alone that `TRIED OUT` changes for the same move. If the numbers were `about the same` after your change and the picture looks no better, leave it.
5. Next round: `./move review NAME yes` if there was something under `TRIED OUT`, otherwise `./move review NAME`. It compares with the round before, move by move, and puts the better settings back into `moves.json` by itself. Do not undo anything by hand: after every round the file holds the best version. Values that were in it before you began are the starting point.
6. Nothing to change, or round 3 is done: go to step 7. After round 3 write nothing more into `moves.json`, also when you still see something: put it into your report. Copy the lines under `NOT for you to fix` into your report.

`moves.json` looks like this. `all` is for every move, the others for one move. Write only what you change:
```
{"all": {"arms_out": 8}, "walk": {"stride": 0.85, "weight": 1.25}, "attack": {"size": 0.8}}
```
| Setting | Normal | Range | What it does |
|---|---|---|---|
| `stride` | 1 | .4 to 1.8 | length of a step |
| `step_height` | 1 | .2 to 2.5 | how high the feet come up |
| `arm_swing` | 1 | 0 to 2 | how far the arms swing |
| `arms_out` | 0 | -10 to 45 | degrees the arms stand off the body |
| `elbows` | 0 | -40 to 60 | degrees the elbows bend more |
| `stance` | 1 | .6 to 1.8 | how far apart the feet are |
| `lean` | 0 | -15 to 25 | degrees the body leans forward |
| `bounce` | 1 | 0 to 2.5 | body goes up and down |
| `sway` | 1 | 0 to 2.5 | hips and body turn and roll |
| `weight` | 1 | .5 to 2 | heavier: slower, sinks more into the steps |
| `speed` | 1 | .5 to 1.8 | quicker |
| `crouch` | 0 | 0 to .3 | knees more bent |
| `size` | 1 | .4 to 1.6 | how big the gestures of an action are (attack, jump, wave, roar) |

`./move review NAME walk,run` checks only these moves. `./move review NAME again` starts from round 1.

## Only if something is wrong
Everything is found from the shape. Correct only what is wrong, in `work/rig_NAME/figure.json`, under `"rig"`. Numbers: x to the figure's own left, y minus = front, z up. Only the left side; the right side follows.

| What you see | Write |
|---|---|
| a joint is in the wrong place | `"shoulder": [.42,.06,1.24]` also `elbow wrist palm hip knee ankle toe neck head pelvis` |
| a piece bends and should not | `"pieces": {"buckle": "rigid"}` |
| a piece should lie on the skin and bend with it | `"pieces": {"strap": "worn"}` |
| an apron or cape should swing | `"pieces": {"cape": "skirt"}` |
| a figure of blocks bends inside a block (or the other way round) | `"stiff": true` (or `false`). Found by itself for figures made of `blocks` |
| in T pose a web of skin hangs between arm and body (the arm touches the body in the picture) | `"armpit": [[.52,1.09],[.63,.78]]` the line between arm and body seen from the front: its top x, z and its bottom x, z. Then step 2 again |
| a scarf end, sash or rope should hang and swing | `"chains": [{"name":"scarf tail","type":"hang","on":"spine","of":["tailred","fringered"],"points":[[.2,-.27,1.1,.06],[.26,-.35,.78,.06],[.27,-.36,.66,.04]]}]` points from where it hangs to its end: x, y, z, thickness |
| it should walk differently | `"style": "brute"` or `waddle soldier old sneak zombie bouncy proud plain` |
| more movements | `"moves": ["dig","hammer","smash","swing"]` |
| more ways to walk in the viewer | `"styles": ["old","soldier"]` |
| too many triangles | `"faces": 30000`. A unit that stands in a crowd: 8000 to 15000, with `"light_pixels": 2048` |
| the light file is too big | `"light_pixels": 2048` (a little less sharp) |

After a change of joints or pieces: step 4. After a change of the shape: steps 1, 2 and so on.
