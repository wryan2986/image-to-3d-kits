# How to build an animal or a monster that moves

You write no 3D code. You fill in one file, `work/NAME/creature.json`. The kit makes the skin, the skeleton, the colours, the fur and all movements from it. Do not edit anything in `lib/`. Stay in this folder (`creatures`).

## Steps
1. `mkdir -p work/NAME` and write `work/NAME/creature.json`. **Start from the example nearest to your animal** and change its numbers: `wolf` (four legs, fur), `dragon` (four legs, wings, scales), `spider` (many legs), `ogre` (stands on two legs, arms), `serpent` (no legs).
2. `./kit build NAME`. If it prints `STOP` or `FIX`, do what it says.
3. Look at `work/NAME/shots/sheet.jpg` with the Read tool. Five pictures: side, front, quarter, back, face. Write down the three things that look most wrong **compared with the real animal or the picture you were given**. Shape first, then the head, then colour.
4. Fix those three. Build again. Do this 4 to 8 times. If a round looks worse, go back to the last good file (keep copies: `creature_1.json`, `creature_2.json`).
5. Choose the way it moves (see below). `./kit moves NAME walk run attack` and look at `work/NAME/moves/walk.jpg` and the others. Eight pictures of one movement.
6. `./kit final NAME`, then `./kit styles NAME`. Makes `out/NAME/NAME.glb` with all movements, and a small file with every other way of moving.

## Directions and sizes
Metres. `x` = left and right, the middle is 0. **The front is minus y**: the head has a negative y, the tail a positive y. `z` = up, the ground is 0. Use the real size of the animal.

## Limbs: the body is made of chains
A chain is a row of points along the middle of a body part. A point is `[x, y, z, half width, half height]`. **Half** means from the middle to the skin: a neck 20 cm thick has 0.10.

```json
{"name": "neck", "type": "neck", "on": "spine", "blend": 0.12, "points": [[0,-0.34,0.76,0.10,0.15],[0,-0.50,0.86,0.09,0.12],[0,-0.66,0.91,0.08,0.09]]}
```

- `on`: the chain it grows from. That chain must come earlier in the file. **The first point must lie inside that chain**, or the limb hangs in the air.
- `mirror: true`: write the left one (x above 0), the kit makes the right one too.
- `blend`: how softly it melts into the body, in metres. About half the thickness of the limb.
- Every point is a joint that bends. The movements need the right number of points.

| type | points | how |
|---|---|---|
| `spine` | 4 to 6 | always first in the file, from hips to shoulders (four legs: from high y to low y; standing: from low to high) |
| `neck` | 3 to 5 | from inside the shoulders to inside the head |
| `head` | 4 to 6 | from the back of the skull to the nose. The width of each point gives the shape: wide skull, narrow muzzle |
| `jaw` | 3 to 4 | on `head`, just below it, from the cheek to the chin. Leave a gap of about 1 cm, or the mouth is glued shut |
| `leg` | 5 for four-legged animals | hip, knee, **heel (hock) or wrist**, ball of the foot, toe tip. The last two lie on the ground. The heel of a dog, horse or cat is high up and points backwards |
| `leg` | 4 for one that stands like a person | hip, knee, ankle, toe tip |
| `leg` | 4 to 6 for insects | a high knee, the last point on the ground |
| `arm`, `hand`, `digit` | 3, 2, 3 | shoulder, elbow, wrist; then a hand; then each finger on the hand |
| `tail`, `tentacle`, `feeler`, `ear`, `hang` | 3 to 7 | they swing by themselves |
| `wing` and `finger` | 4 and 3 | see `dragon` |

## Lumps: muscles, brows, cheeks, eye sockets
`{"at": [x,y,z], "size": [x,y,z], "mirror": true, "blend": 0.03, "on": "head"}` adds a bump (sizes are half sizes too). `"cut": true` takes it away: use this for eye sockets and nostrils. Big muscles at the shoulder and the thigh make the difference between a toy and an animal.

## Hard parts
- `eye`: `at`, `size` (radius), `look` (direction), `colour`, `pupil` (`round`, `slit`, `wide` or `none`). Half of the ball must be inside the head. Cut a socket first.
- `horn`: points along the horn, `colour`, `tip`.
- `row`: teeth or claws along a line: `points`, `count`, `size`, `to` (direction they point).
- `spikes`: along the back of a chain: `on`, `count`, `size`.
- `membrane`: skin between wing fingers, see `dragon`.

## Skin and colour
`"skin": {"like": "...", "colour": "#...", "paint": [...]}`. `like`: `hide`, `skin`, `fur`, `scales`, `chitin`, `slime`, `stone`, `bone`, `bark`, `metal`, `plain`.

Paint rules are laid over each other, the last one on top. Each has a `colour` and says where: `on` (a chain, with `from` and `to` 0 to 1 along it), `above`, `below` (z), `before`, `behind` (y), `near` + `size`, `facing` (`up`, `down`, `front`, `back`, `side`), `pattern` (`patches`, `mottled`, `spots`, `giraffe`, `stripes`) + `scale` + `amount`. `strength` 0 to 1. Always do: a darker back (`facing: up`), a lighter belly (`facing: down`), a different colour on the muzzle and the feet.

