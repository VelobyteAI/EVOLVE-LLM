set -o pipefail
unset SELECTION PROBLEM SERVE_CONFIG
export RATTLE_SDK EVOLVE_HOME
export EVOLVE_HOST=$PWD
g=framework/first/guard
echo "#### start"
s=$SECONDS
code=0; $g/all-answers || code=$?; echo "all-answers $code"
for log in conversing-log drawing-log no-log; do code=0; $g/played_before framework/first/$log || code=$?; echo "played before, $log: $code ($((SECONDS-s)) s)"; done
cp framework/first/conversing-log /tmp/kept
echo "== a log that can no longer be played"
cp framework/first/drawing-log framework/first/conversing-log; echo why > framework/first/conversing-log.unplayable
code=0; DRAWS=1 LOGS="framework/first/conversing-log framework/first/drawing-log" $g/all || code=$?; echo "all $code ($((SECONDS-s)) s)"
rm framework/first/conversing-log.unplayable; cp /tmp/kept framework/first/conversing-log
echo "#### stop"
exit 0
