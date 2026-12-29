# What is left of a stream after its last whole frame

`rest width x` is the end of `x` that doesn't fill a frame of `width` bytes. It is a step in reading a stream, not a choice for an engine: EVOLVE offers it wherever bytes are asked for, and there it cuts most of them off.

## Its numbers

`rest.width` is the length of a frame in bytes. Fewer than that many bytes are left, namely the remainder of the length divided by it. With 0 all of `x` stays.
