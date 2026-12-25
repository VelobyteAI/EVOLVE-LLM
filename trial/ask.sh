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
framework/first/build admit owed_turn > /tmp/l/ranked 2>&1; grep -c "verified owed_turn" /tmp/l/ranked || { grep -v "^kept" /tmp/l/ranked | cut -c1-900 | head -90; echo "#### stop"; exit 0; }
a="shortest_prefill.shortest_prefill first_come.first_come"
sel=framework/first/selections
mixed() {
  local n="(owed_turn.owed_turn $1 $a)"
  if [ $2 = default ]; then log "$n" $3; else sed "s/shortest_prefill\.shortest_prefill/$n/" $sel/$2/log > $3; fi
}
admit
for e in default never_ahead; do for n in 16 32; do
  mixed $n $e /tmp/l/log; echo "== $e $n"
  $g/play /tmp/l/log $(seq 10) > /tmp/l/out 2>&1 || { tail -c 1500 /tmp/l/out; continue; }
  sed -nE 's/.*Number\. places //p' /tmp/l/out | awk '{ k = $1 " " $2; n[k]++; p[k] += $3; t[k] += $4; o[k] += $5; s[k] += $6 } END { for (k in n) print k, "passed", p[k] / n[k], "came in", t[k] / n[k], "older done", o[k] / n[k], "short", s[k] / n[k] }' | sort
  sed -nE 's/.*Number\. classes //p' /tmp/l/out | awk '{ k = $1 " " $2; n[k]++; f[k] += $4; m[k] += $5 } END { for (k in n) print k, "first", f[k] / n[k], "longest", m[k] / n[k] }' | sort
done; done
echo "$((SECONDS-s)) s"
rm -r library/engine/guard_play; cp -r trial/guard_play library/engine/guard_play; admit
guard() {
  echo "== guard $1"; $g/play $2 $(seq 200) > /tmp/l/g 2>&1 || tail -c 1500 /tmp/l/g
  $g/judged /tmp/l/g | jq -r .guard | cut -c1-600
  grep "Remark\." /tmp/l/g | sed -E 's/^draw [0-9]+: //' | sort | uniq -c
  grep "Short replies beside" /tmp/l/g | sed -E 's/.*waited ([0-9]+) .*/\1/' | awk '{ s += $1 } END { print "short ones wait on average", s / NR }'
  grep -c "Over\." /tmp/l/g
}
for e in default never_ahead running_ahead; do mixed 16 $e /tmp/l/log; grep -c "owed_turn 16 " /tmp/l/log; guard "$e, 16" /tmp/l/log; done
guard "running_ahead as it is" $sel/running_ahead/log
echo "$((SECONDS-s)) s"
echo "#### stop"
exit 0
