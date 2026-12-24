export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
evolve/evolve build > /dev/null
rm -rf /tmp/k; mkdir -p /tmp/k
for l in conversing-log selections/in_steps/log selections/smooth/log selections/spread_ahead/log selections/overlapped/log selections/running_ahead/log selections/fair/log; do n=$(echo $l | sed 's/selections.//; s/.log//'); mkdir -p /tmp/k/$n
echo "#### start $l"; time KEEP=/tmp/k/$n framework/tools/domains framework/first/$l > /tmp/k/$n.json 2> /tmp/err; echo "status $?"; cut -c1-400 /tmp/err | head -12
python3 -c '
import json,sys;d=json.load(open(sys.argv[1]));p=d["parameters"];print(len(p),"names", len(d["ties"]), "ties")
for n,v in p.items():
    if v["kind"]=="str": print("  ",n,len(v["choices"]),v["default"],"round",len(v.get("round",[])))
print("   numbers of the log:", " ".join(n for n,v in p.items() if v["kind"]=="int" and "=" not in n))
print("   without range:", sum("choices" in v for v in p.values() if v["kind"]=="int"))' /tmp/k/$n.json; done
echo "#### instead"; git fetch -q --depth 1 origin main; mkdir -p /tmp/old; mkdir -p old/tools; for t in instead logs; do git show FETCH_HEAD:framework/tools/$t > framework/tools/old-$t; done; sed -i 's/tools.logs/tools\/old-logs/' framework/tools/old-instead; chmod +x framework/tools/old-instead
for t in instead old-instead; do PROBLEM=spreading SELECTION=framework/first/selections/spread_ahead/log ONLY='^(first_come|quad_age_order)$' framework/tools/$t shortest_prefill /tmp/$t 2>&1 | sed "s/$t//"; cat /tmp/$t/* | md5sum; done
framework/tools/instead-answers
echo "#### parts"; tar czf - -C /tmp k/conversing k/conversing.json k/smooth.json k/spread_ahead.json k/in_steps.json k/spread_ahead | base64 -w 200
