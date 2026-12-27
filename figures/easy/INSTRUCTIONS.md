# How to build a soft figure from its pictures

For puppets, plush toys, felt and cartoon figures. You do not write any 3D code. You fill in one file, `parts.json`. The kit builds it, measures it against the pictures and tells you what is wrong. You fix that and run it again.

**Do the steps in order. Do not skip any.** Stay in this folder (`figures/easy`) for every command. Run each `./kit` command on its own. Do not edit anything in `lib/`.

The examples say `NAME`. Use the figure's short name.

---

## Step 1. Start

```
./kit new NAME ../../picturekit/subjects/NAME
```

If the folder `work/NAME` is already there, skip this command: `work/NAME/START.txt` has what it printed. The kit cuts the pictures into views, puts numbers on them, finds where each piece of clothing sits, and reads the main colours. Read its answer well: it saves you work. Look at these with the Read tool, all of them that exist:

- `work/NAME/grid-body-front.png`, `grid-body-side.png`, `grid-body-back.png`: the bare body
- `work/NAME/grid-head-front.png`, `grid-head-side.png`: the head with its hair
- `work/NAME/grid-dressed-front.png`, `grid-dressed-side.png`, `grid-dressed-back.png`: with all clothes
- `work/NAME/grid-hat-front.png` and so on: one picture for each piece of clothing

## Step 2. Learn to read the numbers

The numbers on the edges are the same numbers you write in `parts.json`. They mean the same place in **every** picture.

| Picture | Across | Up |
|---|---|---|
| front | x (minus is left) | z (height) |
| side | y (minus is the front, the nose points left) | z |
| back | x, **running backwards** | z |

To read small things exactly, zoom in, then look at `work/NAME/zoom.png`. The four numbers are left, right, bottom, top:

```
./kit zoom NAME body-front -0.3 0.3 1.9 2.4
```

**Zoom in on the face, the hands and every small thing before you write its numbers.** Do not guess.

## Step 3. Write down everything you see

Open `work/NAME/parts.json`. In `"seen"`, replace every `"?"` with how many there are. Write `0` if there is none. Do not delete lines. Add a line for anything special (a tail, a badge). Later, put the names of your parts in each line's `"parts"`.

Then read all of `PARTS.md`.

## Step 4. Colours

The kit has already put the main colours of every picture into `"materials"`: `"coat 1"`, `"scarf 1"`, `"scarf 2"` and so on. The colours are right. **The surface is not:** every one says `"like": "felt"`. Change `"like"` for each of them: `felt`, `yarn` (hair), `wool` (knitted), `oilcloth` (shiny coat), `rubber` (boots), `leather`, `plastic`, `wooden`, `gold`, `bronze`, `iron`, `cotton`, `skin`. Two colours of one thing, like stripes, are both there. A very dark second colour is usually only shadow: leave it alone.

Only for small things that have no colour yet (nose, eyelids, buttons, soles) read a clean spot:

```
./kit colour NAME body-front -0.05 0.05 2.08 2.16
```

It prints a line to paste into `"materials"`. If it says there is more than one colour in that spot, choose a smaller spot.

## Step 5. The bare body

Build the figure in **T pose**, arms straight out, as in the body picture. The kit turns the arms down by itself for the other pictures. Use this order: `head`, `trunk` (both `soft`), `arm` (`limb`), `hand`, `leg` (`limb`), `foot` (`soft`).

```
{"name": "head", "type": "soft", "layer": "head", "z": [1.77, 2.49], "skip_side": [[2.03, 2.41]], "material": "body felt"},
{"name": "trunk", "type": "soft", "z": [0.85, 1.85], "material": "body felt"},
{"name": "arm", "type": "limb", "points": [[0.2, 0, 1.69], [0.55, 0, 1.69], [0.88, 0, 1.69]], "material": "body felt", "mirror": "x"},
{"name": "foot", "type": "soft", "z": [0.09, 0.35], "x": [0.02, 0.5], "even": false, "material": "body felt", "mirror": "x"}
```

- A `soft` shape is measured from the pictures. You give only the bottom and the top. Let neighbours overlap a little, so there is no gap.
- `skip_side` and `skip_front`: heights where **something else** sticks out (a nose in the side view, a tail, a belly patch). The kit draws a calm line across. Arms are found by the kit itself.
- `x` keeps the measuring on one side (one foot, not both). A foot is not the same on both sides: `"even": false`.
- Points of a `limb` go along the middle of the tube. Start inside the body.

```
./kit build NAME
```

Look at `work/NAME/now.jpg` (picture above, yours below). Go on when the bare body's outline is about 90% in every view.

## Step 6. The face

