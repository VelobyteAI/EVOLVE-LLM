# The port with the fewest tokens

`fewest_tokens` sends a question to the port whose open questions have the fewest tokens in all, prompts and replies so far, and on a tie the fewest questions. Unlike `least_loaded` it tells long texts from short ones. It ignores stored texts, how much is still to be written and how many sequences a port has.
