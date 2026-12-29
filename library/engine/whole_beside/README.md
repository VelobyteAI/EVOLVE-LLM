# New requests beside the begun ones

`whole_beside memory percent` first sets memory aside for the text and `percent` of the remaining reply of every begun request, wherever it stands in the order, then lets new ones in while they fit in the same way. The first that doesn't fit stops all behind it. At 100 whole replies fit; a lower number runs more at once, but replies may run out of room. Unlike `room_kept` it asks only about new requests.
