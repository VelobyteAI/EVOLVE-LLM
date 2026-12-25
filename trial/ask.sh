export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
[ ! -f "$RUNNER_TEMP/kept-proofs" ] || evolve/evolve kept "$RUNNER_TEMP/kept-proofs" > /dev/null
G=framework/first/guard
echo "#### answers"; $G/all-answers || exit 1
echo "#### everything"; s=$SECONDS; $G/all; echo "status $? $((SECONDS-s)) s"
echo "#### budgets of 0 and 8, and the old overlapped"; O=framework/first/selections
for b in 0; do mkdir $O/budget$b; sed "s/shared_budget.shared_budget 512/shared_budget.shared_budget $b/" $O/running_ahead/log > $O/budget$b/log; done
mkdir $O/before; sed 's/(begun_first.begun_first shortest_prefill.shortest_prefill)/shortest_prefill.shortest_prefill/' $O/overlapped/log > $O/before/log
printf '%s\n' $O/before/log $O/budget0/log > /tmp/files; : > /tmp/packages; DRAWS=40 $G/all /tmp/files /tmp/packages 2>&1 | cut -c1-600; echo "status ${PIPESTATUS[0]}"
echo "#### parts"
