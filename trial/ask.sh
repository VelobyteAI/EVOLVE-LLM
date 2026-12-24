export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
evolve/evolve build > /dev/null
rm -rf /tmp/k; mkdir -p /tmp/k
echo "#### start"; s=$SECONDS; framework/tools/domains framework/first/handed-log > /tmp/k/handed.json; echo "handed $? $((SECONDS-s)) s"
framework/tools/instead-answers 2>&1 | grep -a "still\|error"
echo "#### parts"; tar czf - -C /tmp k | base64 -w 200
