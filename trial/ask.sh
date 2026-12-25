export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
[ ! -f "$RUNNER_TEMP/kept-proofs" ] || evolve/evolve kept "$RUNNER_TEMP/kept-proofs" > /dev/null
echo "#### flagged"; LOGS=framework/first/selections/smooth/log framework/first/guard/all; echo "status $?"
echo "#### all but the draws of one"; framework/first/guard/play framework/first/selections/overlapped/log $(seq 9 72) | grep "Stop"
echo "#### parts"
