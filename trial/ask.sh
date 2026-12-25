set -o pipefail
export RATTLE_SDK EVOLVE_HOME EVOLVE_HOST=$PWD
mkdir -p /tmp/l
echo "#### start"
if (PROBLEM=answering SELECTION=$PWD/trial/log framework/first/build) > /tmp/l/built 2>&1; then
  echo "built and proved"; tail -4 /tmp/l/built | cut -c1-300; cat "$RUN_RESULTS_DIR/offline.verdict.axioms" | cut -c1-300
  python3 trial/asks.py "$RUN_RESULTS_DIR" "$SERVE_CONFIG" 2>&1 | tail -40
else grep -v "^admitted" /tmp/l/built | cut -c1-700 | tail -50; fi
unset SELECTION PROBLEM SERVE_CONFIG
export RATTLE_SDK EVOLVE_HOME EVOLVE_HOST=$PWD
g=framework/first/guard
s=$SECONDS
for p in steps_back guard_play; do
  if evolve/evolve admit $p > /tmp/l/said 2>&1; then echo "admitted $p"; tail -3 /tmp/l/said | cut -c1-300
  else echo "REFUSED $p"; grep -A14 "goal\|error" /tmp/l/said | cut -c1-500 | head -110; [ $p = steps_back ] || { echo "#### stop"; exit 0; }; fi
done
live="(running_ahead.running_ahead ground (ranking.ranking (guessing.places ground) shortest_prefill.shortest_prefill least_recent.least_recent 4294967295 64) (fixed_chunk.fixed_chunk 256) (shared_budget.shared_budget 512) (enough_ahead.enough_ahead 90) (evenly_cut.evenly_cut 112 3 (second_chance.second_chance 100 16 64 2 (self_suffix.self_suffix 4 8 2 4096))) (fixed_count.fixed_count 16 1) 4294967295)"
play() { # name, back, states
  awk -v b="$2" '{ i = index($0, "(live_back.live_back ground)"); if (i) $0 = substr($0, 1, i - 1) b substr($0, i + 28); print }' framework/first/conversing-log > /tmp/l/log
  sed -i "s/^(log\$/(log$3/" /tmp/l/log
  echo "== $1"
  $g/play /tmp/l/log $(seq 6) > /tmp/l/out 2>&1 || tail -c 1800 /tmp/l/out
  sed -nE 's/.*Number\. tiers //p' /tmp/l/out | awk '{ k = $1 " " $2 " " $3; n[k]++; for (i = 4; i <= 13; i++) t[k, i] += $i; if ($7 > m[k]) m[k] = $7 } END { for (k in n) { printf "%s", k; for (i = 4; i <= 13; i++) printf " %.1f", t[k, i] / n[k]; print "  worst", m[k] } }' | sort
}
echo "many ended first_mean first_longest over_50 done_mean last_done still calls rounds"
play live "$live" ""
for r in 0 4; do for e in 64; do
  play "rank reserved $r every $e" "(waiting.waiting $live (by_rank.by_rank 1000 $r) 0 $e ground)" "\\n  (state (by_rank.Ranks 1000 $r))\\n  (state (waiting.Allowed_past $e))"
done; done
echo "$((SECONDS-s)) s"
echo "#### stop"
exit 0
