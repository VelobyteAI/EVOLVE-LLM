# Not in main, on purpose

`begun_goes piece` is a floor for [`passes`](../passes): in every plan, the first reply that has to read its text again gets room for a piece of it, whatever the row above prefers. It's proved.

It was written because a reply stood still after a failure. That had another cause: a reply whose own sequence was still busy was put into the sequence of another reply. With this floor and without it, every call of the load that showed it was the same.

It's worth taking up again if a reply is seen to wait for room, and not for a sequence. Then look first at how it finds such a reply: it asks for `given`, which `view_facts` forgot while a guess was being checked.
