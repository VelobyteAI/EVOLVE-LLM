# The menu of a callable

`read` turns [the menu that a callable gives](../vendor/CALLABLE.md#the-menu) into the `Menu` of [`conversing`](../../library/engine/conversing). It gives nothing if the text can't be read, or if a setting doesn't say what it does to computed state. The worker then stops, because an engine continues a sequence without looking at its settings.

What is proved is that it ends without a panic and passes the limit and the base for seeds on. That it understands the text rightly is tested, not proved.
