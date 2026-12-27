# Build an animal or a monster from its pictures

You write no 3D code. You do not describe shapes or colours: **the pictures give the shape and the colours, the kit finds the bones by itself.** Your work is to read about 12 places from pictures with a numbered grid, to look at the result, and to correct what you read wrongly.

Only follow this page. `INSTRUCTIONS.md` is for animals without pictures; from it you need only the part "The way it moves". Do not edit anything in `lib/`. Stay in this folder (`creatures`).

The pictures come from `picturekit` (kind `creature`): `side.png` (nose to the left), `frontback.png`, `top.png`, `head.png`. The others (concept, mouth, feet, surface) are only for your eyes.

**A figure that stands on two legs** (goblin, robot, cartoon person) may instead come as `dressed.png`: one sheet with the whole figure three times, front, side, back. `head.png` is then the same three views of the head. For these, `LENGTH` is the **height** and `PAIRS` is 1. Good for stout figures with close clothes. **Not** for thin open coats, capes, skirts or long loose hair: these come out as solid lumps; use the kit for people (`figures`).

## 1. Begin
```
./kit begin NAME PICTURE-FOLDER LENGTH LEGS PAIRS
```
Example: `./kit begin pony ../picturekit/subjects/horse/pictures 2.4 hoof 2`

- `NAME`: a new name you choose. It need not be the name of the picture folder.
- `LENGTH`: from nose to tail end, as it stands in the side picture, in metres.
- `LEGS`: the kind of legs. `hoof` (horse, deer, cow, goat), `paw` (dog, cat, wolf, fox: the heel is high up), `flat` (bear, badger, **every person or figure with feet, shoes or boots**: walks on the whole foot), `claws` (lizard, dragon, griffin), `web`, `bird`.
- `PAIRS`: pairs of legs. 2 for four legs, 3 for six legs. For a body that stands upright on two legs write 1.

This cuts the animal out, puts metres on the pictures and writes `work/NAME/marks.json`. Places still to be read are `null`.

## 2. Read the places
Look at the grid pictures with the Read tool, in `work/NAME/pics/`: `grid-headside.jpg`, `grid-headfront.jpg`, `grid-side.jpg`. **Read numbers from the yellow lines, not by guessing.** Between two lines, estimate tenths. Example: a point a quarter of the way from the line -1.10 to the line -1.05 is at -1.09.

In the side pictures a place is `[across, up]`. Numbers left of 0 are negative: the nose has the smallest number.

| mark | where |
|---|---|
| `nose` | tip of the nose |
| `lip` | front end of the mouth line |
| `mouth` | back end of the mouth line (corner of the mouth). The mouth is the **dark line where the lips meet**, not a border between two colours of fur. If you see no line, take a place one third of the way from nose to skull |
| `chin` | lowest point of the chin, just behind the lower lip. Not the throat |
| `eye` | middle of the eye |
| `skull` | behind the ears, where the head meets the neck, **in the middle** between the upper and the lower edge of the neck |
| `ear_root`, `ear_tip` | the ear nearest to you. `ear_root` = middle of the place where the ear grows out of the skull (the lower end of the ear). No ears: `"none"` for both |
| `tail_root` | where the tail leaves the body, on the outline of the rump. No tail: `"none"` for both. A stump of a tail is a tail |
| `tail_tip` | the very end of the tail |

If there is no `headside` or `headfront` picture (the kit says so when the head sheet does not fit), read the same places from `grid-side.jpg` and `grid-front.jpg`.

From `grid-headfront.jpg`, one number each, **distance from the 0 line** (never negative): `eye_x`, `mouth_x`, `ear_x` (where the ear **grows out of the head**, not its tip). Also `eye_width` (how wide the open eye is) and `ear_width`: these two are **full** widths, from edge to edge. If left and right differ, take the average. If the eye is only painted, a hollow or a fold, write `"eye_width": 0`: then no eyeball is made. Do this for every figure whose eyes are drawn or painted. Without ears leave `ear_x` and `ear_width` at `null`.

If a place is hard to see, make a larger picture of it. This works for every view (`side`, `front`, `headside`, `headfront` ...); the numbers are left, right, bottom, top. Then look at `work/NAME/pics/zoom.jpg`:
```
./kit overlay NAME headside -1.25 -0.95 1.25 1.50
```

`feet` is filled in by the kit: `[front end, back end]` of each foot **on the side nearest to you**. **Check them on `grid-side.jpg`, the kit is often wrong here.** How to tell near from far: near feet stand a little lower, and their legs run up **in front of** the body without being covered. In the pictures `over-...` the far legs are grey. Correct them if the kit took a foot of the far side. If the kit says there are more feet than you marked, count the legs again; if they really are far feet, write `"far_feet": true`.

### Things that grow out of the body
Look at the concept picture. Everything thin that stands out needs one line, or it will be missing or smeared:

