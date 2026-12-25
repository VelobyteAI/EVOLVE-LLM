export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
evolve/evolve build > /dev/null
rm -rf /tmp/k; mkdir -p /tmp/k
for l in conversing-log selections/in_steps/log selections/smooth/log; do n=$(echo $l | sed 's/selections.//; s/.log//'); s=$SECONDS; echo "#### $l"
framework/tools/domains framework/first/$l > /tmp/k/$n.json; echo "$? $((SECONDS-s)) s"
python3 -c '
import json,sys
p=json.load(open(sys.argv[1]))["parameters"]
for a,v in p.items():
    if v["kind"]=="str": print("  ",a,len(v["choices"]),{c:[s.split(".")[-1] for s in x] for c,x in v["unordered"].items()})' /tmp/k/$n.json; done
framework/tools/instead-answers 2>&1 | grep -a "still\|error"
echo "#### parts"; tar czf - -C /tmp k | base64 -w 200
