# Clothes and gear you can make

Every piece goes into `"parts"` in `person.json` as one line:

```
{"name": "vest", "type": "fitted", "zone": "body", "material": "leather", "outline": "half", "front": [[332,398],[332,316],[287,190],[214,203],[205,398]], "back": [[1205,398],[1205,181],[1143,152],[1092,202],[1072,398]]}
```

`name` is your own word for it. `type` is one of the headings below. **Order matters: write the inside layers first** (trousers, boots, shirt, then vest, then belt, then buckles and bags).

**Numbers** are read off the pictures with numbers on the edges: `grid-front.png`, `grid-side.png`, `grid-back.png`. The first number of a point is across (x), the second is down (y). **y grows downwards.** Front numbers for x are small, back numbers are big (over 900), because all three figures are on one sheet. That is right. Never subtract anything.

**Outlines** (`front`, `back`) are a list of points going round the edge of the piece, in order, like joining dots. 6 to 15 points is enough. Three ways to give them with `outline`:

| `outline` | You draw | Use for |
|---|---|---|
| `"whole"` | all the way round the piece | anything that is not the same left and right |
| `"half"` | only the half on the LEFT of the picture, up to the middle line of the body | vest, bodice, shirt. The tool copies it to the other side |
| `"pair"` | only the one on the LEFT of the picture | sleeves, bracers, gloves, leg armour. The tool makes the other one |

With `half`, the points on the middle line must all have the same x: the middle of the body in that picture.

**`twin: true`** on small things makes a second one on the other side.

**Colours of cloth are painted on from the picture by itself.** You never choose the colour of a `fitted`, `skirt`, `panel`, `belt` or `boots`. Only small things and trims need `colour`. Read it off the picture: `./kit colour rolf outfit 280 405 292 412` prints the colour of that box. Write it like `"#8A5A2B"`, or `"#C9A24B metal"` for metal. Ready colours, if one fits: gold, silver, iron, dark_leather, brown_leather, black, white, linen, dark_red, red, blue, green, rope, wood.

**Materials** only say how it shines: cloth, velvet, leather, metal, fine_cloth. Shirts and trousers are `cloth`.

**`fit`**: `tight` for things under other things, `normal`, `loose` for baggy sleeves, `thick` for heavy coats.

### fitted
Cloth or armour that follows the body: shirt, bodice, vest, trousers, sleeve, bracer. Give its outline on the front picture and on the back picture. side is an extra outline on the side picture, for the edge under the arm; most pieces do not need it.

- `zone` **needed**: one of: body, arms, legs
- `material` **needed**: one of: cloth, velvet, leather, metal, fine_cloth
- `front`: list of [x, y]
- `back`: list of [x, y]
- `side`: list of [x, y]
- `outline`: one of: whole, half, pair (normally whole)
- `fit`: one of: tight, normal, loose, thick (normally normal)
- `piece`: name of one of the pieces
- `folds`: number (normally 1.0)
- `trim`: a colour read off the picture ("#8A5A2B", or "#C9A24B metal" for metal) or a ready one: gold, silver, iron, dark_leather, brown_leather, black, white, linen, dark_red, red, blue, green, rope, wood
- `covers_shoulder`: true or false (normally false)

### trousers
Trousers, leggings or tights: both whole legs, all round. No outline needed. top is the row of the waist; bottom is the row of the hem (leave it out when boots cover the hem).

- `top` **needed**: whole number
- `material` **needed**: one of: cloth, velvet, leather, metal, fine_cloth
- `bottom`: whole number
- `fit`: one of: tight, normal, loose, thick (normally normal)
- `folds`: number (normally 1.0)

### sleeves
A pair of sleeves or bracers, all round the arm. Give only two short lines across an arm in the FRONT picture: top_edge is the line nearest the shoulder, bottom_edge the line nearest the hand. Each line is two points, one on each side of the arm. Are the two arms different? Make one part for each arm, with "arms": "one", and draw the lines on the arm you mean.

- `top_edge` **needed**: [[x, y], [x, y]]
- `bottom_edge` **needed**: [[x, y], [x, y]]
- `material` **needed**: one of: cloth, velvet, leather, metal, fine_cloth
- `arms`: one of: both, one (normally both)
- `piece`: name of one of the pieces
- `fit`: one of: tight, normal, loose, thick (normally normal)
- `folds`: number (normally 1.0)
- `trim`: a colour read off the picture ("#8A5A2B", or "#C9A24B metal" for metal) or a ready one: gold, silver, iron, dark_leather, brown_leather, black, white, linen, dark_red, red, blue, green, rope, wood

