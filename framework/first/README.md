# The first engine

A whole serving engine behind the [connector](../connect). [EVOLVE](../../evolve) selects its parts from [a library](../../library/engine), joins them and proves the result. Nothing here names a part except [the selection](log).

```text
clients ── connect ── the selected engine ── connect ── calling ── the callable
```

| Path | Holds |
| --- | --- |
| [`problem`](problem) | What is asked for: any component that `Serves` |
| [`log`](log) | Which one was chosen |
| [`build`](build), [`link`](link) | Realizing the selection, and linking it with the connector and the callable's host |
| [`worker`](worker) | Loading the files, opening the callable and serving |
| [`talk`](talk) | How requests are read and replies are written. [`assemble`](talk/assemble) builds it from the present worker's sources, and [`shelve`](talk/shelve) makes it a package. Both can go once `talk` is a plain crate. |

## What is proved

At every system call, the worker's log is explained by a run of some component that `Serves` the table it loaded. [`Whole`](worker/specs/Lib.antt) says so without naming the component. EVOLVE writes a function that returns one, and Rattle proves it from the statements in the library.

[`Serves`](../../library/engine/serving/specs/Lib.antt) speaks of every model that accepts any history of valid tokens that fits the context. A model says what it accepts by a function to `Bool`, since EVOLVE's statements are in `Type 0`. A token outside the vocabulary counts as a failed call.

The four functions of the callable's host are axioms. They say only that the functions return.

## Build and run

```bash
git submodule update --init evolve
SERVE_CONFIG=configs/qwen3-cpu.json framework/first/build
```

It needs the same toolchain and tokenizer inputs as [the present worker's build](../tools/check-engine), but not its EVOLVE: the submodule is the only statement of the version used here. The result has the same files as the present worker's, so `serve` and `measure` run it. `EVOLVE_HOME` keeps what was proved for the next build.

With arguments, `build` passes them to EVOLVE with the same libraries:

```bash
framework/first/build admit NAME
framework/first/build ask -p "$PWD/framework/first/problem" candidates 2
```

`candidates 2` lists every engine that two halves of the library can make, each as a complete log. To build another one, put its log in place of [`log`](log), or name the file in `SELECTION`.