```json
"horns": [{"name": "spike", "from": [-0.95, 1.10], "to": [-0.86, 1.27], "wide": 0.12, "x": 0}],
"limbs": [{"name": "feeler 1", "type": "feeler", "on": "jaw", "from": [-1.93, 0.70], "to": [-1.92, 0.42], "x": 0.08, "wide": 0.03}]
```

- `horns`: stiff things: horns, spikes, tusks. `from` = root, `to` = tip, `wide` = width at the root, `x` = distance from the middle line, never negative (0 = one in the middle; more than 0 = one on **each** side; `[0.1, 0.3]` = root and tip). The same holds for `limbs`. `bow`: how much it bends, 0.12 is normal, minus bends the other way.
  The kit paints them with the picture. Ears of a dragon, frills and crests of stiff points are horns too.
- `limbs`: soft things that bend: feelers, tentacles, trunk. `type`: `feeler`, `tentacle`, `arm`, `hang`. `on`: `spine`, `neck`, `head`, `jaw` or `tail`. `wide` = **half** the width at the root.

### Wings
Wings (also large fins and sails) are cut out of the side picture. One entry for the pair, all places from the wing **nearest to you**:

```json
"wings": [{"root": [-0.39, 0.96, 0.18], "wrist": [-0.39, 1.28, 0.28], "tip": [0.65, 0.44, 0.33], "body": 0.26,
  "back": [[-0.43, 0.94], [0.04, 0.76]],
  "outline": [[-0.43, 1.01], [-0.50, 1.24], [-0.43, 1.38], [0.00, 1.38], [0.35, 1.15], [0.67, 0.76], [0.71, 0.35], [0.60, 0.43], [0.32, 0.62], [0.14, 0.72], [-0.11, 0.73], [-0.35, 0.82]],
  "far": [[-0.53, 0.44], [-0.43, 0.68], [-0.21, 0.60], [-0.39, 0.43]]}]
```

- `root`, `wrist`, `tip`: `[across, up, out]`. Where the wing leaves the shoulder; the bend at the top; the far end. `across` and `up` from `grid-side.jpg`, `out` = distance from the 0 line in `grid-front.jpg`.
- `body`: half the width of the body **without** wings, from `grid-front.jpg`.
- `back`: two places on the back line of the body: where the back disappears under the wing, and where it comes out again behind it.
- `outline`: 8 to 16 places round the near wing, in order. Where the wing stands before empty ground, go generously **outside** it (the kit finds the true edge). Where it lies on the body, follow its edge exactly.
- `far`: only if the other wing peeps out: the same kind of line round that piece.

### Bodies that stand upright
`begin` with 1 pair writes these too. The body gets its shape from both outlines by itself; you read the hips and **one arm**, the one nearest to you in the side picture:

```json
"stand": "up", "hip": [-0.02, 0.46],
"arms": [{"front": [[0.27, 0.90], [0.38, 0.77], [0.45, 0.68], [0.51, 0.53]],
          "side":  [[0.06, 0.88], [0.07, 0.75], [0.05, 0.67], [0.04, 0.50]], "far": null}]
```

- `hip`: `[across, up]` on `grid-side.jpg`: middle of the body, just above where the legs begin.
- `front`: shoulder joint, elbow, wrist, fingertips, each `[distance from the 0 line, up]` on `grid-front.jpg`. All in the **middle** of the arm. The shoulder joint lies inside the shoulder, about half an arm's thickness below its top.
- `side`: the same four places on `grid-side.jpg`, `[across, up]`. The four heights must be nearly the same as in `front`, if the arm is held the same way.
- `far`: look at the side picture: does the **other** hand or arm peep out in front of the body? Then give the same four places of that arm (estimate what is hidden). Otherwise `null`. If the kit complains but it is no arm, write `"none"`.
- The front picture shows both arms alike; it does not matter which one you read.
- A robot or a monster without nose, mouth or chin: take the places where they would be (front of the face; lower edge of the head). Its painted eyes: `"eye_width": 0`. Ear pads that belong to the head are not ears.
- Tusks and teeth that are already painted on the face need no `horns`.
- `chin`: the chin itself, not the end of a beard. A beard, a pony tail or an antenna is a line in `limbs` (`"type": "hang"` or `"limb"`, `"on": "head"`). A hat needs nothing.

## 3. Make the skeleton
```
./kit marks NAME
```
This writes `work/NAME/creature.json`.

`FIX` tells you which number cannot be right, and often the right one. Then look at `work/NAME/pics/over-side.jpg` and `over-headside.jpg` (they show the bones over the picture; blue haze = how thick the body will be) and ask yourself these five questions. Correct `marks.json` and run it again until all five are "yes":

