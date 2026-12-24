export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
evolve/evolve build > /dev/null
echo "#### start"
framework/tools/instead-answers 2>&1 | grep -a "still\|error"
for l in overlapped smooth; do framework/tools/domains framework/first/selections/$l/log 2>&1 >/dev/null | cut -c1-300; done
echo "#### parts"
