#!/bin/bash
# usage: glf.sh term1 term2 ... -> fetch NIST glossary pages in parallel (skip if exists)
S=/tmp/claude-1000/-home-kassemi-projects-security-plus-engine/1a3c9bed-3e34-42d6-bf58-2645480502c5/scratchpad
for t in "$@"; do [ -f $S/fetched/nist-$t.txt ] || echo $t; done | xargs -P 8 -I{} bash $S/fetch.sh nist-{} https://csrc.nist.gov/glossary/term/{} >/dev/null
for t in "$@"; do W=${W:-300} python3 $S/gl2.py $S/fetched/nist-$t.txt; done
