# Where the label stands in the menu

[`apart`](../apart) and [`labelled`](../labelled) take the label's place in the callable's [menu](../../../framework/menu) as a plain number, and their theorems hold for any number. With a wrong one, clients would be kept apart by their temperature, or not at all. This package gets the number from the menu.

| Name | What it says or does |
| --- | --- |
| `Has_label menu` | Exactly one setting of the menu has the state `"apart"`, and its form is a text. |
| `Label_at menu label` | That setting stands at the place `label`, counted from 0. |
| `label_in menu` | Its place. A program computes it (`label_in_open`). |
| `menu_has_label` | If `Has_label menu` holds, `label_in menu` is the right place. |
| `has_label` | A program that checks a menu. If it says yes, `Has_label` is proved for the menu it has read. |

**Without `Has_label`, the number means nothing.** For a menu without such a setting `label_in` is 0, which may be the temperature's place. With two of them, only the first would keep clients apart. So a worker has to ask `has_label` before it starts.

**No worker does so yet**, because no problem file asks for labels. When one does, `Has_label` is its premise, and the engine gets `label_in menu`. That one engine reads the menu and also hands it to its front hasn't been tried in a build.
