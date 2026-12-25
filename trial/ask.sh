set -o pipefail
unset SELECTION PROBLEM
export RATTLE_SDK EVOLVE_HOME
export EVOLVE_HOST=$PWD
unset SERVE_CONFIG
g=framework/first/guard
echo "#### start"
s=$SECONDS
evolve/evolve admit guard_play guard_pool 2>&1 | tail -c 5000
$g/all-answers | grep -v "^ok"; echo "all-answers $?"
mkdir -p /tmp/l
swap() { sed "s/shortest_prefill\.shortest_prefill/$2/g" $1 > /tmp/l/$3; }
grep -o "[a-z_]*prefill\.[a-z_]*" framework/first/conversing-log framework/first/welcoming-log | sort | uniq -c
swap framework/first/conversing-log longest_output.longest_output longest-log
swap framework/first/conversing-log least_owed.least_owed owed-log
for log in framework/first/conversing-log /tmp/l/longest-log /tmp/l/owed-log framework/first/welcoming-log framework/first/sharing-log; do
  echo "== $log"; $g/play $log $(seq 40) > /tmp/l/out 2>&1 || tail -c 1500 /tmp/l/out
  grep "^draw 1:" /tmp/l/out
  sed -nE 's/.*Number\..* waited ([0-9]+) rounds.*/\1/p' /tmp/l/out | awk '{ s += $1; n++ } END { print "mean of", n, "draws:", n ? s / n : "none" }'
  $g/judged /tmp/l/out | cut -c1-300
done
echo "== beside"; $g/beside framework/first/conversing-log /tmp/l/longest-log 1 2>&1 | tail -n 12 | cut -c1-300
echo "== open"; PROBLEM=opened SELECTION=framework/first/conversing-log framework/first/build > /tmp/l/b 2>&1 || tail -c 3000 /tmp/l/b
$g/build_open $RUN_RESULTS_DIR > /tmp/l/b 2>&1 || tail -c 3000 /tmp/l/b
$g/play_open $RUN_RESULTS_DIR $RUN_RESULTS_DIR/opened/today.json 1 2>&1 | tail -n 14
echo "$((SECONDS-s)) s"
echo "#### stop"
exit 0
