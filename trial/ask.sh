export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
e=evolve/evolve; $e build; R=/tmp/row; python3 trial/neighbours.py
count() { tr -s '\n ' ' ' < $1 | grep -oE '\(log ' | wc -l; }
asked() { local s=$(date +%s.%N); timeout 300 "${@:2}" > /tmp/said 2>&1 < ${IN:-/dev/null}; r=$?; echo "$1: exit $r, $(count /tmp/said) logs, $(awk -v a=$s -v b=$(date +%s.%N) 'BEGIN{printf "%.2f",b-a}') s; $(tr -s '\n ' ' ' < /tmp/said | grep -oE '\(stopped [a-z]+\)|\((refused|error|unproved)[^()]*' | sort | uniq -c | head -4 | tr '\n' ' ') $(head -c 160 /tmp/said | tr '\n' ' ')"; }
for q in one bare mixed all; do IN=$R/$q asked "standing $q (row)" $e session -p $R/problem; done
IN=$R/all-engine asked "standing all (engine)" $e session -p framework/first/conversing
