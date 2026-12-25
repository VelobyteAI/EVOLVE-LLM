# `completions_ids`

Takes token ids as the prompt of `/v1/completions`: a list, `[1, 2, 3]`, or a list with one such list in it, as lm-eval sends them.

**The ids go to the model as they stand,** without a start token, as in vLLM. How long the reply may be is counted from them.

**How:** the reader below hears the same request with a short text as its prompt, and then the ids take the place of that text. So every other field means the same as with a text.

**What it refuses:**

* An id outside the model's vocabulary, with a reason of its own.
* An empty list, several prompts, and anything that isn't a whole number, as before.
* A prompt that leaves no room for a reply.

| Name | What it is |
| --- | --- |
| `by_ids` | The reader |
| `ids_asked` | The entry in the [list of kinds](../kinds) |
| `id_bodies` | What [`json_kind`](../json_kind) needs, as the request is written anew |
| `Straight` | What the reader inside has to be: on this path it hears what [`completions_reader`](../completions_reader) hears |

**It belongs directly round [`by_path`](../by_path).** A reader between the two could count or look at the short text in place of the prompt. So `by_ids` can only be built if `Straight` holds, and `by_path_straight` proves it for `by_path`.
