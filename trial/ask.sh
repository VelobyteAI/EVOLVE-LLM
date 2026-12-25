export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
[ ! -f "$RUNNER_TEMP/kept-proofs" ] || evolve/evolve kept "$RUNNER_TEMP/kept-proofs" > /dev/null
G=framework/first/guard
echo "#### answers"; $G/all-answers; echo "status $?"
echo "#### everything"; s=$SECONDS; $G/all; echo "status $? $((SECONDS-s)) s"
echo "#### the log before"; mkdir framework/first/selections/before; git show HEAD:framework/first/selections/overlapped/log | sed 's/(begun_first.begun_first shortest_prefill.shortest_prefill)/shortest_prefill.shortest_prefill/' > framework/first/selections/before/log
s=$SECONDS; printf 'framework/first/selections/before/log\n' > /tmp/files; : > /tmp/packages; $G/all /tmp/files /tmp/packages; echo "status $? $((SECONDS-s)) s"
evolve/evolve ask -p framework/first/conversing -l framework/first/selections/overlapped/log check | tail -c 200
echo; echo "#### parts"
