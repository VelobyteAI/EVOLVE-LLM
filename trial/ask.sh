set -o pipefail
unset SELECTION PROBLEM SERVE_CONFIG
export RATTLE_SDK EVOLVE_HOME
g=framework/first/guard before=56f5dc3b13d456a8bc873fda5a4c256fe8851cbf
echo "#### start"
s=$SECONDS
sees() { echo "== $1"; LOGS=$2 DRAWS=2 BEFORE=$3 $g/all 2>&1 | cut -c1-900; echo "exit ${PIPESTATUS[0]} at $((SECONDS-s)) s"; }
b=framework/first/selections/smooth/back
sees 'smooth as it is' $b $before
cp $b /tmp/back
sed -i 's/^(back$/(back\n  (state (room_kept.Percent 500))/' $b; head -3 $b | cut -c1-80
sees "a back that can't be played, against main before #829, where it was a log" $b $before
sees 'the same against main, where it is a back' $b origin/main
cp /tmp/back $b
mkdir framework/first/selections/new; cp framework/first/selections/smooth/problem framework/first/selections/new/; sed 's/^(back$/(back\n  (state (room_kept.Percent 500))/' /tmp/back > framework/first/selections/new/back
sees "a new back that can't be played" framework/first/selections/new/back origin/main
echo "#### stop"
exit 0
