set -o pipefail
unset SELECTION PROBLEM SERVE_CONFIG
export RATTLE_SDK EVOLVE_HOME EVOLVE_HOST=$PWD
g=framework/first/guard
new=framework/first/selections/sharing_ahead/log
s=$SECONDS
told() {
  echo "== $1"; $g/play $2 $3 > /tmp/l/out 2>&1 || tail -c 2500 /tmp/l/out
  grep -E "^draw [12]?0?[1-3]:.*waits for memory: [0-9]" /tmp/l/out
  sed -nE 's/.*waits for memory: ([0-9]+) younger.* It came in ([0-9]+) rounds.*/\1 \2/p' /tmp/l/out | awk '{ print $1 > "/tmp/l/a"; print $2 > "/tmp/l/b" }'
  for f in a b; do sort -n /tmp/l/$f | awk -v f=$f '{ v[NR] = $1; s += $1 } END { print f, "least", v[1], "middle", v[int((NR + 1) / 2)], "most", v[NR], "mean", s / NR, "of", NR }'; done; rm -f /tmp/l/a /tmp/l/b
  $g/judged /tmp/l/out | tr '"' '\n' | grep "draw [12]*0*1:" | cut -c1-300
  echo "$((SECONDS-s)) s"
}
mkdir -p /tmp/l
echo "#### start"
cp -a "$EVOLVE_HOME" /tmp/home2 2>/dev/null || mkdir -p /tmp/home2
framework/first/build admit countable_memory 2>&1 | tail -c 1500
evolve/evolve admit guard_play guard_pool 2>&1 | grep verified
told "every 6 rounds" $new "$(seq 101 110)"
told "every 12 rounds" $new "$(seq 201 210)"
export EVOLVE_HOME=/tmp/home2
cp -r trial/red/* library/engine/gives_way/
framework/first/build admit countable_memory 2>&1 | tail -c 1500
evolve/evolve admit guard_play guard_pool 2>&1 | grep verified
told "the same, where who is turned away counts for nobody" $new "$(seq 1 6)"
told "that, every 6 rounds" $new "$(seq 101 110)"
told "that, every 12 rounds" $new "$(seq 201 210)"
echo "#### stop"
exit 0
