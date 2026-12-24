export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
evolve/evolve build > /dev/null
rm -rf /tmp/k; mkdir -p /tmp/k
for l in conversing-log selections/{in_steps,smooth,overlapped,running_ahead}/log spreading-log; do n=$(echo $l | sed 's/selections.//; s/.log//')
echo "#### start $l"; for t in domains-before domains; do s=$SECONDS; framework/tools/$t framework/first/$l > /tmp/k/$n.$t 2> /tmp/k/$n.$t.err; echo "$t status $? $((SECONDS - s)) s"; done
diff <(sort /tmp/k/$n.domains-before.err) <(sort /tmp/k/$n.domains.err) | cut -c1-600 | head -40
python3 trial/compare.py /tmp/k/$n.domains-before /tmp/k/$n.domains; done
echo "#### parts"; tar czf - -C /tmp k | base64 -w 200
