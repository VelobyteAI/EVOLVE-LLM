export RATTLE_SDK EVOLVE_HOME
evolve/evolve build
run() { echo "== $*"; mkdir -p /tmp/o$((++n)); time env "${@:2}" framework/tools/instead "$1" /tmp/o$n || echo "exit $?"; }
R=SELECTION=framework/first/selections/running_ahead/log
run sure_match $R
run second_chance $R ONLY='worthwhile|second|ring|earning'
run fixed_count A=b
run shortest_prefill ONLY='first_come|fair'
run least_recent ONLY='.'
run running_ahead $R ONLY='labelled|cut_guessing'
run least_loaded PROBLEM=spreading ONLY='rendez|round'
run sure_match A=b ONLY='self_suffix|ring_corpus'
run ranking $R ONLY=.
