# The same, with an eye on free memory

`mem_guarded ground adviser feed target reserve min_chunk` is `paced` with `min_chunk` in place of 16, and it reads less if the callable reports little room: no more new tokens than are free above `reserve`, and with nothing above it one piece of `min_chunk` a call. A higher `reserve` slows down sooner. If the callable reports no room, it goes by time alone.
