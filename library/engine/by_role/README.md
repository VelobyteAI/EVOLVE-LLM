# Ports for reading, ports for writing

`by_role readers rule` shows `rule` only the first `readers` ports for a question that may write at most one more token, and only the other ports for the rest. So reading long prompts and writing replies don't disturb each other, but one group can be idle while the other is full. If the group has no living port, `rule` sees them all. It goes by the tokens still allowed, not by the prompt's length.
