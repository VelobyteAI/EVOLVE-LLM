# Local development and review

Use and inspect this project locally under [Apache 2.0](LICENSE). Local work needs no account or sign-off. Keep measurements, prompts, traces, comparison programs, fixtures, proof runs, model files and credentials outside the repository. Sharing requires explicit opt-in. No background uploads, private request sampling, tuning or activation.

The packages in `library/engine` are shared. The file [`SHARE`](library/engine/SHARE) says so, and under which licence. [The shared library](https://evocompiler.com/network/library) lists a package once Graphide has proved it and Careful has found no hostile code in the same commit.

## Ownership

* `library/engine` contains the parts of the engine and the contracts between them. [How to add one](#contribute-a-part-of-the-engine).
* `contract` holds the promises and every setting.
* `framework/connect` owns sockets and time, `framework/calling` the callables, and `framework/first` the selections and the worker. `framework/vendor` owns the interface of a callable. None of them names a part of the engine except the selection.
* `callables` connect a model. They stay thin and hold no kernels.
* `evolve` is the only statement of the EVOLVE version used here.

Keep modules small and grouped by the decision they hide. Put rationale in the contract or documentation. Keep sources free of comments. Run `framework/tools/lint` first. It catches structural mistakes and is only a preliminary check.

## Contribute a part of the engine

**The boundary is the model.** GPU kernels, layers and anything else inside the model's computation aren't part of this project, and contributions of that kind aren't wanted. The model is supplied through a [callable](framework/vendor/CALLABLE.md). The adapters in `callables` only connect one, and stay thin.

The worker serves whatever [its problem](contract/promises/conversing) asks for. [The contract](contract) says in words what that is. An engine can be one package, or [a front and a back](library/engine/halves/specs/Lib.antt) that are joined. A new part is one new directory `library/engine/NAME`. [The library's guide](library/engine/README.md#add-a-half) shows what it declares. No other file has to change.

[EVOLVE says](evolve/README.md#see-it-on-a-program-of-your-own) how to fetch the Rattle toolchain. To check a part you need nothing else:

```bash
git submodule update --init evolve
export RATTLE_SDK=/path/to/toolchain EVOLVE_HOME=/path/to/keep/proofs RUN_RESULTS_DIR=$(mktemp -d)
framework/first/build format NAME
framework/first/build admit NAME
framework/tools/places conversing
```

`format` prints the form that `package.evolve` has to have. `admit` proves the package. `places` lists each place in the back of an engine with everything that fits it, the new part among them if an engine can use it already. To run an engine with it, [write out its log](framework/first/README.md#choose-an-engine) to a file and set [the other inputs of the build](framework/first/README.md#build-and-run):

```bash
callables/build build/callables
SELECTION=steps SERVE_CONFIG=configs/qwen3-cpu-metered.toml framework/first/build
./measure "$RUN_RESULTS_DIR" configs/qwen3-cpu-metered.toml workloads/distinct.jsonl
```

The replies have to have the same digest as those of the present selection.

With write access you can have a branch proved on GitHub's runners instead: push it as `try/NAME`. [The workflow](.github/workflows/try.yml) admits the packages that the branch changes and writes the engine for every problem in [`framework/first/admits`](framework/first/admits), as its `NAME-log` selects it, together with [every other ready engine](framework/first/engines). Each engine has a job of its own, so more engines don't make you wait longer. It builds the worker for each engine that rests on a package that changed, and all of them if anything outside the packages did, except pages. The summary of the run says which workers were built and why, and which were left out. If the branch edits a package that `main` has, it merges today's `main` first and also proves every package that rests on the edited ones. The summary then names the commit of `main`, too. It merges nothing into `main`.

**Prove a thing once.** What was proved stays true, so checking it again shows nothing and takes time that grows with the library. The time for a change should depend on the change alone.

- Prove the package you changed first, on its own. Build an engine only when that stands, and run the full `try` once for a commit that somebody will use.
- Changed only a test or the guard? Then play it with a worker that is built already. Its proof still holds.
- Proving everything from the start is for a new toolchain or a doubt about the prover. Say so in the pull request when you do it.
- Does a `try` or `build` stop at `evolve kept`, with an error from `tar`? Then your branch has an older EVOLVE than `main`, which saves the finished proofs. Merge `main` into it and push again.
- Was a runner lost in the middle of a `try`? `gh run rerun RUN --failed` does only that job again, and takes the rest from the first attempt.
- Does a check take more than three minutes? Look in its log for work that the change does not need, and mend the cause there.

**Does an engine find your part?** `try` says whether it's proved, not where it fits. Without a toolchain of your own, call the branch `try/parts/NAME`, and the log also lists what fits at every place of the back, for each problem.

So `try` can't show how an old state of an edited package behaves. Push that one as `build/NAME`: [the workflow](.github/workflows/build.yml) takes the branch as it is, and proves and builds the worker of one selection. After that it serves two models with the worker, derives their profiles again and stops it amid long replies. To leave these three out, for example for one of many engines to compare, call the branch `build/short/NAME`.

**One engine from its log, without a toolchain of your own:** [`on_runners.py`](framework/tools/on_runners.py) hands a commit and a log to the runners and waits. They prove and build the engine. Then [the guard](framework/first/guard) plays it on your machine, which takes seconds.

```bash
jq -n --arg commit "$(git rev-parse HEAD)" --rawfile log framework/first/conversing-log '{commit: $commit, problem: "contract/promises/conversing", log: $log}' |
    framework/tools/on_runners.py --store ~/engines
```

| In the answer | |
| --- | --- |
| `worker` | A folder that [`prepare`](prepare) takes |
| `numbers` | What to write under `[numbers]` in the configuration. `null` if they are built in. |
| `proved` | The promise, and in `ranges` the numbers it's **proved** for: every one from the first to the last. `built_in` says why an engine's numbers couldn't be left open. The proof then holds for the numbers in the log and no others. |
| `guard` | What the guard saw when it **played** the numbers in `for`, in the draws in `draws`. It says nothing about other numbers. |
| `refused` | Instead of a worker: the `stage`, which is `commit`, `here`, `numbers`, `prove`, `build` or `guard`, and `why` |

**Your numbers stay on your machine.** The runners get the engine with the [first numbers that the library lists](framework/varying/plain.py), and the worker they build takes any in range. The guard plays it here with yours. Some engines can't be built that way: if a number has to be built in, or the log writes one where the library has no name for it. **A package of your own is published whole, with every file in its folder**, so one that lists first numbers is such a case too, and numbers anywhere else in it, for example in its ranges or its page, are published without a question. The command then refuses with the stage `numbers`. A word that neither the library nor the problem knows, such as `0.5`, is refused with the stage `commit`. With `--publish-numbers` it builds them all the same, and anybody can read the log. All this holds for the command as it is now: a copy from an older version publishes the whole commit and the log as it is. With `--only-here` it pushes nothing at all: it takes an engine that the store holds and refuses any other with the stage `here`.

**The same engine with other numbers isn't built again.** If they are in range, the worker in the store takes them and the guard plays them. In range isn't enough: with `shared_budget.tokens` at 0 the promise is proved, but replies stand still and the guard stops it.

Any exit but 0 says that the command failed, not the engine. The commit doesn't have to be pushed. If the store lacks the engine, the command says on the terminal what it pushes and where, and then pushes one commit of its own, by `on_runners`, as a branch `asked/...`. It rests on the last commit that yours shares with `HEAD` and adds only your new packages, the problem's name and the log, so whoever can see the repository can see those. No other file of your commit goes along, and no commit behind it. If what it would rest on isn't on GitHub's `main`, the command refuses; with packages committed on a branch of your own, add `--base origin/main`. Deleting the branch once the answer is here hides nothing: anybody can still read what it held by the commit that the public run names, and fetch what the runners made for 7 days. The commit may add packages and change none. If another checkout holds it, such as an older version, name that folder as `checkout` beside `commit`. Several copies can run side by side. It needs `jq`, and `gh` with leave to push.

[Graphide](.github/workflows/graphide.yml) proves the packages of every pull request again on its own machines and signs the result for the shared library on evocompiler.com. A package is listed there as soon as that run passes, also if the pull request is never merged. It holds up nothing.

### Show that a new statement can be met

A proof says: if the premises hold, the promise holds. If a premise can never hold, the proof is accepted all the same, and it promises nothing. No check finds that.

So a new statement needs a **witness** if a problem file uses it or other packages will rest on it: one small, concrete case in which all premises are proved together, with the theorem applied to it. It stands beside the statement in `specs` and is checked with the package. A constant model that always gives the same token is often enough. A statement that only rewords one with a witness needs none.

The reason is a mistake we made. A statement about shared memory asked something of every port, by number, and so also of ports that don't exist. A port that says nothing counts as one with no memory, and that could never meet the premise. The proof was complete, and it said nothing about the real program.

### Show what a new part is for

After the proof, EVOLVE looks for an engine that can't be built without the new package, and names it in its comment. That search never invents a function and stops after a few minutes, so it can miss a real use. You can bring the use along instead, with two files in the package:

* `case/problem`: the problem that the engine solves, for example the contents of [`contract/promises/conversing`](contract/promises/conversing).
* `case/log`: an engine for it that uses the new package, for example a changed copy of [`conversing-log`](framework/first/conversing-log).

If that engine holds with the package and not without it, the comment names the case as its use, and the engine is built before the merge. Both files are needed, each at most 256 KiB. If a pull request brings several packages, one case counts for every package it needs. Any other extra file, also a `README.md` in the package, sends the pull request to a person.

But an agent that searches knows a part only by its name and [what its README.md says of it](library/engine/README.md#say-what-it-does). If your part should be merged by itself, bring that page in a pull request of its own right after it. Until then a search doesn't offer the part by itself.

### Let a search vary it

Give every argument of a part a premise that names its values, even one that asks nothing of them, as `Guesses` does for guessers. Without it EVOLVE's search can't choose a value for that argument, and it finds no engine that needs the part.

Then say in the same package which values meet the premise. For a number that takes two kinds of lines, shown here for the premise `Total n = n ≤ 65535`.

**First a range, so that any number can be written into a log.** EVOLVE works the condition out for the number it finds there.

```
(know any_total ((total Nat)) ((le total 65535)) ((Total total)))

pub any_total : (total : ℕ) → total ≤ 65535 → Total total
any_total _ fits = fits
```

Give the range the very bounds of the premise. With a lower bound as well it has two conditions, `(le 2 n) (le n 16)`, and the proof is `any_order _ low high = (low, high)`. If the program takes less than a statement allows, the range says the smaller one. Otherwise `check` accepts a number that the program can't take. No wrong engine comes of it: `plan` and the build refuse it with `no-default-realization` before anything is built. But whoever chose the number learns it late.

**Then a few single values, as starting points.** A search doesn't pick a number out of a range by itself: it tries the values that have a line of their own. Three to five are enough, among them the one you'd use and the one that switches the rule off, if there is one.

```
(know total_64 () () ((Total 64)))

pub total_64 : Total 64
total_64 = omega
```

**A name that stands for a whole row of parts needs an equality.** Without it nobody can look inside, and the search finds nothing to vary there. [`live_back`](library/engine/live_back) has one:

```
(know NAME_is ((ground contract.Ground)) () ((same (NAME ground) TERM)))

pub NAME_is : (ground : Ground) → NAME ground ≡ TERM
NAME_is ground = refl
```

`TERM` is the row written out. If only one of the two changes later, the proof fails. One more line at the end of a log opens the name where it stands: `(rewrite (yield 1) NAME.NAME_is 0 forth)`. A log that is meant to be searched writes its parts out from the start.

## Authority

EVOLVE merges a pull request by itself if it only adds new packages to `library/engine` and every one of them is proved. An exact copy of a package under another name is left for a person. Whether an engine can use the package yet is a remark in the comment and no condition, so shared machinery and small contracts merge as well. Speed and usefulness aren't judged: the library is there to offer options. [EVOLVE says](evolve/docs/admission.md#use-it-in-another-repository) how it decides. For an author without write access, someone who has it must start the workflow.

Everything else requires human review: an edit to an existing package, the contract, the submodule, `evolve.host`, the workflow, the build tools, the callables and any other file. A merge adds to the library and selects nothing. It conveys no deployment permission. The framework, caller law, existing library meanings, pins, foreign assumptions, review policy, build logic and verification environment are protected. Do not evaluate untrusted submissions with the research compiler on a shared host.

**Before a person merges a change to a merged package, a log, the guard or the EVOLVE version, it needs a green `try`** on the same files that `main` will have afterwards, and the pull request names the run. `try` proves what rests on the change and [plays every ready engine it touches](framework/first/INSTEAD.md). Nothing enforces this. A pull request that EVOLVE merges by itself only adds packages, and no ready engine rests on those yet.

Future additive admission must use the applicable EVOLVE policy and trusted rechecks for the exact change, with a single 600-second budget across the entire verification path. A timeout, an incomplete check, an unverified dependency or a failed proof cannot authorize a merge. Any later publication also needs the applicable protected review and attestation. A merge, a proof, a measurement or a registry update never changes running traffic.
