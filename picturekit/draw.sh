#!/usr/bin/env bash
# ./draw.sh OUT.png PROMPT.txt [ATTACHED.png ...] : one picture through Codex CLI (goes to OpenAI, uses the ChatGPT plan).
# Codex works in a new empty folder and is given only the prompt and the attached pictures.
full() { echo "$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"; }
out="$(full "$1")"; txt="$(full "$2")"; shift 2; a=(); for i in "$@"; do a+=(-i "$(full "$i")"); done
d=$(mktemp -d "${TMPDIR:-/tmp}/draw.XXXXXX"); t0=$(date +%s)
{ echo "Use your built-in image generation tool to make exactly ONE picture from the description below. Pass the description on as it is; do not add things to it. Do not draw it with code. Afterwards copy the finished picture file to ./picture.png in this folder and answer only: done. If you cannot make pictures, answer: cannot."; [ ${#a} -gt 0 ] && echo "The attached picture is the reference: use it as an input image, so that the character stays exactly the same."; echo; echo "DESCRIPTION:"; cat "$txt"; } > "$d.prompt"
codex exec --ignore-user-config --ignore-rules --no-read-memories --ephemeral --skip-git-repo-check -s workspace-write -C "$d" "${a[@]}" - < "$d.prompt" > "$d.log" 2>&1
if [ -s "$d/picture.png" ]; then cp "$d/picture.png" "$out"; echo "OK $out $(( $(date +%s)-t0 )) s"; else echo "NO PICTURE after $(( $(date +%s)-t0 )) s, log $d.log"; tail -15 "$d.log"; fi
