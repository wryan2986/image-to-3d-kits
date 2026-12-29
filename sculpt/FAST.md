# The fast way (for a strong model)
Goal: the model beside the picture looks like the same thing, from the front, the side and the back. The kit measures; you name the items and judge the result. Budget: **about 5 builds in all**. Look things up in `SCULPT.md` (table of kinds, hard cases), do not read it through.

Input: `../picturekit/subjects/NAME/pictures/dressed.png` (front, side, back in one picture). Not there yet: `../picturekit/subjects/duneguide/dressed.txt` is the prompt that works; with the user's yes `../picturekit/draw.sh OUT.png PROMPT.txt CONCEPT.png` has Codex draw it.

## 1. Start (all pictures at once, 4 minutes)
    ./redraw NAME            # then look at work/NAME/large/all.jpg: same heights, side view looks LEFT
Read `STYLES.md` B and C: they decide the face line, the eye line and `like`. Write **both** lists before you draw any map: `work/NAME/parts.txt` and, for a figure with a face, `work/NAME_head/parts.txt`.

    name | like | kind | what it is, and what does not belong to it
    head   | skin  | away round            | face, ears and neck: all bare skin above the collar
    dress  | cloth | round bust            | the bodice with its skirt, without sleeves and belt
    cape   | cloth | bell on dress,sleeves | the short shoulder cape
    belt   | metal | trim .015 on dress     | the gold belt

- What sticks out is an item. What is not listed is only painted on. At most 22 lines, `---` starts a second map (its first line: `rest | plain | solid | everything else`). Straps, bags and all that sticks out go in map 1; map 2 is for small things that lie flat on others (emblem, pocket, small buckle).
- Hair, hat and horns are `away` in the body list and get their real kind in the head list.
- Order: what lies below comes first. `on X` names what it really touches.

## 2. Maps, head and body side by side (5 minutes)
    ./map NAME
    ./headsheet NAME Z .3    # Z = height where the neck goes into the collar (figure is 2.0 high)
    ./map NAME_head
Look at `map/parts-front1.jpg`, `-side1`, `-back1` of both. Mend the map before you build: clearer words, `REDO=side ./map NAME`, `drop belt.s2`, `fix back 0 1.14 straps`. Two items mixed up in one view: say in their words what belongs to which, then `ONLY=cape,bodice REDO=front ./map NAME` changes the border between those two and leaves all else alone. **A wrong map is the most common cause of a bad model.**

## 3. Build
    ./build NAME_head &  ./build NAME --body & wait     # both at once
    ./kit clay NAME          # once: every piece in plain colour. Shows holes, shelves and sleeves that poke through
Look at `see.jpg` of both. Write down the faults, worst first, with the place. Change several lines at once, then build again.
At the end once: `./build NAME --fine` (head and body together, 5 to 8 minutes), and look at `see.jpg` and `shots/turned.jpg`.

| It looks like | Do this |
|---|---|
| flat or oval chest on a woman | `round bust` |
| cape or wide sleeve closed, sunk in, pipes | `bell on what is below`; its edge `trim .012 on it` |
| pearls, chains of beads | `beads on everything they touch`; big single ones `ball on X` |
| string, tail, tentacle, handle, spout | `rod on X`; a count that is wrong: `rod 3 on X` |
| band round something, folded boot top, cuff | `trim .012 on X`, not `raised` |
| strap across the chest, torn or wavy | `raised .014 strap on jacket,belt` : one clean band along its middle line. Needs map 1 |
| scarf over a shoulder, wound sash, anything soft that lies on several things | `raised .035 drape on coat,sleeves`; a sash `raised .018 drape on coat` : bridges the steps, calm edges |
| free end of a scarf or sash that ends in the air | `hang .03 on jacket,sleeves` |
| coat that stands open over a shirt | see "An open coat" below |
| a thing drawn twice (it hangs in front, and the back picture shows it too) | `drop lantern.b1` : its shadow goes from the paint as well |
| buttons | `disc on jacket,cuffs` |
| ear flaps of a cap | `solid on cap`, not `bell` |
| goggles pushed up on a hat, smeared | rims by hand in `extra.py`: `ring([x,y,z],radius,r,normal=[..])`, a flat `ball` as lens |
| buckle, frame with a hole | `plate .015 on X` |
| shield, blade, sign | `board .04` |
| inflated parts that touch | `balloon 5 on X` round a body; a plume `balloon on X` |
| mitten hands on a real person | `human hand` |
| eyes flat or bulging | cartoon `lidded on face`; realistic `human man/woman` with `eyeballs`; drawn `anime` family |
| smeared on the side | add `front`, or redraw the side map |
| one stubborn piece | after two goes stop trying kinds and write it in `work/NAME/extra.py` (words: `PIECES.md`): `piece('strap')['shapes']=[tube([[x,y,z],...],[.02]*n)]` changes a piece, `remove('strap')` takes it out, `pc('name','material',[...])` adds one. The kit leaves these where you put them |

### An open coat
    coat   | cloth | round coat                | the upper part of the coat, without sleeves, above the sash
    shirt  | cloth | paint on coat             | the shirt between the edges of the coat
    chest  | skin  | paint on coat             | the bare skin in the V of the shirt
    sash   | cloth | raised .018 drape on coat | the wound sash
    skirt  | cloth | open                      | the coat below the sash
    lining | cloth | lining on skirt           | its inner side, seen behind the legs
The coat is the trunk, shirt and chest are its paint. `coat` lays the raised front edges by itself, over the sash down to the skirt; `open` ends in the waist below the sash. Give the coat and its skirt two different names.

## 4. Rules that save time
- `./kit clay NAME 0,0,1.4,.8 "0,40,90,180" "--only=coat,sash,strap"` shows a few pieces without paint in under a minute. Use it instead of a build while you mend one place.
- Look at `shots/turned.jpg` in every round, not only at the end: things painted double show only there.
- `./map NAME` and `./headsheet NAME` one after the other; the map of the head may run beside a build of the body.
- A line `WRONG: "sash" could not be made` names the item. Look at it in `map/parts-*.jpg`: mostly a stray spot, `drop` it.
- Do not wait for a build: write the other list, or look at the maps meanwhile. Two builds at once are fine, more are not.
- Numbers (`outline 95 %`) only warn you. Your eyes decide: face front and side, hands, chest, then edges.
- Do not edit `parts.txt` while a build of the same figure runs.
- Never change `make.py` or `lib/`. Keep the better list: `cp parts.txt parts-1.txt`.
- Stop when a round makes nothing better. Report what still differs, with the place.
- Poses, movement, game files: `MOVE.md`. A head built on its own comes along by itself.
- Finished lists to learn from: `examples/` (duneguide: open coat, sash, scarf, strap; bronzecaptain: armour; skycourier: cartoon; paperwizard: paper; animeknight: anime). The pictures of duneguide are in `../picturekit/subjects/duneguide/`, so you can build it as a first test: `mkdir -p work && cp -R examples/duneguide examples/duneguide_head work/`, then steps 1 to 3.
