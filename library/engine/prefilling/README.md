# Computing a prompt on another port first

`prefilling ground router back` has another port read the prompts that `router` picks, one a call, before the back gets them, so that running replies aren't held up. `by_length` picks long ones; `round_robin` or a rule by load alone picks none. It needs an untrusted port that lists the first port's first store, or it does nothing, and a `Keeper` around it that saves the text there, or prompts are computed twice.

`lacking ground` is `ground` without the port on which `prefilling` computes prompts, and all of `ground` if there is none. It decides nothing. Give it to the back inside `prefilling`, which must not use that port itself; anywhere else it only hides a port.

The prefill port is the first untrusted port with a sequence that lists the first port's first store. By giving two ports a store of the same name, the operator promises that both run the same model with the same weights.

## Which Router

It sees two sides. Place 0 is "straight to the back" and always looks empty. Place 1 is the prefill port, with how many texts wait there and how long they are.

* **`by_length 1024 1`** sends prompts of more than 1,024 tokens to the prefill port.
* **A rule by load alone**, such as `least_loaded`, never chooses the prefill port.

## Which back

One that takes a prompt whole. A back that cuts prompts into pieces still needs a call for each piece, even if the store has them all. `stocked` doesn't help either: it knows only what it has stored itself.

Give its `ranking` or `ranked` the open budget, 4294967295. The back doesn't know what the store holds, so a prompt that the other port has just computed still counts as new tokens. With a budget of 512 such prompts would be answered one after another. The router bounds a call instead: what goes straight to the back is at most 1,024 tokens a question.

As the plan for `shelved`, take `write_steps`. `write_through` also writes at every step of a reply.

## Two engines

More than one decoding port, each with a back that guesses. [`spreading`](../../../contract/promises/spreading) takes this engine, also for chats with settings and notes of their own: [`noted_prefilling`](../noted_prefilling) says that `prefilling` keeps the promise of the back it stands around.

```
(log
  (name back_for ((own contract.Ground)) (guessing.guessing own (ranking.ranking (guessing.places own) first_come.first_come least_recent.least_recent 4294967295 64) (last_match.last_match 3 4096) (fixed_count.fixed_count 4 1)))
  (state (spread.Makes_noted_backs dialect back_for) (own)
    (state (guessing.Alone own))
    (state (advising.Places (guessing.places own)))
    (state (advising.Advises (ranking.ranking (guessing.places own) first_come.first_come least_recent.least_recent 4294967295 64))))
  (state (spread.Makes_backs dialect back_for))
  (state (contract.Told dialect (prefilling.lacking ground)))
  (state (roomy.Roomy (prefilling.lacking ground)))
  (state (spread.Ready (prefilling.lacking ground)))
  (state (roomy.Few_ports ground))
  (bind engine (joint.together serving.Client serving.Handle packing.Channel (hosting.hosting dialect (conversing.chat_reader dialect book menu) (hosting.wire_cover (hosting.model_name dialect))) (storing.storing (prefilling.prefilling ground (by_length.by_length 1024 1) (spread.spreading back_for (least_loaded.least_loaded 4) least_recent.least_recent (prefilling.lacking ground))) (shelved.shelved ground (write_steps.write_steps 64) least_recent.least_recent)))))
```

A back that goes ahead, such as `overlapped`, only has `contract.Always_backs_within`. It goes into the same engine: `back_for` names it, the first state line is about `spread_within.Makes_backs_within` instead of `spread.Makes_noted_backs`, the line about `spread.Makes_backs` goes, and `(state (seated.Seated (prefilling.lacking ground)))` comes after the one about `roomy.Roomy`. `noted_prefilling` and [`storing_within`](../storing_within) carry that promise on.

[`running_ahead`](../running_ahead) goes in the same way, with the `back_for` line of [`spread_ahead`](../../../framework/first/selections/spread_ahead/log). The line about `advising.Advises` has to name the same adviser. Set the last number of `running_ahead`, `reach`, to `0` here. Then it takes prompts whole, which suits a prefill port better, as said above. The price is that a question can't start from a reply that is still running.

