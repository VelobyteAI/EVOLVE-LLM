export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
evolve/evolve build > /dev/null
for l in selections/{in_steps,smooth,overlapped,running_ahead,fair,spread_ahead}/log conversing-log welcoming-log spreading-log; do
echo "#### start $l"; s=$SECONDS; framework/tools/domains framework/first/$l > /tmp/a.json 2> /tmp/err; echo "status $? $((SECONDS - s)) s"; cut -c1-300 /tmp/err
python3 -c '
import json;d=json.load(open("/tmp/a.json"));p=d["parameters"];print(len(p),"names",sum(v["kind"]=="str" for v in p.values()),"places",sum(len(v["choices"])-1 for v in p.values() if v["kind"]=="str"),"choices",len(d["ties"]),"ties")'; done
