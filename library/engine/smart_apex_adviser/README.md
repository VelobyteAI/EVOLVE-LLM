# Nearly finished replies first, with a choice of draws

`smart_apex_adviser prefill_budget finish_cut zero_cut dup_share` is `apex_adviser` with one more number. A question with more than `zero_cut` tokens to compute draws only one token in that call; `apex_adviser` has 16 fixed there, and with 16 both are the same. Raising it lets longer prompts go on writing in the call that reads them. The order is the same, and it does nothing if a call draws one token anyway.

## Its numbers

`smart_apex_adviser.prefill_budget` is how many tokens the prompts of a call may have to compute together; whoever has over 16 is a prompt, and goes whole or not at all. The first goes anyway. A higher value reads prompts sooner in longer calls.

`smart_apex_adviser.finish_cut` is from how few tokens still to write a reply goes before all other replies. A higher value lets more finish first and frees their sequences sooner; the others wait longer if there is no room for all.

`smart_apex_adviser.dup_share` is how long two questions have to begin alike for the second to wait until the first has stored that beginning. One that has as much stored already doesn't wait. A higher value makes fewer wait and computes more twice.
