# Not learning from an engine that isn't warm yet

`warming feed` is made of a feed that learns from reported times, such as those of [`timed_cuts`](../timed_cuts) or [`guarded_cuts`](../guarded_cuts). If a call was larger than every one before it, `feed` gets its report without the time. So a size that is slow just once doesn't make pieces small, but each new largest one is learned only from its second call. Without reported times it does nothing.

It is for a callable that is slow at its first call, or once for each new size, because it compiles or captures something. A callable that warms up before it is ready doesn't need it. Without either, `timed_cuts` keeps to small pieces for some sixty calls, or for much longer if each new size is slow once.

Put it around both feeds of an engine that passes the reported times on, such as [`hearing_cuts`](../hearing_cuts):

```
(warming.warming (timed_cuts.timed_first 8 128)) (warming.warming (timed_cuts.timed_rest 8 128))
```

[`Growing`](specs/Growing.antt) computes both cases with `timed_cuts`, alone and with `warming`, for invented times. It is checked with the package.

## What it costs

With a callable that is warm already the pieces grow a little later, and a size that really is too large is tried once more.

## What it doesn't do

* If the same size is slow more than once, the second time counts.
* A smaller size that is slow at its first use counts too.
* A pause later on counts, such as a restart of the model, unless that call is the largest so far. `timed_cuts` gets over one by itself.
* It isn't for `paced`, `mem_guarded` or `predicted_guard`: they aren't feeds.
