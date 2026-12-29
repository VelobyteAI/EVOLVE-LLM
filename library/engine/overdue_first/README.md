# Overdue questions first

`overdue_first calls order` puts questions that have waited for `calls` calls before all others, equal among themselves, and leaves the rest to `order`; 0 turns it off. A smaller `calls` ends long waits sooner, but follows `order` less. Overdue questions go even before replies, whatever `order` says. If many are overdue at once, nothing tells them apart, neither their length nor how long they are overdue.
