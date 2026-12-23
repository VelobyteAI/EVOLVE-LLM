# The gates before the front

[`refusing`](../refusing) wraps a front and asks a [`Door`](../refusing/specs/Deciding.antt) about each new question. [`expiring`](../expiring) wraps one, too, and asks a [`Patience`](../expiring/specs/Gating.antt) which waiting question to give up. This package proves that the front of [`hosting`](../hosting) behind either gate keeps the promise of [`conversing`](../conversing), for any reader and any rule. It has no program of its own: `refusing.gate_open` and `expiring.expiring_open` wrap any front.

| Statement | Says |
| --- | --- |
| `gated_hosts` | The gate before `hosting` keeps `Always_hosts`, so `halves_converse` joins it with any back that keeps the contract |
| `expiring_hosts` | The same for the gate that gives up waiting questions |
| `gated_hosts_bare`, `expiring_hosts_bare` | Both for `Plain_hosts`, where the menu is empty |

**The veils have to leave a refusal alone.** A gate writes the bare error 429 itself, so the rule may promise nothing else: `Leaves_answers` says that the veils turn the page of an error into that error. `outward_leaves` proves it for HTTP. `stack_leaves` proves it for veils behind HTTP that don't change such a page (`Keeps_pages`). Both speak only of the server's own errors, `failure n`: a veil that hides reasoning may change a page with other bytes.

**A door can't refuse too early.** The gate asks it only while at least as many questions are being answered as there are seats. The proof names those clients, which is what the promise asks for.

What a question needs besides is in [`Gathering`](specs/Gathering.antt): a play that keeps `Turns_away` can stand behind the gate, whatever it tells.

**A question can be given up as long as no token has come for it.** Until then its client has heard nothing, so what it is told can still be a refusal. The clients that filled the house when it arrived are the reason for that refusal. They have to have been served, so none of them may be given up later. [`Expiring`](specs/Expiring.antt) keeps the two apart.

**Only one of the gates can stand before a front.** `refusing` turns a client away because of those that are being answered. `expiring` isn't told of that, so it could give up one of them.
