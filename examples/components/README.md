# Components as Rattle traits

A component of the law (`framework/law/specs/Component.antt`) has a hidden state, a
first state and a step. Here it is a Rattle trait, and the crates that use it are
written as EVOLVE packages. Every crate is proved with the pinned toolchain. EVOLVE
cannot take the packages yet, and this directory is the test case for that.

```rattle
pub trait Component<level l, P> where l >= 1, logic l {
    ghost meaning: { Self → specs.Component P };

    fn step(&mut self, event: Event<P>) -> Vec<Act<P>>
        ensures state { meaning self.new ≡ specs.advance (meaning self.old) event }
        ensures acts { result ≡ specs.answer (meaning self.old) event };
}
```

A value means the `Component` that starts from its present state. The state's type is
a field of `meaning`, so a caller never sees it. The trait names a level because that
record is in `Type 1`.

| Path | Holds |
| --- | --- |
| `library/component` | Events, acts, the trait, and `run`. |
| `library/echoes` | Two components with different states that keep `Repeats`, and `echoed` and `repeat`, which work for any component that keeps it. |
| `library/recorder` | A third one, contributed apart, that writes two bytes of a buffer at each step. |
| `library/joint` | `join`, generic in both parts, and `link`, which gets the outer promise from `compose`. |
| `library/relay` | A relay, and the statement that a relay joined to any echo trails its input. |
| `library/law` | Links to the law, as a package without entries. |
| `problems` | Two problems that ask for any component with a promise, and selections for them. |
| `wanted` | What `evolve realize` should write, by hand: the binding crates, `selected_echo` and `selected_trail`. |
| `refusals` | The smallest package for each thing that EVOLVE lacks. `refusals/run` prints its answers. |
| `programs/live` | A driver that serves standard input for the life of the process, over `selected_echo`. |
| `programs/moving`, `programs/pace` | The same step by `&mut self` and by value, and their cost. |

`EVOLVE_ROOT` is an export of EVOLVE and `RATTLE_SDK` the pinned toolchain. From the
root of the repository, inside `agent-run`:

```sh
examples/components/check
examples/components/refusals/run
```

## What EVOLVE needs

In order of size. The answers are from EVOLVE at `cefa3ba`.

1. **A sort whose values are carried by a trait.** `(mean Component () (fn Type Held))`
   says that `component::Component` is a trait with a ghost `meaning`, as the
   generated `call1::Call` is. An argument of such a sort is a type parameter bounded
   by the trait, a result is an `impl Component<..> + Drop`, and a clause reads
   `X-Component.meaning x` for the value. Its AnTT sort is in `Type 1`, so each such
   function binds `<level l, ..> where l >= 1, logic l`. The engine learns nothing about
   events or steps.
   - `refusals/held`: `(error this-name-is-not-declared-Held)`
   - `refusals/universe`: ``expected type `Type 0`, but this has type `Type 1` ``
   - `refusals/trait`: `error: expected a type`, at `-> cell::Cell`
2. **Arguments that are given away.** A held argument is passed by value and used once.
   A wire or a `share` of a held term has to be refused or computed at each use. A
   function that returns a held value takes all of its arguments by value, since an
   `impl` result captures the lifetime of any reference.
   - `refusals/owned`: ``expected `Cell`, found `&Cell` ``
   - Passing `&e_1` in `wanted/selected_echo`: `a borrowed value doesn't live long enough`
   - `refusals/twice` shows that a repeated term is already computed twice.
3. **Implementations and problems that are generic in a type.** A binder of sort `Type`
   becomes a type parameter `P: Drop<l>`, and a plan leaves it out of calls.
   - `refusals/generic`: `(error this-impl-takes-an-argument-whose-sort-has-no-Rattle-type-cell.none_new)`
   - `refusals/type_input`: `(error an-input-has-a-sort-with-no-Rattle-type-for-chosen_one)`
   - With `Held` replaced by `Type`, the plan of `problems/trail`:
     `(unmet (no-default-realization (yield 101) (joint.Either Q A)))`
4. **Proofs that name what a result hides.** A goal about a value that holds a
   `VecDeque` takes the instance `collections-vec_deque-VecDeque-read-Hidden`, and its
   level is bound as `{(𝓁 ≥ 1)}`. `wanted/selected_trail/proofs` shows the form. EVOLVE has
   to learn the list of instances from Rattle's message or from the package.

Discovery needs nothing. With `Held` replaced by `Type`, `sufficient` lists the echo,
the counted echo and the recorder for `problems/echo`, and the joined relay for
`problems/trail`, and `plan` picks the right calls.
