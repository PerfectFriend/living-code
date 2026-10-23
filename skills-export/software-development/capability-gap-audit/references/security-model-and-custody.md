# Security model: site custody and the installer who cannot disarm

Concrete instance of the access-control-as-workflow rule in SKILL.md, kept
here because the design is reusable but the specific names are not.

## The workflow

    superadmin installs an empty system on a new object
      -> configures equipment, creates the site admin
      -> local admin logs in, configures equipment and notifiers,
         invites operators and viewers
      -> superadmin arms the object, then offers the handover
      -> local admin accepts, acknowledging the protocol
      => from here the local admin is accountable

After the handover the superadmin keeps exactly two things: watching the object
and reading the log. The single exception is an equipment test, and only while
the local admin has switched his remote access on — see below. Nothing else.

Note what the workflow does *not* say: the local admin is never required to be
logged in for the object to keep working. He configures, repairs, upgrades,
signs in, does the work, signs out; the crew run the object afterwards. Any
guard that reads somebody's connection state is a defect, not a stricter policy.

## Why the installer loses control

The superadmin is the most privileged account in the system and the one who can
add users to it. If that account could also disarm any site, a single
coerced or compromised installer would be able to silence every object at
once. The restriction is the feature, not a courtesy. He remains the auditor,
which is why the log has to be readable by him and append-only.

## Two phases, one exception, four flat role tables

    COMMISSIONING  installer holds it end to end
    OPERATIONAL    local admin holds it; installer sees and reads logs

That is the whole lifecycle, and the reduction from three phases is the point.
A `HANDOVER_PENDING` phase existed to distinguish "offered" from "not offered
yet", but both answer the same question the same way — the admin has not taken
the object over, so the installer still holds it — and the distinction was
already in the audit log as two events. It was a second source for one fact,
and two sources eventually disagree.

Transfers still need both sides: transferring on the offer strands the object
between a new owner who has not read the protocol and an installer who can no
longer act. The fix is that the *object* keeps its status until acceptance —
not a third state. An object whose admin never accepts simply stays in
commissioning, held by the installer, which is correct: an object nobody has
taken responsibility for is not yet running.

Then look at what the phases actually change. Only the installer's row moves;
`local admin`, `operator` and `viewer` are identical in both. A role × phase
grid constant everywhere except one row is four small dicts wearing a
spreadsheet, so write it as four dicts and branch on the installer alone.

`is_superuser` must not widen a lower role. If the check reads
`if is_superuser or has_role(...)`, granting the flag re-grants everything the
handover removed.

### "Reset his keys" is a per-object role, not a cleared flag

The owner asked for the transfer as a button that resets the superadmin's keys.
The tempting implementation — clear `is_superuser` — is wrong, and wrong in a
way that only shows up across objects: the flag is one account-wide bit, so
clearing it ends the service centre's access to *every other customer* at the
same moment. A handover becomes a global outage nobody requested.

So the reset is a row in the per-object role table (`SUPERVISOR`), and the
policy consults the role **before** the flag. That ordering is the whole
mechanism: with it inverted, the flag wins on every object, the transfer
completes, the state flips to operational, and access is unchanged — the
product reports a successful handover that did nothing.

    may(role, state, capability, is_superuser):
        if role is SUPERVISOR:          # consulted FIRST
            return capability in _SUPERVISOR   (+ the one switch-gated test)
        if is_superuser: ...

The test that makes this worth having is the cross-object one: handing over
object A must cost him nothing on object B. Assert that explicitly — it is the
property that separates a per-object role from a blunt global demotion, and a
suite that only checks object A cannot tell the two designs apart.

Acceptance does its work in one transaction, because a transfer that records
the acceptance but not the rest leaves the previous installer inside somebody
else's installation with nobody having invited him: write the accepting
administrator's role, step every *other* service account on that object down to
SUPERVISOR, and revoke remote access. One commit or none.

