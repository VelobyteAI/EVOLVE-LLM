# answering_spread_hearing

**[`answering_sharing_hearing`](../answering_sharing_hearing) on several cards: long chats that come back, on cards that each have a memory of their own and a callable with further tokens ready.**

Each card has the engine of that page, with the same numbers. A request goes where the fewest tokens have to be read, and each open request of a card counts as 512 more ([`home_or_free`](../../../../library/engine/home_or_free)). So a long chat goes back to the card that still has its text.

It is built for [`answering_spread`](../../README.md#several-cards-that-each-share-a-memory). That page says what the callables have to state, and what happens if a card is lost. As on the other page, have each callable state `draws` as 0.

The choice of a card doesn't see how full its memory is. A new long question may wait on one card while another has room.

It has not served a real model yet.
