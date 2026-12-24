export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
e=evolve/evolve; $e build; R=/tmp/row; python3 trial/neighbours.py
count() { tr -s '\n ' ' ' < $1 | grep -oE '\(log ' | wc -l; }
asked() { local s=$(date +%s.%N); timeout 300 "${@:2}" > /tmp/said 2>&1 < ${IN:-/dev/null}; r=$?; echo "$1: exit $r, $(count /tmp/said) logs, $(awk -v a=$s -v b=$(date +%s.%N) 'BEGIN{printf "%.2f",b-a}') s; $(tr -s '\n ' ' ' < /tmp/said | grep -oE '\(stopped [a-z]+\)|\((refused|error|unproved)[^()]*' | sort | uniq -c | head -4 | tr '\n' ' ') $(head -c 160 /tmp/said | tr '\n' ' ')"; }
for q in one bare mixed all; do IN=$R/$q asked "standing $q (row)" $e session -p $R/problem; done
IN=$R/all-engine asked "standing all (engine)" $e session -p framework/first/conversing
for d in 8 16 24; do asked "candidates $d, row as it stands" $e ask -p $R/problem candidates $d "(row $(cat $R/term))"; done
asked "candidates 24, one left out" $e ask -p $R/problem candidates 24 "(row $(cat $R/left))"
asked "candidates 24, two swapped" $e ask -p $R/problem candidates 24 "(row $(cat $R/swapped))"
for b in 64 1000; do asked "candidates 24, a new name at one place, budget $b" $e ask -p $R/problem --budget $b candidates 24 "(row $(cat $R/hole))"; tr -s '\n ' ' ' < /tmp/said | grep -oE 'turns_home.turns_home \(passes.and_then \(?[a-z_]+\.' | sort | uniq -c | sort -rn | head -20; done
asked "parts 2, a new name at one place" $e ask -p $R/problem parts 2 "(row $(cat $R/hole))"; head -c 2500 /tmp/said
for p in turns_home repeats_wait; do mkdir -p /tmp/o-$p; echo "== instead $p"; time DEPTH=16 PROBLEM=$R/problem SELECTION=$R/row-log framework/tools/instead $p /tmp/o-$p; done
for f in /tmp/o-turns_home/passes.and_then /tmp/o-turns_home/*and_then*; do [ -f $f ] && tail -1 $f; done
echo "== instead in the engine"; mkdir -p /tmp/oe; time DEPTH=16 SELECTION=$R/engine-log ONLY='and_then|few_begin' framework/tools/instead turns_home /tmp/oe
