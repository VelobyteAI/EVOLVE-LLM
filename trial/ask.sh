export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
evolve/evolve build > /dev/null
rm -rf /tmp/k; mkdir -p /tmp/k
echo "#### start"; s=$SECONDS; framework/tools/domains framework/first/handed-log > /tmp/k/handed.json; echo "handed $? $((SECONDS-s)) s"
framework/tools/domains > /tmp/k/default.json; echo "default $?"
python3 -c '
import json; d=json.load(open("/tmp/k/handed.json"))
for n,v in d["parameters"].items():
    if "=" not in n: print(n, {k:x for k,x in v.items() if k not in ("terms","unshown")} if v["kind"]=="int" else (len(v["choices"]),v["default"],v["build"],v["unshown"]))
print(d["template"]); print({v["build"] for v in json.load(open("/tmp/k/default.json"))["parameters"].values()})'
framework/tools/instead-answers 2>&1 | grep -a "still\|error"
echo "#### parts"; tar czf - -C /tmp k | base64 -w 200
