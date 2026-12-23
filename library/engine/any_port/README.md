# The general run of a back with one call out at a time

A back asks a port for the next tokens of many questions. What it may send depends on the port: whether sequences share memory, or which texts may share a beginning. This package proves everything about such a back that doesn't depend on that, once for all of them. It has no program.

**You need it** to prove a new back that has one call out at a time, for a port whose condition differs from today's. For today's port, take [`guessing`](../guessing) or [`cut_guessing`](../cut_guessing), which are complete.

## What you give

* **The port's condition**, as a `Site`: which messages it accepts (`asks`), and that a message can be read in one way only (`one`). If the condition also depends on what the clients have said, `Said` holds that, and `said_later` says that it stays true when more is said.
* **What your back remembers** beside the texts, as `Mem`, and a statement `Own` about it that stays true.
* **How it starts a call**, as a `Beginning`: from what it remembers, the texts and the waiting questions to the message.

## What you prove

* **`Begins_well`:** the message fits the condition, it asks for the first question in line, and `Own` holds afterwards.
* **`Releases` and `Lands`:** `Own` survives a client that leaves, and an answer.
* **`Blank`:** `Own` holds at the start.

`picking_starts` in `Picking` does a large part of `Begins_well` for a back that chooses its entries as `guessed` does.

## What you get

* **`hands_meet`:** the back answers every question correctly, and every question gets its end.
* **`says_so`:** every message it sent fitted what the clients had said until then.

Two calls out at a time aren't covered.
