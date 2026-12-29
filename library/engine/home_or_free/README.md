# Stay with the stored text or take a free port

`home_or_free each` takes the port with the lowest sum of prompt tokens not stored there and `each` tokens for every open question. A low `each` keeps a conversation where its text is, a high one spreads the load; at 0 only the stored text counts. It leaves out how long the open questions are and how many sequences a port has.
