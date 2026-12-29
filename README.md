# image-to-3d-kits

One picture in, 3D game assets out. Early version, work in progress.

Point an AI agent (Claude Code, Codex or similar) at this repo, give it a picture and say what you want. The agent reads [AGENTS.md](AGENTS.md), has the missing views drawn, fills in one file with numbers, and the kit builds the model in Blender, compares it with your picture and tells the agent what is wrong. No 3D generator is involved. It is made and tested with a small, cheap model (Claude Haiku), which did all the building in the pictures below.

![A picture and the 3D scene made from it](docs/farmyard.jpg)
*Left: one generated picture. Right: the 3D scene. Every thing in it is a model of its own.*

![A low-poly desert camp, picture and 3D scene](docs/camp.jpg)
*The same in another style. Whole scenes are exported as one GLB (4.5 MB and 19 MB here).*

![Creatures and characters in different styles](docs/creatures.jpg)

![Two people, picture above and 3D model below](docs/people.jpg)
*Made with `sculpt/`: the picture above, the 3D model below. Every item, from the strap to the buttons, is a solid piece of its own.*

![The same two in A pose and walking](docs/people-moving.jpg)
*The finished game files: 50,000 triangles left, 12,000 right, with skeleton and movements.*

## Which kit

| You want | Folder | Start with | State |
|---|---|---|---|
| Reference pictures that agree with each other | `picturekit/` | `README.md` | works |
| Buildings, vehicles, props, plants | `environment/easy/` | `INSTRUCTIONS.md` | works, tested with three models |
| People and figures with real clothes, armour and gear, any style | `sculpt/` | `FAST.md` | newest and best; made for a strong model (Claude Opus), 30 to 50 minutes a character |
| Puppets, plush toys, cartoon figures | `figures/easy/` | `INSTRUCTIONS.md` | works, results uneven with the smallest model |
| Animals, monsters, robots, cartoon characters, with skeleton and movements | `creatures/` | `PICTURES.md` | works; best with separate legs and a clear side view |
| A whole place from one picture | `scene/` | `INSTRUCTIONS.md` | new, tested with two scenes |
| Realistic people, the older way | `heroes/easy/` | `INSTRUCTIONS.md` | needs body files that are not in here; use `sculpt/` instead |

## What it takes
Measured with Claude Haiku, one helper per thing, pictures drawn by Codex:

| | time | tokens |
|---|---|---|
| Character or animal from pictures | 2.5 to 7 min | 105,000 to 125,000 |
| Building or prop | 3 to 6 min | 118,000 to 165,000 |
| Stone, tree, barrel, crate in a scene | seconds | none, the kit makes them alone |
| A picture sheet | about 1 min, many side by side | |

## Needs
- Blender 5 and ImageMagick 7 (`magick`), `python3` 3.9 or newer. Made and tested on an Apple Silicon Mac with Blender 5.3.
- `sculpt/` and `picturekit/draw.sh` run in `bash`, so also on Linux and in Git Bash on Windows. **Windows itself is not tested yet**, see `sculpt/WINDOWS.md`. The other kits need `zsh`.
- To have pictures drawn: the Codex CLI, signed in.

## Try it

    cd environment/easy && ./kit new tower example/sheet.png && cp example/parts.json work/tower/ && ./kit build tower
    cd figures/easy && ./kit build wick          # puppet from the pictures in work/wick
    cd creatures    && ./kit build lowpolyfox    # an animal made from picture sheets
    cd creatures    && ./kit build wolf          # an animal made from numbers alone
    cd creatures    && ./kit moves wolf walk run # pictures of the movements
    cd creatures    && ./kit final wolf          # baked model with all movements, out/wolf/wolf.glb

To see a finished creature move: write `creatures/out/list.json`, for example `[{"name":"wolf","title":"Wolf"}]`, run `python3 -m http.server 8125` in `creatures/`, and open `http://localhost:8125/viewer/`.

## Known gaps
- Models are heavy (the wolf is about 460,000 faces and 70 MB). There is no light version for games yet.
- Only GLB export. No patterned armour trim.
- People in layered clothes with fine detail (an anime knight, for example) do not work in `creatures/` yet.
- A scene needs flat ground and things that stand free. Hills, water and rooms do not work yet.
- The score against the picture can go up while the model looks worse. Always look at it.
- Fur looks right in Blender but is mostly hidden in the web viewer.
- `heroes/` needs the MakeHuman/MPFB files in `heroes/mpfb/`, and the painted sheets of each hero. Neither is included.

## Licences
No licence has been chosen for this repo yet. `creatures/viewer/three` and `figures/easy/viewer/lib` hold parts of three.js (MIT, see `THIRD-PARTY.md`), so does `sculpt/viewer/three`. `sculpt/base` comes from the CC0 assets of MakeHuman/MPFB.
