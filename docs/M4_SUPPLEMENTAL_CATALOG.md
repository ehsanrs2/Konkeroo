# Private supplemental sense catalog V1

Refs #187; follows the [offline overlap audit](M4_SUPPLEMENTAL_OVERLAP.md).
A local sidecar for authored contextual lessons, not a curriculum
import. Headword membership and proposed meaning identity are different.
No external textbook data or private records are committed.

## Contract

Use one or more digest-pinned supplemental-headwords-v1 inventories.
Each must declare LOCAL_ANALYSIS_REVIEWED (a caller declaration, not a
license certificate). UNVERIFIED inventories are allowed for descriptive
overlap only, not for this catalog. Retain the actual rights evidence
separately. One revision per distinct source ID per catalog. The exact
normalized headword membership is derived from all supplied inventories,
not proof that any source teaches this particular sense.

The review is a JSON object with exactly version
(supplemental-sense-review-v1), status (ASSISTANT_PROVISIONAL),
source_sha256s (all input source pins, once each), bank_sha256 and senses.
Use the pinned, previously validated context lesson bank; no claim that
this validator revalidates that bank against SQLite.

Each sense has exactly the following fields. This is independently
authored illustrative content, not copied textbook material:

```json
{
  "sense_id": "plant-living",
  "headword": "plant",
  "pos": "Noun",
  "meaning_fa": "گیاه",
  "study": "The plant needs more sunlight.",
  "study_fa": "گیاه به نور بیشتری نیاز دارد.",
  "practice": "She placed the plant near a window.",
  "practice_fa": "او گیاه را کنار پنجره گذاشت.",
  "origin": "AUTHORED_PROVISIONAL",
  "bank_link": null
}
```

Sense IDs are reviewer-assigned stable lowercase identifiers (letters,
digits, hyphens and underscores; maximum 80 characters). Same spelling
can have multiple distinct proposed senses, including same POS with
different gloss. Exact normalized word/POS/gloss duplicates fail.
V1 supports Noun, Verb, Adjective, Adverb and exact single-token
headwords; use other forms or multiword expressions in a later contract.
Translations must be nonempty; accuracy and naturalness need independent
semantic review. Study and practice must contain the headword exactly
once, at least four tokens and end punctuation, using the existing
context-bank span check. Identical normalized examples are rejected
throughout this catalog. Sentence provenance V1 is authored-only;
external licensed sentence ingestion needs a separate provenance
contract, and software cannot verify authorship.

An optional bank_link is an object containing artifact_sha256, unit_id
and a nonempty review_note. The referenced row must exist in the pinned
bank, match exact headword and POS, and not be linked twice. Its cluster
and prompt pins are copied to the output with PROPOSED_ONLY status.
A null link is unresolved, not proof the sense is absent from the exam.
This is a candidate crosswalk, not semantic equivalence, a new unit,
a gate change, or a mechanism to share mastery. No links to unbanked
units are supported yet; authoring/review must precede such links.

## Local use

```bash
uv run --dev python -m english_exam.m4_supplemental_catalog \
  --source /private/source-a.json SOURCE_A_SHA256 \
  --source /private/source-b.json SOURCE_B_SHA256 \
  --bank /private/validated-context-bank.json \
  --bank-sha256 BANK_SHA256 \
  --review /private/sense-review.json \
  --review-sha256 REVIEW_SHA256 \
  --output /private/supplemental-catalog.json
```

Output is deterministic, sorted by sense ID with exact source membership
pins, spans, optional proposed crosswalk, snapshot/bank/review pins and
aggregate coverage. Use a fresh private output path (exclusive 0600).
No automatic source priority, runtime, scheduler, grading, XP, schema
or release change. No real 504 catalog or licensed sentence dataset
imported yet. Synthetic tests exercise two sources and two meanings of
one word, duplicate rejection, source/bank pins, POS mismatch and
exclusive deterministic output. Next: review actual permitted inputs,
author small batches with independent bilingual and morphology review,
then extend the provenance and explicit sense-link contracts. #187
remains open; D-010 and deferred #96 unchanged.