Zoom in first. `nose` (`blob`), `eye` (`eye`), `mouth` (`mouth`), ears (`limb` or `blob`), then stitches (`seam`).

The easy way to place them: `"at": [x, z]` read from the front picture, and `"on": "head"`. The kit finds the surface. `"out"` says how much of it stands out: check that in the side picture.

Half-closed eyes have a `"lid"` of about 0.4. Eyes that look bored or friendly depend on the lid, so compare it closely.

Build. Look closely at the face:

```
./kit shots NAME body 700
```

then look at `work/NAME/look-body.jpg`.

## Step 7. Hair, if there is any

- `beard` is for a full beard. Zoom into the dressed picture and read heights: where the threads start (`edge`) and where they end (`tips`), first at the middle of the chin, then going round to the ear. A real beard is a thick mass of short threads that lie over each other like roof tiles: give `long` (the length of one thread, 0.15 to 0.2) and 5 or 6 `rows`, and let the tips hang over the scarf or collar if they do so in the picture.
- `yarn` is the hair on the head, sides and back. If there is a `beard` part, give it `"beard": false`. If the face is bare up to a seam or the ears, say where the hair begins with `behind` (a line read in the side picture) and give `z`. `sweep` makes the threads lean backwards. A short stubbly beard can stay part of `yarn`: then leave `"beard"` out. Use `not_at` only for the small boxes where a `lock` lies.
- `lock` is a bundle of threads side by side: one eyebrow, **half a moustache**, a fringe. Use `"mirror": "x"`. Look at the head picture: a moustache lies between nose and mouth and is easy to forget.

```
{"name": "hair", "type": "yarn", "on": "head", "size": 0.06, "long": 0.3, "row": 0.085, "puff": 0.13, "not_at": [[-0.3, 0.3, 2.04, 2.6]], "material": "hair 1"},
{"name": "beard", "type": "beard", "on": "head", "size": 0.055, "edge": [1.885, 1.945, 2.03, 2.09], "tips": [1.52, 1.55, 1.66, 1.80], "round": 100, "long": 0.19, "rows": 6, "tuck": 0.5, "loose": 0.4, "puff": [0.10, 0.085, 0.05, 0.02], "material": "hair 1"},
{"name": "moustache", "type": "lock", "on": "head", "line": [[0.01, 2.01], [0.17, 2.045], [0.31, 2.045]], "fall": [0.03, -0.13], "fall_end": [0.16, -0.16], "size": 0.06, "count": 10, "overlap": 1, "puff": 0.03, "material": "hair 1", "mirror": "x"}
```

- The moustache ends just above the mouth and the beard starts just below it: the opening of the mouth stays free, and no bare skin shows between them. Give the `mouth` a `lip` of about 0.045 for that.
- If the hair stands off the head at the sides in the front picture, use `flare` (0.4) on `yarn`. If the threads in the picture are not combed, use `loose` (0.3 to 0.5).

- Hair is on the head: `"on": "head"`.

Count the threads in the picture. Thick yarn must look thick. Then look at `./kit shots NAME head 700`.

## Step 8. Clothes

Work from the inside to the outside: boots, coat, sleeves, hood or collar, scarf, hat, then buttons, pockets and stitches.

**A piece with its own picture** is already in the right place: size, height, and how far it leans. Its grid picture has the final numbers. Give the whole height of that grid as `z` and set no `tilt` and no `move`. Only if the kit said `NOT found`, or the piece is plainly wrong in `now.jpg`, set it by hand (left, right, bottom, top, read from the **dressed** grid): `./kit place NAME boot 0.11 0.57 0.05 0.60`

| Piece | Use |
|---|---|
| hat | `soft`, `"picture": "hat"`, `"layer": "clothes"`, `"on": "head"`. For wool `knit` (count the stitches you see from the front and double that), with `"rib": true` if there are grooves between the columns of stitches; for a turned-up edge `brim` (its height) |
| boot, shoe | `boot`, `"picture": "boot"`, `"on": "leg"`, `"even": false`, `"mirror": "x"`, `"hides": ["foot"]`. It has its own sole. If the toes point outward in the dressed front picture: `turn` (degrees), and `toe` for a big round toe. If its size is then wrong: `scale` |
| coat, dress, shirt | `garment` with only `z` (hem to neck, read from the dressed front grid), `"on": ["trunk"]`, `"hides": ["trunk"]` and a material. The kit finds the armpits, leaves the sleeves out and makes the neck hole. Give `x`, `skip_front` or `top` only if that went wrong |
| sleeve, trouser leg | `limb`, the same points as the arm or leg, `"grow": 0.045`, `"open": true`, `"layer": "clothes"` |
| hood, pouch | `bag`. `rim` goes round the opening: for a hood lying on the back, start beside the neck, go round behind the neck and back to the front. `bottom` is its lowest tip in the back picture. `stitched` for a line of stitches |
| scarf, belt, ribbon | `band`, with `around` for the part round the neck. The hanging end is a second `band` with `points`, `"on": "coat"`, `"seen_from": "front"` and `fringe`. **Measure `wide` in the grid.** Stripes: `"stripes": {"colours": ["scarf 1", "scarf 2"], "count": 14}`. Wool: `"knit": 5` |
| pocket, collar flap, badge | `patch` |
| buttons | `button`, with `copies` and `step` |
| stitches | `seam` |
| a thing in the hand | parts with `"layer": "held"`. If it has its own picture, the kit already put it at the hand in **T pose**, and its grid has the numbers. It moves with the arm, and if it does not touch the hand yet, the kit hangs its highest point in the palm. Give the holding hand its own `hand` part with `"curl": 0.85`. Build round things as two to four `soft` slices from that picture, one above the other, each with its own `z` and material (foot, glass, lid), then the handle as a `rope`. `x` keeps the handle out of the measuring. `held` is a layer, not a type of part |

