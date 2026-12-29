# Build a figure from its pictures
**A strong model (Opus) reads `FAST.md` instead: one page, and comes here only to look a kind up.**

The goal is **1 to 1**: put the model next to the picture and it looks like the same thing. The kit does the measuring. You do two things: **say what the items are**, and **look hard at the result**.

Do the steps in order. Run one kit command at a time. Commands that take over a minute: start them in the background and wait until they are finished before you look at a picture, else you see an old one. Look at pictures with the Read tool.

**First `STYLES.md`**: three short tables that say which parts fit this picture. Write down its three lines, then come back here.

You need `picturekit/subjects/NAME/pictures/dressed.png` (front, side and back in one picture). No pictures yet? Start with `picturekit/README.md`.

| Step | Command | Time |
|---|---|---|
| 1 large pictures | `./redraw NAME` | 2 min |
| 2 list the items | write `work/NAME/parts.txt` | you |
| 3 colour maps | `./map NAME` | 2 min |
| 4 the head, larger | `./headsheet NAME Z`, then steps 2, 3, 5 for `NAME_head` | 5 min |
| 5 build | `./build NAME` | 2 to 9 min |
| 6 look and correct | change parts.txt, `./build NAME` | 2 to 4 rounds |

## 1. Large pictures
`./redraw NAME`, then look at `work/NAME/large/all.jpg`. All three views must show the same thing at the same heights, and the side view must look to the LEFT. One is wrong: `REDO=side ./redraw NAME`.

## 2. parts.txt: one line for every item
Look at `large/front.png`, `side.png` and `back.png`, one at a time. Then write `work/NAME/parts.txt`:

    name | like | kind | what it is

    shirt   | cloth   | round                | green shirt: the trunk with its collar, without the sleeves
    sleeves | cloth   | round                | both green sleeves from shoulder to elbow
    arms    | skin    | round                | bare forearms between the sleeves and the bracers
    hands   | skin    | hand                 | both bare hands, without the rings
    bracers | leather | raised .012 on arms  | brown leather bracers
    buckle  | metal   | plate .015 on belt   | round bronze belt buckle
    trousers| leather | legs                 | brown trousers between the skirt and the boots

**The words after the last | go to the picture generator.** Say what belongs to the item and what does not ("without the sleeves"). Two items never share the same area. One item is everything of the same kind: both boots are ONE line. **At most 22 lines.** A line `---` starts a second map if you need more: large and simple bodies go first, small things after the line. In a second map all that is not listed there must stay plain: give it a first line `rest | plain | solid | everything that is not one of the other items` and, after `./map`, `drop rest.f1`, `drop rest.s1`, `drop rest.b1`.

**Everything that sticks out is an item of its own**: glasses, buckles, buttons, straps, rings, tusks, brows, hems, soles (a high heel belongs to `soles`: say "the soles and the high heels"). What you do not list is only painted on. A **shoulder cape, hood or wide collar** that lies over the tops of the sleeves is an item too: `cape | cloth | bell on robe,sleeves`; without it the shoulders tear. Its trim is then `trim .012 on cape`.

**like** (the surface): skin, cloth, cotton, felt, knit (knitted wool: scarf, beanie, jumper, a whole crocheted toy), leather, oilcloth, rubber (balloons, boots: soft shine), metal, iron, gloss (also gold and polished things of plastic), eye, horn, hair, clay, smoothclay, plain, wood, cork, tin (old metal with rust), paper, wax, glass (solid, not see-through). Hand-painted game style: painted, hairpaint, leather, iron, cloth.

**kind** (the shape). Ask: what is it if I touch it?

