# When the clothes come as separate pictures

Read this if your picture folder has a folder called `pieces` in it. There is then no outfit sheet and no gear sheet. You need sheets 1 to 4 (face, head, hair, body) and, for each piece of clothing or gear, `NAME-front.png` and `NAME-back.png`. Only one boot or one bracer is drawn: the tool makes the other.

The tool lays the pieces on the painted body, like clothes on a paper doll. The result is the outfit sheet. After that, everything in INSTRUCTIONS.md works as written there, with the changes below.

## After step 1: put the pieces in the right place

`./kit new` makes a first guess. Look at the piece pictures in `../refs/rolf/pieces/` first, so that you know what each one is. Then look at `../people/rolf/wear.jpg`. In `person.json`, `"wear"` has one line for each piece:

```
{"piece": "boot", "on": "legs", "pair": true, "front": {"top": [215, 660], "bottom": [195, 985], "width": 80}, "back": {"top": [1160, 662], "bottom": [1140, 984], "width": 82}}
```

- `top` is where the middle of the piece's upper edge goes, `bottom` where the middle of its lower edge goes, `width` how wide the whole piece is there. The numbers are the ones on `grid-front.png` and `grid-back.png`.
- `on`: trunk, hips, arms, legs or head.
- `pair`: true for boots, bracers and gloves. Give the one on the LEFT of the picture, in the front and in the back.
- The order counts: later lines lie on top of earlier ones.
- `openings`: the tool cuts away the dark inside you see at the neck, waist or sleeve, so that the body shows there. If it cut away something it should not have, write `"openings": "keep"` and cut by hand: `"holes_front": [[[x, y], [x, y], [x, y]]]`. These numbers are pixels of the piece picture itself, not of the grid. `holes_back` works the same.

Check, in this order:

1. Is each piece at the right height? A belt at the waist or hips, a chest plate with its cups on the chest and its shoulder parts on the shoulders, boots with their soles on the ground.
2. Is it wide enough? Clothes go round the body, so the piece must reach the edge of the body or go a little past it. If skin shows beside a chest plate or a boot, make `width` bigger.
3. Do front and back fit together? The upper edge of a belt must be at the same height in both.

Change numbers, run `./kit wear rolf`, look again. Two or three rounds is usually enough. **Take your time here. Everything after this is measured on this picture.**

Things the person holds (sword, shield, bag in the hand) do not go in `"wear"`.

## Step 3: pose

If the person holds things in both hands use `"pose": "hold_both"`, in one hand `"hold_right"`.

## Step 5: parts from pieces

First make one part for each piece. It takes its outline from the piece, so you give no numbers:

```
{"name": "boots",   "type": "boots",  "piece": "boot"},
{"name": "skirt",   "type": "skirt",  "piece": "skirt", "material": "leather"},
{"name": "cuirass", "type": "fitted", "zone": "body", "piece": "breastplate", "material": "metal"},
{"name": "bracers", "type": "fitted", "zone": "arms", "piece": "bracer", "material": "metal"},
{"name": "sword",   "type": "held",   "piece": "sword",  "hand": "right", "length_cm": 90, "grip": 0.12, "points": "up"},
{"name": "shield",  "type": "held",   "piece": "shield", "hand": "left",  "length_cm": 100, "grip": 0.4, "strapped": true, "curved_cm": 4}
```

Build that. It already looks like the pictures, but flat, because everything is only painted on. **Then make it real, layer by layer.** Look at the big piece pictures and ask of each thing: does it stick out, is it a separate plate, is it fur? Read its outline from the grids with `./kit zoom` and add:

- **Shoulder plates, upper sleeves**: a chest piece only covers the trunk. What it has on the arms needs its own part: `fitted`, `"zone": "arms"`, `"outline": "pair"`, `"fit": "thick"`, with the outline of the shoulder plate in front and back. A second plate on top of the first is a `panel` on it.
- **Fur collar or cape over the shoulders**: a `fitted` part, `"zone": "body"`, `"covers_shoulder": true`, `"fit": "thick"`, `"material": "cloth"`, and then `fur` on it with the same outline. The outline must follow the fur in the picture and leave the neck free.
- **Other fur** (hem, cuffs): `fur` on the skirt or bracer part, with the outline of the furry strip.
- **Rows of plates or flaps**: a `panel` on the skirt for each row, the lowest row first, each with a bigger `raise` (0.008, 0.015, 0.022).
- **A belt that is part of a skirt**: a `panel` with the highest `raise`.
- **Metal plates on boots or bracers**: `panel` with `"material": "metal"` and a `trim`.
- **Round ornaments and buckles with a pattern**: `medallion` with `"painted": true`. It takes its pattern from the picture.
- **Raised edges**: `trim` on the part, or a `strap` along the edge.
- **Studs** that stand out: `studs`.
- **Dark cloth you see behind an open neckline**: a `fitted` part with `"fit": "tight"` before the chest plate, `"material": "leather"` or `"cloth"`.

For `held`, `points` says where the TOP of its picture goes. A sword drawn with its handle at the top hangs down with `"points": "up"`, and is raised with `"points": "down"`.

Nobody painted the sides, so the tool neither shows nor judges a side picture. `look.jpg` still shows your side view, below the painted body from the side: the body's shape should match, the clothes come on top of it. Check it yourself for holes, floating bits and skin that comes through. Write such a fault down under `front` or `back`, whichever is nearer.

If you change `"wear"` later, outlines you typed by hand do not move with it.
