export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
evolve/evolve build
[ ! -f "$RUNNER_TEMP/kept-proofs" ] || evolve/evolve kept "$RUNNER_TEMP/kept-proofs"
L=framework/first/selections/in_steps/log
time framework/tools/neighbours $L /tmp/n > /tmp/list || { echo "exit $?"; cat /tmp/list | head; }
wc -l < /tmp/list; sed 's/: .*//' /tmp/list | sed -n '1,30p;$p' ; grep -E "left out|changed" /tmp/list; grep -c "not stand" /tmp/list
ls /tmp/n | head -3; cat "$(ls /tmp/n/*-put-in-behind-repeats_wait | tail -1)" | cut -c1-200
awk -F: '{print $1}' /tmp/list | awk '{print $1}' | sort | uniq -c
echo "== a name for the row, a name for the back"
mkdir -p library/engine/row_case/specs
row=$(grep -oE '\(passes.under .* 4294967295' $L | tail -1 | sed 's/ 4294967295$//')
python3 - "$row" <<'P'
import re,sys
row=sys.argv[1]; names=sorted(set(re.findall(r'[a-z0-9_]+\.[a-z0-9_]+',row)))
out="".join(f"from Rattle.{n.split('.')[0]}.specs use {n.split('.')[1]}\n" for n in names)
flat=re.sub(r'[a-z0-9_]+\.([a-z0-9_]+)',r'\1',row)
open('library/engine/row_case/specs/Lib.antt','w').write(out+f"\nabbrev pub row_case : Pass\nrow_case = {flat[1:-1]}\n")
P
python3 - "$row" $L <<'P'
import sys
row,log=sys.argv[1:]; s=open(log).read().splitlines()
open('/tmp/named','w').write("(log\n"+"\n".join(l for l in s[1:] if '(passes.Passes' not in l and 'Thinks' not in l).replace(row,'row_case.row_case')+"\n")
P
tail -1 /tmp/named | cut -c1-400
time framework/tools/neighbours /tmp/named /tmp/m > /tmp/list2 || echo "exit $?"
head -2 /tmp/list2; wc -l < /tmp/list2; diff -r /tmp/n /tmp/m | head -5 | cut -c1-300
echo "== refusals"; framework/tools/neighbours framework/first/conversing-log /tmp/q || echo "exit $?"; framework/tools/neighbours $L /tmp/n || echo "exit $?"
echo "== instead"; time framework/tools/instead-answers || echo "exit $?"
echo "== play"; time framework/first/guard/play $L 1 || echo "exit $?"
for w in repeats_wait-left-out turns_home-left-out ordered_by-first_come-and-shared_out-changed-places few_begin-put-in-behind-repeats_wait; do f=$(ls /tmp/n/*-$w | head -1); echo "== beside $w"; time framework/first/guard/beside $L $f 1 | tail -8 || echo "exit $?"; done
