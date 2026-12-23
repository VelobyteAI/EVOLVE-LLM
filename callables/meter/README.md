# Meter

Wraps another callable and counts what the worker asks of it. The answers pass through unchanged.

Its configuration is one line: the report's path, the inner library's path and then the inner callable's own configuration, separated by single spaces. The two paths can't contain spaces. A relative report path starts at the worker's directory. [qwen3-cpu-metered.json](../../configs/qwen3-cpu-metered.json) is an example.

The report is a file of eight 64-bit counters in the host's byte order, updated after every step: steps, entries, tokens fed, tokens drawn, answers wanted, tokens borrowed from another sequence, failed steps, and nanoseconds spent in the inner callable. [measure](../../measure) reads it while the worker runs.

The inner callable's settings and stores are offered as its own. Tokens fed are those of the entries as asked, also where the callable found some of them in a store: the time shows that, not the count.

One worker can have only one meter, because the library keeps its state in one place.
