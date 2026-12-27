# Catalog operations

## Input boundary

Use trusted local files and one writer. Start with an empty database. Seed a
JSON array of [kind, positive ID, name, publisher ID or null] as shown in
examples/agents.json. Publisher IDs are authoritative. This small model binds
each designer to one publisher. Names are Unicode-normalized, case folded and
token sorted for matching. A SequenceMatcher score below 0.90, a lead below
0.06, initials or a single token trigger review. Scores are similarities,
not calibrated probabilities.

Accept v1 JSON with seq (positive contiguous int64, starting at 1), source
and nonempty rows. Use the same ID namespace across sources. Send either
id/title/designer/publisher or {"id":101,"delete":true}. Use each game once
per batch. The local XML adapter accepts only the subset in examples/games.xml
with one primary name, one designer and one publisher per board game.
Multiple credits, pending responses and unsupported schema versions fail
closed. Keep the last checkpoint and retry when a valid file becomes available.
The parser rejects markup declarations and inputs above two million characters.
It reads a whole local file into memory. No remote fetch or untrusted upload service.

## Inspect and resolve

Open the database after the CLI exits. In Python use duckdb.connect('demo.db',
read_only=True) and execute these queries separately.

```sql
SELECT r.game,r.raw_name,r.publisher,r.score,b.source,b.digest
FROM review r JOIN batches b USING(seq) ORDER BY r.game;

SELECT h.*,b.source FROM history h JOIN batches b USING(seq)
WHERE game=101 ORDER BY seq;

SELECT * FROM collaborations ORDER BY games DESC LIMIT 10;
```

Check the proposed identity against the authority register. Submit the verified
full credit at the next sequence with a curator source. For the demo, save
the following as correction.json and run
`python -m catalog demo.db apply correction.json`.

```json
{"schema":"v1","seq":3,"source":"curator","rows":[
  {"id":101,"title":"Moon Orchard II","designer":"Ada Monteluna","publisher":1}
]}
```

The previous decision remains in history. If the registry is insufficient,
leave the case pending. Authority changes require a separate rebuilt database
and revalidation. Homonyms within a publisher cannot be disambiguated by this
contract. A tombstone removes current edges and the game, retaining history.

## Recovery and verification

Replay the identical logical JSON batch after interruption. Object key order
is ignored, array order matters. A committed sequence with a different digest
is rejected. Fix missing sequences before resuming. Use a compensating event
for published mistakes. Preserve input files for full rebuilds. Copy a closed
database before maintenance. Run status to check shape and orphan constraints.
The crash test forcibly exits a subprocess before checkpoint publication and
checks the previous graph on reopen. A full graph scan per batch favors
integrity over sustained ingestion rate.

Run the suite from a clean checkout. The legacy guard pins original Git blobs
including LFS pointers, excluding README. It cannot certify external LFS
objects or notebook execution. CI has read-only contents access and no
deployment steps. To roll back the example simply stop using the separate
database. No source notebook or CSV migration is involved.
