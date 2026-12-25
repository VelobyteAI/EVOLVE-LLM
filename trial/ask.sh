export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
[ ! -f "$RUNNER_TEMP/kept-proofs" ] || evolve/evolve kept "$RUNNER_TEMP/kept-proofs" > /dev/null
rm -rf /tmp/k /tmp/l; mkdir -p /tmp/k /tmp/l; F=framework/first; export EVOLVE_SDK_DIR=$RATTLE_SDK
echo "#### conversing"; framework/tools/instead-answers 2>&1 | grep -a "still\|error"
framework/tools/domains > /tmp/k/conversing.json; tail -c 330 /tmp/k/conversing.json
v() { mkdir -p /tmp/c; echo "$2" > /tmp/c/given; PYTHONPATH=framework python3 -B -m varying.candidate /tmp/c/given /tmp/k/conversing.json /tmp/c > /tmp/c/said && cp /tmp/c/log /tmp/l/$1 || cat /tmp/c/said; }
for o in first_come longest_output least_owed take_turns response_ratio min_srpt_cache_order longest_prefix begun_first; do v order_$o "{\"ranking.order\": \"$o\"}"; done
cp $F/conversing-log /tmp/l/ready_default; cp $F/welcoming-log /tmp/l/ready_welcoming; for s in in_steps overlapped running_ahead smooth; do cp $F/selections/$s/log /tmp/l/ready_$s; done
for o in longest_output first_come; do sed "s/shortest_prefill.shortest_prefill/$o.$o/" $F/welcoming-log > /tmp/l/welcoming_begun_$o; done
for l in /tmp/l/*; do $F/guard/play $l $(seq 40) > /tmp/p 2> /tmp/e || { echo "NOT $l $(head -c 200 /tmp/e)"; continue; }
python3 -c '
import re,sys
r=[list(map(int,m[1].split())) for m in re.finditer(r"LIST mixed (.*)",open("/tmp/p").read())]
c=list(zip(*r)); n=len(r)
print("%-32s %d draws | pause %d | longest wait mean %.0f most %d = %.2f of the need | short ones: longest mean %.0f most %d, mean %.0f | rounds %.0f calls %.0f"%(sys.argv[1],n,max(c[0]),sum(c[1])/n,max(c[1]),max(x[1]*16/x[5] for x in r),sum(c[2])/n,max(c[2]),sum(x[3]/x[4] for x in r)/n,sum(c[6])/n,sum(c[7])/n))' $(basename $l); done
echo "#### parts"; tar czf - -C /tmp k | base64 -w 200
