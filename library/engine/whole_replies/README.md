# Only who fits with the whole reply

`whole_replies memory` lets a request in only if its text and all that it may still write fit in the shared memory beside those before it. While begun requests stand in front of new ones, none has to stop for want of memory. New ones wait longer, and few run at once if requests allow far more tokens than they use. `room_kept` can count a part of the reply instead.
