# Metrics that exist but cannot be believed

For latency/throughput instrumentation on an alerting path, and for the
chart that has to make it legible. Two failure classes: the mark is in the
wrong place, and the reader is shown a number that flatters the system.

## 1. Place the mark where the work completes

The dominant instrumentation bug is a timestamp at the call site of something
that returns before finishing.

    create_task(send(...))       # returns immediately
    mark(t3, now())              # WRONG: this is enqueue time

That records when the work was *scheduled* — smaller than the truth by the
whole network round-trip. It is the one measurement that can only err in the
flattering direction, so no amount of green dashboards will expose it. Put
the mark inside the code that actually finishes:

    async def _mark_notified(self, alarm, t3):
        try:
            await self._send_telegram_alarm(...)
            mark(t3, now())      # after the send returns
        finally:
            commit on its own session

**A late mark needs a live session.** The alarm's `db` is usually committed
and closed by the time a background task runs; writing to a closed session
gives "sometimes the mark is missing", which is indistinguishable from a slow
network and therefore never investigated. Give the mark its own short-lived
session.

Two invariants keep the mark service honest, and both are cheap:

- **A mark may not precede an already-recorded earlier mark.** A clock
  correction between hosts would otherwise produce a *negative* delay, and
  negative is the one number a reader cannot check without knowing the mutual
  order of the marks. Refuse the write instead of repairing it.
- **A missing mark is `None`, never `0.0`.** Zero asserts "instantaneous";
  absent is a different claim, and a gap silently becomes a great-looking
  average.

## 2. Split the path, and take the target from the product

One end-to-end number cannot tell you which part is slow, and the parts need
different fixes. Mark each stage boundary separately, choosing marks that
partition the path into *actions someone can take* — not "code that happened
to run". For an alarm pipeline: frame read → detection → persisted → notifier
sent → acknowledged.

Take the target from the product ("a night alarm nobody hears for four
seconds is a failed alarm"), not from what the data looks like, and put it in
code as a constant. A target that lives only in a design document is not a
target anything enforces.

Label the two populations (`met_target="true"|"false"`) rather than charting
one average — a single mean cannot distinguish four slow events in ten from
four hundred in ten thousand. And keep a separate family per stage: slow
capture and slow send are different problems, and a merged "latency" chart
averages two unrelated distributions.

## 3. Buckets that answer the question

Uniform buckets are the default and they are wrong for latency: a uniform
scale puts resolution far below the interesting range or far above it, and
every bucket in the useless middle is screen space.

- Put the **target on a bucket edge**, so "met the target" is a comparison the
  reader can see and the chart can colour past-target bands.
- Give a **named case its own bucket**. If the product calls out a four-second
  night alarm, `4.0` must be an edge — otherwise it lands in `>3s` next to a
  fifteen-second failure and the reader learns nothing.
- Put **half the buckets below the target**: above it "how late" is one
  question, below it "did it make it" and "by how much" are two.

## 4. Read Prometheus exposition correctly

Harder than it looks in two ways that both look right when wrong:

- **Buckets are cumulative.** `le="0.5"` counts everything at or below 0.5, not
  the band from 0.2 to 0.5. Reading a row as a band gives a histogram that
  grows to the left and passes a glance. Difference against the previous
  edge, and **sort edges first** — the exposition does not promise ascending
  order, and differencing an unsorted series yields a sawtooth.
- **`+Inf` is required.** Without it nothing records what fell outside the
  last finite bucket, so the slowest events vanish instead of appearing as the
  slowest bar.

Also:

- `prometheus_client` writes **`1.0`, not `1`**, because values pass through a
  float. A parser assuming integers renders NaN and the chart quietly loses
  every observation.
- A cumulative value **below the previous one is a counter reset** (process
  restart), not a negative band. Clamp at zero — the true value is unknowable,
  and a negative bar is a chart bug that readers blame on the data.
- Two label combinations can share a bucket edge, so a parser that *assigns*
  per edge instead of *adding* shows one series wearing another's name.

## 5. Draw it so it cannot mislead

- **Square-root bar scaling.** A linear scale on latency histograms lies in
  the direction that matters: most observations are fast, they become
  invisible slivers, and one slow night draws as a full column — so the
  reader concludes the system is slow. Print the count on each bar so the
  scaling hides nothing; it only stops half the data vanishing.
- **Show an empty state.** "No measurements yet" is information. A chart of
  nothing reads as a chart of a healthy zero.

## 6. Two adjacent traps worth knowing

- **Do not assign over a JSON column holding more than the mark.**
  `obj.metadata = {**meta, "k": v}` replaces the whole column — `**` only
  copies the keys passed in — wiping sibling fields (scores, counts, earlier
  marks) at the moment a human is looking at the record.
- **Grep the test tree for a helper's name before widening its return type.**
  A reader that must now hand back a timestamp (`fetch_frame -> (frame,
  t0)`) breaks every hand-rolled e2e stub that reimplements the old shape, and
  the suite goes red on a shard you were not expecting. A stub that does not
  match the real contract is exactly how a suite stays green across a change
  it should have caught.

## 7. Test the format, not a hand-written fixture

When the parser lives in a frontend with no test runner, pin the *format* on
the backend against the same fixtures. The parser and the fixture are two
readings of one specification, and a disagreement means one is wrong.

- **Never pin a mark to a fixed date.** If the endpoint stamps a mark with
  `now` while the test pins earlier marks to a literal date, an ordering guard
  correctly refuses it — and the test also fails the first time it runs on a
  machine whose clock is behind that date. Build marks relative to a captured
  `now`.
- **Drive global append-only registries in a child process.** A hand-written
  fixture keeps passing after somebody renumbers the buckets, which is
  exactly when it would matter. Call the real recording functions and read
  the exposition the server actually writes.
- **Interpolate JSON, not a Python literal, into a generated script.** `true`
  passed through `repr` arrives as a name rather than a boolean, and the
  failure surfaces as a confusing `json.loads` TypeError far from the cause.
- **Watch for dead locals.** Strict TS (`noUnusedLocals`) fails the build on
  an unused variable left behind while restructuring — remove it, do not
  suppress.

Assert properties, not rows: bands sum to `_count`, a named case lands in the
bucket named for it, the two populations stay separable, nothing is lost at
`+Inf`. Then mutate the bucket list to prove the tests bite — remove a named
bucket, move the target off an edge, make the buckets uniform, drop a label.
