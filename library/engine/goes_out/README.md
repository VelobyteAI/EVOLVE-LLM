# Which text a store gives up first

[Every store here](../ranked/specs/Admitting.antt) gives up the stored text with the **lowest** number first. A rule that gives the highest number to the text it means to give up does the opposite of its name, and `scoring.Keeps` doesn't notice: it asks nothing about the numbers.

`goes_out` has small examples of two stored texts that differ in one thing. Each statement says which of them goes out first:

| Statement | Goes out first | Before |
| --- | --- | --- |
| `Idle_out` | one that nobody has used for long | one just used |
| `Rarely_used_out` | one used once | one used often |
| `Unwanted_out` | one that no waiting question wants | one that some want |
| `Old_out` | an old one | a young one |
| `Young_out` | a young one | an old one |
| `Just_used_out` | one just used | one that nobody has used for long |

The one that goes out stands second in the list, so a tie doesn't count. In a rule of your own, state each one that its name or its page promises. [`goes_first`](../goes_first) does the same for the orders of questions and shows how to write it.

These are examples, in the first call of a rule. They catch a rule that is the wrong way round, and say nothing about how good it is.
