export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM SERVE_CONFIG
if [ -f "$RUNNER_TEMP/kept-proofs" ]; then evolve/evolve kept "$RUNNER_TEMP/kept-proofs" | tail -1; fi
evolve/evolve build > /dev/null
echo "#### start"
for p in $(cat trial/which); do
  evolve/evolve format $p > /tmp/entry && if ! cmp -s /tmp/entry library/engine/$p/package.evolve; then echo "== entry $p"; cat /tmp/entry; cp /tmp/entry library/engine/$p/package.evolve; echo "== end"; fi
  s=$SECONDS; echo "== $p"; evolve/evolve admit $p 2>&1 | tail -c 90000; echo "exit ${PIPESTATUS[0]} $((SECONDS-s)) s"
done
echo "== worker"; export RUN_RESULTS_DIR=$RUNNER_TEMP/worker; mkdir -p $RUN_RESULTS_DIR
s=$SECONDS; PROBLEM=tooling SELECTION=framework/first/tooling-log framework/first/build 2>&1 | grep -v "^kept" | tail -c 40000; echo "$((SECONDS-s)) s"
cat $RUN_RESULTS_DIR/offline.verdict.axioms
echo "#### stop"
