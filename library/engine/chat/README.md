# chat

From the messages of a conversation to the tokens of its prompt, and from the tokens of a reply back to text. What differs between models is data, in [`Template`](src/lib.rt); no model is named here.

[`Prompt`](specs/Template.antt) says which prompt is the right one:

* Before the messages stands the template's opening. Which one depends on whether the first message is a system message: `opening` if it is, `bare` if it isn't. A template that writes a system message of its own when the client sends none has it in `bare`.
* Every message is told without the characters that the profile lists in `trimmed`, at either end.
* Of a reply that has an end-of-thinking mark, only what follows the last one is told, and there the characters in `stripped` are left out at the front.
* After the messages stands `closing`, where the model's reply begins.

A template with the same opening twice and nothing in `trimmed` asks for neither: [`Unasked`](specs/Unasked.antt) proves that its prompts are then made of the one opening and the messages as they were sent. [`Examples`](specs/Examples.antt) computes an opening for either case and some trimmed messages.

A character is listed as its bytes in UTF-8. [`Trimming`](specs/Trimming.antt) takes one listed character after the other off the front, then off the back, and trims a reply before it looks for the mark.