Finally, delete the old flag-only guard. `require_superuser` had zero callers
left once the endpoints moved to capabilities, and an unreferenced guard that
admits the global flag is worse than dead code — it is a spare key hanging on
the wall for the next endpoint to pick up.

## The two presses

    POST /sites/{id}/handover/offer    the service centre gives the object up
    POST /sites/{id}/handover/accept   the administrator takes it

The offer changes nothing. That is the whole reason it is a separate press:
transferring on the offer makes somebody accountable for an object they have
not looked at, and lets the service centre leave an object in limbo that
nobody is running. Neither press is reversible — a transfer either side can
cancel is not a transfer, and if the service centre could take an object back
the customer could never be sure it was theirs.

Make the protocol acknowledgement a **required field with no default**. It is
the claim accountability rests on; defaulting it makes the field a formality
and the responsibility a fiction, because a caller who has not read the
protocol can still press the button. Required-with-no-default is the shape,
and the mutation to run is making the check optional.

## Role capabilities

The post-handover installer and the pre-handover installer are the *same human
on a different object*, so they are one actor with a phase, not two roles. The
row that changes is his alone.

| capability            | installer (commissioning) | installer (after) | local admin | operator | viewer |
|-----------------------|--------------------------|--------------------|-------------|----------|--------|
| configure equipment   | ✅                        | —                  | ✅          | —        | —      |
| invite users          | ✅                        | —                  | ✅          | —        | —      |
| arm                   | ✅                        | —                  | ✅          | —        | —      |
| disarm                | ✅                        | —                  | ✅          | —        | —      |
| acknowledge / resolve | ✅                        | —                  | ✅          | ✅       | —      |
| report false alarm    | ✅                        | —                  | ✅          | ✅       | —      |
| equipment test        | ✅                        | switch on only     | ✅          | ✅       | —      |
| grant remote access   | —                        | —                  | ✅          | —        | —      |
| read audit            | ✅                        | ✅                  | ✅          | ✅       | ✅      |
| view                  | ✅                        | ✅                  | ✅          | ✅       | ✅      |

Three of these rows were wrong in earlier drafts, each found by the endpoint
tests rather than by the function tests:

- **Installer with `arm` but not `disarm` in commissioning.** Arm a
  half-configured object, find a camera that will not stream, and there is no
  way to take it back off. Holding an object means taking it off again.
- **Installer with no `acknowledge` in commissioning.** Alarms raised during
  commissioning are mostly his own configuration misbehaving — a detector
  tuned against a camera that is not aimed yet. No operator is on site yet and
  nobody else is responsible, so he must be able to clear them himself.
- **Operator with no `resolve`.** This one went the other way: over-restriction
  is the same defect wearing a different hat. A crew that must call the
  administrator to close an alarm it is already responding to will leave
  alarms open, because the predictable outcome of an unfollowable protocol is
  not a careful escalation, it is nobody acting. Who closes an incident is
  the customer's protocol to decide; on a small crew that is whoever is
  watching.

The rule that resolves all three: **deny changes to what the object protects,
allow the acts of responding to it.** Arming, disarming and configuration
decide what is watched and how sensitively — those belong to the accountable
admin. Acknowledging, resolving and reporting are the protocol being executed,
and the description assigns them to the crew.

Note what operators *still* cannot do: arm, disarm, reconfigure, invite. And
that they *can* test their own equipment without asking — otherwise the test
happens once at handover and never again, and an untested camera is an
untested camera.

Viewers: view and read the journals, nothing else. Their read is management's
audit of the response, and it must be asserted separately from the refusals —
otherwise a guard that blocks the write is silently also blocking the read,
and the role stops being able to observe anything.

## The remote-access switch

The only power the installer regains after handover is an equipment test,
which fires real sirens and actuators — without it he cannot diagnose anything
and "support" means "look at a screen". It comes back as a **switch on the
object** (`remote_access_enabled`), flipped by that object's own admin: not a
phase, not a session, and not a window.

