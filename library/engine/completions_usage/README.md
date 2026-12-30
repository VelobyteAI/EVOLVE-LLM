# `completions_usage`

Says whether a request to `/v1/completions` asked for the counts, by `stream_options` with `include_usage`. It's the `Counted` of [`completions_writer`](../completions_writer).

`sent` gives the fields of such a request. [`completions_voice`](../completions_voice) uses it too, so both read the same body.
