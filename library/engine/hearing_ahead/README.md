# Two calls going, with the callable's own guesses

`ahead_hearing thinker` works like `running_ahead`: the next call starts while the last is out. Before each call its one part, the thinker, says who goes, where, with which guess and how far a prompt is read. It also passes the thinker the guesses that the callable reports. That helps only with a thinker that listens; the one made by `by_parts` ignores them. What the thinker says about shared memory isn't used.

`sharing_hearing thinker` is `ahead_hearing` for a callable whose sequences share one memory. The thinker also says how large that memory is, and the back gives up texts and holds questions back so that all fit. More short texts can run at once than if each had room for the longest, but a text that was given up is read again. It takes a thinker that keeps to that memory.