The switch is the right shape because the owner described an activate/deactivate
control, and the alternatives are worse. A session grant is extendable by
reconnecting and outlives the person who opened it. A time-boxed window has to
cover a real repair, and an expiry generous enough for that has stopped being
temporary; worse, an expiry firing mid-repair locks the engineer out of the
object he was invited onto, at the moment he is needed. A timer also invites
"who renews this", which reopens "who decides". A switch has none of that: the
person who answers for the object decides when somebody is let in, and is
there to turn it off.

Assert that the switch opens *exactly one* capability. Widening the check from
"is this permitted while on" to "while on, the actor is unrestricted" is one
edit that hands back everything the transfer removed through a much less
visible door — and it is the mutation to run.

**The switch is itself a capability, and the installer never holds it.** It
decides whether an outsider reaches the object, so who may flip it is the whole
question, and he must not be able to let himself in. This bit in a specific
way: the commissioning table was built as `dict(admin_table)`, so the copy
inherited the switch and handed the service centre the one control whose
purpose is that the customer's side holds it. Exclude it explicitly and assert
the exclusion in *both* states, including commissioning where he otherwise
holds the object outright — a derived table is exactly where an exclusion
silently disappears.

Audit both transitions with who, which way, and the scope granted. "The service
centre was inside my object" and "they are not any more" are the two facts a
customer asks about later, and neither is visible in equipment status. Do
**not** audit the read: a poll of the state must not fill the journal, because
a log that records the act of checking is harder to read than one that records
decisions.

## "Read-only" has to be checked against every write path

Describing a role as read-only is a claim about the entire endpoint layer, and
the design discussion only names a few endpoints. Auditing the sweep found
four unguarded writes in the same file, none of which had been looked at: a
`PATCH` with no role check at all, a `DELETE` gated on "is an admin
*somewhere*", a create with no check, and the test endpoint the switch was
supposed to reach.

So enumerate the mutating routes and ask what guard each carries — an endpoint
nobody designed a role for is indistinguishable from one that is deliberately
open. And note that a cross-cutting helper ("an admin anywhere") admits the
admin of one object against another customer's, which for a destructive route
destroys equipment, alarms and journal. It needs the same per-object
capability as an ordinary edit.

## Accountability is NOT a "duty admin" column

The obvious design — `sites.duty_admin_id` updated on login — was built here
and then removed, because it is the wrong model. Administrators do not sit at
their post: they configure, repair, upgrade, log in, do the work, log out. The
operators work the site afterwards, and they do so whether or not an
administrator happens to be connected. A stored current-holder is therefore
not a fact about the site, it is a snapshot that goes stale the moment its
holder leaves — and the column's name tells the next reader to trust it.

Worse, a duty roster invites a session gate, and a session gate means the site
becomes unprotectable whenever its maintainer takes a break. In a security
system the protection must not be switchable from a login dialog. Custody is
authorisation data; it is never a presence check, and nothing may read
whether somebody is currently signed in.

So accountability is answered by the journal, not by a field: logins, logouts,
alarms, arm/disarm, configuration changes. The trail is the deliverable —
"who was on site at 03:00" is a search, and that is the correct answer to a
question about a person. Logins AND logouts, symmetrically, or the log shows
arrival with no departure.

## Persisted fields

`custody_state`, `custodian_id` (ON DELETE SET NULL — a departing owner must
not be able to delete the record of their own responsibility),
`handed_over_at`, `handover_offered_at`, `protocol_acknowledged_at`,
`remote_access_enabled` (NOT NULL, default 0).

The acknowledgement is stored because it is the basis for holding the new
owner accountable; a UI checkbox is not enough. Defaults must mean "not handed
over" — defaulting to operational asserts a handover that never happened,
which in a system whose product is an honest record is the one lie that
matters.

An unknown or missing state must read as **commissioning**, the direction
that is safe for every actor at once: the installer still holds the object,
and the customer's own roles keep their own powers. Defaulting to operational
hands a half-built object to nobody.

