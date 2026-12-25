set -o pipefail
unset SELECTION PROBLEM SERVE_CONFIG
export RATTLE_SDK EVOLVE_HOME EVOLVE_HOST=$PWD
g=framework/first/guard
s=$SECONDS
mkdir -p /tmp/l
echo "#### start"
admit() { evolve/evolve admit guard_play > /tmp/l/said 2>&1 || { grep -A6 "goal\|error" /tmp/l/said | cut -c1-400 | head -60; echo "#### stop"; exit 0; }; }
log() { # order file
  back="running_ahead.running_ahead ground (ranking.ranking (guessing.places ground) $1 least_recent.least_recent 4294967295 64) (fixed_chunk.fixed_chunk 256) (shared_budget.shared_budget 512) (enough_ahead.enough_ahead 90) (evenly_cut.evenly_cut 112 3 (second_chance.second_chance 100 16 64 2 (self_suffix.self_suffix 4 8 2 4096))) (fixed_count.fixed_count 16 1) 4294967295"
  sed "s/live_back.live_back ground/$back/" framework/first/conversing-log > $2
  case "$1" in *"order 256 "*|*"order 512 "*) n=$(sed -E 's/.*order ([0-9]+) .*/\1/' <<< "$1"); sed -i "s/^(log\$/(log\n  (state (min_deadline_order.SlackWarn $n))/" $2 ;; esac
}
cp -r library/engine/guard_play /tmp/l/mine
admit
for order in shortest_prefill.shortest_prefill first_come.first_come "(min_deadline_order.min_deadline_order 24 4096 1)" "(min_deadline_order.min_deadline_order 256 0 0)" "(min_deadline_order.min_deadline_order 512 0 0)" "(begun_first.begun_first take_turns.take_turns)"; do
  log "$order" /tmp/l/log
  echo "== $order"
  $g/play /tmp/l/log $(seq 10) > /tmp/l/out 2>&1 || tail -c 1500 /tmp/l/out
  sed -nE 's/.*Number\. places //p' /tmp/l/out | awk '{ k = $1 " " $2; n[k]++; for (i = 3; i <= 10; i++) t[k, i] += $i; if (!(k in lo) || $4 < lo[k]) lo[k] = $4; if ($4 > hi[k]) hi[k] = $4 } END { for (k in n) { printf "%s", k; for (i = 3; i <= 10; i++) printf " %.0f", t[k, i] / n[k]; print "  came in", lo[k], "to", hi[k] } }' | sort
  sed -nE 's/.*Number\. classes //p' /tmp/l/out | awk '{ k = $1 " " $2; n[k]++; for (i = 3; i <= 10; i++) t[k, i] += $i } END { for (k in n) { printf "%s", k; for (i = 3; i <= 10; i++) printf " %.1f", t[k, i] / n[k]; print "" } }' | sort
done
echo "$((SECONDS-s)) s; places: which passed came_in older_done short_mean longest still calls rounds. classes: many first_mean first_longest over_200 done_mean still calls rounds"
rm -r library/engine/guard_play; git checkout -q origin/framework/crowd -- library/engine/guard_play; admit
i=0
for order in default "(min_deadline_order.min_deadline_order 256 0 0)" "(min_deadline_order.min_deadline_order 512 0 0)"; do
  i=$((i+1)); if [ "$order" = default ]; then cp framework/first/conversing-log /tmp/l/log; else log "$order" /tmp/l/log; fi
  echo "== guard, 200 draws: $order"
  $g/play /tmp/l/log $(seq 200) > /tmp/l/g$i 2>&1 || tail -c 1500 /tmp/l/g$i
  $g/judged /tmp/l/g$i | jq -r .guard | cut -c1-600
  grep "Remark\." /tmp/l/g$i | sed -E 's/^draw [0-9]+: //' | sort | uniq -c
  grep "Short replies beside" /tmp/l/g$i | sed -E 's/.*waited ([0-9]+) .*/\1/' | awk '{ s += $1 } END { print "short ones wait on average", s / NR }'
  grep "Over\." /tmp/l/g$i | sed -E 's/^draw [0-9]+: //' | sort | uniq -c
  cmp /tmp/l/g1 /tmp/l/g$i && echo "the same words as the default"
done
echo "$((SECONDS-s)) s"
echo "#### stop"
exit 0
