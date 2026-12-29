# Most stored first, with a limit on waiting

`writers_lpm_order fw aw ss` puts replies first, then new questions with the most tokens stored, less `fw` sixteenths per token to compute, plus `aw` per call waited. Those that waited `ss` calls go before the other new ones, fewest tokens to compute first. A smaller `ss` ends waits sooner and uses stored text less; 4096 never applies, since waits count up to 4095.
