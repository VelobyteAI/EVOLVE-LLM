# `parts_joined`

Reads a message with two or more text parts as one text, the parts joined with a line break. vLLM does the same for a template that takes texts only. It's a change for [`asked_anew`](../asked_anew).

* **Nothing but these messages is changed.** A message with one part or a plain text stays as written.
* **Escapes stay as they are.** The parts are joined as they're written in JSON, without reading them first.
* **An empty part counts.** A line break stands beside it.
* **A part that isn't text** leaves its message alone, and the reader below refuses it.
* **Requests that [`tools_first`](../tools_first) takes** with the message joined stay unchanged too: with tools, tool messages or calls. It joins the parts itself, with the same line break.

[`Examples.antt`](specs/Examples.antt) has a case for each.
