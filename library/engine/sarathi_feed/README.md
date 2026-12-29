# A shared budget without tiny pieces

`sarathi_feed budget min_chunk short_cut` shares `budget` tokens as `shared_budget` does: replies and the first request come off first and go whole, then prompts in order. If less than `min_chunk` is left, a prompt that doesn't fit whole waits, and a shorter one behind it may go. Requests with up to `short_cut` unread tokens go as replies do. With 1 for both it is `shared_budget`. A higher `budget` slows replies.
