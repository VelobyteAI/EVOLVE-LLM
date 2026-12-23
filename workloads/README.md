# Workloads

Each line of a workload is a request: when it is sent, what it says and how long the reply may be. [`many`](many) prints as many as you like from a seed, so large ones need no file:

```bash
workloads/many 200 8 1 40 128 > "$TMPDIR/shared.jsonl"
```

That is 200 requests, 8 a second on average, seed 1, 40 rules that all of them begin with, and replies of up to 128 tokens. With 0 rules nothing is shared.

## Compare with another server

[`measure`](../measure) can also talk to a server that is already running:

```bash
./measure http://127.0.0.1:8000 Qwen/Qwen3-0.6B "$TMPDIR/shared.jsonl" '{"chat_template_kwargs": {"enable_thinking": false}}'
```

It needs Python's `tokenizers`, and counts the tokens of every server's replies in the same way. The last argument is added to each request. Our profile of Qwen3 answers without thinking, so other servers have to be told to do the same, or they answer a different prompt.

For a fair comparison, everyone gets the same model files, precision, context, number of sequences and share of the card, and has its prefix cache on. One server runs at a time, after a warm-up, and the rounds take turns. Then each runs as its authors ship it, and a second time as they recommend for this kind of load:

| | As shipped | As recommended |
| --- | --- | --- |
| All | `bfloat16`, context 2048, 16 sequences, half of the card | |
| vLLM | `--dtype bfloat16 --max-model-len 2048 --max-num-seqs 16 --gpu-memory-utilization 0.5` | `--performance-mode throughput` for many requests, `interactivity` for few |
| SGLang | `--dtype bfloat16 --context-length 2048 --max-running-requests 16 --mem-fraction-static F` | `--schedule-policy lpm` for shared prefixes |
| Ours | `capacity` 16, `context` 2048, `gpu_memory_utilization` 0.5 for the callable | Another selection of the engine, named with the result |

* SGLang's share covers only the weights and the cache. Choose `F` so that the whole server takes half of the card, and check it.
* If our engine guesses ahead, let the others do so too, for instance vLLM with `ngram`.
* Replies can differ between servers through rounding. `each` in the output has a digest of every reply, so you can count how many do.
