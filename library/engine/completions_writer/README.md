# `completions_writer`

Writes the replies of `/v1/completions`: `text_completion`, whole or as a stream that ends with `data: [DONE]`.

`completions_veils` says what a client gets, and `completions_cover` makes it. Whether the counts come with a stream is an argument, `Counted`: [`completions_usage`](../completions_usage) reads it from the request, and `never_counted` always says no. A whole reply always has them.
