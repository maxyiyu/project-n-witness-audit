# Witness-transfer audit

A small, CPU-only utility for checking whether a counterexample to an analytical proxy also distinguishes executable implementations, using explicit finite verdict tables.

The utility implements comparisons of recorded decisions, not automatic verifier repair, an optimal counterexample generator, or a generalized proof of semantic equivalence. Its built-in executable example is newly authored and intentionally uses an unrelated access-policy domain. It is not a reconstruction or replay of the historical Project N artifacts.

## Quickstart

Python 3.10 or later; standard library only. No model, GPU, installation, network connection or API key is required.

```bash
python3 -I -S -B tools/witness_audit.py demo
python3 -I -S -B tools/witness_audit.py demo --json
python3 -I -S -B -m unittest discover -s tests -v
python3 -I -S -B tools/check_package.py
```

`demo` executes the eight simple predicates implemented in the utility, evaluates them over 24 synthetic inputs, and analyzes the resulting verdict table. It does not read the historical research summaries to produce its answers. The 24 inputs are enumerated as a Cartesian product of four features; a declared rule partitions them into 19 agreement-domain cases and five diagnostic-domain cases. These are illustrative deterministic counts, not a new scientific evaluation of Project N.

### Selected synthetic results

| Input (eligible, unsigned) | Reference | Proxy | Each toy implementation | Family certificate | Observed separation |
|---|---|---|---|---|---|
| Express, unreviewed | Reject | Accept | Reject | FAIL | FAIL |
| Relay, unreviewed | Reject | Accept | Accept | PASS | PASS |
| Relay, reviewed | Reject | Accept | Accept | FAIL | PASS |
| Direct, unreviewed | Reject | Reject | Reject | FAIL | FAIL |

The first row illustrates non-transfer. The second distinguishes both implementations and all listed family members from the reference. The third shows why a family-wide certificate is not necessary for an observed artifact separation. Pairing the second and fourth rows preserves eligibility, signature and review status, as well as reference and faulty verdicts; only the declared channel field changes. Both toy implementations then match the reference.

The synthetic example deliberately does not reproduce the historical transactional-replay ordering condition, W1/DEF payloads, evaluation domain, model generation records, or proprietary source.

## Apply to your own verdicts

Evaluate your reference, faulty comparator, diagnostic, proposed family and implementations in your own authorized environment. Export their decisions as a JSON document. The audit program never imports, evaluates, executes, or deserializes user-supplied code. It treats the supplied decisions as unverified data.

The example file [synthetic_verdicts.json](../examples/synthetic_verdicts.json) is a complete input template:

```bash
python3 -I -S -B tools/witness_audit.py analyze examples/synthetic_verdicts.json --json
```

Replace the example cases, predicate names and domains with your own records. Save working inputs and reports outside the release tree so that its exact-file manifest remains valid. To generate a fresh copy of the toy table, run `python3 -I -S -B tools/witness_audit.py demo-input` and redirect stdout outside the repository.

### Input contract

| Field | Required contents |
|---|---|
| `schema_version` | Integer `1`. |
| `target`, `faulty`, `diagnostic` | Distinct nonempty string identifiers for the reference, faulty comparator and analytical proxy. |
| `family` | Nonempty list of unique predicate identifiers including `diagnostic`. |
| `artifacts` | Nonempty list of unique implementation identifiers, disjoint from the target, faulty comparator and family. |
| `agreement_domain`, `diagnostic_domain` | Nonempty, unique case-ID lists. This utility requires disjoint declared domains. Together they must contain every input case exactly once. |
| `cases` | A list of objects with exactly `id`, `features`, `verdicts`. `features` maps named fields to finite JSON scalar values. `verdicts` contains exactly one entry for every declared predicate and artifact. |
| `pairs` | A list (possibly empty) of objects with exactly `witness`, `counterpart`, `preserve`, `vary`. Both IDs must be distinct diagnostic-domain cases. The two nonempty field lists must be disjoint and account for all features of both cases. |

Allowed verdict values are `accept`, `reject`, `missing`, `error`, `timeout`, and `indeterminate`. Missing columns, duplicate JSON keys, duplicate case IDs, non-finite numbers, incomplete domain membership and invalid pair declarations are rejected. The input file size is bounded to 32 MiB. The utility assumes case IDs correctly identify the supplied inputs; it cannot establish that premise from labels alone.

### Output contract

- **Finite agreement:** per-artifact comparison with the diagnostic on the declared agreement domain, including known comparisons, disagreements and unresolved IDs. `PASS` is restricted to this finite domain.
- **Reconstruction comparison:** comparison of each non-diagnostic family member against each artifact on the diagnostic roster; any unique consistency is relative to that declared set and those inputs.
- **Target-relative separation:** per-case and per-artifact recorded verdicts, direction of disagreement, proxy separation, family certificate, actual separation and non-transfer. Family certificate and artifact separation are separate fields.
- **Matched-pair check:** exact type-sensitive equality on preserved declared fields; each declared varied field must differ in value; numerically equal values such as `1` and `1.0`, or `true` and `1`, do not count as a change; reference and faulty-comparator verdicts must be known and equal. Separately checks whether each artifact disagrees with the reference on the witness and matches it on the counterpart.
- **Evidence label and digest:** `SYNTHETIC_EXECUTABLE_EXAMPLE` for the built-in demonstration; `USER_SUPPLIED_VERDICTS_UNATTESTED` for external tables. A canonical JSON SHA-256 identifies the input contents; it is not proof of their authenticity.

For each proposition, `PASS` means all its necessary comparisons are known and satisfied; `FAIL` means a known comparison falsifies the proposition; `UNRESOLVED` means the remaining unknowns prevent establishing it and no known comparison falsifies it. For separation specifically, `PASS` means a disagreement with the reference, not that an implementation accepted the input. Unknown outcomes are never converted into reject/accept. The program returns exit code 0 for a completed valid analysis, including findings of failure or unresolved propositions, and 2 for invalid input. Use the JSON fields rather than treating exit code 0 as a scientific verdict.

A matched pair controls only the declared fields and supplied verdicts. This does not authenticate reference truth, ensure every relevant factor has been observed, or identify a causal effect. The certificate is not a statement about the generator's probability of exact repair. No statistical inference, universal equivalence, protected historical replay, or corrective efficacy is claimed.

## Tests and provenance

The test suite checks the synthetic example, external-table entry point, both error directions, missingness, finite-domain disagreement, non-transfer, family-certificate/actual-separation dissociation, and malformed or mismatched controls. It is a test of this new audit utility, not of the historical experiment. The [technical note](TECHNICAL_NOTE.md) states the evidence boundary for the historical results. [File-specific rights](RIGHTS_STATUS.md)
