export RATTLE_SDK EVOLVE_HOME
unset SELECTION PROBLEM
evolve/evolve build
time framework/tools/instead-answers || echo "exit $?"
R=$PWD; D=/tmp/dead; mkdir -p $D/framework/tools $D/evolve; ln -s $R/library $D/library; ln -s $R/framework/first $D/framework/first; cp framework/tools/instead $D/framework/tools/
for how in 'exit 0' 'head -n 3 | exec "$REAL" "$@"' 'sleep 1; exit 3'; do
echo "== session: $how"
printf '#!/usr/bin/env bash\nREAL=%q\nexport EVOLVE_HOST=%q\nif [ "$1" = session ]; then %s; exit; fi\nexec "$REAL" "$@"\n' $R/evolve/evolve $R "$how" > $D/evolve/evolve; chmod +x $D/evolve/evolve
mkdir -p /tmp/x; time SELECTION=$R/framework/first/selections/running_ahead/log ONLY='self_|ring' $D/framework/tools/instead sure_match /tmp/x || echo "exit $?"
done
echo "== no answer to sufficient"
printf '#!/usr/bin/env bash\nexport EVOLVE_HOST=%q\n[[ " $* " != *" sufficient "* ]] || exit 1\nexec %q "$@"\n' $R $R/evolve/evolve > $D/evolve/evolve
SELECTION=$R/framework/first/selections/running_ahead/log ONLY='self_|ring' $D/framework/tools/instead sure_match /tmp/x || echo "exit $?"
echo "== spreading"
mkdir -p /tmp/y; time PROBLEM=spreading SELECTION=framework/first/selections/spread_ahead/log ONLY='self_suffix|ring' framework/tools/instead sure_match /tmp/y
echo "== all"; time SELECTION=framework/first/selections/running_ahead/log framework/tools/instead sure_match /tmp/y | awk '{print NF}' | sort | uniq -c
