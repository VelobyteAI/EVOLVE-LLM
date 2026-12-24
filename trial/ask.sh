export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
evolve/evolve build > /dev/null
P=framework/first/conversing
root=$PWD; source framework/tools/logs
B='(joint.together serving.Client serving.Handle packing.Channel (hosting.hosting dialect (conversing.chat_reader dialect book menu) (hosting.wire_cover (hosting.model_name dialect))) (running_ahead.running_ahead ground (ranking.ranking (guessing.places ground) ORDER least_recent.least_recent BUDGET 64) (fixed_chunk.fixed_chunk CHUNK) FEED (enough_ahead.enough_ahead 90) (evenly_cut.evenly_cut 112 3 (second_chance.second_chance GAIN 16 64 2 INNER)) (fixed_count.fixed_count COUNT 1) 4294967295))'
fill() { local s=$B k; for k in ORDER=shortest_prefill.shortest_prefill BUDGET=4294967295 CHUNK=256 'FEED=(shared_budget.shared_budget 512)' GAIN=100 'INNER=(self_suffix.self_suffix 4 8 2 4096)' COUNT=16; do
  v=${k#*=}; for a in "$@"; do [ "${a%%=*}" != "${k%%=*}" ] || v=${a#*=}; done; s=${s/${k%%=*}/$v}; done; echo "(engine $s)"; }
say() { echo "#### $*"; }
for a in GAIN BUDGET CHUNK COUNT; do say $a here parts 2; time ask 100 $P parts 2 "$(fill $a=here)" | cut -c1-400 | head -40; done
say three numbers at once; time ask 100 $P parts 2 "$(fill GAIN=gain BUDGET=budget COUNT=count)" | cut -c1-400 | head -60
say sufficient small
echo '(problem (inputs (ground contract.Ground)) (params (here Nat)) (yield here Nat) (promise total))' > /tmp/s
for q in '(worthwhile.Gain here)' '(drafting.Counts (fixed_count.fixed_count here 1))' '(feeding.Feeds (fixed_chunk.fixed_chunk here))'; do say "$q"; time ask 60 /tmp/s sufficient "$q" | cut -c1-600; done
say two places at once; time ask 200 $P parts 4 "$(fill ORDER=order FEED=feed)" > /tmp/o; wc /tmp/o; cut -c1-300 /tmp/o | head -80
say small problem for guesser
echo '(problem (inputs (dialect serving.Dialect) (ground contract.Ground)) (params (here drafting.Guesser)) (require (drafting.Guesses here)) (yield here drafting.Guesser) (ensure (drafting.Guesses result)) (promise total))' > /tmp/g
time ask 200 /tmp/g parts 2 > /tmp/o; wc /tmp/o; cut -c1-300 /tmp/o | head -100
