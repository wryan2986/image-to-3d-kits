# Words for pieces you make by hand
You need this page only for `work/NAME/extra.py` (see SCULPT.md, step 7), or to build a figure without maps.

**A piece without maps:** the figure is 2.0 high, ground z = 0. x plus = the figure's own left = RIGHT side of the front picture. y minus = front. z up. Read numbers with `./kit close NAME front 0 1.75 .5`, never guess them.
**measured(z from, z to, x=[from,to])** reads a round body from the pictures. `skip=[[1.05,1.12]]` leaves out heights where a belt or knife sticks out, `calm=1` keeps every fold, `calm=20` makes it smooth.
**`plate`** stands upright and faces the front: its outline is in x and z counted from the point `at`, `thick` goes front to back. `turn=[a,b,c]` in degrees, for every piece that has it: `a` plus tips the top towards the FRONT, `b` plus tips the top towards the RIGHT side of the front picture, `c` plus turns the front face towards the RIGHT side of the front picture. For the right one of a pair (`**M`) it is mirrored by itself.
**`op='cut'`** takes away from the shapes written before it in the same piece. A piece can not be only a cut.
**"move x +.010, z -.004"** in the output means: the paint of the picture fits better if the piece is moved by that much. Under .01 leave it.
**`**M`** comes with `from words import *`: it makes the right one too. The right piece is then called `NAME R`; in `on=` write only `NAME`.
**views of `./kit look`:** front, left, back, right, quarter, quarter2, three, or a number of degrees. There is no "side": write left. (`./kit close` has front, side, back.)
**How long:** compare 1 to 4 minutes, look 1 to 3 minutes, close about 1 minute.

---
# How make.py looks
```python
import sys;sys.path.insert(0,'lib')
from words import *
#    name     like         main       dark       light
mat('skin',  'skin',      '#E8B08C','#A8664A','#FFD6B8')
mat('coat',  'cloth',     '#3A5A8C','#1E3050','#6A8ABC')
mat('gold',  'metal',     '#D8A840')
mat('thread','plain',     '#F4E9CF',picture=False)

pc('head','skin',[rings([1.50,-.05,.05,-.06,.05],[1.60,-.14,.14,-.16,.14],[1.75,-.17,.17,-.18,.18],[1.90,-.13,.13,-.12,.14],[1.96,-.04,.04,-.03,.05]),
                  ball([0,-.19,1.68],[.06,.07,.08],melt=.02)])               # the nose melts into the head
pc('eye','white',[ball([.06,-.15,1.74],[.06,.05,.06])],**M)                  # **M makes the right one too
pc('coat','coat',[wear('body',.018,[[-.3,1.4],[.3,1.4],[.36,.7],[-.36,.7]],gap=.01,through=True)])
pc('button','gold',[stud([0,z],.035,'coat') for z in(1.2,1.05,.9)])
save()
```
Run it from the `sculpt` folder. Take the colours from the large picture (the middle tone, not the shadow).

## Shapes
Every number is in figure sizes (2.0 = whole height). `size` is always the full width, `r` is half the thickness.

| Word | Use it for |
|---|---|
| `lids('eyes')`, `eyeball('eyes','face')` | **eyes with lids** (kind `lidded`). `lids` stands in the shapes of the face, after `body` and before the nose; the balls are a piece of their own after it: `pc('eyes','eyes',[eyeball('eyes','face')],item='eyes',views=['front'],step=.0035)`. `flat=1` a round ball, `.7` a flatter one, `lid=.01` thicker lids, `size=1.2` a bigger ball |
| `rings([z, x from, x to, y from, y to], ...)` | like `measured`, with your own numbers: heads, round things, anything with a middle line going up. 5 to 10 rings, lowest first. `square=2.8` makes it boxier |
| `ball([x,y,z],[wide,deep,high])` | muscles, noses, cheeks, toes. `turn=[a,b,c]` in degrees |
| `tube([[x,y,z],...],[r,r,...])` | arms, legs, fingers, horns, cords, rims, folds. One r for each point. `flat=.4` makes a band, `closed=True` a loop |
| `box([x,y,z],[wide,deep,high],round=.01)` | soles, buckles, straight things |
| `blocks([x,y,z],[x,y,z],[nx,ny,nz])` | cubes with seams between two corners (voxel style) |
| `plate([[x,z],...],[x,y,z],thick)` | a flat thing with any outline, `holes=[[...]]`, `smooth=True` for a round outline |
| `ring([x,y,z],radius,r,normal=[0,-1,0])` | earrings, rims of glasses, buckles, metal rings. `square=6` for a square one |
| `wear('piece',thick,outline,gap=.01)` | **clothes and armour**: a layer that follows the piece below. outline = corners in x,z of the front picture. `seen='back'` or `'left'` for the other pictures, `through=True` goes all the way round, `flare=.05` stands off at the bottom |
| `traced('piece',thick,[x from,x to,z from,z to],view='front')` | **flat ornaments** (emblem, gold border, pattern): cut out exactly as the picture shows them, found by the colour of the material |
| `strap('piece',[[x,z],...],wide,thick)` | belts, straps, bands. `stitch=.003` presses a seam along both edges |
| `band('piece',z from,z to,thick)` | a belt, cuff or hem **all the way round** |
| `buckle('strap',[x,z],wide,high)` | a buckle with its pin |
| `rivets('piece',[[x,z],[x,z]],count,size)` | rivets in a row. `stud([x,z],size,'piece')` = one |
| `hand([wrist x,y,z],[finger tips x,y,z],wide)` | **a whole hand or glove** of the figure's left side: five fingers, relaxed. `wide` = across the knuckles, read it off the side picture. `curl=0` flat to `1` fist, `fat=1.2` thicker, `fingers=3`. In its own piece with `**M`. Never build a hand from a few balls |
| `stitches('piece',[[x,y,z],...])` | hand stitches along a line |
| `rope([[x,y,z],...],[r,...])` | yarn, cord, thick strands of puppet hair |
| `dict(type='locks',on='head',guides=[[[x,z],...],...],count=9,wide=.05)` | combed hair, beards, fur in locks: guide lines from root to tip, the kit lays locks between them. `layers=2` |
| `dict(type='tufts',points=[...],count=18,length=.12,wide=.05)` | fur edges, `closed=True` round a boot |
| `dict(type='curls',on='head',size=.09,count=60)` | curly hair |

