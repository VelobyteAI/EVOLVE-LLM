export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
evolve/evolve build > /dev/null
rm -rf /tmp/k; mkdir -p /tmp/k
echo "#### start"; framework/tools/instead-answers 2>&1 | grep -a "still\|error"
framework/tools/domains > /tmp/k/default.json; framework/tools/domains framework/first/selections/in_steps/log > /tmp/k/in_steps.json
python3 -c '
import json
for n in ("default","in_steps"):
    p=json.load(open("/tmp/k/%s.json"%n))["parameters"]
    print(n,"build:",{k:sum(v.get("build")==k for v in p.values()) for k in (True,False,None)},"false at",[a for a,v in p.items() if v.get("build") is False])
    for a,v in p.items():
        if v.get("unshown"):
            g={}
            for c,x in v["unshown"].items(): g.setdefault("+".join(s.split(".")[-1] for s in x),[]).append(c)
            print("  ",a,len(v["choices"]),{k:(len(x),x if len(x)<16 else "...") for k,x in g.items()})'
echo "#### parts"; tar czf - -C /tmp k | base64 -w 200
