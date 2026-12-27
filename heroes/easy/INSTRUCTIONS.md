# How to build a person from picture sheets

You do not write any 3D code. You fill in one file, `people/<name>/person.json`, with numbers you read off pictures. The tool builds the person, measures it against the paintings and tells you what is wrong.

**Do the steps in order. Do not skip any.** Do not edit anything in `lib/` or `../lib/`. Do not touch `../people/` folders that are not yours.

Run every command in this folder (`heroes/easy`). Below, the person is called `rolf`. Use your person's name. The tool writes `people/rolf/...`: that is `../people/rolf/...` from here.

If the tool prints `STOP`, read it and do what it says. If it says the tool itself broke, stop and tell the user.

---

## Step 1. Start

You need a folder with six pictures. Their names end in 1 to 6: 1 face, 2 head from three sides, 3 hair, 4 body in undergarments (front, side, back), 5 outfit (front, side, back), 6 gear.

**Is there a folder called `pieces` in it instead of sheets 5 and 6?** Then read `PIECES.md` now. It says what is different.

Three more help a lot, if they are there: 7 arms straight up (left side, right side, front), 8 arms out (front, back), 9 seen from four corners. The tool finds them by itself.

```
./kit new rolf ../sheets/rolf --man
```

Use `--woman` for a woman. Then look at the outfit and gear sheets: `../refs/rolf/rolf-5.png` and `../refs/rolf/rolf-6.png`. Get to know what this person wears. If there are sheets 7, 8 and 9, look at them too: `../refs/rolf/rolf-7.png` and so on. They show what an arm hides on sheet 5.

**The pictures do not always agree with each other.** A braid may be on the other side, or a buckle may look like a braid. Sheet 5 decides about clothes, sheet 4 about the body, sheet 1 about the face, sheet 3 about the hair. Write down what you saw that did not agree, and put it in your report.

## Step 2. The face points

Look at `../people/rolf/eyes.png`. The tool has guessed the eyes. It is usually close.

- **Green** line: must lie on the edge of the upper lid, where the eye white or iris begins. Not on the eyelashes. Not on the fold above.
- **Blue** line: must lie on the edge of the lower lid.
- **Yellow** circle: must lie on the outer edge of the coloured part of the eye. Its top may be hidden under the lid.

The numbers on the edges are the numbers in `person.json`. y grows downwards. `inner` is the corner beside the nose, `outer` the corner beside the ear, `top` the highest point of the upper lid, `bottom` the lowest point of the lower lid. `iris` is [x, y, radius]. "left" means the eye on the left of the picture.

If a line is off by more than 2, change the number, then run `./kit eyes rolf` and look again. Two or three rounds is enough.

Now look at `../people/rolf/grid-face.png` and set:

- `"neck"`: [x of the left edge of the neck, x of the right edge], read halfway down the neck.
- `"look"`: open `looks.jpg` and pick the hair that is closest in SHAPE. Do not worry about colour. The names are only names of hair shapes. Men: aldric, gideon, harrow, ansel (bald). Women: maud, kestrel, ashka, ysolde.
- `"hair_colour"`: read it off the picture. Put a small box on a clean, middle-bright spot of the hair: `./kit colour rolf face 420 200 470 240` (left, top, right, bottom). Use the first colour it prints, like `"#553322"`.
- `"beard"`: none, short or full.
- `"pose"`: `arms_down`, `fists_down`, `hold_right` (holds something in the right hand), `hold_both`, `offer_right` (right hand held out, palm up) or `as_painted`.

## Step 3. Body and head

```
./kit body rolf
```

Look at `../people/rolf/body.jpg`. The grey body must fill the red line, except the hair and the undergarments. Look at `../people/rolf/head-shape.jpg`. The grey face must have the same eyes, nose, mouth and jaw as the painting. If the eyes look torn or bulging, your eye points are wrong: go back to step 2.

```
./kit head rolf
```

Look at `../people/rolf/head.jpg`. Hair shape wrong: change `look`. Colour wrong: change `hair_colour`. Then run it again. The hair will be close, not the same.

## Step 4. Write down everything this person wears

Look at `../people/rolf/grid-front.png`, `grid-side.png` and `grid-back.png`. If there is a `grid-side2.png`, that is the other side of the person: things hang there that you cannot see anywhere else. With sheet 7, the arm is cut away below the armpit in both side pictures. That is on purpose. In `person.json`, `"seen"` has a line for each kind of thing. Replace every `"?"` with how many there are, 0 if none. Do not delete lines. Make `"thing"` more exact, like `"red vest with gold studs"`. You will fill in `"parts"` as you make them.

