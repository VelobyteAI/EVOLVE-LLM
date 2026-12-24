export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
evolve/evolve build > /dev/null
rm -rf /tmp/k; mkdir -p /tmp/k
echo "#### start"; time KEEP=/tmp/k framework/tools/domains > /tmp/answer.json 2> /tmp/err; echo "status $?"; cut -c1-500 /tmp/err | head -40
wc /tmp/k/*; python3 -c 'import json;d=json.load(open("/tmp/answer.json"));p=d["parameters"];print(len(p), sum(v["kind"]=="str" for v in p.values()), sum("when" not in v for v in p.values()))'
echo "#### parts"; tar czf - -C /tmp k answer.json | base64 -w 200
