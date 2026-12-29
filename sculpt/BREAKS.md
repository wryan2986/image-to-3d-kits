# Where the kit breaks, and the part that answers it

How this kit grows: build something in a new style, look at it large from the front, the side and turned. Where it breaks, add ONE part for that break. Then build the older test figures again: a new part may not make them worse.

**When Haiku struggles with a figure:** let Opus build the same figure in a copy of the kit (`sculpt_opus`). Everything Opus had to make by hand in `extra.py` is a part the kit lacks: Opus turns it into a kit part as it goes. Test that part on the older figures, then give Haiku the improved kit and the same figure again, from the pictures only.

"Works" means: seen large, from the side and turned, on a finished model. Until then a part is "being tried".

| What broke | Seen on | The part | State |
|---|---|---|---|
| Flat eyes, no lids or sockets, doubled nose on a realistic person | bronze captain | parts.txt: face `human man` (or `human woman`), eyes `eyeballs`, nose, lips, ears and neck `grown paint on face` | works on one head (work/captain3_head); eye corners being finished; a woman not tried yet |
| Eyes, lids and sockets for faces that are not realistic (orc, anime, cartoon) | orc, chef | kind `lidded` (lib/lids.py): round balls, sockets, lids with the picture's lid line and the fold above | works on the chef and the orc; not tried on anime |
| Front and side picture both paint a whole nose | captain, orc, chef | one picture owns each face part; `snout` makes the nose narrow at its tip | works on the orc and the chef: calm skin is blended over a wide band, a ball of a nose is recognised and built round. Captain not looked at again |
| Nobody notices a doubled part | captain, orc | the `DOUBLE` line in the build report | works: with `one_owner` false it catches the old noses of orc and captain, with it on it is silent |
| Leaning arms end in a flat shelf, or float free of sleeve and hand | mole, chef, captain | `limb()`: built along the arm, from the sleeve to the hand (never across it), and running on into both | works on all four |
| Body steps back under the chin | mole | the trunk goes on straight up inside the head | does NOT work yet: the ledge is still there |
| Face pasted on another face, from the side | captain, mole | faces bent to the depths both pictures show | works on four heads |
| Eyeballs flat from the side | mole | eyeballs seen round in both pictures are `solid` | works |
| Soles stick out like slabs | captain, orc | `sole()`: the sole follows the boot above it | works |
| A thing seen in the front and in the side picture is built twice: leaf on the bracer, claws | captain, mole | none yet: keep only the picture that shows it broadest | open |
| A leg or arm meets the body with a ragged shelf | mole | `join_to()`: two pieces with the same `like` flow into each other | works |
| A leaning hat is torn into slices | chef | kind `turned` (lib/depth.py) | works on one hat |
| A hole through the neck behind a beard | orc | what is covered in the side picture goes on as far forward as it is seen lower down | works |
| Clean shapes torn when pieces are sorted in front of each other | all | the push eases off (`ease` in lib/order.py); layers sink at most a third of their thickness | much better; a waistband on a breastplate still tears (captain), so does a rolled cuff (chef) |
| A thin ring or buckle frame breaks into bits | orc, captain | lib/loops.py: the closed loop is worked out from the bits seen, also from two halves beside a strap | works |
| A layer has square holes | captain | its edge is asked at its own surface (`face` in lib/make.py) | works; small gaps left under an arm |
| A layer frays where an arm hides it from the side | captain | `beside`: a hidden place has no say | works |
| A raised or held-out arm or hand is empty | gingerbread pirate, paper wizard, junk robot | `other`, `lone`, `arm_of` in lib/depth.py | first version |
| The head sheet cuts off a beard, a brim, handles | wizard, robot | `./headsheet` measures the size itself | works on paper, to be tested |
| The collar stands before the chin | chef | `give` in lib/order.py | to be looked at |
| Wires, pipes, handles, spouts | junk robot | in work: `rod`, `cage` | open |
| A READY after a step that failed | chef | `./build` stops at once and says FAILED | works |
| Nobody sees torn shapes under the paint | all | `./kit clay NAME`: bare shapes, one colour each | works |
| Glasses painted on
| Whiskers and quills stuck to the skin | mole | thin free-standing rods | works |
| Ears doubled or blocky | orc | ears as single leaves | works |
| Anime face: knob nose, flat chin, smudged skin, lashes painted on | animeknight | `anime`, `animeeyes`, `lashes`, `animebrows`, `animeears`, `animehair` | faces work on three heads (knight, chibi baker, sharp man); hair is good in front, rougher at the seam between side and back |
| Handles, spouts and wire arms torn, doubled or missing; a whisk like a balloon; round lids twisted when turned | junkbot | `rod`, `cage`, `disc`, `ball`, `coil`, `pot` (lib/rods.py) | works |
| Green left between thin wires | junkbot | `gap()` in lib/pics.py clears small gaps that have the background colour | works |
| `./headsheet` with a new width drew nothing and did not say so | junkbot | it says so now | works |
| Green eyes cut out with the green background | chibi baker | `keyed()` in lib/pics.py keeps green that is enclosed and not the background colour | works |
| Ponytail, bun: torn flat sheets | animeknight | `locks on X` (lib/locks.py): one closed body of ovals with single pointed locks on it | works; the body is smoother than the drawing |
| Hair ribbon and leaves float or end in the air | animeknight, animescholar_head | `ribbon on X`, `ornament on X`; the hidden end of a ribbon leans in under the hair | attached from all sides; on a whole figure the ribbon is one ragged band without its two tails, the leaves lose their single tips |
| Coat skirt and collar as solid blocks | animeknight | `open`, `lining on X`; the skirt is one wall with three clean lines (`openskirt` in lib/cloth.py) | works; from the side the hem rises too fast behind its front corner, because front and side picture disagree |
| Wide sleeves as solid blocks, ragged hems, trims and cuffs | paperwizard, animeknight | `bell`, `trim N on X` (lib/cloth.py) | works on both |
| A layer (armour, bands) torn under the arm | bronze captain | `wrap` in lib/make.py asks the front picture a little further in where the side picture sees nothing | better; the paint there is still blotchy |
| Hat brim with a wave at its front lip, gap under the crown | paperwizard | `brim`, `standing` in lib/cloth.py, used by `turned` by itself | works on one hat |
| Two legs become one when cloth hangs behind them | animeknight | `legs` in lib/pmap.py looks for the gap in the trousers, not in the background | works |
| Long beard and hanging hair ragged, crumbs, holes, neck shows through | paperwizard_head | `strands on X` (lib/hairlocks.py): a closed smooth body, every point of the outline a lock of its own, repeated round the head | works; rear locks stand a little finer than in the picture |
| Wavy hair a smooth block with flat cut sides | bronzecaptain_head | `strands on X`: the light and dark of the pictures become ridges (`relief`), curls at the rim stay | works from all sides |
| Green left inside loops of hair | bronzecaptain_head | `loop()` in lib/pics.py | works; an old head needs its pictures cut out again |
| Sideburns missing in the side view | bronzecaptain_head | `wrap` in lib/make.py: on the side of a head the side picture counts | works |
| Rim of the drawn hair a smooth cap, single strands lost | animeman_head, chibi_head | rim leaves, single locks and side locks in lib/anime.py | works on the man; small tabs at the corners of the hairline; the chibi's lower rim is torn and has slits at the back |

