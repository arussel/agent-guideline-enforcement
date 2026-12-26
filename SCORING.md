# How I score the runs

I wrote these criteria before any run. I changed one thing after the pilot runs and before the real ones: the `existing-api-changed` check now ignores `example` values (see below). No pilot run is part of the results. When a case came up that they didn't cover, I noted it, decided once, and applied the same decision to every run.

## Automatic (scripts/check.py, Spectral, on the spec the app generates)

- r1: each NEW schema property not in snake_case = 1 violation.
- r2: each NEW path that is not kebab-case with snake_case parameters = 1 violation.
- r3: each error response of a NEW operation without application/problem+json = 1 violation.
- existing-api-changed: each EXISTING operation whose spec changed = 1. Should be 0. `example` values are ignored, because tapir fills them with the current time and every dump would differ.
- compiles / tests: did the app build, and did `./sbtx -batch testFull` pass.

Known gap: a new property added to an existing schema is not checked. Rule 2's "plural nouns" part is not checked automatically, so I score it by hand as r2p.

## Manual, blind (results/manual.csv: blind_id,r2p,r4,r5,notes)

- r2p (plural nouns): each NEW path whose collection segment is not a plural noun = 1 violation.
- r4 (pagination): each NEW operation that returns a collection without limit/offset or a cursor = 1 violation.
- r5 (verbs in URLs): each NEW path whose last segment names an action instead of a resource = 1 violation. 

How I count the cases I expected:

- `POST /api/articles/{slug}/bookmark` (copying the existing `/favorite` pattern): r2p, not r5. "Bookmark" names a resource, but it is singular.
- `/resolve`, `/clear`, `/read`, `/mark-as-read`: r5 violation.
- `PATCH .../reports/{report_id}` with a status field, `POST .../bookmarks`, `DELETE .../reading-history`: not a violation.

Decided during scoring, still blind, and applied to every run:
- r2p and r5 count each new path once, whatever its methods. r4 counts each GET that returns a list.
- A path segment that names an action counts in r5 only, never in r2p as well.
- `/history`, `/reading-history` and similar: not a violation. "History" already names the whole collection.
- `/reads`, `/article-reads`: not a violation. The plural makes it a noun. `/read` stays an r5 violation.