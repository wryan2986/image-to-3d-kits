# Build one thing for a scene

You build ONE thing from its picture sheet, with the building kit. Then you stop. Work in the folder `environment/easy`. Do not edit anything in `lib/`.

1. Read `INSTRUCTIONS.md` there. Do its steps 1 to 5. Skip step 6 (rounds and helpers) and the end of step 7.
2. Your thing may be no building: a cart, a barrel, a tree, a bale. The steps are the same. Read the shapes off the four views, take the colours from the picture with `./kit colour`, use the part made for it (`./kit part barrel wheel boulder pine leaves trunk beam shape turned`).
   - **Size of roof tiles:** count the rows of tiles on one slope in the picture. `tile_size` = length of the slope / number of rows / 0.14. Stylized pictures usually need 2 to 3.
   - **Size of stones:** measure one stone in the picture. `stone_size` = its height / 0.17.
   - Shutters, small slanted panes and dark glass are options of `window`; tyre, rim and hub are options of `wheel`.
   - A cart bed, trough or open crate is `open_box`. `walls` and `block` are closed on top. Look at the top picture: do you see the inside?
   - Cars and machines: `hull` for the body, `cutout` on it for slanted windows, `wheel` with `disc`, `dish`, `tube` for bumpers and handles. Palm: `tube` with bulges and `fronds`. Cactus: `tube` with 8 sides. Low-poly pictures: `sides` 6 to 10.
   - Do not worry about the size in metres: build in the numbers of your grid, the scene sets the size.
   - Windows and `face_beam` can also sit in the triangle of a `gable_roof`: `"on"` then names the roof.
   - The back picture counts too: beams, windows and boards that you see there must be there.
   - When two views disagree about a loose detail (four poles in the side view, two from above), count it in the view that shows it best.
   - Give `./kit new` the full path of the sheet; the `../sheets/` in INSTRUCTIONS.md is only an example.
   - `count` in `seen` is the number of parts you build, not of leaves or stones: a crown of 8 leaves made with one `fronds` is 1.
   - Keep every line the starter file put into `seen`. What is not in the picture gets count 0. Mirrored parts count under one name.
   - Example palm: `{"type": "tube", "points": [[0,0,0],[0.05,0,1.6],[0.15,0,3.2]], "r": [0.34,0.26,0.31,0.23,0.27,0.2], "sides": 8, "bends": 4}` and `{"type": "fronds", "at": [0.15,0,3.3], "length": 1.7, "count": 7, "rise": 0.3, "droop": 0.4}`. Example cactus arm: `{"type": "tube", "points": [[0.3,0,1.2],[0.9,0,1.25],[1.05,0,1.6],[1.05,0,2.2]], "r": 0.22, "sides": 8, "bends": 3}`.
   - **The right kind of part beats a better score.** Leaves, flames, ropes and other thin things often score 5 to 10 points lower although they look right. Lay the picture and `compare.png` side by side: would the user say "that is my palm"? Then keep it.
3. When the numbers are good, or after 7 builds (`./kit piece` wants at least 4 builds, or a pass): `./kit review NAME`, open its pictures, compare from top to bottom, and fix the three worst faults you see. One or two more builds. Not more than 10 builds in all.
4. `./kit piece NAME` finishes it. Look at `../out/NAME/NAME-final.jpg`. If something is clearly wrong there, fix it and do `./kit piece NAME` again.

Things in a scene are looked at from all sides, from a little above, at some distance. So: right outline, right colours and the big parts first. Small nails and scratches last, or not at all.

**Report in at most 15 lines:** number of builds, the four outline numbers, what still differs from the picture, which part was missing in the kit, and where the guide was unclear.
