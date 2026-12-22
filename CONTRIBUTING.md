# Local development and review

Use and inspect this project locally under [Apache 2.0](LICENSE). Local work needs no account or sign-off. Keep measurements, prompts, traces, comparison programs, fixtures, proof runs, model files and credentials outside the repository. Sharing requires explicit opt-in. No background uploads, private request sampling, tuning or activation.

## Ownership

* `framework/law` owns the caller's definitions. Review them before choosing an implementation.
* `framework/selection` owns the application policy and the exact EVOLVE dependency inputs. A bind must name the authorized, installed artifact for the current snapshot, request, locks, target, environment and permissions.
* `framework/engine` owns resource lifetimes, allowed effects, transport and the proofs for this build. `framework/vendor` owns the only foreign declarations and linkage inputs. `framework/tools` owns dependency checks, build and proof invocation.
* `library` contains ordinary realizations. An EVOLVE package under `library/programs/` has a fresh uppercase initial name and the appropriate upstream `operation.antt`, `rule.antt`, `proof.antt`, `body.rt` and `gain.antt` files. Discovery of a new package requires no catalogue edit. An additive proposal introduces fresh entries under this directory, with an explicit law, dependencies and proof obligations. An edit to an existing entry, deletion, rename or mixed change is outside that scope. Never add a foreign declaration, custom effect, arbitrary entry point, verification exemption or publication logic through a library proposal.

Keep modules small and grouped by the decision they hide. Put rationale in the contract or documentation. Keep sources free of comments. Run `framework/tools/lint` first. It catches structural mistakes and is only a preliminary check.

Use the pinned EVOLVE CLI with a private store. Run `evolve verify ADDITIONS --library BASE` before admitting a new set and `evolve check --library library/programs` to check the installed collection. A gain witness compares against the library at the time of addition. Here `HttpReply` came first, followed by `HttpHead` with `Expose`, then `SameLength` with `Reuse`. Their definitions and programs are checked together. Retargeting the locked worker requires a separate protected review.

## Authority

All changes to EVOLVE-LLM currently require human review, including additive proposals. EVOLVE’s verification receipt describes the checked contribution. It conveys no review exception or deployment permission here. The framework, caller law, existing library meanings, pins, foreign assumptions, review policy, build logic and verification environment are protected. No machine-only admission is enabled. Do not evaluate untrusted submissions with the research compiler on a shared host.

Future additive admission must use the applicable EVOLVE policy and trusted rechecks for the exact change, with a single 600-second budget across the entire verification path. A timeout, an incomplete check, an unverified dependency or a failed proof cannot authorize a merge. Any later publication also needs the applicable protected review and attestation. A merge, a proof, a measurement or a registry update never changes running traffic.
