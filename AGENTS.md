# For the agent: start here

The user gives you one picture (or a description) and wants 3D assets for a game. You need no 3D knowledge and write no 3D code: you read pictures, write down numbers, look at the result and correct it. A small, cheap model is enough for most kits; `sculpt/` is made for a strong one (Opus).

## 1. What is it?

Look at the picture and pick the kit. Read its guide completely before you begin. Do all `./kit` commands in that kit's folder.

| In the picture | Folder | Guide |
|---|---|---|
| a whole place with several things in it | `scene/` | `INSTRUCTIONS.md` |
| an animal, monster, robot, or a very simple character whose clothes are only painted on | `creatures/` | `PICTURES.md`, and `INSTRUCTIONS.md` for movements |
| a puppet or plush toy of cloth, wool and separate clothes | `figures/easy/` | `INSTRUCTIONS.md` |
| a building, vehicle, prop, plant | `environment/easy/` | `scene/PIECES.md` for a single thing, `INSTRUCTIONS.md` for a building at full quality |
| **a person or figure with clothes, armour or gear of its own, in any style** (soldier, knight, wizard, realistic, painted, anime, toy, statue) | `sculpt/` | `FAST.md` for a strong model (Opus), with `STYLES.md`; look things up in `SCULPT.md`. Movements and game file: `MOVE.md` |

On Windows only `sculpt/` and `picturekit/draw.sh` are prepared: read `sculpt/WINDOWS.md` first.

If you are unsure, ask the user one question.

## 2. Pictures first

One picture shows one side. The kits need the thing from several sides, flat, on a plain background. Each guide says which pictures it needs and has the prompts for them. `picturekit/README.md` has the general rules and the checks.

**Ask the user once, before the first picture is made:** "I need about N more pictures of this from other sides. Shall I have them drawn with Codex (this sends your picture and its description to OpenAI), or do you want to make them yourself from my prompts?" Without a yes, give the user the prompts and the folder to put the pictures in.

Look at every picture that comes back. Pictures from an image generator often disagree with each other. If two views contradict each other in something that matters, show the user both and ask one plain question. Do not guess.

## 3. Build, look, correct

- Build, look at the pictures the kit makes, name the worst three faults, fix them, build again. The guides say how many rounds. After two rounds without a visible gain, stop.
- A higher score is not always a better model. Your eyes decide.
- If a round looks worse, go back to the last good one.
- If you can start helpers, give each its own thing. Two helpers never work on the same thing.
- Do not edit anything in a `lib/` folder. If a kit stops with an error of its own, tell the user what it said.

## 4. Show it

Show the user the comparison picture (theirs beside yours) and say honestly what still differs. Characters: also show the T pose, the A pose and a few movements. Then give the path of the `.glb`.
