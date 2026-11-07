---
name: chunked-p2p-transfer
category: software-development
description: "Use when shipping binaries peer-to-peer over a socket."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [p2p, chunking, merkle, resume, replication, integrity, socket]
metadata:
  hermes:
    tags: [p2p, chunking, merkle, resume, integrity, socket]
    related_skills: [flutter-widget-testing]
---

# Chunked P2P Transfer

Class-level skill for moving multi-hundred-KB-to-MB artifacts between peers over
a raw socket: chunking, integrity, and resuming an interrupted transfer after
the process restarts. Language-agnostic; call sites noted for Dart/Flutter.

## When to use
- Sending paintings/files/archives peer-to-peer over a socket
- A transfer that can be interrupted and must not restart from zero
- More than one implementation of the same protocol (e.g. Flutter + Electron)
  that must stay byte-compatible

## Layers

1. **Chunk + Merkle.** File → chunks, SHA-256 each, Merkle root on top. Chunk
   size and tree construction MUST be identical in every implementation, or the
   roots won't match and a perfectly good file looks corrupt. Define the chunk
   size in exactly ONE place — a constant duplicated across files produces
   ambiguous imports and silent incompatibility. 48 KB keeps a frame under a
   typical socket MTU.
2. **Announcement.** Metadata + root + a **required** list of per-chunk hashes.
   The hash list must be non-optional: without it a chunk from a foreign set has
   a valid hash of its own, there is nothing to compare against, and the
   mismatch surfaces only at assembly time (or never, if the root check isn't
   invoked). Receiving it costs nothing — it already came over the wire.
3. **Append by offset**: `index * chunkSize`, never append-to-end. After a
   drop, appending would write on top of bytes already received, splicing junk
   into the middle of the file.
4. **Write the announcement on arrival, before the first chunk.** A drop between
   announcement and first payload otherwise leaves no trace of what was in
   flight.

## The iron rule

**On restore, no byte from disk is taken on faith.** Persist the expected hashes
alongside the partial data and re-verify every restored piece against them.
Skipping this makes a tampered `.part` a way to get someone else's content
displayed as your own — the file arrived over a network.

Test it with a hostile fixture: bytes on disk generated from a *different* seed
than the announced hashes, assert zero chunks accepted.

## What deliberately isn't built

- **No background auto-resume.** Resuming requires the sender to be online and
  willing. Restore the set and let it *wait*; silently "resuming" with no peer
  would be lying to the user. Auto-trigger on link-up is a separate step.
- **No trusting the filename** as proof of identity — the hash is the proof.

## Assembly order

Verify each chunk's hash **immediately** (a corrupt chunk otherwise surfaces a
minute later as an unrecognizable "Merkle mismatch"), then on completion:

```
assemble → verify root → write via .part + rename
        → update catalog AFTER the rename
        → drop the partial → send "stored"
```

Updating the catalog before the rename leaves an entry for a file that doesn't
exist: visible in a list, impossible to open.

## Tests that prove it

- Interrupt mid-transfer → restart (fresh receiver, disk only) → request the
  missing indices by index+hash → byte-for-byte match with the original.
- Tampered `.part` (different seed) → zero chunks accepted.
- Completed transfer → partial state removed.
- An already-complete artifact must survive a resume pass untouched.
- Data without a manifest → not restored; there is nothing to verify against.
- Receiver without a partial store still works (backwards-compatible path).
- **Real size**: 1 MB ≈ 22 chunks at 48 KB. Print transfer stats (chunks, bytes,
  ms) into the run output. Small fixtures prove the happy path and nothing
  about stream behaviour — see `flutter-widget-testing` for the
  `fixture / threshold >= 3` rule.

## Cross-implementation compatibility

Two clients with different chunk sizes or tree rules produce different roots for
the same bytes. When a second implementation exists, pin the shared constants
and add a test that asserts an agreed digest vector, so drift fails a test
rather than surfacing as "the other version's pictures are broken".