1. Do the leg lines run down the middle of the legs **nearest to you**, down to the foot?
2. Does the head line begin behind the ears and end in the nose?
3. Does the yellow jaw line lie in the lower jaw?
4. Does the tail line follow the tail to its end?
5. Is nearly the whole animal under the blue haze, except the grey legs of the far side?

**Now set the style and the surface, before the first build** (sections 5 and 6): two lines in `creature.json`. They stay when you run `marks` again.

## 4. Build and compare
```
./kit build NAME
```
One to two minutes. Look at these with the Read tool, in `work/NAME/shots/`: `compare-head.jpg` and `compare-body.jpg` (above: the picture, below: yours, same scale), `sheet.jpg`.

| what you see | what to do |
|---|---|
| two pairs of eyes, or the eye beside the painted eye | `eye`, `eye_x` or the height of `eye` is wrong |
| a second mouth, or the mouth line in the wrong place | `lip`, `mouth`, `mouth_x` |
| jaw hangs down or is torn | `chin` too low, or `lip` below the mouth line |
| a ball or a bump on top of the head | `ear_root` too high or too low, or a horn is missing in `horns` |
| `WARNING: separate pieces` | a limb begins outside the body: move its `from` inwards |
| a dark lump under the body | `feet`: a foot of the far side |
| body has a hump or hole under the wing | `back` in `wings` |
| ears in the wrong place, too thin or too thick | `ear_root`, `ear_tip`, `ear_x`, `ear_width` |
| a leg bent, thin or doubled | `feet`: the wrong foot, or front and back end too far apart |
| the face is there twice | `eye`: read it again on the side picture of the head; `ear_x` too large |
| an arm is torn, melted into the body or doubled | `arms`: a place not in the middle of the arm, or `side` and `front` do not have the same heights |
| smeared points on the back or the chin | a horn or feeler is missing in `horns` / `limbs` |
| eye has the wrong colour or pupil | in `creature.json` under `hard`, change `colour` and `pupil` (`round`, `slit`, `flat` for horses, goats and deer, `none`) |

After a change in `marks.json` run `./kit marks NAME`, then `./kit build NAME`. What you changed in `creature.json` under `hard`, `skin` and `style` stays; the bones are written anew. 2 to 4 builds are enough. Keep a copy of every version that you built (`marks_1.json`, `marks_2.json`); if a build looks worse, go back. The percentages say how well the outline fits: the number after the last arrow of `side` should be above 95 % for animals; for upright figures and for blocks 80 to 90 % is normal. They say nothing about the face: use your eyes.

## 5. The surface
In `creature.json`, `"skin": {"like": "..."}` sets how the light falls on it; the colours stay those of the pictures: `coat` (short hair, the default), `skin`, `hide` (elephant), `scales`, `slime` (wet), `chitin` (insects), `stone`, `bark`, `metal`, `plain` (smooth, toys; also for paper and clay).

**Fur**: for a shaggy animal add `"fur": {"like": "shaggy"}` (or `short`, `long`) at the top level. Leave it out for smooth coats with a pattern (tiger, horse): the picture already shows the hair.

## 6. Styles that are not realistic
Put one line at the top level of `creature.json`. Look at the concept picture and choose the one that fits. No line = realistic or painted, the colours of the picture as they are.

| the picture shows | write | numbers you may change |
|---|---|---|
| low poly, flat triangles | `"style": {"like": "facets"}` | `faces` (900, never below 800; more = finer), `colours` (6: how many flat colours the animal has, light and shade not counted) |
| voxels, cubes, bricks | `"style": {"like": "blocks"}` | `cells` (56: cubes along the longest side; count them in the picture), `colours` (leave it out: the kit counts them itself), `edge` (0.3: dark line between cubes) |
| folded paper, cut paper | `"style": {"like": "paper"}` | `faces` (2600) |
| comic, ink lines round the shape | `"style": {"like": "ink"}` | `line` (0.003: thickness, as part of the length) |
| anime with flat areas of colour, no outer line | `"style": {"like": "cel"}` | `glow` (0.35: 0 = normal light, 0.8 = nearly flat) |
| cartoon film, or painted by hand (fantasy games) | `"style": {"like": "painted"}` | |
| modelling clay, stop motion | `"style": {"like": "clay"}` | |

In `facets` and `blocks` set `"claws"` and small hard parts only when the picture shows them.

## 7. Movement
For figures with arms run `./kit poses NAME` first and look at `work/NAME/shots/poses.jpg`: its own pose, T pose and A pose. Nothing may tear at the shoulders. Then:

On the first line of `limbs` in `creature.json` (the `spine`) add `"move": "cat"`. The list of ways to move is in `INSTRUCTIONS.md` under "The way it moves". Then `./kit moves NAME walk run`, look at `work/NAME/moves/walk.jpg`, and `./kit final NAME`, `./kit styles NAME`.
