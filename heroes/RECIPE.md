# Kingfall heroes: how all eight are built

One shared builder makes every hero from six painted sheets. This replaces `hero-kit/RECIPE.md` (Ysolde v3 only), though its list of mistakes is still worth reading.

## Needs
Blender 5.3 (Cycles on Metal), ImageMagick. System `python3` has no numpy; numpy code runs inside Blender. The base body (MakeHuman/MPFB) is already on disk. No downloads. No TRELLIS.

## Run
    blender -b --factory-startup --python lib/hero.py -- <hero> [options] <views>

| Option | What it does |
|---|---|
| `spp 14 size .55 a_front a_side a_back` | Quick check, lined up to compare with sheet 5 |
| `bake fresh match 2` | Rebuild the skin and correct its colour against the painting (needed after any face, skin or light change) |
| `N 4096 ... match 3 spp 64 full threeq rear port blend` | Final quality, and saves the `.blend` |
| `turn 0 72` | Frames for a full turn |
| `bare`, `bald`, `rest` | Plain top and shorts, no hair, no pose |

Results go to `out/<hero>/`. Never bake the same hero twice at once. Two or three different heroes at once is fine on this Mac.

## Files in `lib/`
| Step | Files |
|---|---|
| Read the sheets | `ref.py`, `eyes.py` |
| Body fitted to sheet 4 (outline pulled onto the painted outline, front and side) | `bodyfit.py`, `t_body.py` |
| Face fitted to sheet 1 (lids, nose, lips, jaw), side profile from sheet 2 | `facefit.py`, `t_face.py` |
| Skin painted from the sheets, evened to one skin tone | `skin2.py` |
| Hair, brows, beards as strands | `strands.py`, `hair.py`, `styles.py` |
| Pose | `pose2.py`, `outfit.py` |
| Clothing tools | `dress.py` |
| Weapons and props from sheet 6 | `gear.py` |
| **One file per hero's outfit** | `wear_<hero>.py` |
| Lights, cameras, colour match | `stage.py` |

## Adding or changing an outfit
1. Grid sheet 5 (`grid.sh`) and read outlines in sheet pixels.
2. In `wear_<hero>.py`: `shell` or `lathe_px` makes a surface over the body, `cut` or `patch` trims it to the painted outline, `add` paints it from the sheet, `rim`, `studs`, `strap`, `buckle` add raised detail, `fur` and `rope` do what they say.
3. List in `HIDE` anything painted in front of the clothes (an arm, a braid). Use `FILL` to give the hidden part a colour when its surroundings are wrong.
4. Compare front, side, back and close-ups with the sheet.

## The easy way
`easy/INSTRUCTIONS.md` lets a small, cheap model make a new person by filling in one settings file. Use the code route below it only for capes, unusual hair, mechanical parts and animals.

## Special settings in `wear_<hero>.py`
`COPY` takes a clean piece of cloth from another place, `TILE` repeats a small clean piece, `ALT` reads a part from another view, `BACKING` puts plain cloth behind thin layers so no gaps show from the side. Always look at a full turn, not only front and back: that is where gaps show.

## Mistakes already paid for
- Sheet 5 is not drawn to the same scale as sheet 4. It is lined up joint by joint; do not go back to one scale.
- Skirts can sink into the hips. Use `lathe_px(..., gap=.013, snug=.4)`.
- Ragged hems at the sides: end the front and back outlines at the same height.
- Pale or skin-coloured patches on clothes mean the picture is being read from the wrong place: use `inset`, `side`, `HIDE` or `FILL`.
- Blonde hair turns green unless its colour has much more red than green.
- Fur must not be rooted under plates, or it grows through them.
- Delete old renders before looking at new ones.

## What the user cares about
Attractive women and muscular, handsome men. Body shape from the body art, clothes shaped around the body. Faces as close to the painting as possible. Heroes are adults, clothed, neutral.

## Not done
Display models only: no rig, no animation, not in the game, and far too heavy for real time. A game version needs a lighter mesh, hair cards, baked textures and a rig.
