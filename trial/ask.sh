set -o pipefail
unset SELECTION PROBLEM SERVE_CONFIG
export RATTLE_SDK EVOLVE_HOME
export EVOLVE_HOST=$PWD
g=framework/first/guard
echo "#### start"
s=$SECONDS
evolve/evolve admit guard_play guard_pool 2>&1 | tail -c 3000
mkdir -p /tmp/l
for p in 50 0; do sed "s/room_kept.room_kept memory 100/room_kept.room_kept memory $p/" $g/flagged/twins_unchecked > /tmp/l/kept-$p; done
[ -f trial/ahead ] && cp trial/ahead /tmp/l/ahead
for log in framework/first/sharing-log $g/flagged/twins_unchecked /tmp/l/kept-50 /tmp/l/kept-0 $(ls /tmp/l/ahead 2>/dev/null); do
  echo "== $log"; $g/play $log $(seq 40) > /tmp/l/out 2>&1 || tail -c 1500 /tmp/l/out
  grep "^draw 1:.*\(waits for memory\|Over\)" /tmp/l/out
  sed -nE 's/.*waits for memory: ([0-9]+) younger.* more than ([0-9]+) calls.*/\1 \2/p' /tmp/l/out | awk '{ print $1 > "/tmp/l/a"; print $2 > "/tmp/l/b" }'
  for f in a b; do sort -n /tmp/l/$f | awk -v f=$f '{ v[NR] = $1; s += $1 } END { print f, "least", v[1], "middle", v[int((NR + 1) / 2)], "most", v[NR], "mean", s / NR, "of", NR }'; done; rm -f /tmp/l/a /tmp/l/b
  $g/judged /tmp/l/out | cut -c1-300
done
echo "$((SECONDS-s)) s"
echo "#### stop"
exit 0
