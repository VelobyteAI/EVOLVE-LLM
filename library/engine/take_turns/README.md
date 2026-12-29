# Longest passed over first

`take_turns` lets the question go first that has waited the most calls; nothing else counts, neither length nor stored text nor whether it has begun. So a reply whose `waited` is 0 goes after every question that has waited at all; `begun_first` around it puts replies first. `first_come` goes by the place in line instead. It has no numbers to set.
