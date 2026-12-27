# How to build a building from its picture sheet

You do not write any 3D code. You fill in one file, `parts.json`. The tool builds it, measures it against the pictures and tells you what is wrong. You fix that and run it again.

**Do the steps in order. Do not skip any.** Do not edit anything in `lib/`.

Stay in this folder (`environment/easy`) for every command.

---

## Step 1. Start

```
./kit new cottage ../sheets/cottage-sheet.png
```

Use the building's short name everywhere (`cottage`, `barracks_1`, ...). The tool cuts the sheet into four views and puts numbers on them.

Then **look at all four pictures** with the Read tool:

- `work/cottage/grid-front.png`
- `work/cottage/grid-side.png` (the right side)
- `work/cottage/grid-back.png`
- `work/cottage/grid-top.png` (from above)

**If there is a second sheet** (`cottage-sheet2.png`: the left side and two corners), add it now, then look at `grid-left.png`, `corner_front.png` and `corner_back.png` too:

```
./kit extra cottage ../sheets/cottage-sheet2.png
```

Smoke and fire glow are not part of the building. Leave them out.

If there is an old painting in `../refs/cottage.png`, look at that too.

**Two checks:**
1. In `grid-side.png` the FRONT of the building must be on the LEFT. If the front is on the right: `./kit flip cottage side`. Find something that is only on the front (a door step, a banner, a lamp). If the side looks the same both ways, do NOT flip
2. In `grid-top.png` the front must be at the BOTTOM. If it is at the top: `./kit flip cottage top`

If the tool prints `STOP`, do what it says. If it says the top view is tilted, take every y number from the side view.

The four pictures are drawn by an artist and do not always agree. When they disagree, the front view wins, then the side view. That is not a fault of your model: do not write it down, or close it with `./kit leave cottage 1 "pictures disagree: the flag"`. If there is no picture of the LEFT side, never leave it bare: build the same beams, windows and corner posts there as on the right side (`"face": "left"`), unless the front picture shows something else.

## Step 2. Learn to read the numbers

The numbers on the edges are the same numbers you write in `parts.json`.

| Picture | Across | Up |
|---|---|---|
| front | x (minus is left) | z (height) |
| side | y (minus is the front) | z |
| back | x, **running backwards**: minus is on the right | z |
| left | y, **running backwards**: minus (the front) is on the right | z |
| top | x | y (minus is the front) |

Bright lines are every 0.5. Faint lines are every 0.1. Red lines are 0.

To read small things exactly, zoom in, then look at `work/cottage/zoom.png`:

```
./kit zoom cottage front -0.6 0.6 0 1.2
```

The four numbers are left, right, bottom, top. **Zoom in on every door, window and banner before you write its numbers.** Do not guess.

## Step 3. Write down everything you see

Open `work/cottage/parts.json`. `"seen"` already has a line for each kind of thing. Look at the front, the side, the back and the top. Replace every `"?"` with how many there are. Write `0` if there is none. Do not delete lines. Make `"thing"` more exact, and split a line in two when it helps:

```
{"thing": "windows with crossed bars, front", "count": 2, "parts": []}
```

**Now decide what kind of roof it is.** This matters more than anything else. Ask in this order:

1. Look at the FRONT picture. Is there a small triangle of wall, narrower than the house, with roof tiles going on above or beside it? Then the house has a **porch**: whatever main roof you choose, also give it `porch_x` and `porch_z`. Read them off the front grid: the left and right tips of the small triangle's roof edge, and its bottom and its point.
2. Now forget the small triangle and choose the main roof. Look for triangles (gables) under the roof:

| Triangle in the front picture? | Triangle in the side picture? | Use |
|---|---|---|
| no | yes | `gable_roof` with `"ridge": "x"` |
| yes | no | `gable_roof` with `"ridge": "y"` |
| yes, as wide as the house | yes | `cross_roof` |
| no | no, it slopes in on all sides | `hip_roof` |
| only a small one over the door, and the roof's outline slopes in at both ends | no | `hip_roof` with `ridge_length`, and `porch_x`, `porch_z` for the small triangle |
| only a small one over the door, and the outline goes straight up at both ends | yes | `gable_roof`, `"ridge": "x"`, and `porch_x`, `porch_z` for the small triangle |
| round | round | `cone_roof` |

These roofs have straight slopes. **Is the outline of the roof bent, rounded, or longer on one side?** Then use `curved_roof` and read 5 to 9 points along its outline. Round roofs that are not a plain point (domes, onions, bells) are `cone_roof` with a `profile`.

Never build a roof out of a `block`.

## Step 4. Build the big shapes first

Read `PARTS.md` now. It has one short line for each part. **Before you use a part for the first time, ask for its details:** `./kit part stakes gate fire` (as many names as you like). Do not build by hand what is already a part: a fence, gate, railing, ladder, fire, barrel, sack or banner is one line. Also look at `example/parts.json`. It is a finished tower.

Replace the starter part. Add **only** the walls, base, big floors and roofs. One line per part. Then:

```
./kit build cottage
```