### gloves
Gloves that cover the whole hand and all fingers. top_edge is one short line across the arm in the FRONT picture, where the glove begins: two points, one on each side of the arm. Only one glove? Use "arms": "one" and draw the line on that arm. A long cuff over it is a "sleeves" part.

- `top_edge` **needed**: [[x, y], [x, y]]
- `material` **needed**: one of: cloth, velvet, leather, metal, fine_cloth
- `arms`: one of: both, one (normally both)
- `trim`: a colour read off the picture ("#8A5A2B", or "#C9A24B metal" for metal) or a ready one: gold, silver, iron, dark_leather, brown_leather, black, white, linen, dark_red, red, blue, green, rope, wood

### skirt
Cloth that hangs loose from the waist or hips: skirt, coat tails, robe. The tool reads the outer edges off the picture. Outlines are only needed if it does not go all the way round, or if its hem is not straight: then give front, back and side, following every point of the hem.

- `rows` **needed**: [top y, bottom y]
- `material` **needed**: one of: cloth, velvet, leather, metal, fine_cloth
- `front`: list of [x, y]
- `back`: list of [x, y]
- `side`: list of [x, y]
- `outline`: one of: whole, half, pair (normally whole)
- `left_edge`: list of [x, y]
- `piece`: name of one of the pieces
- `right_edge`: list of [x, y]
- `folds`: number (normally 1.0)
- `trim`: a colour read off the picture ("#8A5A2B", or "#C9A24B metal" for metal) or a ready one: gold, silver, iron, dark_leather, brown_leather, black, white, linen, dark_red, red, blue, green, rope, wood

### panel
An extra layer lying on something you already made: flap, collar piece, pocket, armour plate, rolled cuff.

- `on` **needed**: name
- `material` **needed**: one of: cloth, velvet, leather, metal, fine_cloth
- `front`: list of [x, y]
- `back`: list of [x, y]
- `outline`: one of: whole, half, pair (normally whole)
- `raise`: number (normally 0.006)
- `piece`: name of one of the pieces
- `puffy`: number (normally 0.0)
- `trim`: a colour read off the picture ("#8A5A2B", or "#C9A24B metal" for metal) or a ready one: gold, silver, iron, dark_leather, brown_leather, black, white, linen, dark_red, red, blue, green, rope, wood

### belt
A belt round the waist.

- `front_rows` **needed**: [top y, bottom y]
- `material` **needed**: one of: cloth, velvet, leather, metal, fine_cloth
- `back_rows`: [top y, bottom y]

### boots
A pair of boots. top is the row where they start. cuff is the turned-down part, if any.

- `top` **needed**: whole number
- `piece`: name of one of the pieces
- `cuff`: [top y, bottom y]
- `heel`: true or false (normally true)
- `sole`: a colour read off the picture ("#8A5A2B", or "#C9A24B metal" for metal) or a ready one: gold, silver, iron, dark_leather, brown_leather, black, white, linen, dark_red, red, blue, green, rope, wood (normally dark_leather)

### shoes
A pair of low shoes.

- `heel`: true or false (normally false)
- `sole`: a colour read off the picture ("#8A5A2B", or "#C9A24B metal" for metal) or a ready one: gold, silver, iron, dark_leather, brown_leather, black, white, linen, dark_red, red, blue, green, rope, wood (normally dark_leather)

### shirt_collar
A folded, open shirt collar. front_y and back_y are the rows where it meets the neck.

- `front_y` **needed**: whole number
- `back_y` **needed**: whole number
- `colour` **needed**: a colour read off the picture ("#8A5A2B", or "#C9A24B metal" for metal) or a ready one: gold, silver, iron, dark_leather, brown_leather, black, white, linen, dark_red, red, blue, green, rope, wood
- `size`: number (normally 1.0)

### strap
A flat strap through points on one picture. Use 3 or more points.

- `view` **needed**: one of: front, side, back
- `points` **needed**: list of [x, y]
- `width` **needed**: number
- `colour` **needed**: a colour read off the picture ("#8A5A2B", or "#C9A24B metal" for metal) or a ready one: gold, silver, iron, dark_leather, brown_leather, black, white, linen, dark_red, red, blue, green, rope, wood
- `twin`: true or false (normally false)

### rope
A twisted rope or braid through points on one picture.

- `view` **needed**: one of: front, side, back
- `points` **needed**: list of [x, y]
- `width` **needed**: number
- `colour` **needed**: a colour read off the picture ("#8A5A2B", or "#C9A24B metal" for metal) or a ready one: gold, silver, iron, dark_leather, brown_leather, black, white, linen, dark_red, red, blue, green, rope, wood
- `twin`: true or false (normally false)

