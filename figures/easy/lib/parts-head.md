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
