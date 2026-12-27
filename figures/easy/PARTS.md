# Parts you can use

`parts.json` has a list of these. Copy the names exactly. This page shows one line for each part. Before you use a part for the first time, ask for its details: `./kit part soft limb eye` (as many names as you like).

**Numbers:** x = left/right (0 is the middle, minus is left in the front picture). y = front/back (minus is the front). z = height. A range is always `[smaller, bigger]`.

**Every part needs** `"name"` (your own, each one different) and `"type"`.

**Any part may also have:**
- `"mirror": "x"` makes its twin on the other side. Use it for arms, hands, legs, feet, eyes, brows, boots. Give the numbers of the side with **plus** x.
- `"copies": 3, "step": [0, 0, -0.2]` makes 3, each moved by that much in x, y, z. Good for buttons.
- `"layer"`: where it belongs. `"body"`, `"head"`, `"hair"`, `"clothes"` or `"held"`. The kit guesses it. Set `"clothes"` on a `soft` or `limb` that is worn (hat, boot, sleeve), and `"held"` on a thing in the hand.
- `"hides": ["foot"]` takes away parts that are wholly covered by this one, so that they cannot poke through.

**Materials:** `felt`, `yarn`, `wool`, `redwool`, `oilcloth` (shiny coat), `rubber`, `muddy` (rubber with flecks of dry mud: boots and soles), `thread`, `wooden`, `leather`, `plastic`, `cotton`, `skin`, `whiteball` (eyeball), `dark`, `gold`, `iron`, `copper`, `bronze`, `glass`, `yellowglow`.

**Your own materials:** the ready colours are only a start. Read the real ones from the picture with `./kit colour` and add them under `"materials"`.

**Loose fibres:** felt, yarn and wool get thin loose fibres by themselves. `"fuzz": 0` at the top level of `parts.json` (beside `"parts"`) takes them away, for smooth toys; `0.5` is half as many, `2` twice.

## Parts that stand on their own

- `soft` A rounded shape measured from the pictures: head, trunk, foot, boot, hat.
- `boot` A boot or shoe, measured like soft: give z (floor to upper edge) and x (left and right of ONE boot in the front view).
- `limb` A tube along points: arm, leg, tail, sleeve, trouser leg.
- `hand` A soft hand: palm, round fingers and a thumb, melted together.
- `blob` A ball or egg: nose, tail, pompom, paw.
- `eye` An eyeball with a pupil and eyelids.
- `mouth` An open mouth pressed into the head.
- `garment` A hollow piece of clothing round the body: coat, dress, skirt, shirt.
- `bag` An open bag: hood, pouch, sack.
- `band` A strip: scarf, belt, ribbon, strap, trim.
- `patch` A flat piece lying on something: pocket, collar flap, badge, cheek, spot.
- `seam` A line of hand stitches on something.
- `button` A round button with holes, on something.
- `yarn` Hair or a beard of thick threads.
- `beard` A full beard of thick threads, in rows that hang over each other, from under the lip to the ears.
- `lock` A bundle of threads side by side: an eyebrow, half a moustache, a fringe.
- `turned` Anything round like a vase: cauldron, still, pot, brazier, pillar, bell.
- `ring` A level hoop: iron band, gold trim around a tower.
- `rope` Rope, chain or pipe through a list of points.
- `sphere` A ball: orb, lantern light, cannonball, knob.
- `block` A plain box: crate, plinth, ledge, stone slab, band around a wall.
- `beam` A straight piece of timber (or stone) between two points: posts, rails, braces, crane arms.
- `shape` A solid of ANY outline, for things no other part can make: a carved bracket, a curved beam, a dragon head, a sign board.
