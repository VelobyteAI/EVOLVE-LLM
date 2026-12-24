export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
evolve/evolve build
time framework/tools/instead-answers || echo "exit $?"
run() { echo "== $*"; mkdir -p /tmp/o$((++n)); time env "${@:2}" framework/tools/instead "$1" /tmp/o$n || echo "exit $?"; }
S=SELECTION=framework/first/selections/spread_ahead/log
cat framework/first/selections/spread_ahead/log
run sure_match PROBLEM=spreading $S ONLY='self_suffix|ring_corpus|earning'
run least_loaded PROBLEM=spreading ONLY='.'
run shortest_prefill
