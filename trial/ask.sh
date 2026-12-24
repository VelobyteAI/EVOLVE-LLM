export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
evolve/evolve build > /dev/null
for l in conversing-log selections/in_steps/log selections/smooth/log selections/spread_ahead/log; do for d in 6 12 24; do
mkdir -p /tmp/k; echo "#### $l $d"; time KEEP=/tmp/k DEPTH=$d framework/tools/domains framework/first/$l
cut -f1-3,6 /tmp/k/holes; wc /tmp/k/parts; grep -c '^(parts' /tmp/k/parts; grep -E '^\(' /tmp/k/parts | grep -v '^(parts' | cut -c1-300 | sort | uniq -c| head
awk '/^\(parts/ {if (n) print n, p, v, f; n++; p=v=f=0} /^  \(place/ {p++} /^    \(values/ {v++} /^    \(fit/ {f++} END {print n,p,v,f}' /tmp/k/parts | paste -sd'|'
done; done
for l in 2; do DEPTH=12 KEEP=/tmp/k framework/tools/domains framework/first/conversing-log; echo "#### raw"; cut -c1-260 /tmp/k/parts | grep -vE '^    \(fit \(here here\)' | head -700; done