**On another piece:** give two numbers instead of three and `on='piece'`: `ball([x,z],size,on='head')`. The kit finds the depth. `seen='back'` or `'left'` = placed from that side. `lift=.01` raises it.

**For every shape:** `melt=.03` runs smoothly into the shapes before it (skin, muscles, folds). Without melt there is a crisp edge. `op='cut'` takes away (mouth, eye socket, hollow of a hood). `**M` or `mirror=True` makes the other side as well.
**Fine work on tubes and rings:** `knit=dict(wide=.05,high=.04)` real knitted stitches, `part=[[0,.2],[.4,.6]]` only these stretches (stripes), `tilt=dict(turn=[-20,0,0],at=[x,y,z])` turns the whole shape.
**For a piece:** `fine=.5` more detail for small things (or `step=.002`), `picture=False` no picture paint, `views=['front','back']` paint only from these pictures.

## Materials
`like` is one of: skin, cloth, cotton, felt, leather, oilcloth, rubber, metal, iron, gloss (eyes), horn (teeth, claws), hair, clay, smoothclay, plain. Hand-painted game style: painted, leather, iron, cloth, hairpaint.
Useful extras: `trim=2` paint from the picture's edge is left out more (against smears and dark rims), `seam=.7` darkens narrow grooves (yarn, blocks), `spec=.12` less shine, `rough=.9` dull, `relief=.3` how deep the grain is, `show=.4` how strongly it shows.
Drawn styles (anime, comic): `save(ink=dict(wide=.003,colour='#1a1420'))` adds ink lines.

**Metal:** polished parts look best without paint: `mat('brass','metal','#C9A050','#6A4A18','#F6DC9A',picture=False)`. Then they mirror a real studio. Worn or hammered metal keeps the paint.

## When something is wrong
| You see | Do |
|---|---|
| a painted line beside the real one | the real piece is in the wrong place: move it onto the painted line. Or `picture=False` on the piece below |
| smears, dark or foreign colour at an edge | `trim=2` to `3` on that material |
| yarn, knitting or cubes look dirty | `picture=False` on that material, choose the colour yourself, `seam=.7` |
| a piece is missing in the picture of the model | it is inside another one: more `lift`, or y further to the front |
| "is empty: nothing of it is left" | the outline does not lie over the piece named first: name the right one (left and right leg, trunk or sleeve) |
| "not on the piece seen from the front" | the x,z lies beside that piece: correct x,z or use `seen` |
| a piece looks like a lump | too few points or `fine=.5` missing |
| outline good, face wrong | look at `./kit look NAME front,left 0,-.1,1.75,.5 1000` beside the picture, correct nose, brow, mouth and jaw one at a time |
| two pictures disagree | the front picture is right for x and z, the side picture for y. Say which ones disagree in your report |

Ready examples, from the same shapes: `examples/wick/make.py` (puppet, yarn, knitting), `examples/voxelrobot/make.py` (blocks), `examples/animeknight/make.py` (anime, traced gold), `examples/paintedorc/make.py` (muscles, leather, fur), `examples/cartoonchef/make.py` (cartoon). Look into one for a part you do not know how to make. Do not change them.