For [`welcoming`](../../../contract/promises/welcoming), with one decoding port:

```
(log
  (state (contract.Told dialect (prefilling.lacking ground)))
  (state (narrowed.Plain (prefilling.lacking ground)))
  (state (serving.Told dialect (narrowed.narrowed (prefilling.lacking ground))))
  (state (contract.Narrowed (prefilling.lacking ground) (narrowed.narrowed (prefilling.lacking ground))))
  (bind engine (joint.together serving.Client serving.Handle packing.Channel (welcome.welcome book (front.front dialect)) (storing.storing (prefilling.prefilling ground (by_length.by_length 1024 1) (ranked.ranked (narrowed.narrowed (prefilling.lacking ground)) shortest_prefill.shortest_prefill least_recent.least_recent 4294967295 64)) (shelved.shelved ground (write_steps.write_steps 64) least_recent.least_recent)))))
```

Around a back that guesses, the log has to spell out the steps between, and [`now_plain`](../now_plain) supplies one of them. With `guessing`:

```
(log
  (state (contract.Told dialect (prefilling.lacking ground)))
  (state (narrowed.Plain (prefilling.lacking ground)))
  (state (guessing.Alone (prefilling.lacking ground)))
  (state (advising.Places (guessing.places (prefilling.lacking ground))))
  (state (advising.Advises (ranking.ranking (guessing.places (prefilling.lacking ground)) shortest_prefill.shortest_prefill least_recent.least_recent 4294967295 64)))
  (state (drafting.Guesses (last_match.last_match 3 4096)))
  (state (drafting.Counts (fixed_count.fixed_count 4 1)))
  (state (contract.Always_backs dialect (prefilling.lacking ground) (guessing.guessing (prefilling.lacking ground) (ranking.ranking (guessing.places (prefilling.lacking ground)) shortest_prefill.shortest_prefill least_recent.least_recent 4294967295 64) (last_match.last_match 3 4096) (fixed_count.fixed_count 4 1))))
  (state (plain.Plain_backs dialect (prefilling.lacking ground) (guessing.guessing (prefilling.lacking ground) (ranking.ranking (guessing.places (prefilling.lacking ground)) shortest_prefill.shortest_prefill least_recent.least_recent 4294967295 64) (last_match.last_match 3 4096) (fixed_count.fixed_count 4 1))))
  (state (plain.Plain_backs dialect ground (prefilling.prefilling ground (by_length.by_length 1024 1) (guessing.guessing (prefilling.lacking ground) (ranking.ranking (guessing.places (prefilling.lacking ground)) shortest_prefill.shortest_prefill least_recent.least_recent 4294967295 64) (last_match.last_match 3 4096) (fixed_count.fixed_count 4 1)))))
  (bind engine (joint.together serving.Client serving.Handle packing.Channel (welcome.welcome book (front.front dialect)) (storing.storing (prefilling.prefilling ground (by_length.by_length 1024 1) (guessing.guessing (prefilling.lacking ground) (ranking.ranking (guessing.places (prefilling.lacking ground)) shortest_prefill.shortest_prefill least_recent.least_recent 4294967295 64) (last_match.last_match 3 4096) (fixed_count.fixed_count 4 1))) (shelved.shelved ground (write_steps.write_steps 64) least_recent.least_recent)))))
```

`cut_guessing` goes the same way, with a `(state (feeding.Feeds …))` for each of its two feeds. But it cuts prompts into pieces, and loads a stored prompt piece by piece, so `guessing` suits a prefill port better.

The backs in these logs are examples written on 2026-12-23, not the one in [`welcoming-log`](../../../framework/first/welcoming-log), which changes. To use that one, put its back in place of `guessing` in every line that names it.

All were assembled on 2026-12-23. None has run with a second port or a store.

## Its places

`prefilling.router` says for each new question, once, whether another port reads its prompt first: 0 is straight to the back, any other answer that port. Place 0 is always shown empty, with 0 sequences, however busy the back. Place 1 has 1 sequence, and `running`, `waiting` and `queued` for what is there. All else is 0, also `idle`, `cached` and `owed`, so taking turns or the least load sends all to the back.
