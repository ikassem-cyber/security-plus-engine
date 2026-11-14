#!/bin/bash
# usage: fetch.sh slug url  -> fetched/slug.raw + fetched/slug.txt (raw text, whitespace-normalised)
d=/tmp/claude-1000/-home-kassemi-projects-security-plus-engine/1a3c9bed-3e34-42d6-bf58-2645480502c5/scratchpad/fetched
code=$(curl -sS -L -m 60 -A "Mozilla/5.0" -o "$d/$1.raw" -w "%{http_code}" "$2")
echo "$1 $code $(stat -c %s "$d/$1.raw") $2" >> "$d/fetchlog.txt"
python3 -I /tmp/claude-1000/-home-kassemi-projects-security-plus-engine/1a3c9bed-3e34-42d6-bf58-2645480502c5/scratchpad/totext.py "$d/$1.raw" "$d/$1.txt"
echo "$1 $code"
