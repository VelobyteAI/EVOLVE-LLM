# Queues weigh more when memory is short

`pressed_load capacity` counts the questions at a port, but a waiting one counts up to 4 times as the tokens of its open questions rise from half of `capacity` to all of it. Set `capacity` to the tokens that fit into a port; if it's too high, only the number of questions counts. While nobody waits it does the same as counting questions. Stored texts don't count.
