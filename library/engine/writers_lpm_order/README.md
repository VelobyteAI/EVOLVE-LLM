# Most stored first, with a limit on waiting

`writers_lpm_order fresh age limit` puts replies first, then new questions with the most tokens stored, less `fresh` sixteenths per token to compute, plus `age` per call waited. Those that waited `limit` calls go before the other new ones, fewest tokens to compute first. A smaller `limit` ends waits sooner and uses stored text less; 4096 never applies, since waits count up to 4095.
