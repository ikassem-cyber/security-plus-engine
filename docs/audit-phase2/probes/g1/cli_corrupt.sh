#!/bin/bash
# Runs each CLI mode from an isolated temp cwd (relative data/user paths resolve there) with corrupt history files.
SRC=/home/kassemi/projects/security-plus-engine/src
MAIN=$SRC/security_plus_engine/main.py
BASE=/tmp/claude-1000/-home-kassemi-projects-security-plus-engine/d466a85a-b0b7-4dca-a1cb-fdf7e2ec880d/scratchpad/audit/g1/cli
PBQIN=$'1\n1\n1\n1\n1\n1\n1 2\ns\n'
run() { # name file content mode-args stdin
  d=$BASE/$1; rm -rf $d; mkdir -p $d/data/user; printf '%s' "$3" > $d/data/user/$2
  out=$(cd $d && printf '%s' "$5" | PYTHONPATH=$SRC timeout 60 python3 $MAIN $4 2>&1); rc=$?
  tb=$(echo "$out" | grep -c Traceback)
  echo "== $1 [$2] args='$4' rc=$rc traceback=$tb :: $(echo "$out" | grep -E 'Error|Could not|saved|Nothing|Stopped' | tail -2 | tr '\n' ' ' | cut -c1-220)"
  ls $d/data/user | tr '\n' ' '; echo
}
for f in study_history.json pbq_history.json mock_exam_history.json; do
  for c in '{bad' '{"a":1}'; do
    run "pbq-$f-${#c}" $f "$c" "--pbq PBQ-0003" "$PBQIN"
    run "readiness-$f-${#c}" $f "$c" "--readiness" ""
    run "mock-$f-${#c}" $f "$c" "--mock" $'s\ny\n'
    run "adapt-$f-${#c}" $f "$c" "--adaptive-session" $'1\ns\nq\n'
  done
done
for c in '{bad' '[1,"x"]' '[{"question_id":5}]'; do
  run "progress-${#c}" study_history.json "$c" "--progress" ""
  run "coverage-${#c}" study_history.json "$c" "--coverage" ""
  run "review-${#c}" study_history.json "$c" "--review" ""
  run "quiz-${#c}" study_history.json "$c" "--limit 1" $'1\ns\n'
  run "study-${#c}" study_history.json "$c" "--study 1.1" $'q\n'
  run "readiness-list-${#c}" study_history.json "$c" "--readiness" ""
  run "adapt-list-${#c}" study_history.json "$c" "--adaptive-session" $'1\ns\nq\n'
  run "pbq-list-${#c}" pbq_history.json "$c" "--readiness" ""
  run "mock-list-${#c}" mock_exam_history.json "$c" "--readiness" ""
  run "mockrun-list-${#c}" mock_exam_history.json "$c" "--mock" $'s\ny\n'
done
