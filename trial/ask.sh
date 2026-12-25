export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
[ ! -f "$RUNNER_TEMP/kept-proofs" ] || evolve/evolve kept "$RUNNER_TEMP/kept-proofs" > /dev/null
F=framework/first; echo "#### open"; W=/tmp/worker; mkdir -p $W
$F/build realize -p $PWD/$F/handed -l $PWD/$F/handed-log selected_engine /tmp/engine > /tmp/said 2>&1 || tail -5 /tmp/said
PROBLEM=handed RUN_RESULTS_DIR=$W $F/prove /tmp/engine > /tmp/said 2>&1; echo "prove $?"; tail -2 /tmp/said | cut -c1-300; ls $W
$F/guard/build_open $W > /tmp/said 2>&1; echo "build_open $?"; tail -5 /tmp/said | cut -c1-400
framework/tools/domains $F/handed-log | python3 -c 'import json,sys; print(json.dumps({n:v["default"] for n,v in json.load(sys.stdin)["parameters"].items()}))' > /tmp/today
jq '."shared_budget.tokens" = 8' /tmp/today > /tmp/eight
$F/guard/play_open $W /tmp/today > /tmp/a; echo "today $?"; $F/guard/judged /tmp/a; $F/guard/play $F/conversing-log > /tmp/b; cmp /tmp/a /tmp/b && echo "the same words as play"
$F/guard/play_open $W /tmp/eight > /tmp/c; echo "eight $?"; $F/guard/judged /tmp/c /tmp/a
echo "#### parts"
