export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
evolve/evolve build > /dev/null
[ ! -f "$RUNNER_TEMP/kept-proofs" ] || evolve/evolve kept "$RUNNER_TEMP/kept-proofs"
L=framework/first/selections/in_steps/log
framework/tools/neighbours $L /tmp/n > /tmp/l; wc -l < /tmp/l
mkdir -p /tmp/p /tmp/o; cp /tmp/n/*left-out* /tmp/p/
cp /tmp/n/*-few_begin-put-in-behind-repeats_wait /tmp/n/*-piece_at_most-put-in-behind-lead_piece /tmp/n/*-put_off-put-in-behind-every_ask /tmp/n/*-draws_all-put-in-behind-guessed_by /tmp/p/
B='(passes.both owners_stay.owners_stay (oldest_goes.oldest_goes 256))'
python3 - "$B" <<'P'
import sys
s=open('framework/first/selections/in_steps/log').read()
for n,f in (("owners_stay","(oldest_goes.oldest_goes 256)"),("oldest_goes","owners_stay.owners_stay")): open(f"/tmp/p/floor-{n}-left-out","w").write(s.replace(sys.argv[1],f))
P
one() { framework/first/guard/beside framework/first/selections/in_steps/log "$1" > "/tmp/o/$(basename "$1")" 2>&1 || echo "failed $?" >> "/tmp/o/$(basename "$1")"; }
export -f one
time one $L; cat /tmp/o/log
time ls /tmp/p/* | xargs -P 4 -I{} bash -c 'one {}'
for f in /tmp/o/*; do echo "#### $(basename $f)"; grep -E "^==|: |failed|rror" $f | sed -E 's/  In short: /    /' ; done
