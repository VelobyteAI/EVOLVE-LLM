export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
evolve/evolve build > /dev/null
rm -rf /tmp/k; mkdir -p /tmp/k
for l in conversing-log selections/in_steps/log selections/smooth/log spreading-log; do n=$(echo $l | sed 's/selections.//; s/.log//')
echo "#### start $l"; s=$SECONDS; framework/tools/domains framework/first/$l > /tmp/k/$n.json 2> /tmp/k/$n.err; echo "status $? $((SECONDS - s)) s"; sort /tmp/k/$n.err | uniq -c | cut -c1-300 | head -40
python3 -c '
import json,sys;d=json.load(open(sys.argv[1]));p=d["parameters"];print(len(p),"names",sum(v["kind"]=="str" for v in p.values()),"places",len(d["ties"]),"ties; no default:",sum("default" not in v for v in p.values()))
for n,v in p.items():
    if v["kind"]=="str": print("  ",n,len(v["choices"]),"unshown",len(v["unshown"]),v["unshown"].get(v["default"]))
for s in d["template"]: print("   ",s["step"][:300],s.get("when"))' /tmp/k/$n.json; done
python3 trial/fill.py /tmp/k/conversing.json > /tmp/f1
python3 trial/fill.py /tmp/k/conversing.json '{"ranking.order":"quad_age_order","evenly_cut.guesser":"worthwhile","second_chance.gain":123}' > /tmp/f2
python3 trial/fill.py /tmp/k/conversing.json '{"second_chance.gain":70000}' > /tmp/f3
python3 trial/fill.py /tmp/k/in_steps.json '{"passes.and_then[lead_piece]":"put_off","guessed_by.guesser":"self_suffix"}' > /tmp/f4
for i in 1 2 3 4; do (printf '(ask standing '; cat /tmp/f$i; echo ')') > /tmp/q; evolve/evolve session -p framework/first/conversing < /tmp/q | wc -c; done; cut -c1-900 /tmp/f2
SELECTION=framework/first/selections/running_ahead/log ONLY='^(self_suffix|ring_corpus|earning)$' framework/tools/instead sure_match /tmp/i
echo "#### parts"; tar czf - -C /tmp k | base64 -w 200
