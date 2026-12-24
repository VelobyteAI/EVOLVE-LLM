export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
evolve/evolve build
framework/tools/neighbours framework/first/selections/in_steps/log /tmp/n > /tmp/l; wc -l < /tmp/l
grep "last pass" /tmp/l; framework/tools/instead-answers
