# Parts you can use

`parts.json` is a list of these. Copy the names exactly. This page is made from the checker's own table, so it is always right.

**Numbers:** x = left/right (0 is the middle, minus is left). y = front/back (minus is the front). z = height (0 is the ground). A range is always `[smaller, bigger]`.

**Every part needs** `"name"` (your own, each one different) and `"type"`.

**Any part may also have:**
- `"copies": 5, "step": [0.35, 0, 0]` makes 5 in a row, each moved by that much in x, y, z.
- `"mirror": "x"` also makes its twin on the other side, left/right. `"mirror": "y"` makes a front/back twin. Works together with copies.

**Materials:** `stone`, `greystone`, `rock`, `mossstone`, `mossrock`, `darkrock`, `plaster`, `wood`, `darkwood`, `bark`, `oak`, `lightwood`, `blue`, `slate`, `red`, `gold`, `iron`, `copper`, `bronze`, `bluecloth`, `redcloth`, `cream`, `dark`, `glass`, `yellowglow`, `greenglow`, `purpleglow`, `blueglow`, `green`, `lightgreen`, `pine`, `autumn`, `pink`, `grass`, `water`, `thatch`, `shingle`, `greencloth`, `whitecloth`, `fire`, `sackcloth`, `sharpwood`

Which one is which: `stone` cream blocks, `greystone` darker blocks, `mossstone` cut stones with moss, `rock` / `darkrock` / `mossrock` rough natural rock, `plaster` smooth wall, `wood` normal timber, `darkwood`, `oak`, `lightwood` darker to lighter wood, `blue` / `red` / `slate` roof tiles, `shingle` wooden roof tiles, `thatch` straw roof, `bronze` cannon metal, `copper` stills and pots, `...cloth` flags and banners, `...glow` lamps and fire.

**Your own materials:** these colours are only a start. Read the real ones off the picture with `./kit colour` and add them under `"materials"` (see INSTRUCTIONS.md, step 4). Then use your own names everywhere a material is asked for, also for `tiles` and `light`.

## Parts that stand on their own

- `walls` A box of wall with four sides.
- `round_walls` A round tower or round base.
- `gable_roof` A roof with two slopes and a ridge.
- `cross_roof` Two house roofs crossing: use this when you see a triangle (gable) on the FRONT and also a triangle on the SIDE.
- `hip_roof` A roof sloping on all four sides.
- `cone_roof` A round pointed roof.
- `curved_roof` A roof with any side outline: bent slopes, one slope longer than the other, a round top, a broken slope.
- `lean_to` A roof with one slope.
- `panel_roof` One flat sheet of roof between any four corners.
- `battlements` A square ring of wall with teeth on top.
- `round_battlements` A round ring of wall with teeth on top.
- `arches` An open gallery you can see through: four sides of posts with round arches between them.
- `deck` A flat plank floor.
- `round_deck` A round plank floor.
- `beam` A straight piece of timber (or stone) between two points: posts, rails, braces, crane arms.
- `shape` A solid of ANY outline, for things no other part can make: a carved bracket, a curved beam, a dragon head, a sign board.
- `hull` A closed body with a slanted or stepped outline: car, truck cab, boat, plane, machine.
- `tube` A bent pipe or stem through a list of points [x, y, z]: cactus arm, bumper, handle, pipe, hose, horn, segmented palm trunk.
- `dish` A shallow round bowl that looks in any direction: antenna dish, lamp shade, shield, plate.
- `fronds` A crown of big single leaves that arch out from one point: palm, fern, banana plant, agave.
- `open_box` A box of boards that is OPEN at the top, with a floor inside: the bed of a cart, a trough, an open crate, a stall counter.
- `block` A plain box: crate, plinth, ledge, stone slab, band around a wall.
- `steps` Stairs.
- `chimney` A chimney.
- `finial` Spike for the top of a roof.
- `flag` A pole with a flying flag.
- `hanging_banner` A banner that hangs straight down from a pole sticking out sideways (from a tower, post or roof).
- `sun` The golden sun of the chapel.
- `sphere` A ball: orb, lantern light, cannonball, knob.
- `ring` A level hoop: iron band, gold trim around a tower.
- `turned` Anything round like a vase: cauldron, still, pot, brazier, pillar, bell.
- `fire` Real flames: for a campfire, a fire bowl, a torch or a forge.
- `sack` A round full sack, tied at the top.
- `barrel` A barrel standing up.
- `rope` Rope, chain or pipe through a list of points.
- `ladder` A ladder.
- `logs` A stack of round logs.
- `round_arches` An open ROUND gallery you can see through: posts in a circle with round arches between them.
- `boulder` One rock.
- `standing_stone` One tall rough rock standing on its end, narrow at the top, with moss.
- `rocks` A heap of rocks filling the box x, y, z, highest in the middle.
- `gate` A gate or double door that stands by itself in a fence: upright boards with iron straps, seen from both sides.
- `railing` A railing round a platform: posts, rails and short upright boards on all four sides.
- `stakes` A fence of pointed logs.
- `wheel` A spoked wheel.
- `cannon` A cannon on its carriage.
- `ballista` A giant crossbow on a stand.
- `trunk` A tree trunk, branch or root through a list of points.
- `leaves` One round clump of leaves.
- `pine` The green part of a pine tree.
## Parts fixed onto a wall or roof

All of these also need `"face"` (`"front"`, `"back"`, `"left"` or `"right"`) and `"on"` (the name of the wall or roof they sit on). The first number of `at` is **x** on the front and back, and **y** on the left and right.

- `door` A plank door.
- `window` A window.
- `banner` A hanging banner.
- `medallion` A round stone ring in the wall with a glowing or gold sign in it.
- `lantern` A lamp hanging from a small arm on a wall.
- `emblem` A sign on a wall or roof.
- `cutout` A flat shape of ANY outline lying on a wall or roof: a crest, a letter, a carved board, a shutter.
- `face_beam` A timber lying flat on a wall: half-timbering, trim, rails.
- `awning` A striped cloth shade over a door or stall.