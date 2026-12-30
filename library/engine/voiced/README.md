# `voiced`

[`hosting`](../hosting) with a description of the model that may differ from request to request.

The rule for a reply takes three things from the model's template: which tokens stay hidden, whether the reply begins hidden, and which tokens end it. In [`conversing`](../conversing) that's one template for all. No veil can bring back what the rule has already left out, so an engine that shows thoughts on one path and hides them on another needs a template for each request.

| Name | What it is |
| --- | --- |
| `Voices` | Gives a template for a client and what it sent |
| `Fitting` | Every such template fits the model's vocabulary. The engine needs it |
| `Always_converses_by` | `conversing.Always_converses` with voices |
| `voiced_hosting` | The front half. Any back that keeps today's promise completes it (`halves_converse_by`) |

**It's one promise and not two.** With `one_voice`, which always gives the model's own template, `Always_converses_by` is `Always_converses`, in both directions: `as_one_voice` and `in_one_voice`.

[`completions_voice`](../completions_voice) is an example of voices.
