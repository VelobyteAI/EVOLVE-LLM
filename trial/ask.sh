e=evolve/evolve
time $e build
cat > /tmp/p <<'P'
(problem (inputs (dialect serving.Dialect) (ground contract.Ground)) (params (port_back (component.Component (component.Either serving.Handle packing.Channel))))
  (yield port_back (component.Component (component.Either serving.Handle packing.Channel))) (promise total))
P
echo "== sufficient"; time $e ask -p /tmp/p sufficient "(apart.Always_backs_apart dialect ground 0 port_back)" || true
echo "== uses"; time $e ask -p /tmp/p uses apart.Always_backs_apart || true
echo "== session"
cat > /tmp/s <<'P'
(do (state (own_guesses.Own_text (self_suffix.self_suffix 4 8 2 4096))))
(do (state (own_guesses.Own_text (sure_match.sure_match 5 4096))))
(do (state (own_guesses.Own_text (ring_corpus.ring_corpus 5 4096 4 4096))))
(do (state (own_guesses.Own_question (ring_corpus.ring_corpus 1 2))))
(do (state (own_guesses.Own_text shortest_prefill.shortest_prefill)))
(do (state (own_guesses.Own_text (worthwhile.worthwhile 100 16 64 (sure_match.sure_match 5 4096)))))
(do (state (own_guesses.Own_question (second_chance.second_chance 100 16 64 2 (sure_match.sure_match 5 4096)))))
(do (state (own_guesses.Own_text (second_chance.second_chance 100 16 64 2 (corpus_lookup.corpus_lookup 3 8 4096)))))
(do (state (drafting.Counts (fixed_count.fixed_count 4 1))))
(do (state (advising.Advises (ranking.ranking (guessing.places ground) shortest_prefill.shortest_prefill least_recent.least_recent 4294967295 64))))
(do (state (own_guesses.Own_text missing.missing)))
(do (state (own_guesses.Own_text (fixed_count.fixed_count 4 1))))
P
time $e session -p /tmp/p < /tmp/s || true
time $e session -p framework/first/conversing -l framework/first/conversing-log < /tmp/s || true
export RATTLE_SDK EVOLVE_HOME
mkdir -p /tmp/o; time SELECTION=framework/first/selections/running_ahead/log framework/tools/instead sure_match /tmp/o || true
head -50 /tmp/o/ring_corpus /tmp/o/*corpus* 2>/dev/null
