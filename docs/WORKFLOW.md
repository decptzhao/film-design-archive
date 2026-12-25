# Workflow and data contract

A round accepts exactly ten distinct closed 35 mm cartons from the calibrated four-panel family. Source scans must be complete, sharp and traceable. Other structures need their own geometry and review. The registration and print pipeline restores flat inks, scuffs and edge wear conservatively, leaving evidence intact.

INPUT/
- sources.json: array of records: n, id, title, meta (string with Format and ISO), links (first href exact source URL), rotation_degrees (0/90/-90/180/270), rights evidence.
- raw/{n}/source.jpg: immutable original.
- thumbs/{n}.jpg: identically rotated registration copy, exactly 300×360.
- measurements.tsv: 17 integers per line: n, left fold X, right fold X, five increasing Y boundaries, hero/end row index (0..3), left/right outer X for each of four rows.

Preflight checks duplicate IDs, hashes and URLs and warns on matching titles or references. Copy the latest private collection catalog into film-work/catalog before starting; confirm visually similar variants before approval. Use the existing source reserve first. Do not download again if an identical source already exists. 

A successfully built package is named Film-Round-NN-Models.zip and has 10 entries, original evidence, registration, hybrid artwork (not necessarily full vector), cleaned UV atlas, GLB, editable Blender, interactive HTML, QA, provenance and review sheet. Each item has an independent cache key. The committed neutral template does not contain historical art.

## Durable handoff

1. Run preflight; start only after prior round archive receipt is verified.
2. Build; if interrupted, rerun in the same work directory with the identical input. Cache verifies hashes, rebuilds only missing or invalid jobs.
3. Run `python checkpoint.py prepare --round N --archive PATH`. This checks ZIP CRC, source/atlas/model hashes, structure and technical logs.
4. Save the model ZIP and review sheet in a persistent private destination. Record the real storage receipt; never invent IDs.
5. Run `python sync.py stage PATH --round N`. Upload images and native cut/fold vector to Figma using a separately authorized connector. Read back all ten records, all required images and vector nodes. Retain intermediate states and annotations. 
6. Use `checkpoint.py record --round N --stage library|figma --receipt FILE` for actual storage/readback. Receipt JSON requires round and archive_sha256 plus the stage-specific fields: library status=succeeded and library_file_id; figma ok=true, verified=10, signature and board. This CLI validates receipt structure, not the service itself. A connector must verify the actual service before recording.
7. Save ledger and updated private cumulative index externally. `checkpoint.py resume --round N` reports missing stages; `checkpoint.py next --round N` blocks if archival receipts are absent. Explicit visual and rights approval require evidence and reviewer; never infer them.
8. Keep pending, approved and publication-ready counts separate. Never change historical rounds or delete user annotations. Revisions have independent archive hashes; retain old ledgers.

Technical QA: correct near/far perspective; stable pivot; rounded paper folds and 0.3–0.6mm board; only true seams; subtle ink texture; rotating shade variation; no floor shadow; no white ghost lines; retain real print details and review tiny text, closure, and dimensions. Technical evidence: GPU 34 views, CPU renderer, geometry checks, saved Blender/GLB re-open. No automatic visual or rights approvals.
