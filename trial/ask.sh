set -o pipefail
unset SELECTION PROBLEM SERVE_CONFIG
export RATTLE_SDK EVOLVE_HOME EVOLVE_HOST=$PWD
g=framework/first/guard
mkdir -p /tmp/l
echo "#### start"
admit() { evolve/evolve admit guard_play guard_pool > /tmp/l/said 2>&1 || { grep -A6 "goal\|error" /tmp/l/said | cut -c1-400 | head -60; echo "#### stop"; exit 0; }; }
timed() { local a b c; a=$(date +%s%N); $g/play $1 1 > /tmp/l/one 2>&1; b=$(date +%s%N); $g/play $1 $(seq 201) > /tmp/l/out 2>&1 || tail -c 2000 /tmp/l/out; c=$(date +%s%N); echo "one draw $(((b-a)/1000000)) ms, 201 draws $(((c-b)/1000000)) ms, so 200 draws $(((c-2*b+a)/1000000)) ms"; }
stops() { grep -E "^draw [0-9]+: Stop|^draw [0-9]+: *$|refused|unmet" /tmp/l/out | sed -E 's/^draw [0-9]+: //' | sort | uniq -c | cut -c1-220; }
numbers() { sed -nE 's/^draw [0-9]+: Number\. (.*)$/\1/p' /tmp/l/out | sed -nE 's/^(A crowd[^:]*: no reply sat out more than|Long prompts beside short ones:) ([0-9.]+) (.{0,28}).*/\1|\3|\2/p' | sort -t'|' -k1,2 | awk -F'|' '{ k = $1 " .. " $2; n[k]++; s[k] += $3; if (!(k in a) || $3 < a[k]) a[k] = $3; if ($3 > b[k]) b[k] = $3 } END { for (k in n) print "   " k ": mean", s[k] / n[k], "least", a[k], "most", b[k] }'; }
for f in 100 50 0; do sed "s/room_kept.room_kept memory [0-9]*/room_kept.room_kept memory $f/" $g/flagged/twins_unchecked > /tmp/l/kept-$f; done
nproc
admit
grep -m1 "^" /dev/null
for log in framework/first/sharing-log /tmp/l/kept-100 /tmp/l/kept-50 /tmp/l/kept-0; do echo "== $log"; timed $log; stops; numbers; done
$g/judged /tmp/l/one | cut -c1-600
echo "== other backs"; timed framework/first/conversing-log; stops; numbers
for at in framework/passed-over main; do git checkout -q origin/$at -- library/engine/guard_play library/engine/guard_pool; admit; echo "== $at"; timed framework/first/sharing-log; stops; done
echo "#### stop"
exit 0
