# Texts that left their sequence still count

`remembers_left adviser tokens` tells `adviser` that a question's text is stored also if it lately left a sequence. It remembers the newest such texts, `tokens` in all; one longer than that makes it forget everything. That helps where a store can bring them back. Without one, the adviser takes for stored what must be computed again. With 0 it is `adviser` alone.
