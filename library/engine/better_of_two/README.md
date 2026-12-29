# The better of two ports

`better_of_two` draws two living ports and sends the question to the one with fewer waiting tokens, then fewer waiting and running questions. The draw starts from a fixed seed, so it is the same in every run. It spreads load without sending every new question to the same port, but takes no account of stored texts, and a free third port can be missed.
