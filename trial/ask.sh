export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
[ ! -f "$RUNNER_TEMP/kept-proofs" ] || evolve/evolve kept "$RUNNER_TEMP/kept-proofs" > /dev/null
F=framework/first; mkdir -p /tmp/l /tmp/n
export EVOLVE_SDK_DIR=$RATTLE_SDK
framework/tools/domains > /tmp/d.json 2>/dev/null
v() { mkdir -p /tmp/c; echo "$2" > /tmp/c/given; PYTHONPATH=framework python3 -B -m varying.candidate /tmp/c/given /tmp/d.json /tmp/c > /tmp/c/said && cp /tmp/c/log /tmp/l/$1 || cat /tmp/c/said; }
v nowait '{"ranking.share": 4294967295}'
for b in 8 16 32 64 128 2048; do v budget$b "{\"shared_budget.tokens\": $b}"; done
v lastin '{"ranking.order":"begun_first"}'
v firstcome '{"ranking.order":"first_come"}'
v mostrecent '{"ranking.worth":"most_recent"}'
framework/tools/neighbours $F/selections/in_steps/log /tmp/n > /dev/null
for p in repeats_wait turns_home first_rides; do cp /tmp/n/*-$p-left-out /tmp/l/no_$p; done
cp $F/conversing-log /tmp/l/A_default; cp $F/welcoming-log /tmp/l/A_welcoming; for s in in_steps overlapped running_ahead smooth; do cp $F/selections/$s/log /tmp/l/A_$s; done
echo '(log (bind back_for batched.batched))' > /tmp/l/batched
cp $F/guard/flagged/before_begun_first /tmp/l/flagged_begun; cp $F/guard/flagged/reads_again /tmp/l/flagged_again
echo "#### rows"
for l in /tmp/l/*; do n=$(basename $l); if $F/guard/play $l 1 2 3 4 5 6 7 8 > /tmp/p 2> /tmp/e; then python3 trial/sum.py /tmp/p $n; else echo "NOT $n $(head -c 200 /tmp/e | tr '\n' ' ')"; fi; done
echo "#### parts"
