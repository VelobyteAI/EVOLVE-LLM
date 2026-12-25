set -o pipefail
unset SELECTION PROBLEM SERVE_CONFIG
export RATTLE_SDK EVOLVE_HOME EVOLVE_HOST=$PWD
g=framework/first/guard
s=$SECONDS
mkdir -p /tmp/l
echo "#### start"
evolve/evolve admit guard_play > /tmp/l/said 2>&1 || { grep -A6 "goal\|error" /tmp/l/said | cut -c1-400 | head -60; echo "#### stop"; exit 0; }
tail -1 /tmp/l/said
tail -1 framework/first/conversing-log | grep -c "(live_back.live_back ground)"
for order in default first_come.first_come "(begun_first.begun_first (stall_guard_order.stall_guard_order 16 128))" "(begun_first.begun_first (stall_guard_order.stall_guard_order 16 32))" "(min_deadline_order.min_deadline_order 24 4096 1)" "(begun_first.begun_first take_turns.take_turns)"; do
  back="running_ahead.running_ahead ground (ranking.ranking (guessing.places ground) $order least_recent.least_recent 4294967295 64) (fixed_chunk.fixed_chunk 256) (shared_budget.shared_budget 512) (enough_ahead.enough_ahead 90) (evenly_cut.evenly_cut 112 3 (second_chance.second_chance 100 16 64 2 (self_suffix.self_suffix 4 8 2 4096))) (fixed_count.fixed_count 16 1) 4294967295"
  if [ "$order" = default ]; then cp framework/first/conversing-log /tmp/l/log; else sed "s/live_back.live_back ground/$back/" framework/first/conversing-log > /tmp/l/log; fi
  echo "== $order"
  $g/play /tmp/l/log $(seq 5) > /tmp/l/out 2>&1 || tail -c 2500 /tmp/l/out
  grep -c Over /tmp/l/out
  grep "^draw [1-5]:.*Number\. [^p]" /tmp/l/out | cut -c1-260
  echo "load which passed came_in older_done short_mean longest_wait still calls rounds (means of the draws, and least and most passed)"
  sed -nE 's/.*Number\. places //p' /tmp/l/out | awk '{ k = $1 " " $2; n[k]++; for (i = 3; i <= 10; i++) t[k, i] += $i; if (!(k in lo) || $3 < lo[k]) lo[k] = $3; if ($3 > hi[k]) hi[k] = $3 } END { for (k in n) { printf "%s", k; for (i = 3; i <= 10; i++) printf " %.0f", t[k, i] / n[k]; print "  passed", lo[k], "to", hi[k] } }' | sort
  echo "$((SECONDS-s)) s"
done
echo "#### stop"
exit 0
