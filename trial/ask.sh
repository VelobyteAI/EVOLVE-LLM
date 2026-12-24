export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
evolve/evolve build > /dev/null
echo "#### start"; framework/tools/instead-answers; echo "status $?"
framework/tools/domains > /tmp/one.json
echo "#### parts"; base64 -w 200 <(gzip -c /tmp/one.json)
