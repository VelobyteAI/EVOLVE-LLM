# Whom an order puts first

[Every engine here](../ranked/specs/Admitting.antt) takes the question with the **lowest** number first. An order that gives the highest number to the one it means to favour does the opposite of its name, and `scoring.Orders` doesn't notice: it asks nothing about the numbers.

`goes_first` has seven small examples of two questions. Each statement says which of them gets the lower number:

| Statement | Goes first | Before |
| --- | --- | --- |
| `Short_first` | a short new prompt | a long new prompt |
| `Waited_first` | a long prompt that has waited | the same one, just come |
| `Stored_first` | a long prompt, most of it stored | the same one with nothing stored |
| `Reply_first` | a reply that has begun | a long new prompt |
| `Finishing_first` | a reply near its end | a reply far from its end |
| `Come_before_first` | a long prompt that came earlier | the same one, come later |
| `Long_reply_first` | a long prompt that may get a long reply | the same one with a shorter reply |

The favoured question always stands second in the list. An engine takes the earlier one of two equal numbers, so a tie doesn't count.

**In an order of your own,** state each one that its name or its page promises, with ordinary values. The numbers are worked out, so the proof is one word:

```
pub my_order_short : Short_first (my_order 4)
my_order_short = omega
```

**An order that lacks one of them isn't wrong.** Some go against one on purpose: `longest_output` puts the question with the longest reply first, and `take_turns` doesn't care how long a prompt is.

These are examples, in the first call of an order. They catch an order that is the wrong way round. They don't say that it favours every short prompt, or that it makes an engine faster.
