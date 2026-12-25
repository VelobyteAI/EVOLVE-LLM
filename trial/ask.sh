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
framework/first/build admit now_and_then > /tmp/l/ranked 2>&1; grep -c "verified now_and_then" /tmp/l/ranked || { grep -v "^kept" /tmp/l/ranked | cut -c1-900 | head -90; echo "#### stop"; exit 0; }
a="shortest_prefill.shortest_prefill first_come.first_come"
ahead=framework/first/selections/never_ahead/log
mixed() { # number engine file
  n="(now_and_then.now_and_then $1 $a)"
  if [ $2 = default ]; then log "$n" $3; else sed "s/shortest_prefill\.shortest_prefill/$n/" $ahead > $3; fi
}
rm -r library/engine/guard_play; cp -r trial/guard_play library/engine/guard_play; admit
guard() {
  echo "== $1"; $g/play $2 $(seq 200) > /tmp/l/g 2>&1 || tail -c 1500 /tmp/l/g
  $g/judged /tmp/l/g | jq -r .guard | cut -c1-600
  grep "Remark\." /tmp/l/g | sed -E 's/^draw [0-9]+: //' | sort | uniq -c
  grep "Short replies beside" /tmp/l/g | sed -E 's/.*waited ([0-9]+) .*/\1/' | awk '{ s += $1 } END { print "short ones wait on average", s / NR }'
  grep -c "Over\." /tmp/l/g
}
for e in default never; do for n in 7 8; do mixed $n $e /tmp/l/log; grep -c "now_and_then $n " /tmp/l/log; guard "$e, now_and_then $n" /tmp/l/log; done; done
echo "$((SECONDS-s)) s"
echo "#### stop"
exit 0
