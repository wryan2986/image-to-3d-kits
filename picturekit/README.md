# Pictures: make, check, redraw

One description in, a full set of pictures that a 3D build can trust out. Works for any art style. Needs python3, ImageMagick and an agent that can start small helpers (Haiku is enough).

1. `./pics new NAME`, then fill in `subjects/NAME/plan.json`: description, pieces, and things that can be counted ("3 buttons").
2. `./pics prompts NAME` writes every prompt, in the order they must be made. If the user has said yes to Codex making pictures, set `draw_with` to `codex` and `./pics draw NAME` makes them side by side. Otherwise give the prompts to the user.
3. `./pics check NAME` runs the plain checks and prints one line per helper. Start all of them at once.
4. `./pics checked NAME` compares what they saw with the plan.
5. `./pics redraw NAME` makes only the bad ones again (two tries, then it prints one question for the user), then check again.
6. The user must like the concept first: `./pics approve NAME`. All other pictures are made from it.

**Helpers are never told what is expected.** They write down what they see ("view 2: front", "4 buttons"); the kit compares.

| Found by | What |
|---|---|
| Kit, no AI | cut off, number of views, views of different height, front and back outline differ, back is a copy of the front, a colour the concept lacks |
| One helper is enough | wrong count; figure or head tilted or seen from the wrong side |
| Both helpers must agree | missing sleeve and other nonsense, differs from the concept, views that disagree (braids in front in one view, on the back in another) |

When views disagree the kit does not redraw: it prints a question for the user, because only they know which view is right.

Test results: `RESULTS.md`, pictures in `before-after.jpg`.
