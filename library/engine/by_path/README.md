# `by_path`

Two readers and two writers in one server, chosen by the request's first line. `by_path line one other` hears a request with `one` if it begins with `line`, and with `other` if not. `veils_by_path` and `cover_by_path` do the same for the replies.

It's proved for any line and any two of each: if both readers keep what the engine asks of a reader, so does the choice, and the same for the writers.

**While the line isn't there yet,** the request goes to `other`. So `other` has to wait as long as the line may still come, and must not answer early.