### laces
Criss-cross lacing. left and right are the holes, top to bottom, the same number on each side.

- `view` **needed**: one of: front, side, back
- `left` **needed**: list of [x, y]
- `right` **needed**: list of [x, y]
- `colour` **needed**: a colour read off the picture ("#8A5A2B", or "#C9A24B metal" for metal) or a ready one: gold, silver, iron, dark_leather, brown_leather, black, white, linen, dark_red, red, blue, green, rope, wood
- `holes`: a colour read off the picture ("#8A5A2B", or "#C9A24B metal" for metal) or a ready one: gold, silver, iron, dark_leather, brown_leather, black, white, linen, dark_red, red, blue, green, rope, wood
- `width`: number (normally 2.4)
- `twin`: true or false (normally false)

### buckle
A square buckle.

- `view` **needed**: one of: front, side, back
- `at` **needed**: [x, y]
- `size` **needed**: [width, height]
- `colour` **needed**: a colour read off the picture ("#8A5A2B", or "#C9A24B metal" for metal) or a ready one: gold, silver, iron, dark_leather, brown_leather, black, white, linen, dark_red, red, blue, green, rope, wood
- `twin`: true or false (normally false)

### ring
A metal ring lying on the clothes.

- `view` **needed**: one of: front, side, back
- `at` **needed**: [x, y]
- `size` **needed**: number
- `colour` **needed**: a colour read off the picture ("#8A5A2B", or "#C9A24B metal" for metal) or a ready one: gold, silver, iron, dark_leather, brown_leather, black, white, linen, dark_red, red, blue, green, rope, wood
- `twin`: true or false (normally false)

### studs
Round studs or buttons. One point for each.

- `view` **needed**: one of: front, side, back
- `points` **needed**: list of [x, y]
- `size` **needed**: number
- `colour` **needed**: a colour read off the picture ("#8A5A2B", or "#C9A24B metal" for metal) or a ready one: gold, silver, iron, dark_leather, brown_leather, black, white, linen, dark_red, red, blue, green, rope, wood
- `twin`: true or false (normally false)

### medallion
One big round ornament. painted: true takes its pattern from the picture under it; then colour is only the colour of its edge.

- `view` **needed**: one of: front, side, back
- `at` **needed**: [x, y]
- `size` **needed**: number
- `colour` **needed**: a colour read off the picture ("#8A5A2B", or "#C9A24B metal" for metal) or a ready one: gold, silver, iron, dark_leather, brown_leather, black, white, linen, dark_red, red, blue, green, rope, wood
- `ring`: a colour read off the picture ("#8A5A2B", or "#C9A24B metal" for metal) or a ready one: gold, silver, iron, dark_leather, brown_leather, black, white, linen, dark_red, red, blue, green, rope, wood
- `painted`: true or false (normally false)
- `twin`: true or false (normally false)

### fur
Fur growing on something you already made. Give the outline of the furry area.

- `on` **needed**: name
- `colour` **needed**: a colour read off the picture ("#8A5A2B") or a ready one: white, brown, grey, blond
- `front`: list of [x, y]
- `back`: list of [x, y]
- `outline`: one of: whole, half, pair (normally whole)
- `length`: number (normally 0.045)

### pouch
A round thing hanging on the clothes, cut out of the props sheet: bag, bottle, horn. from_props is the box round it on grid-props.png; at is its top middle; height is how tall it is on the outfit picture.

- `from_props` **needed**: [left, top, right, bottom]
- `view` **needed**: one of: front, side, back
- `at` **needed**: [x, y]
- `height` **needed**: number
- `finish`: one of: leather, metal, cloth (normally leather)
- `twin`: true or false (normally false)

### held
A weapon or tool in a hand, cut out of the props sheet. grip is how far down from its top the hand holds it (0 = top, 1 = bottom). length_cm is its real length. strapped: true for a shield: it lies in front of the hand instead of going through it. curved_cm bends a shield round the arm.

- `from_props` **needed**: [left, top, right, bottom]
- `hand` **needed**: one of: right, left
- `length_cm` **needed**: number
- `grip` **needed**: number
- `shape`: one of: flat, round (normally flat)
- `thick_cm`: number (normally 3.0)
- `points`: one of: up, down, forward (normally up)
- `finish`: one of: leather, metal, cloth (normally metal)
- `piece`: name of one of the pieces
- `strapped`: true or false (normally false)
- `curved_cm`: number (normally 0.0)
