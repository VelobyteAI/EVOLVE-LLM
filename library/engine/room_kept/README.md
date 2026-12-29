# Room for a share of each reply

`room_kept memory percent` lets a request in if its text and `percent` of what it may still write fit beside all before it. Raising `percent` lets fewer run at once and makes it rarer that a reply stops for want of memory; 0 counts only the text. A request with at most one token not yet computed always passes, also a new one whose prompt is already stored. At 100 take `whole_replies`, which has no such exception.