Test figures to build again after every new part: captain, chef, mole, orc. Then the knight, Wick, the robot and the drummer.

Other specialists beside this kit: `../creatures` (animals), `../scene` (places), `../environment` (things and buildings).
| Icing, sash and body of a flat cookie torn at the sides; arms like tubes | gingerpirate | `cutout`: one flat body with a rounded rim | works |
| Printed stars doubled where the front and the side picture meet | paperwizard | `paint on X` is printed into X's own colour, every star from ONE picture (stamps in lib/pictures_on.py) | new |
| The hanging end of a sash torn where the skirt under it ends | animeknight | `hang on X`: a free curved sheet | new |
| New head pictures, old colour maps: a face on the hat | paperwizard | `./map` draws a map again when its picture is a new one | works |
| Lines of the body drawn over the head in the map | gingerpirate | `heads()` in lib/pmap.py gives them back to the head | works |
| A staff or cane drawn into the head picture; the side head drawn from the front | gingerpirate | wording in `headsheet`; WRONG message when a head picture does not fit | works |
| A bust turns into one flat shelf | jellyfish queen | `round bust` (lib/bust.py): two forms, a dip between them, the ribs and waist drawn in below | works painted, front and side |
| Strings of pearls become a ribbed band | jellyfish queen | `beads on X` (lib/beads.py): equal balls threaded along the line on the map | works for belt strings; a faint necklace still breaks up |
| A long hanging sleeve is torn into strips | jellyfish queen | `droop` (lib/depth.py): one sheet from the shoulder to the raised hand | works |
| Under a hat one looks into there is no skull, or the brow is pushed out | jellyfish queen | the skull is an egg inside the hat; the seen face keeps its own profile and its own jaw edge | works on one head |
| Loose tentacles hang before the face | jellyfish queen | a strand that the front AND the back picture show hangs beside the figure (lib/rods.py) | works in clay |
| An arm sticks out through its shield | balloon knight | `limb()`: an arm hidden by a wide flat thing lies behind it | being tried |
| Balloons that touch become one lump | balloon knight | `balloon N on X`: cut along the dark creases into N | works for petals round a body; NOT for a plume of long bent ones |
| A body is built with an old head | jellyfish queen | `./build` makes the head again when it is older than its list, map or the kit | works |
| Mouth and chin crushed in when the head is set on the body, so the nose sticks out like a beak | jellyfish queen | `tuck` in lib/order.py leaves alone what the picture shows as head | works in clay |
| The big pearl of a string falls through the gap and lands behind the neck | jellyfish queen | `ball on X`: a ball on a string of beads also rests on what the string lies on | works in clay |
| A sleeve pokes out through the cape above it | jellyfish queen | a sleeve under a `bell` ends a little above where it is last seen (`peel`) | being tried |
| A cape or collar that is open in front came out closed and hid the chest | jellyfish queen | `open_front` in lib/cloth.py: a `bell on X,Y` is cut away in front wherever the front map sees X or Y | works |
| Every look cost 4 to 6 minutes | all | quick look by default (coarser net, fewer light samples), `--body`, `--fine` for the end | works |
| Ruffles that run over a whole skirt (`paint on skirt`) wiped out to a blur from the side | jellyfish queen | `stamps()` in lib/pictures_on.py: large prints stay in every picture, only small ones (stars, letters) are taken from one | works |
| Loose beads beside a string, and strings that stop at the side | jellyfish queen | lib/beads.py: no bead where the front or back picture shows cloth; ends that point at each other are joined | works, small gaps left |
| One wrong border in a map, but drawing it again spoils the rest | jellyfish queen | `ONLY=item,item REDO=front ./map NAME` (lib/mapmix.py) | works |
| Sleeve as wide as the scarf that hides it; build stops with "index out of bounds"; glove cuffs too thin; heels too low; stray skin dots stretch an arm | sky courier | `peel()` in lib/pmap.py (the other arm, mirrored, shows how wide), lib/order.py (wider grid), `sleeve()` in lib/hands.py (the glove's own rim), `heel()` for soles | works |
| Strap across the chest wavy and torn | sky courier | the word `strap`: `raised .014 strap on jacket,belt` (`straps()` in lib/rods.py) | works; ends where the picture hides it |
| Pieces made by hand were moved by the sorting | sky courier | what extra.py adds or changes stays in place (`generated()`, `piece()`, `remove()` in lib/words.py) | works |
| Skin comes out through the sleeve at the elbow | bronze captain | `limb()` in lib/depth.py: the forearm runs into the middle of the sleeve | works |
| Coat open over a shirt: shreds, no front edges, a shelf at the waist | desert guide | `round coat` (`coat_edges()` in lib/rods.py), `openskirt()` in lib/cloth.py starts at the waist it is seen at | works |
| Scarf over the shoulder and sash torn | desert guide | the word `drape` (`wrap()` in lib/make.py) | works |
| Strap dives in under a sash, has gaps | desert guide | `strap` in lib/make.py is pulled tight over steps and is not cut to the map | works |
| Ragged pale patches where the neck of the head meets an open chest | desert guide | the trunk takes the picture's own neck as its paint up there (lib/pmap.py) | works |
| Shadow of a dropped thing stays in the paint | desert guide | `label()` in lib/pictures_on.py leaves its surroundings out | works |
| Build stops with an index error and names no piece | desert guide | the piece is named and left out, the rest is built | works |
| Only runs on a Mac | Windows user | lib/env.sh, scripts in bash, finder/ in place of Apple Vision | scripts tried on a Mac with bash; finder/ and Windows itself not tried yet |
| Turban cut straight over the forehead, not in an arch; `ring` earrings in fragments; `turned` lantern painted double from the side | desert guide | by hand in extra.py | open |
