export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
evolve/evolve build > /dev/null
[ ! -f "$RUNNER_TEMP/kept-proofs" ] || evolve/evolve kept "$RUNNER_TEMP/kept-proofs"
D=framework/first; S=$D/selections
evolve/evolve ask -p $D/conversing -l $S/in_steps/log state > /dev/null
framework/tools/neighbours $S/in_steps/log /tmp/n > /dev/null
cp /tmp/n/*-repeats_wait-left-out $D/no_repeats_wait; cp /tmp/n/*-turns_home-left-out $D/no_turns_home; cp /tmp/n/*-first_rides-left-out $D/no_first_rides
for l in selections/fair/log guard/flagged/reads_again welcoming-log selections/smooth/log conversing-log; do
echo "#### $l"; time timeout 400 $D/guard/play $D/$l 1 2 3 4 5 6 7 8 > /tmp/played 2>/tmp/err || { echo "FAILED"; tail -5 /tmp/err | cut -c1-600; }
python3 trial/sum.py /tmp/played
done
