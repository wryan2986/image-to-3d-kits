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

**Colours of cloth are painted on from the picture by itself.** You never choose the colour of a `fitted`, `skirt`, `panel`, `belt` or `boots`. Only small things and trims need `colour`. Read it off the picture: `./kit colour rolf outfit 280 405 292 412` prints the colour of that box. Write it like `"#8A5A2B"`, or `"#C9A24B metal"` for metal. Ready colours, if one fits: {{COLOURS}}.

**Materials** only say how it shines: {{PAINT}}. Shirts and trousers are `cloth`.

**`fit`**: `tight` for things under other things, `normal`, `loose` for baggy sleeves, `thick` for heavy coats.