Look at `work/cottage/compare.png` and `work/cottage/difference.png`. Red is missing, blue sticks out. Fix the big shapes until the outline match is about 85% in every view. Then go on.

**Choose materials by what they are, never by the score.** Is it cut stone, rough rock, smooth wall, wood, metal, cloth, tiles, straw? `PARTS.md` lists ready ones. Changing a material only to raise the number is cheating, and the last check will catch it.

**Take the colours from the picture.** The ready materials will often be the wrong colour, because every game looks different. For each big material (walls, base, roof, timber), read a clean spot that shows only that:

```
./kit colour cottage front -0.9 -0.5 0.9 1.3
```

The numbers are left, right, bottom, top. The tool prints the colours and a `"materials"` line to paste into `parts.json`, above `"seen"`. Set `"like"` to the ready material with the same surface. Then use your own name anywhere a material is asked for:

```
{
 "style": "painted",
 "materials": {
  "warm tiles": {"like": "red", "colours": ["#924526", "#A9532F", "#BD5F35"]},
  "base stone": {"like": "stone", "colours": ["#A89A82", "#BBAE96", "#978A74"]}
 },
 "seen": [ ... ],
```

`"style"`: `"painted"` gives grain, wear and a little moss. `"clean"` is for simple, smooth, toy-like or cartoon pictures: plain colours, nothing rough. Look at the picture and pick one.

**Size of tiles and stones matters for the look.** Count the rows of tiles or stones in the picture. If the picture has big chunky ones, use `"tile_size": 2` or `"stone_size": 1.8`. For a smooth roof with no tiles, `"tile_size": 0`.

**The painter looks down on the building a little.** So things at the far side sit a bit higher in the picture than they really are. A fence is the same height all the way round, even if its far side looks taller. Read heights from the part of a thing that is nearest to you. The tool knows about this when it compares.

How to read a big shape: find its left and right edge in the front picture (x), its front and back edge in the side picture (y), and its bottom and top (z).

## Step 5. Add the details

Add about five parts, build, look, fix. Then five more. Go down your `"seen"` list and put the part names in each line's `"parts"`.

Order: posts and beams, doors, windows, trim and chimneys, banners and flags, loose things on the ground.

After every build, read the tool's messages from the top:

| Message | What to do |
|---|---|
| `BROKEN PARTS` | Fix these first. The message says what is wrong |
| `YOUR LIST` | You wrote it in "seen" but have not built it yet |
| `SIZE` | The whole model is too big or small. Find the part that sticks out furthest |
| `MISSING in FRONT` | Zoom in on that place in the picture. Add the part you see, or make its neighbour bigger |
| `TOO MUCH in FRONT` | It names the part. Make it smaller or move it |
| `COLOUR in FRONT` | Zoom in there. Usually a door, beam or banner is missing, or the material is wrong |
| `WORSE than your best` | Undo your last change, or run `./kit undo cottage` |

Small leftover differences are normal. Paintings are never perfectly even.

## Step 6. Look, write it down, fix it, look again

Numbers cannot see everything. Your eyes can. Do this loop when the numbers are good, or when 8 builds have not made them good. There are at most 4 rounds. The first look does not count: a round is finished when you have answered better or worse.

**If you can start helpers, let them do the looking.** They did not build it, so they see more, and it costs very little.

- `./kit review cottage`, then `./kit judge cottage`. The kit prints a few lines. Start one new helper for each line, all at the same time, and give each exactly its line and nothing else. The cheapest model is good enough.
- When all have answered: `./kit judged cottage`. It writes the faults down for you. Fix them as in steps 3 to 5 below.
- Then `./kit review cottage`, `./kit judge cottage`, helpers, `./kit judged cottage`. Now two helpers compare your best round with the new one without knowing which is which. Only if both take the new one it stays. If they do not agree, there is no clear gain: the best round comes back and you finish.
- Do not argue with the answer, do not tell helpers what you changed, and never open or write an `answers.json` yourself.

If you cannot start helpers, do it with your own eyes:

1. `./kit review cottage` makes big pictures, the painting on the left and yours on the right. Open **every one** and compare from top to bottom.
2. Write down each thing that is wrong, worst first, at most five: `./kit fault cottage front "the gallery is a solid wall, but the picture has open arches"`. Say what, where, and what it should be. Write it down even if you do not know yet how to fix it.
3. Fix the first one. `./kit build cottage`.
4. `./kit check cottage 1` shows the painting, before, and now, side by side. Look. Really gone: `./kit fixed cottage 1`. Not gone: change something else and check again.
5. Do the same for **all** the other faults in this same round. Do not stop after the first one. Try every fault at least once. If three different tries did not help: `./kit leave cottage 1 "why it cannot be done"`. If you searched the parts list and nothing there can make it: `./kit leave cottage 1 "no part: a round window"`. That is useful to the user, so say exactly what is missing.
6. `./kit review cottage` again. That is the next round. **The tool first shows your best round beside this one.** Go through every view. Can you name something that got worse? Then `./kit worse cottage "the door is gone"`: the best round comes back. If most of it is better but one or two pieces are worse, bring only those back: `./kit putback cottage boulder_1 boulder_2`, then build and review again. This costs no round. If you cannot name anything, `./kit better cottage`. Before you answer, also look at `changed.jpg`: the places that changed most, close up. If you worded a fault badly, change the words: `./kit refault cottage 1 "better words"`. Look at the pictures for this, not at the score: a difference under 1 point means nothing.
7. When a review finds nothing more: `./kit clean cottage`.