Add about three parts, build, look, fix. Then three more. Look closely with `./kit shots NAME dressed 700`.

After every build, read the messages from the top:

| Message | What to do |
|---|---|
| `BROKEN PARTS` | Fix these first. The message says what is wrong |
| `YOUR LIST` | You wrote it in "seen" but have not built it yet, or its `"parts"` is empty |
| `MISSING in ...` | Zoom in on that place in the picture. Add the part you see or make its neighbour bigger |
| `TOO MUCH in ...` | It names the part. Make it smaller or move it |
| `COLOUR in ...` | Zoom in. Usually something lies in front there, or the colour was read in the wrong spot. The colour words are rough: trust your eyes |

The score counts every picture, so it stays low until hair and clothes are there. `./kit undo NAME` brings your best build back. The pictures do not always agree with each other. Then the dressed front picture wins. Never change a material only to raise the score.

## Step 9. All poses

```
./kit poses NAME
```

Look at `work/NAME/poses.jpg`: normal, T pose, A pose, and A pose from behind. Hands and sleeves must stay on the arms. Nothing may float, tear or poke through.

## Step 10. Let others look

1. `./kit review NAME`, then `./kit judge NAME`. The kit prints a few lines. If you can start helpers, start one new helper for each line, all at the same time, and give each exactly its line and nothing else. The cheapest model is good enough.
2. When all have answered: `./kit judged NAME`. It writes the faults down.
3. For each fault: look yourself, fix it, `./kit build NAME`, `./kit check NAME 1`, look at the picture it names. Really gone: `./kit fixed NAME 1`. After three different tries without success: `./kit leave NAME 1 "why"`.
4. When none is open: `./kit review NAME`, `./kit judge NAME`, new helpers, `./kit judged NAME`. Now two helpers compare the old and the new round without knowing which is which. The kit keeps the better one.

**At most two rounds.** Stop sooner when the kit says so. Never open or write an `answers.json` yourself, and do not tell helpers what you changed.

**If you cannot start helpers:** open every review picture, write down up to five faults (`./kit fault NAME dressed-front "what is wrong, where, and what it should be"`), fix them as above, then `./kit review NAME` and answer `./kit better NAME` or `./kit worse NAME "why"` honestly.

## Step 11. Finish

`./kit final NAME`. Then tell the user in a few plain sentences: that it is done, where the pose picture is, the score, and anything you could not build or had to guess.

---

## Mistakes other people made

- Writing `[high, low]`. It is always `[low, high]`.
- Measuring the head with the nose in it. Use `skip_side` for the heights of the nose.
- Trusting the score alone. The score cannot see that a coat covers the mouth or that a scarf looks like a lifebuoy. After every build look at the picture and ask: would a child say these two are the same figure? If not, fix that first, whatever the score says.
- Leaving test parts in the list. Take out what did not work.
- The top of a found coat includes its hood or collar. The coat itself ends at the neck.
- Forgetting the moustache, the soles or the second colour of a stripe.
- A head that is smaller than in the dressed picture. Zoom into the dressed front picture and compare its width at the cheeks with yours; correct it with `scale`, and lean it with `tilt` if the forehead slopes back in the side picture.
- Making things too thin. Measure the width of a scarf, a thread or a brow in the grid.
- Eyes that look angry by mistake: `lid_tilt` lifts the outer end. Compare the look of the face with the picture.
- Putting a hat too low, so that it covers the eyebrows. Compare the hat's lower edge in the dressed front picture.
- Modelling the arms hanging down. Always T pose.
- A comma after the last line of a list. JSON does not allow it.
