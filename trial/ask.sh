export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
export EVOLVE_SDK_DIR=$RATTLE_SDK
[ ! -f "$RUNNER_TEMP/kept-proofs" ] || evolve/evolve kept "$RUNNER_TEMP/kept-proofs" > /dev/null
F=framework/first
echo "#### guard try"; $F/guard/try 2>&1 | grep -aE "WORDS|error" | cut -c1-1300
echo "#### everything"; s=$SECONDS; $F/guard/all; echo "status $? $((SECONDS-s)) s"
echo "#### more draws"
for l in conversing-log welcoming-log selections/smooth/log selections/running_ahead/log selections/in_steps/log selections/overlapped/log; do echo "-- $l"; $F/guard/play $F/$l $(seq 9 32) | grep -E "Stop|Remark" | sed -E 's/^draw [0-9]+: //' | sort | uniq -c; done
echo "-- beside"; $F/guard/beside $F/conversing-log $F/selections/in_steps/log 1 | cut -c1-160
echo "#### parts"
