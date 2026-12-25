# Keepers with a fault, for the guard

**Don't take these for an engine.** Each wraps a sound [keeper](../storing) and adds one fault to every call. [The guard](../guard_play) plays them to show that it sees the fault.

* **`never_saved ground keeper`** looks in a place that the store doesn't have.
* **`written_over ground keeper`** looks for a text in the store's first place, and saves another text there in the same call.

Neither makes a reply wrong. [A store that finds nothing, or something else](../../../framework/vendor/CALLABLE.md#settings-stores-and-reports), is no failure, and the engine computes the text itself.

**No engine can be built with them.** They ask for a ground that fits [`small_dialect`](../guard_ground), which only the guard has.
