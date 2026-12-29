# Length first, room to copy second

`order_first_corpus self_order cross_low high_order trust_order search_order gate_tried gate_pct stretch min_avail min_cont max_docs window` is `tight_cont_corpus` ranking by length first; own matches win ties. From `trust_order` up, others with under `min_avail` tokens after them rank lower; `min_cont` breaks ties. The gate raises `cross_low` to `high_order`, never `self_order`; `stretch` acts below `trust_order`.
