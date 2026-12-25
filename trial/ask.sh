export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
[ ! -f "$RUNNER_TEMP/kept-proofs" ] || evolve/evolve kept "$RUNNER_TEMP/kept-proofs" > /dev/null
F=framework/first; echo "#### rows"
for l in selections/overlapped/log conversing-log welcoming-log selections/smooth/log selections/running_ahead/log selections/in_steps/log; do s=$SECONDS; $F/guard/play $F/$l $(seq 1 200) > /tmp/p 2>/tmp/e; echo "$l $? draws $(grep -c 'LIST same' /tmp/p) $((SECONDS-s)) s"
python3 -c '
import re
n={}
for l in open("/tmp/p"):
    m=re.match(r"draw (\d+): .*?LIST (\w+) (.*)",l)
    if not m: continue
    cs=[list(map(int,c.split())) for c in m[3].split("|")[1:]]; p=max(c[5] for c in cs); n.setdefault(m[2],[]).append(p)
    if p>20: print("  draw",m[1],m[2],"rounds",m[3].split()[0],"pauses over 20:",[(i,c[0],c[5]) for i,c in enumerate(cs) if c[5]>20])
print("  most",{k:max(v) for k,v in n.items()})'; done
echo "#### parts"
