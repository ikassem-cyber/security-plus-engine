#!/bin/bash
# usage: df.sh "slug url" ... parallel doc fetch (skip existing)
S=/tmp/claude-1000/-home-kassemi-projects-security-plus-engine/1a3c9bed-3e34-42d6-bf58-2645480502c5/scratchpad
for a in "$@"; do set -- $a; [ -f $S/fetched/$1.txt ] || echo "$1 $2"; done | xargs -P 6 -n 2 bash $S/fetch.sh
