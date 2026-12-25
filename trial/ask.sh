export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
if [ -f "$RUNNER_TEMP/kept-proofs" ]; then evolve/evolve kept "$RUNNER_TEMP/kept-proofs" | tail -1; fi
evolve/evolve build > /dev/null
echo "#### start"
for p in $(cat trial/which); do
  evolve/evolve format $p > /tmp/entry && if ! cmp -s /tmp/entry library/engine/$p/package.evolve; then echo "== entry $p"; cat /tmp/entry; cp /tmp/entry library/engine/$p/package.evolve; echo "== end"; fi
  s=$SECONDS; echo "== $p"; evolve/evolve admit $p 2>&1 | tail -c 90000; echo "exit ${PIPESTATUS[0]} $((SECONDS-s)) s"
done
echo "== realize"; evolve/evolve realize -p $PWD/framework/first/tooling -l $PWD/framework/first/tooling-log selected_engine $RUNNER_TEMP/engine 2>&1 | tail -c 20000
echo "#### stop"
