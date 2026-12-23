# Local development and review

Use and inspect this project locally under [Apache 2.0](LICENSE). Local work needs no account or sign-off. Keep measurements, prompts, traces, comparison programs, fixtures, proof runs, model files and credentials outside the repository. Sharing requires explicit opt-in. No background uploads, private request sampling, tuning or activation.

## Ownership

* `library/engine/law` owns the caller's definitions. Review them before choosing an implementation.
* `framework/selection` owns the application policy and the EVOLVE dependency. `evolve` holds its repository, revision and content digest. Every directory is a selection saved by `evolve pin`, with its plan. A bind must name the authorized, installed artifact for the current snapshot, request, locks, target, environment and permissions.
* `framework/engine` owns resource lifetimes, allowed effects, transport and the proofs for this build. `framework/vendor` owns the only foreign declarations and linkage inputs. `framework/tools` owns dependency checks, build and proof invocation.
* `library/engine` contains the parts of the new worker. [How to add one](#contribute-a-part-of-the-engine).
* The rest of `library` belongs to the present worker. An EVOLVE package for it is a directory `library/programs/NAME` in the form that EVOLVE's own contribution guide describes. The build finds and proves every package there, so a new one requires no edit elsewhere. Only the saved selection names the packages it uses. An additive proposal introduces fresh packages, with explicit statements, dependencies and proofs. An edit to an existing entry, deletion, rename or mixed change is outside that scope. Never add a foreign declaration, custom effect, arbitrary entry point, verification exemption or publication logic through a library proposal.

Keep modules small and grouped by the decision they hide. Put rationale in the contract or documentation. Keep sources free of comments. Run `framework/tools/lint` first. It catches structural mistakes and is only a preliminary check.

Use the pinned EVOLVE with a private `EVOLVE_HOME` and `-L library/programs`. Run `evolve admit NAME` on a new package. To select another program, take the steps with `evolve session`, save them with `evolve pin -p PROBLEM -l LOG DEST`, add the output of `evolve ask plan` as `plan`, and replace the directory of that selection. Retargeting the locked worker requires a separate protected review.

## Contribute a part of the engine

**The boundary is the model.** GPU kernels, layers and anything else inside the model's computation aren't part of this project, and contributions of that kind aren't wanted. The model is supplied through a [callable](framework/vendor/CALLABLE.md). The adapters in `callables` only connect one, and stay thin.

The new worker serves whatever [its problem](framework/first/problem) asks for: a component that `Always_serves`, as [the contract](library/engine/serving/specs/Lib.antt) defines it. An engine can be one package, or [a front and a back](library/engine/halves/specs/Lib.antt) that are joined. A new part is one new directory `library/engine/NAME`. [The library's guide](library/engine/README.md#add-a-half) shows what it declares. No other file has to change.

[EVOLVE says](evolve/README.md#see-it-on-a-program-of-your-own) how to fetch the Rattle toolchain. To check a part you need nothing else:

```bash
git submodule update --init evolve
export RATTLE_SDK=/path/to/toolchain EVOLVE_HOME=/path/to/keep/proofs RUN_RESULTS_DIR=$(mktemp -d)
framework/first/build format NAME
framework/first/build admit NAME
framework/first/build ask -p "$PWD/framework/first/problem" candidates 3
```

`format` prints the form that `package.evolve` has to have. `admit` proves the package. `candidates` lists every engine as a complete log, those with the new part among them if an engine can use it already. `ask parts 3` is easier to read: each engine once, with the values of its settings. To run that engine, copy its log to a file and set [the other inputs of the build](framework/first/README.md#build-and-run):

```bash
callables/build build/callables
SELECTION=steps SERVE_CONFIG=configs/qwen3-cpu-metered.json framework/first/build
./measure "$RUN_RESULTS_DIR" configs/qwen3-cpu-metered.json workloads/distinct.jsonl
```

The replies have to have the same digest as those of the present selection.

With write access you can have a branch proved on GitHub's runners instead: push it as `try/NAME`. [The workflow](.github/workflows/try.yml) admits the packages that the branch changes and realizes the present selection. It merges nothing.

## Authority

EVOLVE merges a pull request by itself if it only adds new packages to `library/engine` and every one of them is proved. An exact copy of a package under another name is left for a person. Whether an engine can use the package yet is a remark in the comment and no condition, so shared machinery and small contracts merge as well. Speed and usefulness aren't judged: the library is there to offer options. [EVOLVE says](evolve/docs/admission.md#use-it-in-another-repository) how it decides. For an author without write access, someone who has it must start the workflow.

Everything else requires human review: an edit to an existing package, the contract, the submodule, `evolve.host`, the workflow, the build tools, the callables and any other file. A merge adds to the library and selects nothing. It conveys no deployment permission. The framework, caller law, existing library meanings, pins, foreign assumptions, review policy, build logic and verification environment are protected. Do not evaluate untrusted submissions with the research compiler on a shared host.

Future additive admission must use the applicable EVOLVE policy and trusted rechecks for the exact change, with a single 600-second budget across the entire verification path. A timeout, an incomplete check, an unverified dependency or a failed proof cannot authorize a merge. Any later publication also needs the applicable protected review and attestation. A merge, a proof, a measurement or a registry update never changes running traffic.
