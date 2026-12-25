export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
[ ! -f "$RUNNER_TEMP/kept-proofs" ] || evolve/evolve kept "$RUNNER_TEMP/kept-proofs" > /dev/null
F=framework/first; W=/tmp/worker; mkdir -p $W; echo "#### start, $(nproc) processors"
$F/build realize -p $PWD/$F/handed -l $PWD/$F/handed-log selected_engine $W/engine > /tmp/said 2>&1 || tail -5 /tmp/said
PROBLEM=handed RUN_RESULTS_DIR=$W $F/prove $W/engine > /tmp/said 2>&1 || tail -5 /tmp/said
$F/guard/build_open $W > /tmp/said 2>&1 || tail -5 /tmp/said
framework/tools/domains $F/handed-log | python3 -c 'import json,sys; print(json.dumps({n:v["default"] for n,v in json.load(sys.stdin)["parameters"].items()}))' > /tmp/today
A='."fixed_count.guesses" = 32 | ."self_suffix.max_order" = 16'
cp /tmp/today /tmp/s_1_today; jq "$A | .\"shared_budget.tokens\" = 2048" /tmp/today > /tmp/s_2_new; jq "$A" /tmp/today > /tmp/s_3_guesses_only; jq '."shared_budget.tokens" = 2048' /tmp/today > /tmp/s_4_budget_only
s=$SECONDS
for n in /tmp/s_*; do $F/guard/play_open $W $n $(seq 200) > $n.out 2> $n.err & done; wait
echo "four settings side by side: $((SECONDS-s)) s"
for n in /tmp/s_?_*[a-z]; do case $n in *.out|*.err) continue;; esac; echo "== $n $(jq -c '[."fixed_count.guesses",."self_suffix.max_order",."shared_budget.tokens"]' $n)"; head -c 300 $n.err; python3 trial/sum.py $n.out; done
sed 's/shortest_prefill.shortest_prefill/(begun_first.begun_first shortest_prefill.shortest_prefill)/' $F/selections/overlapped/log > /tmp/mended
for l in $F/selections/overlapped/log /tmp/mended; do s=$SECONDS; $F/guard/play $l $(seq 200) > /tmp/p 2> /tmp/e || head -c 400 /tmp/e; echo "== $l, realized and played in $((SECONDS-s)) s"; python3 trial/sum.py /tmp/p; done
evolve/evolve ask -p $F/conversing -l /tmp/mended check 2>&1 | head -c 200
echo; echo "#### parts"
