export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
evolve/evolve build
framework/tools/neighbours framework/first/selections/in_steps/log /tmp/n > /tmp/l; wc -l < /tmp/l
for w in few_begin-put-in-behind-repeats_wait seated_by-left-out every_ask-and-ordered_by-shortest_prefill-changed-places guessed_by-put-in-behind-guessed_by; do f=$(ls /tmp/n/*-$w 2>/dev/null | head -1); echo "== next to $w"; [ -z "$f" ] || framework/tools/neighbours $f /tmp/n-$w > /tmp/l || cat /tmp/l; wc -l < /tmp/l; grep -c "not stand" /tmp/l; done
