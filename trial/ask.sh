evolve/evolve build
echo '(problem (inputs (ground contract.Ground)) (params (here passes.Pass)) (require (passes.Passes here)) (yield here passes.Pass) (ensure (passes.Passes result)) (promise total))' > /tmp/pass
for d in 2 3; do for a in '(here here)' ''; do echo "== parts $d $a"; evolve/evolve ask -p /tmp/pass parts $d ${a:+"$a"} | cut -c1-220 | sed -n '1,/place 2/p'; done; done
echo "== c"; time evolve/evolve ask -p /tmp/pass --budget 1 candidates 4 '(here (few_begin.few_begin most))' | cut -c1-300
