# `completions_kind`

The entry for `/v1/completions` in the [list of kinds](../kinds). It works in front of any reader. [`answering`](../../../framework/first/README.md#an-engine-that-answers-more-kinds-of-request) says what a client gets.

| Name | What it is |
| --- | --- |
| `completions_asked` | The entry. It names the reader and the writer, and a request on another path is treated as below it |
| `completions_reached` | Whatever list a reader and its veils meet, they meet the longer one once they stand behind the choice by path |
| `completions_bodies`, `completions_hand_on` | What [`json_kind`](../json_kind) needs to stand round both paths: where a body begins, and that a schema is handed on |

**Use it with [`answers_by`](../answers_by) and not with `kinds.Always_answers`.** With the latter, the rule still hides a model's thoughts, and they'd be missing from the text of a completion without an error. The entry can't say so itself: it sees what was heard and the veil, not the description of the model.

**The entry names its reader exactly.** So whoever wants to serve another field needs a new reader and a new entry.

**The parts:** [`by_path`](../by_path) chooses, [`completions_reader`](../completions_reader) reads, [`completions_writer`](../completions_writer) writes, [`completions_usage`](../completions_usage) says whether counts are wanted, and [`completions_voice`](../completions_voice) leaves the thoughts in.
