unset SELECTION PROBLEM SERVE_CONFIG
echo "#### start"
for p in ordinary conversing welcome asked_reader asked_first tools_first; do s=$SECONDS; echo "== $p"; evolve/evolve admit $p 2>&1 | tail -c 20000; echo "exit ${PIPESTATUS[0]} $((SECONDS-s)) s"; done
echo "#### stop"
exit 0
