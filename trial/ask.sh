export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
evolve/evolve build > /dev/null
[ ! -f "$RUNNER_TEMP/kept-proofs" ] || evolve/evolve kept "$RUNNER_TEMP/kept-proofs"
D=framework/first; S=$D/selections
for l in conversing-log welcoming-log spreading-log selections/running_ahead/log selections/spread_ahead/log selections/fair/log selections/overlapped/log selections/smooth/log selections/in_steps/log; do
echo "#### $l"; timeout 400 $D/guard/play $D/$l 1 2 3 4 5 6 7 8 > /tmp/played 2>/tmp/err || { echo "FAILED"; tail -5 /tmp/err | cut -c1-600; }
python3 trial/sum.py /tmp/played
done
