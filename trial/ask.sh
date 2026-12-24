export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
evolve/evolve build > /dev/null
echo "#### start"; framework/tools/instead-answers 2>&1 | tail -6
for l in conversing-log selections/in_steps/log selections/smooth/log spreading-log; do framework/tools/domains framework/first/$l > /tmp/a.json 2> /tmp/err; echo "$l $?"; cat /tmp/err; python3 -c '
import json; p=json.load(open("/tmp/a.json"))["parameters"]
for n,v in p.items():
    if v.get("unshown"): print("  ",n,len(v["unshown"]),"of",len(v["choices"]),"not known:",[k for k,x in v["unshown"].items() if x==["not known"]])'; done
echo "broken on purpose"; sed -i 's/ \[-1\]//; s/if not yes:$/if False:/' framework/varying/judge.py; grep -c "if False" framework/varying/judge.py; framework/tools/instead-answers 2>&1 | grep -a domains | cut -c1-250
