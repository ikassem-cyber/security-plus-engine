#!/bin/bash
S=/tmp/claude-1000/-home-kassemi-projects-security-plus-engine/1a3c9bed-3e34-42d6-bf58-2645480502c5/scratchpad; w=$1; shift
for a in "$@"; do IFS='|' read -r f p n <<< "$a"; n=${n:-1}; r=$(python3 $S/srch.py $S/fetched/$f.txt "$p" $w $n | tail -1); echo "[$f|$p] ${r:-NOT FOUND}" | cut -c1-$((w+140)); done
