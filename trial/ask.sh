export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
evolve/evolve build > /dev/null
[ ! -f "$RUNNER_TEMP/kept-proofs" ] || evolve/evolve kept "$RUNNER_TEMP/kept-proofs"
L=framework/first/selections/in_steps/log
framework/tools/neighbours $L /tmp/n > /tmp/l; wc -l < /tmp/l
mkdir -p /tmp/p /tmp/o; cp /tmp/n/*first_rides-left-out /tmp/n/*lead_piece-left-out /tmp/n/*guessed_by-left-out /tmp/p/
B="(passes.both owners_stay.owners_stay (oldest_goes.oldest_goes 256))"
python3 -c "import sys;s=open(sys.argv[1]).read();open('/tmp/p/floor-oldest_goes-left-out','w').write(s.replace(sys.argv[2],'owners_stay.owners_stay'))" $L "$B"
one() { framework/first/guard/beside framework/first/selections/in_steps/log "$1" > "/tmp/o/$(basename "$1")" 2>&1 || echo "failed $?" >> "/tmp/o/$(basename "$1")"; }
export -f one
time one $L; cat /tmp/o/log
time ls /tmp/p/* | xargs -P 4 -I{} bash -c 'one {}'
for f in /tmp/o/*; do echo "#### $(basename $f)"; grep -E "^==|: |failed|rror" $f | sed -E 's/  In short: /    /' ; done
