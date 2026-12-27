#!/bin/zsh
# ./drawset.sh NAME ... : all pictures of these subjects, wave after wave (concept must be approved)
cd "${0:A:h}"; t0=$(date +%s)
full(){ for i in 1 2 3 4; do r=$(./pics draw $1 2>&1); echo "$r" | grep -v "^Now" | sed -E "s/^/$1 /; s#/.*/work-##"; echo "$r" | grep -q "Nothing to draw" && break; done; }
for n in "$@"; do full $n & done; wait; echo "SETS DONE: $* in $(( $(date +%s)-t0 )) s"