## Step 5. The clothes

Read `CLOTHES.md` now. Look at the finished example too: `example/person.json` and `example/compare.png`.

**First only the big pieces:** trousers, boots, shirt and sleeves, vest or bodice, skirt. Not the small things yet. Use the types `trousers`, `sleeves` and `gloves` for those (bracers are `sleeves` too): they need only one or two numbers and cannot leave gaps. **Compare the two arms.** If they are not the same, make one part for each, with `"arms": "one"`.

For each piece, zoom in and read its corners. Do not guess:

```
./kit zoom rolf outfit 200 380 460 580
```

The numbers are left, top, right, bottom. Then look at `../people/rolf/zoom.png`. Other pictures: `props`, `face`, `side2`.

Hints:
- Go round the piece in order. Do not jump across.
- At the outer edge of the body, put the points right on the edge of the figure or a little past it. The tool then wraps the piece round the side by itself.
- Where one piece goes under another, let the lower one run 10 to 20 further under it. No bare skin will show.
- Give both `front` and `back`. A piece with only a front has no back.
- A coat or vest that goes on below the belt: make the top as `fitted`, and the part below the belt as `skirt`.
- **A skirt or coat with a ragged, pointed or slanting hem:** go along the hem point by point, down into every tip and up into every gap. Do this in `front`, `back` and also `side`. `rows` must reach down to the lowest tip.
- Small things on the side of the body (a pouch, a buckle): use `"view": "side"` with numbers from `grid-side.png`. Things on the other side: read them from the front or back picture.
- `./kit new` told you where the middle of the body is in the front and back pictures. For `half` outlines, use these two numbers for the points on the middle line. If you lost them: `./kit new rolf ../sheets/rolf --man --again` prints them again and keeps your file.

```
./kit build rolf
```

It takes half a minute. Look at `../people/rolf/compare.png`: painting, your pieces in colours, and the differences. The numbers along the edges are the same numbers as in the grid pictures. The black boxes 1 to 7 in the bottom row show where the differences in the list are.

| The tool says | Do this |
|---|---|
| BARE | The painting has clothes there. Make the piece bigger there |
| COVERED | The painting shows skin there. Pull the outline back |
| STICKS OUT | Your piece is too wide there. Hands and shoulders may be off a little: ignore them |
| MISSING | The painting has something there and you have nothing |
| HIDDEN | Something covers this part. Put it later in the list |
| PARTS THAT FAILED | Fix this first. It says why |

**Change one to three things, then build again.** Always start with number 1 in the list. If the score drops: `./kit undo rolf`.

**When the big pieces are right, add the small ones:** belt, buckle, collar, studs, straps, bags, rings, fur. Bags and weapons are cut out of the gear sheet: read the box round them on `../people/rolf/grid-props.png`. The box must hold the whole thing and nothing else.

If something in the painting covers another thing by accident, such as a hand in front of the vest, or a small area can never be right, list it under `"ignore"` as an outline: `"ignore": [[[640,420],[700,420],[700,500],[640,500]]]`. Use this at most twice, and say so in your report.

(This is not needed for the arm in the side picture when there is a sheet 7.) If a hand or a bag in the painting leaves its own colour printed on the cloth behind it, add to `"hide"`: `{"what": "hand on the skirt", "shape": [[x,y],[x,y],[x,y]], "colour_from": [x, y]}`. The shape goes round the stain on the outfit sheet, and `colour_from` is a clean spot of the same cloth.

## Step 6. Look, write it down, fix it, look again

Numbers cannot see everything. Your eyes can. Do this loop when the numbers are good (the build says PASS), or when the tool says you have tried enough. There are at most 4 rounds. The first look does not count: a round is finished when you have answered better or worse.

First make a real picture: `./kit look rolf`. It takes one to three minutes.

To see what the arms and weapons hide, run `./kit poses rolf` once per round (two to four minutes). It makes `people/rolf/poses.jpg`: T pose on top, A pose below, hands empty. Look for holes, smears and flat patches on the sides, under the arms and at the waist. Do not change `"pose"` for this.

**If you can start helpers, let them do the looking.** They did not build it, so they see more, and it costs very little.