| kind | for |
|---|---|
| `round` | bodies: trunk, sleeves, arms, skirt, boots, helmet. `round 6` keeps folds, `round 900` is perfectly smooth. `round bust`: the trunk of a woman in a bodice, dress, breastplate or tight top: two soft volumes and a waist, measured from the pictures, instead of a plain oval. Use it whenever the side picture shows the chest in front of the waist |
| `cutout` | a FLAT figure or part: gingerbread, paper, felt, cardboard, a tin sign. Its outline comes from the front picture, its thickness from the side, the face is flat with a rounded rim. Body and arms of such a figure are ONE item. Its head sheet has no `neck` item, and a hat on it is `cutout` too |
| `legs` | trousers, bare legs: anything that starts as one and ends as two |
| `hand` | hands and gloves |
| `human hand` | a hand or a tight glove with FIVE separate fingers of true length (styles 5 and 4a, and anime figures with real fingers). A real hand is posed until its knuckles lie on those of the pictures. Not for mittens, paws, claws and thick cartoon fingers. Rings on the fingers: `flat .006 on hands`. If the build says the pictures do not show the fingers clearly: `hand` |
| `turned` | a round thing as if made on a lathe, also when it LEANS: chef's hat, top hat, bottle, pipe, barrel, vase, peg leg. A pointed or bent hat with a wide FLAT ROUND brim (witch, wizard) is TWO items: the brim `turned`, the crown `round`. A hat whose brim is folded up (pirate, cowboy, cap) is ONE item, `round 6`; on a cut-out figure `cutout`. Not for things that lie flat on something |
| `pot` | a round thing made on a lathe that stands UPRIGHT and has other things standing on it: teapot body, bowl, colander, bell, lamp shade. What stands off it (handle, spout, lids) leaves no dent in it |
| `rod on X` | anything LONG and round: handle, spout, wire arm, pipe, hook, cane, antenna, tail, tentacle, cable, branch, spoon. Its middle line, its thickness and its depth are measured. It may bend, branch and close to a ring. Several wires side by side stay separate wires if one can see through between them. X = what its ends are fastened to |
| `cage on X` | thin wires round an axis: whisk, bird cage, lantern, crinoline. The wires are counted |
| `disc on X` | a round lid, a button, a coin, a dial that lies on something round: stays a flat disc when turned |
| `ball on X` | beads, knobs, balls |
| `coil on X` | wire wound round something, a spring. The turns are counted |
| `solid` or `solid on X` | a thing with its own thickness: soles, shoulder plates, ears, nose, tusks, a knife |
| `raised .02 on X` | a layer lying on X: belt, armour plate on the chest, tight cuffs, collar. The number is how thick (.008 thin cloth, .02 belt, .03 armour or fur) |
| `bell` | wide sleeves you can look into. The sleeve's trim must be an item of its own (next row). `bell on robe,sleeves`: a shoulder cape or a wide skirt that ends free. `bell on face` in the head figure: a hat you can look into from below, with a wavy rim (jellyfish, mushroom, lampshade, bonnet) |
| `raised .035 drape on X,Y` | soft cloth laid over several things: a scarf over the shoulder, a wound sash, a shawl. It bridges the step between them and has calm edges |
| `round coat` | the upper part of a coat that stands open; shirt and bare chest are `paint on` it. Its two front edges are laid by the kit. Example in `FAST.md` |
| `raised .014 strap on X` | a long strap or sash of one width that runs across something: bag strap, bandolier, braces. One clean band along its middle line; a buckle or belt that cuts it does no harm |
| `trim .012 on X` | a band that runs along the open end of X: trim of a `bell`, hem of a robe or skirt, a belt round a robe, a wide stiff cuff on a sleeve. One clean band from every side. Always better than `raised` for these |
| `flat .008 on X` | the same, thinner and with sharp edges: emblems, straps, patches |
| `mass .1 on X` | a thick smooth cap of hair or fur, a full beard with a calm rim. The number is how thick |
| `strands .1 on X` | hair or a beard with visible locks: waves and curls with loose ends at the rim, or long hanging locks with points (a wizard's beard). The locks inside are taken from the light and dark in the pictures. Short hair under a hat stays `mass`. It needs the hair on the side map and on the front or back map |
| `beads on X` | a string of small round things that touch: pearls, a rosary, a bead necklace, beads wound round a staff, hanging loops of pearls. X = everything it lies on or hangs in front of (`beads on bodice,skirt`). It counts and sizes the beads itself. A few large single pearls: `ball on X`. Single rivets with gaps between them: `studs`. |
| `balloon` or `balloon on X` | smooth inflated bodies: twisted balloons, bubble shapes, marshmallows, big beads. Every separate spot of the item becomes ONE ball, egg, sausage or lying ring. Several that touch in one item: COUNT the ones you see in the front picture and write the number, `balloon 5 on trunk` (a skirt of five petals round the hips); they are cut apart along the dark creases. Only for balloons that sit side by side ROUND something. Not for a plume or a tail of long bent balloons: that is `balloon on X` without a number, or one item for each balloon. X = what it is tied to: write it always, then nothing floats. Without a number, two balloons that touch must be in different items, else they become one: `thighs`, `knees`, `shins`, `shoes`, `heels`, `toes`. A left and a right one may share an item. Use `---` when that makes more than 22 lines. Not for arms: those are one `round` |
| `studs .01 on X` | many small separate things: rivets, buttons, nuts |
| `plate .015 on X` | a stiff thing with holes that stands off: buckle, window frame |
| `glasses on X` | spectacles: the wire rims stand free in front of the face, the arms run back along the head. One line for rims, bridge and arms together |
| `lidded on X` | the eyes of cartoon and fantasy faces, when the picture shows white, iris and eyelids: makes round eyeballs, and in X the sockets, upper and lower lids and the fold above. Put it on the bare skin of the face |
| `human man` or `human woman` | the face of a REALISTIC person: real sockets, lids, nose, lips and ears. Only for a head as its own figure. Nose, lips, ears and neck then get `grown paint on face`, the brows `grown raised .01 front on face`, a beard `grown raised .02 on face` |
| `eyeballs` | both eyes of a `human` face |
| `ring on X` | a ring that hangs free: earring, nose ring |
| `paint on X` | really flat: lips, a tattoo, printed stars or stripes. It becomes part of the colour of X, no shape of its own |
| `anime` | the face of a DRAWN character: flat clean skin, big flat eyes, a tiny pointed nose, a line for a mouth. Only for a head as its own figure (`./headsheet`), and only together with an `animeeyes` and a `lashes` line |
| `animeeyes on face` | both eyes of a drawn face: white, iris and highlights, between the lashes |
| `lashes on face` | the thick dark line over each drawn eye with its wing |
| `animebrows on face` | thin drawn brows, also where they show through the fringe |
| `animeears on face` | the ears of a drawn head |
| `animehair on face` | drawn hair on the skull: fringe, side locks, a lock standing up on top. Single strands over the forehead, long locks beside the face and curls at the rim belong to it too. A ponytail, bun or ribbon gets its own line, see the next ones |
| `locks on hair` | a ponytail, bun or long hanging hair of a drawn head: everything behind the place where it is tied. Two of them, left and right, are ONE line |
| `board .04` | something STIFF and THIN that both the front and the side picture show from its broad side: a shield, the blade of a sword or an axe, a sign, a book cover, a wing. The number is how thick it is (a blade .025). It gets the angle that fits both pictures. A sword is three items: the blade `board .025`, the cross-guard `solid on blade`, the handle `rod on hands,blade`. A blade as round as a sausage (balloon, felt, sweet): `rod` |
| `hang .02 on X` | cloth that hangs FREE over X and ends in the air: the end of a sash, the hanging ends of a hair ribbon, a cape, a loincloth, a banner, a long apron flap. A thin curved sheet with its own clean edge. (`raised` lies pressed on X and tears where X ends) |
| `ribbon on X` | a thin band that hangs or stands free: hair ribbon with its ends. A band that only runs ROUND something (a hair tie round a bun) is `raised .015 on bun` |
| `ornament on X` | a stiff flat ornament in the hair: leaves, a flower, a comb, a feather |
| `open` | cloth that hangs open in front so that you see what is behind it: the skirt of a coat, a cloak. A collar that stands open and away from the neck: `open .014 on coat`. Below the belt only; the part of the coat on the chest is `round coat` |
| `lining on X` | the inner side of an `open` thing, seen behind the legs |

Which face? Look at the shadows on the skin. No shadows, or shadows with hard edges like cut paper, and lines drawn in ink: `anime` (with all five words above). Soft shadows that model a nose with nostrils: the usual `round` face. An anime head in parts.txt:

    face   | skin  | anime               | all bare skin of the face with its nose and mouth, without the ears, eyes, eyelashes, eyebrows and neck
    neck   | skin  | round on face       | the bare neck below the jaw
    eyes   | eye   | animeeyes on face   | the two eyes: the white and the iris with its pupil and highlights, between the eyelashes
    lashes | plain | lashes on face      | the thick black upper eyelash line of each eye with its pointed outer wing
    brows  | plain | animebrows on face  | the two eyebrows
    ears   | skin  | animeears on face   | the two ears
    hair   | hair  | animehair on face   | all the hair on the skull with its loose strands, without the ponytail
    tail   | hair  | locks on hair       | the ponytail (or bun): all hair behind the ribbon that ties it
    ribbon | cloth | ribbon on tail      | the hair ribbon with its hanging ends
    leaves | cloth | ornament on hair    | the golden leaves in the hair

Leave out the lines your head does not have. A bun instead of a ponytail: `tail` is the bun, `tie | cloth | raised .015 on tail` the band round it, and only the ends that hang down get a line `ribbon | cloth | ribbon on tail` (`on` names the hair it ties, also when it hangs far below). The neck of a drawn head is `round on face`. You began with a head picture and there is no body: skip step 4. Lips, blush or a mole that are only drawn need no line: they come with the face. A ponytail that is longer than the head picture is built with the BODY: there it gets `locks on hair`, `ribbon on tail`, `ornament on hair` in the list of the body, and the same lines in the list of the head get `away` in front of the kind.

The order of the lines matters where things lie in each other: teeth stand BEFORE mouth. You may move lines at any time, the maps stay.

Words you can add, in this order: `[away] [grown] kind [number] [front|both] on X`, for example `grown solid on face`.
- `on X,Y`: it lies on both. Always name what is directly below. **A hat is not `on hair`**: hat or cap: `round`, nothing after it; a slanted brim comes out by itself.
- `front`: it is painted from the front picture alone (eyes, brows). What the side picture shows of it is not used.
- `both`: the front AND the side picture show it straight on (an emblem on a bracer).
- `grown` before the kind (`grown solid on face`): one with X, no edge between them. For the nose, the lips, the neck.
- `away` before the kind: it is built with the head figure and left out of the body, see step 4. Only for what is above the neck (hair, hat, horns, glasses). Never for a scarf, a collar or anything that hangs down on the body: that belongs to the body list.

**Hard cases**
- Only ONE hand can be seen, the other is behind a shield or in a pocket: say so after the last bar (`the one bare hand that can be seen`). Do not invent the hidden one.
- Candles: the candles `rod on hair` (what they stand on), the flames `rod on candles`. Every candle is put under its own flame.
- Wax, icing or hair that FLOWS into the hair belongs to the line of the hair, it is no layer of its own.
- A collar that flares up beside the neck belongs to the BODY, never to the head sheet: in the head's list it does not appear.

Did it count wrong? Write the number behind the kind: `rod 3 on trunk` (3 wires), `cage 12 on arms`, `coil 5 on spoon`.

Common mistakes: a handle, a spout or an arm of wire as `solid` (it breaks when turned): `rod`. The rod runs up to the thing at its end: a round bolt or a metal sleeve on the wire belongs to the rod, the whisk below it is an item of its own. Something worn on the arm lies on `arms`, not on `sleeves`. Fur at the top of a boot lies on `trousers,boots`. Two things may not lie on each other in a circle.

## 3. Colour maps
`./map NAME`. Look at `work/NAME/map/parts-front1.jpg`, `parts-side1.jpg`, `parts-back1.jpg`. Every item must have its own flat colour in the right place. Check small things twice: rings, buckles, buttons.
- An item is missing or in the wrong place: make its words clearer (that draws the maps again), or `REDO=side ./map NAME`.
- A small speck is wrong: `./kit parts NAME` lists every part with its place. Write `drop leaves.s3` (its name there) as a line in parts.txt.
- A thing has the colour of another item in one view: write a line `fix back 0 1.14 straps` (view, across, up, the right item).
- You only change the kind (`flat` to `raised`): the maps stay, nothing is drawn again.

## 4. The head as a figure of its own
Do this for every figure with a face. A face in the whole picture is too small to be sharp.
1. In parts.txt of the body: `head | skin | away round | face, ears and neck: all bare skin above the collar`. Hair, beard, hat, horns, plume: their usual kind with `away` before it, for example `hair | hair | away mass .13 on head`, `hat | cloth | away round 6`, `horns | horn | away solid on hat`. Run `./map NAME` if you changed the words.
2. `./headsheet NAME Z .3`. Z = the height where the neck goes into the collar; read it off `./kit close NAME front 0 1.5 1` (picture `work/NAME/close.jpg`; the picture shows heights 1.0 to 2.0). No neck, as on a mole or an egg: take the height of the chin or a little below it, where the outline is narrowest. A hat, helmet or hood belongs to the head figure: in the list of the body its kind begins with `away`, in the list of the head it is `round 6` or `solid`. .3 = half the width of the head with hair and ears (the tool makes it wider or deeper by itself when a line with `away` sticks out further). What hangs from the head far past the shoulders (tentacles, long ribbons, the ends of a veil) stays in the BODY's list, without `away`.
3. Look at `work/NAME_head/large/all.jpg`: the same head three times? If the back shows a face or other hair: `REDO=back ./headsheet NAME Z .3`. The head must be level in the side view: nose and mouth at the same heights as in the front view. If not: `REDO=side ./headsheet NAME Z .3`. Does the back picture show more of the collar or the trunk than the front one? That does no harm: list it as `collar | cloth | away round`.
4. Write `work/NAME_head/parts.txt`, then `./map NAME_head` and `./build NAME_head`. A good list:

        face | skin | round 6 | skin of the face: forehead, cheeks, chin and jaw, without nose, lips, ears, eyes and neck
        neck | skin | grown round on face | the bare neck below the jaw and behind it
        nose | skin | grown solid on face | the whole nose with its nostrils
        lips | skin | grown paint on face | both lips
        eyes | eye | lidded on face | the two eyeballs: only the white and the iris between the eyelids
        brows | hair | raised .012 front on face | the two eyebrows
        ears | skin | solid on face | the two ears
        beard | hair | raised .025 on face | moustache, beard and sideburns
        hair | hair | mass .13 on face,ears | all the hair of the head

**Thick outlines** (doodle, comic): write the line `inked .02` (how thick the black line is; the head is 2.0 high there) in parts.txt of the head and `inked .009` in that of the body. The kit takes the black outlines out of the paint and draws its own round every item. What is drawn ON something is `paint`: `eyes | plain | paint on face`, `grin | plain | paint on face | the whole mouth with its teeth and black lines`. Stick arms and legs, spikes of hair: `rod on X`.

Eyes, choose one kind. Large lids or lamps as eyes, as wide as half the face: `lids | gloss | disc on face`, and the dot in their middle `beads | gloss | ball on lids`. Sewn-on buttons and small dark beads: `eyes | gloss | solid on face`. Cartoon, fantasy or painted face with eyelids: `eyes | eye | lidded on face`. Eyes behind glasses: `solid on face`. Eyes that are only drawn on (anime, a face on a mug): `flat .008 front on face`. The build report has one line for each lidded eye (`eye eyes.f1: ...`). "depth from the face" there means that the side map shows no eye: look at the side view extra carefully.

The body takes the finished head by itself the next time you build it. Build the head first.

## 5. Build
    ./build NAME                                         (quick look: coarser, less smooth)
    ./build NAME --body                                  (without its head: for rounds on the clothes)
    ./build NAME --fine                                  (the finished model: once, at the end)
    ./build NAME                                         (close-ups of head, chest and belt)
    ./build NAME "front 0 1.45 .8" "side 0 1.45 .8"      (your own: view, middle across, middle up, size)
It ends with READY or with FAILED and the reason. **Look at `work/NAME/see.jpg`**: on top the picture, below it the model, then the close-ups: left the picture, middle the model, right the picture with the edges of your pieces in blue.
Places: the figure is 2.0 high, the ground is 0. In the front view plus is to the RIGHT. In the side view "across" is front to back, minus = front.

## 6. Look and correct
Compare part by part, picture against model: head, chest, shoulders, arms, hands, belt, legs, feet, then the same from the side and the back. Ask each time: is something **missing**? **Painted** although it sticks out? **Too thick or thin**? In the **wrong place**? **Ragged or smeared**? Write the faults into `work/NAME/faults.md`, worst first, with the place. Then correct the worst three and build again.

**Look under the paint once:** `./kit clay NAME` (1 to 4 minutes), then `work/NAME/clay.jpg`: every piece in a plain colour of its own, from four sides. Paint hides torn rims, gaps between arm and hand, and shelves; here you see them. `./kit clay NAME 0.4,0,1.0,.8 0,35,90` shows one place larger (across, back, up, size; then the angles).

| You see | Do |
|---|---|
| a ring or buckle is in bits | say `plate` for it and give every ring its own colour in the map; `./kit draft` prints "a closed loop" for each ring it understood |
| the arm that the side picture does not show (raised, held out) | nothing special: `round` and `hand` as usual. Its depth is worked out from its own thickness. Only check that the arm's colour ends at the body in `parts-front1.jpg` |
| a thing is only painted on | give it a line of its own in parts.txt |
| a thing is missing | is it in the map? No: clearer words. Yes: a larger number, or name what it really lies on after `on` |
| too thick or too thin | change the number |
| a piece of it at a wrong place | `./kit parts NAME`, then `drop` that part |
| a thing worn on the front is smeared on the side | add `front` |
| an emblem is broken in one view | `both` |
| a round thing is boxy, a stiff thing looks like cloth | change the kind: `solid`, `plate`, `round 900` |
| the face is blurred | step 4 was left out |
| one view shows something the others do not | the pictures disagree: draw the odd one again with REDO, then the map of that view with REDO |

**Numbers:** `outline 97 % the same` compares the outer edge only. 95 % or more is normal in front, 92 % or more in the side and back view. It says nothing about the face or the small things: **your eyes decide, not the number.** Loose hair and ribbons lower the number of a head a little (90 to 92 in the side view is fine then). After every change of parts.txt, also when you put an old list back, run `./build NAME` again: the pictures you look at belong to the last build.
Before each round copy the list: `cp work/NAME/parts.txt work/NAME/parts-1.txt`. If a round made it worse, take the better list back. Stop after four rounds, or when a round makes nothing better.

## 7. Only if something can not be done with parts.txt
Write the piece by hand in `work/NAME/extra.py`; every build adds it. The words for it are in `PIECES.md`. **Never change make.py: every build writes it again.** Do not change anything in `lib`.

## At the end
Report: what fits, what does not (with the place), how many rounds, and every message you did not understand. Do not call something done that you have not looked at in `see.jpg`.
Poses, movements and files for games: `MOVE.md`.