## Fur
`"fur": {"tufts": 60000, "long": 0.03, "where": [{"on": "neck", "long": 0.09}, {"on": "head", "long": 0.01}]}`. Hair lengths in metres. **Short on the face and the legs, long on the neck and the tail.** `"long": 0` means no hair there: do that round the eyes, on the nose, hoofs and paws. No fur for reptiles and insects.

## The way it moves
On the spine: `"move": "cat"`, or with changes: `"move": {"style": "cat", "speed": 1.2, "crouch": 0.05}`. **Ask the user which one they want, or pick the one nearest to the animal.** To see one before you choose: `./kit moves NAME horse:walk horse:run`. To put all of them in the viewer: `./kit styles NAME`.

**Four legs**

- `wolf`: wolf, dog, fox, hyena. Light and level; the gallop opens and closes the whole back
- `cat`: lion, tiger, panther. Low and smooth, shoulder blades roll, long soft steps, very bendy back
- `horse`: horse, deer, antelope, unicorn. Stiff back, high wrists, the head nods with the walk
- `heavy`: elephant, rhino, ox, big beasts. Pillar legs, always a foot on the ground, slow sway
- `bear`: bear, badger, boar, brute monsters. Rolling walk with both legs of a side almost together, a rocking gallop
- `hop`: rabbit, hare, frog-like beasts. Hind legs push together, the front feet catch one after the other
- `bounce`: cartoon animals, puppies, lambs. Springy, high steps, the head bobs
- `stalk`: any hunter that sneaks. Very low, slow, one careful foot at a time, the head still
- `undead`: zombie beasts, sick or hurt animals. Uneven, one leg drags, the head hangs
- `sprawl`: lizard, crocodile, salamander. Legs out to the side, the body and the tail bend from side to side

**Two legs**

- `plain`: an ordinary person or creature on two legs
- `brute`: ogre, troll, golem. Slow, wide, rolling, the ground should shake
- `proud`: knight, king, hero. Upright, long even steps, quiet arms
- `sneak`: thief, goblin. Bent knees, long careful steps, hands ready
- `zombie`: zombie, wounded. One leg drags, the body lurches
- `bouncy`: cartoon character, child, imp. Springy steps, big arms
- `bird`: raptor, ostrich, bird-legged monster. Body level, long quick steps

**Six legs or more**

- `spider`: spider, crab-like monsters. Legs in two groups, a ripple from back to front
- `insect`: ant, beetle. Three feet down, three up, quick and level
- `scuttle`: small fast vermin. Very quick tiny steps, the body hardly moves
- `creep`: giant hunter that stalks. Slow, one leg feels its way after the other
- `tank`: armoured giant, walking machine. Heavy, the body sinks with each step
- `sprawl`: lizard or crocodile with many legs. The body and the tail bend from side to side

**No legs**

- `slither`: snake. The body follows its own track in waves
- `swim`: fish, eel, sea serpent. Small at the head, wide at the tail
- `sidewind`: desert snake. Waves that lift off the ground and travel sideways
- `inchworm`: caterpillar, slug, worm. The back arches up and pushes forward

Changes you can add: `speed`: 1.2 = 20 % faster steps; `stride`: 0.8 = shorter steps; `bounce`: body goes up and down more or less, 1 is normal; `flex`: how much the back bends, 1 is normal; `lift`: how high the feet fold up, 1 is normal; `crouch`: 0.1 = body 10 % of the leg height lower; `neck`: degrees, plus = carried higher; `sway`: how much the body rolls from side to side, 1 is normal.

`spring` on a tail or an ear: 1 is normal, 0.5 is limp, 2 is stiff, 0 turns it off.

## How it attacks
The attack belongs to the way it moves: a cat pounces, a bear swipes, a horse rears (and gets a `kick` too), a heavy beast throws its head up, a crocodile lashes, an ogre smashes with both fists, a snake strikes. To choose yourself, on the spine: `"attack": "bite"`. Two or more give extra buttons: `"attack": "rear kick"`.

- Four legs: `bite`, `pounce`, `swipe`, `rear`, `kick`, `gore`, `lash`
- Two legs: `smash` (both fists), `swing` (one hand)
- Six legs or more: `strike`. No legs: always the strike of a snake

## Voice
On the spine: `"voice": "roar"` (default), or `"snarl howl"` for wolves and dogs, or `"none"`. Without legs the default is `"hiss"`.

## Common mistakes
- Legs too thin where they meet the body. The first leg point needs a wide half height (0.10 or more on a wolf).
- The belly as thick as the chest. Most animals are deepest at the chest and slim before the hips.
- The whole animal made of even sausages. Change the widths from point to point.
- A head too big or too small: measure it against the body. Horse head: a bit shorter than the neck. Wolf head: a quarter of the body length.
- Eyes standing out like buttons, or both on the front of a prey animal. Horses, deer and rabbits have them on the sides.
- Colours too dark: the kit adds shadow by itself. Pick the colour you would see in full sun.
