set -o pipefail
export RATTLE_SDK EVOLVE_HOME EVOLVE_HOST=$PWD
mkdir -p /tmp/l
echo "#### start"
unset SELECTION PROBLEM SERVE_CONFIG
export RATTLE_SDK EVOLVE_HOME EVOLVE_HOST=$PWD
g=framework/first/guard
s=$SECONDS
for p in steps_back flex_room guard_play; do
  if evolve/evolve admit $p > /tmp/l/said 2>&1; then echo "admitted $p"; tail -3 /tmp/l/said | cut -c1-300
  else echo "REFUSED $p"; grep -A14 "goal\|error" /tmp/l/said | cut -c1-500 | head -110; [ $p = steps_back ] || { echo "#### stop"; exit 0; }; fi
done
live="(running_ahead.running_ahead ground (ranking.ranking (guessing.places ground) shortest_prefill.shortest_prefill least_recent.least_recent 4294967295 64) (fixed_chunk.fixed_chunk 256) (shared_budget.shared_budget 512) (enough_ahead.enough_ahead 90) (evenly_cut.evenly_cut 112 3 (second_chance.second_chance 100 16 64 2 (self_suffix.self_suffix 4 8 2 4096))) (fixed_count.fixed_count 16 1) 4294967295)"
logof() {
  awk -v b="$1" '{ i = index($0, "(live_back.live_back ground)"); if (i) $0 = substr($0, 1, i - 1) b substr($0, i + 28); print }' framework/first/conversing-log > $3
  sed -i "s/^(log\$/(log$2/" $3
}
play() {
  echo "== $1"
  $g/play $2 $(seq 6) > /tmp/l/out 2>&1 || tail -c 1800 /tmp/l/out
  sed -nE 's/.*Number\. tiers //p' /tmp/l/out | awk '{ k = $1 " " $2; n[k]++; for (i = 3; i <= 12; i++) t[k, i] += $i; if ($6 > m[k]) m[k] = $6 } END { for (k in n) { printf "%s", k; for (i = 3; i <= 12; i++) printf " %.1f", t[k, i] / n[k]; print "  worst", m[k] } }' | sort
}
logof "$live" "" /tmp/l/live
room() { logof "(waiting.waiting $live (by_rank.by_rank 1000 $1) $2 64 ground)" "\\n  (state (by_rank.Ranks 1000 $1))\\n  (state (waiting.Allowed_past 64))" /tmp/l/room$1-$2; }
short() { logof "(waiting.waiting $live (rank_sjf_order.rank_sjf_order 1000 60 0 $1) 0 64 ground)" "\\n  (state (rank_sjf_order.Usual 1000))\\n  (state (rank_sjf_order.AgeStep 60))\\n  (state (rank_sjf_order.OutWeight 0))\\n  (state (rank_sjf_order.Reserved $1))\\n  (state (waiting.Allowed_past 64))" /tmp/l/short$1; }
room 0 0; room 4 0; room 65536 65536; short 0; short 4
echo "many ended first_mean first_longest over_50 done_mean last_done last_came calls rounds"
play live /tmp/l/live
for x in room0-0 short0 room4-0 short4 room65536-65536; do play "$x" /tmp/l/$x; done
echo "== beside short0, no flex"; $g/beside /tmp/l/live /tmp/l/short0 1 2 3 > /tmp/l/out 2>&1 || true; grep "^==\|equal\|error" /tmp/l/out | cut -c1-200 | head -60
echo "$((SECONDS-s)) s"
echo "#### stop"
exit 0
