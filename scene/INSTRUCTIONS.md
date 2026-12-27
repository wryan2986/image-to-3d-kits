# One picture in, a whole 3D scene out

You read the picture and write down what stands where. The kit works out the camera, the sizes and the places. Every different thing is made once and placed as often as the picture shows it. You write no 3D code. Do not edit anything in `lib/`. Stay in the folder `scene` for every `./kit` command here.

The picture must show things standing free on flat ground, seen from a little above. Things cut off by the edge or hidden for more than half are left out.

## 1. Start

`./kit new farmyard PICTURE.png`, then look at `work/farmyard/grid.jpg`. The numbers on its edges are picture points: across from the left, **down from the top**. `./kit zoom farmyard 600 300 950 720` (left top right bottom) shows a part of it larger, with the same numbers, in `zoom.jpg`. Zoom in on every thing before you write its numbers.

## 2. Fill in work/farmyard/scene.json

A finished example: `example/scene.json` with its picture `example/concept.png` beside it.

**look**: the style in a few words ("low-poly toy look, flat pastel colours").

**things**: every different kind of thing once. Two trees of the same kind are one thing.
- `what`: one line that says what it is, with its parts and colours. The picture sheets are drawn from this line.
- `size`: [wide, deep, high] in metres. Wide = across its front, deep = from front to back. Estimate from what such a thing really measures (door 2, barrel 0.9, person 1.75, cart 1.1 high).
- `round`: true if it looks the same from all sides (barrel, tree, well without roof, stone). A cactus with arms counts as round too.
- `front`: only if not round: which side you call the front ("the side with the door"). For a thing without a face take a broad side: for a flag, a sign or a fence the side from which you see its full width.
- `differ`: true if the copies have clearly different sizes (stones).
- `carve`: for things in ONE piece without gaps to look through or loose parts. The kit makes them by itself from their pictures, which is quick and looks best. `"smooth"` (barrel, pot, crate, mushroom, hat), `"rough"` (stone, bale, sack, snow heap), `"leafy"` (tree, bush), `"facets"` (stones and lumps in a low-poly picture: few flat faces). No `carve` for things with legs, posts, rails, wheels, openings or roofs: these are built from parts. Also not for trees with a bare trunk and single big leaves (palm), and not for cactuses with arms.
- `tree`: true for trees and bushes: every copy is turned a little differently.

**places**: one line for every single thing you see.
- `thing`: its name.
- `box`: [left, top, right, bottom], the smallest box around the thing in the picture, without shadow and without grass. If a part is hidden, make the box as large as the whole thing would be.
- For everything that is not round, one of these two:
  - `edge`: ["front", [x, y], [x, y]]: a side of it that you can see, and the two places where that side meets the ground, first the one more to the **left** in the picture. The side is "front", "right", "back" or "left" of the thing itself: when you stand before its front, "right" is the side at your right hand. Take the front if you can see it.
  - `arrow`: [[x, y], [x, y]]: on the ground, from the middle of the thing towards where its front points. Use this when the lower corners cannot be seen (a cart on wheels).

**ground**
- `paths`: [{"what": "sandy path", "line": [[x, y, width], ...]}]: 5 to 12 places along the middle of the path, with its width there in picture points. If it runs out of the picture, end it at the edge.
- `ends_at`: how far down (y) the ground ends and the sky begins, if you can see that. Otherwise `null`.
- `clean`: true if the picture is plain and flat-coloured (low-poly, toy, cartoon): even ground, path with a clean rim, no pebbles.
- `grass`: false if the ground is not grass (sand, snow, stone floor). `flowers`: [[x, y], ...] if there are some.
- `colour_at`: 3 to 6 places [x, y] of bare ground without shadow or path.

**sun**: [[x, y], [x, y]]: from the foot of a thing to the end of its shadow. `null` if there are no shadows.

## 3. Check

`./kit check farmyard`, then look at `work/farmyard/check.jpg`. It answers in seconds. Correct and repeat until all is right:
- Every block sits on its thing, with the same corners on the ground.
- The thick line points out of the **front** of its thing.
- The written heights make sense. `LOOK` lines say where something does not fit: mostly a wrong box, a wrong size, or left and right mixed up in `edge`.
- `CORRECTED` means the kit has moved your numbers onto the things: read scene.json again.
- Count the blocks: is anything in the picture without one?

## 4. Pictures of every thing

`./kit pictures farmyard` writes a prompt for each thing. If the user has allowed Codex to draw, `./kit pictures farmyard --draw` makes all sheets at once (about 90 s). Look at every `work/farmyard/pictures/*-sheet.png`: four views (front, right side, back, from above), the same thing as in the picture, nothing cut off. They are flat on purpose, like a plan: a crate is just a square in each view. In the right side view the front must point left. A sheet that exists is not drawn again: delete a bad one and run the same command, at most twice.

## 5. Make the things

- `./kit carve farmyard` makes all things with `carve`, 2 seconds each.
- `./kit things farmyard` lists what is still to build. For each: start one helper with "Read scene/PIECES.md and follow it for this thing: name farmyard_well, sheet ..." If you cannot start helpers, do it yourself, one after the other.

## 6. Put it together

`./kit build farmyard` (add `good` for the final quality and the file `scene.blend`). Things without a model stand there as grey blocks, so you can do this at any time. Look at `compare.jpg` (left the picture, right yours) and `views.jpg` (from other sides). Ask, thing by thing:
1. Is it there, in the right place, the right size, turned the right way?
2. Does it look like the one in the picture? If not: the thing itself needs work (PIECES.md, step 3).
3. Path, ground, sky and shadows the same?

Fix the three worst faults, build again, at most three times. `placed.json` lists the place, turn and height of every thing, for a game engine.

## 7. For a game

`./kit build farmyard good`, then `./kit export farmyard`: one file `farmyard.glb` with all things, ground and plants, surfaces baked (add `nograss` to leave the blades of grass out). To walk round in it: add a line to `viewer/list.json`, run `python3 -m http.server 8126 --bind 127.0.0.1` in the folder `scene` and open `http://localhost:8126/viewer/?farmyard`.

## Report

What you made, how many builds, what still differs, where this guide was unclear.