Apply that default *once, for every role shape that reaches the check*. A
default applied on the privileged branch and not below it leaves every other
caller with no state at all — the object silently loses its own roles'
powers while the code still reads as a complete guard.

When retiring a state, remember the migration has two jobs and the second is
the one that fails silently: add the replacement column *and* move the rows.
Guard the row update on the schema, not on the data — a check like
`if "retired_state" in {c["name"] for c in columns}` asks whether a state name
is a column, is never true, and leaves the UPDATE unreachable while the
migration reports success. Assert the retired value's row count is now zero,
because verifying only the new column cannot tell "migrated" from "added a
column and did nothing".

## Test shape

Parametrise the negative: one assertion per capability that the former holder
is refused. A mutation that makes the privileged role unrestricted should fail
*many* tests, not one. Also test that the privileged *flag* does not widen a
lower role — that is the case a single negative assertion misses.

When a test starts failing because the model changed, decide whether it is
asserting the *rule* or the *representation* before touching it. A test that
asserts a third lifecycle state exists is asserting the representation and gets
rewritten or deleted; a test that asserts a viewer cannot acknowledge is
asserting the rule and stays. Several "failures" in a refactor pass are
re-encoded decisions, and rewriting them silently is how a reviewer's own
earlier decision gets laundered into "the tests said so".

**Assert the retired representation is gone** — `pytest.raises(ValueError)` on
the old state name. Otherwise the code and the database can disagree about
which states exist, and a stale value will only be discovered by whatever
crashes on it first.

## Wire the table before trusting it, and how to prove you did

The table above was written, unit-tested against pure functions, and committed
while nothing consulted it. Every function-level test was green; the endpoints
checked a generic "is this user an admin somewhere" helper instead. The
policy was real and the product did not obey it.

Unit tests on a pure `may(role, state, capability)` prove the *arithmetic*.
They can never prove the *call site* consults it, because a module that nothing
imports fails nothing. So:

- Grep for the table's own vocabulary in the endpoint layer, not for the
  guard's name. `grep -n "Capability\." app/api/v1/endpoints/` should show one
  import per capability any route needs. Zero hits means the policy is
  decorative.
- Give each endpoint a declaration of *what it needs* rather than *who is
  allowed* (`Depends(require_capability(Capability.ARM))`). A route that
  re-states its own role conditions is a place the next change forgets the
  lifecycle state, and the whole point of the table is that state is half the
  question.
- Read the role **per object**, not globally. The top admin of one object must
  not hold every object, or the system has one point of failure wearing a role
  name.

Once wired, run a mutation per guard. Removing a guard call must fail the
suite, and granting the former holder a revoked capability must fail *many*
tests. A permission test that passes on the unguarded code is not a test.

**Two traps in that mutation step, both of which produce a false "not
caught".**

One: the mutation never applied. Substituting a source string no-ops when the
code has drifted by a token — the file says `elif plan.accepted`, the script
searches for `if plan.accepted`, the replace is a no-op, and the run reports a
surviving mutant for an edit that was never written. `assert target in source`
turns this into a loud harness error instead of a phantom finding.

Two: the defence is doubled, so removing one layer changes nothing. Here the
post-handover restriction exists both as the per-object role table *and* as a
separate flag-only support table, so deleting the role branch is genuinely
invisible. That is not a missing test — it is two independent guards, and the
edit touched the shadowed one. Disambiguate by widening the *other* layer
(grant the support table everything) and confirming that fails many tests; then
say so in the writeup. A "mutation survived" line that is actually a no-op or
a shadowed guard is worse than no mutation at all, because it reads as evidence
the property is untested.

**Watch for a test fixture that leaks state between cases.** Two tests that
each build "the service centre" in the same session collide on shared rows, and
the second one fails on a constraint instead of on the rule. Give each case its
own objects; a test that only passes in a full-file ordering is a fixture
bug reading as a product bug.
