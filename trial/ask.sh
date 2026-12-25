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
cp -a "$EVOLVE_HOME" /tmp/home2 2>/dev/null || mkdir -p /tmp/home2
framework/first/build admit now_and_then owed_turn > /tmp/l/ranked 2>&1; grep -A8 "goal\|error\|refused" /tmp/l/ranked | cut -c1-500 | head -60; tail -1 /tmp/l/ranked
admit
play_orders() {
  for order in "$@"; do
    log "$order" /tmp/l/log
    echo "== $order"
    $g/play /tmp/l/log $(seq 10) > /tmp/l/out 2>&1 || { tail -c 1500 /tmp/l/out; continue; }
    sed -nE 's/.*Number\. places //p' /tmp/l/out | awk '{ k = $1 " " $2; n[k]++; for (i = 3; i <= 10; i++) t[k, i] += $i; if (!(k in lo) || $4 < lo[k]) lo[k] = $4; if ($4 > hi[k]) hi[k] = $4 } END { for (k in n) { printf "%s", k; for (i = 3; i <= 10; i++) printf " %.0f", t[k, i] / n[k]; print "  came in", lo[k], "to", hi[k] } }' | sort
    sed -nE 's/.*Number\. classes //p' /tmp/l/out | awk '{ k = $1 " " $2; n[k]++; for (i = 3; i <= 10; i++) t[k, i] += $i } END { for (k in n) { printf "%s", k; for (i = 3; i <= 10; i++) printf " %.1f", t[k, i] / n[k]; print "" } }' | sort
  done
}
grep -c "verified owed_turn" /tmp/l/ranked || { echo "#### stop"; exit 0; }
a="shortest_prefill.shortest_prefill first_come.first_come"
echo "#### the engine of the default"
play_orders "(owed_turn.owed_turn 8 $a)" "(owed_turn.owed_turn 4 $a)" "(owed_turn.owed_turn 2 $a)"
echo "#### never_ahead"
log() {
  sed "s/shortest_prefill\.shortest_prefill/$1/" framework/first/selections/never_ahead/log > $2
  case "$1" in *"order 256 "*) sed -i "s/^(log\$/(log\n  (state (min_deadline_order.SlackWarn 256))/" $2 ;; esac
  grep -cF "$1" $2
}
play_orders "(owed_turn.owed_turn 8 $a)" "(owed_turn.owed_turn 4 $a)"
echo "$((SECONDS-s)) s"
echo "#### stop"
exit 0