A fault you can see is more important than the score. If a real fix lowers the score by a point, keep the fix.

If you can start a helper, let the helper do 1 and 2 and the better-or-worse answer. Someone who did not build it sees more. Tell it only the name and "do steps 1 and 2 of the loop in INSTRUCTIONS.md".

**Then compare all your rounds one last time:** `./kit pick cottage`. It shows them in mixed order, without numbers. The last round is not always the best one. Choose the one that looks most like the painting (`./kit pick cottage B`). If you can start a helper, let the helper choose.

Then answer the six questions the tool shows, honestly, and finish: `./kit final cottage yes yes yes yes yes yes`

This makes the good pictures in `../out/cottage/`. **Look at `cottage-final.jpg`.** If something is wrong, go back to step 5.

**Do not hand it back half done.** You decide about materials, roofs and small things yourself: choose what looks closest and go on. Never stop to ask because two pictures disagree. Go on until the tool says the numbers are good and you can say yes to the six questions, or until the limit below.

**When to stop:** after the 4th round, or when a review is clean. If the numbers still have not passed then, use `--anyway` as below and say so. A good building usually takes 8 to 15 builds. Do not stop early. After 14 builds, or after 9 if the last 5 did not help, you may run `./kit undo cottage`, then `./kit pick cottage` if the tool asks for it, and then `./kit final cottage --anyway`.

## Step 7. Report

Tell the user, in a few plain sentences:
- which building is done, and show `out/cottage/cottage-final.jpg`
- whether it passed, with the four outline numbers
- anything you could not build or had to guess

Never say it passed if it did not.

---

## Common shapes

**Stone tower that gets narrower:** two or three `walls`, one on top of the other, each with a `top_inset`. Make each new bottom as wide as the last top.

**Half-timbered house:** `walls` with `"material": "plaster"`, then `face_beam` lines on it: one at each corner, one along the top and bottom, then the slanted ones. Use `darkwood`.

**House roof:** see the table in step 3. x and y are the outer edges of the *roof*, not the wall. `gable` fills in the triangle ends.

**A gap you can walk or see through:** build the walls in pieces around it: one `walls` left of the gap, one right of it, and a `block` or `beam` across the top.

**A separate porch roof:** a small `gable_roof`. Its y range must reach back INTO the big roof, as far as the big roof's ridge, or it will look cut off.

**Open platform on posts:** four `beam` parts (use `copies` and `mirror`), then a `deck`, then a `railing`.

**A small roof that slopes two ways at once:** `panel_roof`, with its four corners.

**A roof with corners that turn up:** `hip_roof` with `flare` and `corner_lift`. Its ribs are `trim`, made thicker with `trim_size`.

**Round tower:** `round_walls`, `round_battlements` or `cone_roof`.

**A sign, crest, letter or carved board on a wall:** `cutout`, with the outline read point by point from a zoomed picture.

**A carved bracket, a curved beam, a figurehead, any odd solid:** `shape`, the same way.

**Anything else not in PARTS.md:** make it from `shape`, `turned`, `block`, `beam` and `sphere`. Say so in your report.

## Several pieces side by side in every view (the palisade)

```
./kit new x ../sheets/palisade-sheet.png --pieces palisade_wall,palisade_corner,palisade_gate
```

Give the names from left to right. Each becomes its own small job with four views.

## Six trees or rocks on one sheet

```
./kit new x ../sheets/trees-sheet.png --objects oak_1,oak_2,oak_3,pine_1,pine_2,bush_1
```

For the rocks: `../sheets/rocks-sheet.png --objects boulder_1,boulder_2,boulder_3,rock_tall,rock_flat,rock_pile`. Give six names, in reading order. Each becomes its own small job with only a front view. Do steps 2 to 7 for each one. Trees: `trunk` first, then thick branches, then 12 to 20 `leaves` that overlap so no sky shows between them where the picture has none, or `pine`. Give branches `r` that gets thin at the end. Put some leaves in front of and behind the branches (different y). Rocks: `boulder` and `rocks`, in `rock`, `mossrock` or `darkrock`. Make each about as deep as it is wide. For these, 3 lines in `"seen"` are fine if that is all there is.

## Mistakes other people made

- Writing `[high, low]`. It is always `[low, high]`.
- Forgetting that the back picture is backwards. A window on the **right** of the back picture has a **minus** x.
- Making the wall as wide as the roof. Roofs hang over. Read the wall's edges below the roof.
- Putting a window on a wall that is not behind it. `"on"` must name the part it touches.
- Hanging a banner on a roof. If a banner sits higher than the wall, its numbers are wrong: zoom in and read them again.
- Calling a round shield or a patch of paint a window.
- Changing ten things at once. Then you cannot tell what helped.
- A comma after the last line of a list. JSON does not allow it.