- `./kit review rolf`, then `./kit judge rolf`. The kit prints a few lines. Start one new helper for each line, all at the same time, and give each exactly its line and nothing else. The cheapest model is good enough.
- When all have answered: `./kit judged rolf`. It writes the faults down for you. Fix them as in steps 3 to 5 below.
- Then `./kit review rolf`, `./kit judge rolf`, helpers, `./kit judged rolf`. Now two helpers compare your best round with the new one without knowing which is which. Only if both take the new one it stays. If they do not agree, there is no clear gain: the best round comes back and you finish.
- Do not argue with the answer, do not tell helpers what you changed, and never open or write an `answers.json` yourself.

If you cannot start helpers, do it with your own eyes:

1. `./kit review rolf` makes big pictures, the painting on the left and yours on the right. There are up to six: front, side, back, side2 (the other side), corner and head. In side2 and corner the arms are held differently in the painting. Look at the clothes there, not at the arms. Open **every one** and compare from top to bottom.
2. Write down each thing that is wrong, worst first, at most five: `./kit fault rolf front "the left bracer has a hole at the elbow, it should be whole"`. Say what, where, and what it should be. Write it down even if you do not know yet how to fix it.
3. Fix the first one. `./kit build rolf`. You may fix two or three faults, then `./kit look rolf` once, because the pictures come from the last look.
4. `./kit check rolf 1` shows the painting, before, and now, side by side. Look. Really gone: `./kit fixed rolf 1`. Not gone: change something else and check again.
5. Do the same for **all** the other faults in this same round. Do not stop after the first one. Try every fault at least once. If three different tries did not help: `./kit leave rolf 1 "why it cannot be done"`. If you searched the parts list and nothing there can make it: `./kit leave rolf 1 "no part: a cape"`. That is useful to the user, so say exactly what is missing.
6. `./kit review rolf` again. That is the next round. **The tool first shows your best round beside this one.** Go through every view. Can you name something that got worse? Then `./kit worse rolf "the belt is gone"`: the best round comes back. If most of it is better but one or two pieces are worse, bring only those back: `./kit putback rolf vest belt`, then build and review again. This costs no round. If you cannot name anything, `./kit better rolf`. Look at the pictures for this, not at the score: a difference under 1 point means nothing.
7. When a review finds nothing more: `./kit clean rolf`.

A fault you can see is more important than the score. If a real fix lowers the score by a point, keep the fix.

If you can start a helper, let the helper do 1 and 2 and the better-or-worse answer. Someone who did not build it sees more. Tell it only the name and "do steps 1 and 2 of the loop in INSTRUCTIONS.md".

**Then compare all your rounds one last time:** `./kit pick rolf`. It shows them in mixed order, without numbers. The last round is not always the best one. Choose the one that looks most like the painting (`./kit pick rolf B`). If you can start a helper, let the helper choose.

If you worded a fault badly, change the words: `./kit refault rolf 1 "better words"`.

Then answer the six questions the tool shows, honestly, and finish: `./kit final rolf yes yes yes yes yes yes`

The six questions:

1. Is every piece of clothing in the painting also on your person?
2. Is every edge clean, with no holes, no torn bits, and no skin showing through?
3. Do the layers lie in the right order (belt over vest, boots over trousers)?
4. Does the back look finished?
5. Is everything held or hanging in the right place and the right size?
6. Is the hair and face clearly the same person?

This takes about ten minutes. Look at `../out/rolf/rolf-final.jpg`.

**Do not hand it back half done.** Go on until it passes and you can say yes to the six questions, or until the limit here. If two or three changes did not help, zoom in and read the outline again from scratch. A bag that is worn but is not on the gear sheet: make it a `panel` with `"puffy": 0.03`. Things you were told to leave out: put `"count": 0` and say so in the report.

**When to stop:** after the 4th round, or when a review is clean. Most people take 8 to 20 builds. If you have 12 builds or more and the tool says you have tried enough, run `./kit undo rolf`, `./kit look rolf`, then `./kit final rolf --anyway`, and say clearly that it did not pass.

## Step 7. Report

Tell the user: the name, the score, passed or not, the six answers, anything you left out, and where `rolf-final.jpg` is. Do not say it is perfect.

**Tell the user a stronger model is needed for:** hair that is not like any of the eight, capes and cloaks, wings, a mechanical arm, animals, two people touching.

## Mistakes other people make

- Mixing up x and y. A point is `[across, down]`.
- Using front numbers for the back. Back x is over 900.
- Making an outline `half` and then drawing the whole piece.
- Making things smaller to raise the score. A missing sleeve is worse than a wide one.
- Forgetting the comma between parts, or adding one after the last.
