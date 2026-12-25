export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
if [ -f "$RUNNER_TEMP/kept-proofs" ]; then evolve/evolve kept "$RUNNER_TEMP/kept-proofs" | tail -1; fi
evolve/evolve build > /dev/null
echo "#### start"
for p in $(cat trial/which); do s=$SECONDS; echo "== $p"; evolve/evolve admit $p 2>&1 | tail -c 60000; echo "exit ${PIPESTATUS[0]} $((SECONDS-s)) s"; done
