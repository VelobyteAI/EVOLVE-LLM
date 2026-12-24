export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
[ ! -f "$RUNNER_TEMP/kept-proofs" ] || evolve/evolve kept "$RUNNER_TEMP/kept-proofs" > /dev/null
A=framework/first/guard/all
echo "#### everything"; s=$SECONDS; $A; echo "status $? $((SECONDS-s)) s"
ch() { echo "#### $1 | $2"; printf '%s\n' $1 > /tmp/files; printf '%s\n' $2 | sed '/^$/d' > /tmp/packages; s=$SECONDS; LOGS="framework/first/selections/smooth/log framework/first/selections/in_steps/log" $A /tmp/files /tmp/packages; echo "status $? $((SECONDS-s)) s"; }
ch "START.md library/engine/law/README.md" ""
ch "library/engine/hearing_cuts/specs/Lib.antt" hearing_cuts
ch "framework/first/selections/in_steps/log" ""
echo "#### a fault that is not flagged"; mkdir -p /tmp/f; echo 'Stop. A sentence that never comes.' > framework/first/guard/flagged/reads_again.says; LOGS=framework/first/drawing-log $A; echo "status $?"
echo "#### parts"
