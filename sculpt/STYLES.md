# Which parts for this picture?

Look at the picture and answer A, B and C. In each table **start at the top and stop at the first row that fits.** Then write down the lines of D, and only then begin to build.

A picture that shows the same thing from three sides is one thing. A picture of a head alone counts as a figure.

## A. What kind of thing is it?

| Look for | It is | Go to |
|---|---|---|
| a place: ground with several things standing on it | a scene | `../scene/INSTRUCTIONS.md` |
| stands upright on two legs like a person (also a mole, a robot or a monster, with or without clothes), or a head alone | a figure | question B |
| a living body on four or more legs, or a bird, snake, spider or fish (also a dragon or a monster, also of paper or low poly) | an animal | `../creatures/PICTURES.md` |
| something that turns or drives: wheels, sails, a mill | a machine | `../environment/easy/INSTRUCTIONS.md`; its moving parts as things of their own |
| a figure put together from things (a robot of kitchen tools, a scarecrow of sticks) | a figure | question B, row 4. Bodies: `pot`; handles, spouts, wire arms, sticks: `rod`; whisk: `cage`; round lids and buttons: `disc` with `ball` (SCULPT.md, table of kinds) |
| a house, a tree, a rock, a crate | a thing | `../scene/PIECES.md` |

## B. A figure: which style?

| Look for | Style | What is different |
|---|---|---|
| 1. made of cubes, bricks or blocks | blocks | no parts list: written with the word `blocks` (PIECES.md, example `examples/voxelrobot/make.py`) |
| 2. flat facets with sharp edges between them: low poly, or folded paper | facets | `like`: plain. Few items, each a clear shape. Do not list wrinkles or folds as items |
| 3. thin dark ink lines round eyes, face and hair, skin in ONE flat colour or with a shadow as sharp as cut paper | drawn (anime) | head as its own figure with the seven lines of `anime` (SCULPT.md, "Which face?") |
| 3b. a child's drawing, a doodle, a comic with ONE THICK black outline round everything, simple shapes, dots or scribbles for eyes. **A stained glass figure with black lead lines counts too** (`like`: glass) | doodle | a line `inked .02` in the list of the head and `inked .009` in that of the body; head as its own figure: face `round 900`, and eyes, mouth and nose each `paint on face` (SCULPT.md, "Thick outlines"). NOT anime |
| 4a. a STATUE or wax figure: one material all over, but the face is that of a real human being with real proportions | statue | the head as in style 5 (`human man` or `human woman`, `eyeballs`), and every line gets the material: wax, plain (marble), iron or gloss (bronze) |
| 4. the SKIN itself is felt, wool, clay, wood, tin, wax, glass, knitted wool, balloon or food | toy or made of a material | `like`: the material: felt, knit, gloss (balloons), cotton, clay (finger marks), smoothclay, gloss (glazed), wood, cork, tin, paper, wax, glass, iron, plain (food). Is it CUT OUT of a sheet: a gingerbread man, a paper doll, a tin sign? It counts as cut out even when the sheet is thick in the side picture: look at its front and back, they are flat faces with a rim. Then body and arms are one item of the kind `cutout`, and so is the face |
| 5. a human being with the shape of a real one: small head (the body is 7 to 8 heads high), real nose, small eyes, shaded skin. **Also when clothes and armour look painted** | realistic | head as its own figure with `human man` or `human woman`; bare hands and tight gloves `human hand` |
| 6. an orc, elf, dwarf, demon or hero with a heavy, exaggerated body, brush strokes, painted light edges on metal | painted fantasy | `like`: painted, hairpaint, leather, iron, cloth |
| 7. everything else with smooth soft skin: big head, big round nose or big eyes, as in a cinema cartoon | cartoon | `like`: skin, cotton, cloth, gloss |

Style 5 is about people. A person whose face is hidden (diver, knight with a closed helmet) is style 5 too, but skip the `human` lines.

## C. The face and the eyes

Enlarge the face first (crop the picture). Too small to see? Do not guess: make the head picture (`./headsheet`), then decide. Orcs, elves and cartoon people nearly always have lids.

| Look for | Face line | Eye line |
|---|---|---|
| no face: a helmet, a mask, a screen | `solid` for a box or a mask with corners, `round` for a round helmet. A visor that sticks out: `grown solid on helmet`, the slits `paint on helmet`. A crest or plume: `board .16 on helmet` | none, or for lights and a lit screen: `flat .008 front on face`, like gloss |
| style 3 | `anime` | `animeeyes on face` and `lashes on face` |
| style 5 and 4a | `human man` or `human woman` | `eyeballs`, open or closed eyes alike. If they are closed, the text after the last bar says: only the thin curved line where the lids meet, with the lashes |
| the white AND the iris can be seen, and the eye sits between lids (felt or clay lids too) | `round`; a nose that sticks out: `grown solid on face` | `lidded on face` |
| dark beads or buttons that stick out, also behind glasses | `round` | `solid on face` |
| dots or lines painted on a flat face | `round` | `flat .008 front on face` |

The head gets a sheet of its own whenever it has eyes with an iris, or hair.

## D. Write this down first

    style: (the number, and the thing you saw that decided it)
    face:  (the face line and the eye line)
    hard:  (the two things in this picture that will be hardest to build: thin, hanging, hidden, see-through)

See-through things (glass, water, jelly) come out solid: tell the user before you start. If two rows fit equally well, take the upper one and say so.
