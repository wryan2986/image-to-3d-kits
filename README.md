# image-to-3d-kits

Early version, work in progress. Kits that let an AI agent (Claude, Codex or similar) turn pictures into 3D models by code in Blender. No 3D generator is used: the agent fills in one JSON file, the kit builds the model, compares it with the picture and says what is wrong. Made so that a small, cheap model can do the work.

## Which kit

| You want | Folder | Start with | State |
|---|---|---|---|
| Reference pictures that agree with each other | `picturekit/` | `README.md` | works |
| Buildings, trees, rocks | `environment/easy/` | `INSTRUCTIONS.md` | works, tested with three models |
| Puppets, plush toys, cartoon figures | `figures/easy/` | `INSTRUCTIONS.md` | works, results uneven with the smallest model |
| Animals and monsters with a skeleton and movements | `creatures/` | `work/*/creature.json` as examples | new, no guide yet |
| Realistic people | `heroes/easy/` | `INSTRUCTIONS.md` | needs body files that are not in here, see below |

## Needs
- Blender 5.3 (`blender` on the PATH) and ImageMagick (`magick`). Only tested on an Apple Silicon Mac.
- `zsh`, `python3`.

## Try it

    cd environment/easy && ./kit new tower example/sheet.png && cp example/parts.json work/tower/ && ./kit build tower
    cd figures/easy && ./kit build wick          # puppet from the pictures in work/wick
    cd creatures    && ./kit build wolf          # pictures of the shape
    cd creatures    && ./kit moves wolf walk run # pictures of the movements
    cd creatures    && ./kit final wolf          # baked model with all movements, out/wolf/wolf.glb

To see a finished creature move: write `creatures/out/list.json`, for example `[{"name":"wolf","title":"Wolf"}]`, run `python3 -m http.server 8125` in `creatures/`, and open `http://localhost:8125/viewer/`.

## Known gaps
- Models are heavy (the wolf is about 460,000 faces and 70 MB). There is no light version for games yet.
- Only GLB export. No patterned armour trim.
- The score against the picture can go up while the model looks worse. Always look at it.
- Fur looks right in Blender but is mostly hidden in the web viewer.
- `heroes/` needs the MakeHuman/MPFB files in `heroes/mpfb/`, and the painted sheets of each hero. Neither is included.

## Licences
No licence has been chosen for this repo yet. `creatures/viewer/three` and `figures/easy/viewer/lib` hold parts of three.js (MIT, see `THIRD-PARTY.md`).
