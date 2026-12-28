# The menu of a callable

`read` turns [the menu that a callable gives](../vendor/CALLABLE.md#the-menu) into the `Menu` of [`conversing`](../../library/engine/conversing). It gives nothing if any part of the text can't be used as it stands, and the worker then stops with exit 10. No setting is dropped in silence. That holds for

* a text that isn't such an object, an unknown `form` and any other key in an entry
* a setting that doesn't say what it does to computed state, because an engine continues a sequence without looking at its settings
* a setting called `cache_salt` whose `state` isn't `"apart"`
* a name given twice, and one with anything but printable ASCII or with an escape. Names are compared as the client writes them, so another way to write the same name would never match.

Each `Setting` of the menu carries its `state`. [`Mingles menu`](../../library/engine/conversing/specs/Wishes.antt) says that none is `"apart"`. A problem whose engines don't promise to keep texts apart assumes that, its [`admits`](../first/admits) crate checks it, and the worker stops with exit 10 if it fails.

**An engine that passes no settings on,** such as those for [`welcoming`](../first/welcoming), starts beside a menu whose settings it doesn't read. Only one that can't be used, or that has a setting with the state `"apart"`, stops it as above. If the menu has a `temperature`, the worker says before it serves that settings go nowhere, and what becomes of such a request.

What is proved is that it ends without a panic and passes the limit and the base for seeds on. That it understands the text rightly is tested, not proved: [test](test) starts a built worker with one menu after the other, and the workflow for `build/` branches runs it. The same test starts it with more sequences than [the worker allows](../first/README.md#when-the-worker-stops), which has to end with exit 11.
