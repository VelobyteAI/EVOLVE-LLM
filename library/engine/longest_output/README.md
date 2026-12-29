# Longest allowed reply first

`longest_output` puts questions with at most one token to compute first, then the one that may write the most further tokens; `least_owed` does the opposite. Long replies start early, and short ones wait for them. It goes by the limit and not by the real length, and ignores the length of the prompt and the waiting.
