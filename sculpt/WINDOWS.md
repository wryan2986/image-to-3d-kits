# On Windows

Written for Windows and tried with bash on a Mac. **Nobody has run it on Windows yet.** If something stops, fix it there and write down what it was.

1. Install Blender 5, ImageMagick 7 (tick "Add to PATH") and Git for Windows. Run every `./` command in **Git Bash** (Claude Code uses it by itself).
2. Blender is looked for in `C:/Program Files/Blender Foundation/`. Elsewhere: `export KIT_BLENDER="/d/Blender/blender.exe"`. Without a Python of its own the kit takes the one inside Blender; another one: `export KIT_PYTHON=...`.
3. Once, for realistic faces and hands (`human man`, `human woman`, `human hand`): `./finder/setup.sh`. It needs a Python from 3.9 to 3.12 and loads Google MediaPipe, about 60 MB with its models. On a Mac, Apple's own finder does this work. Without it, use `round` for the face and `hand` for the hands.
4. Clone the repo again, or `git pull`, before you start: `.gitattributes` keeps the line ends that bash needs.

Many characters: one folder in `picturekit/subjects/NAME/pictures/` and one name each. Two builds at once are enough. For a group of soldiers of the same army copy the `parts.txt` of the first one and change only what differs.

A light file for a game: `MOVE.md`, write `"rig": {"faces": 12000, "light_pixels": 2048}` into `work/rig_NAME/figure.json` before `./move mesh NAME light` (without `light` a heavy version is made too). `./move pose NAME "t pose,a pose"` shows it. `./move finish NAME` writes the GLB with skeleton, weights and movements. Putting it on another game's skeleton is not part of this kit.

Does not run on Windows: `./fit` (not needed) and the kits that use `zsh`.
