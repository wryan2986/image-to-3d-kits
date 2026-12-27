# Parts you can use

`parts.json` is a list of these. Copy the names exactly. This page is made from the checker's own table, so it is always right.

**Numbers:** x = left/right (0 is the middle, minus is left). y = front/back (minus is the front). z = height (0 is the ground). A range is always `[smaller, bigger]`.

**Every part needs** `"name"` (your own, each one different) and `"type"`.

**Any part may also have:**
- `"copies": 5, "step": [0.35, 0, 0]` makes 5 in a row, each moved by that much in x, y, z.
- `"mirror": "x"` also makes its twin on the other side, left/right. `"mirror": "y"` makes a front/back twin. Works together with copies.

**Materials:** {{MATERIALS}}

Which one is which: `stone` cream blocks, `greystone` darker blocks, `mossstone` cut stones with moss, `rock` / `darkrock` / `mossrock` rough natural rock, `plaster` smooth wall, `wood` normal timber, `darkwood`, `oak`, `lightwood` darker to lighter wood, `blue` / `red` / `slate` roof tiles, `shingle` wooden roof tiles, `thatch` straw roof, `bronze` cannon metal, `copper` stills and pots, `...cloth` flags and banners, `...glow` lamps and fire.

**Your own materials:** these colours are only a start. Read the real ones off the picture with `./kit colour` and add them under `"materials"` (see INSTRUCTIONS.md, step 4). Then use your own names everywhere a material is asked for, also for `tiles` and `light`.
