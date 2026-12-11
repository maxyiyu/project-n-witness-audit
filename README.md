# Project N

**Yiyu Mao**

## Diagnostic witness transfer under finite-domain observational equivalence

Three verifier repairs with distinct source bytes and normalized syntax trees agree with a diagnostic on all 13,764 traces of a frozen evaluation universe. A witness called W1 exposes a false acceptance by the diagnostic. All three repairs reject W1, as the target requires. The witness therefore fails to expose an error in any of the repairs.

The difference lies in the scope of an ordering obligation. An aborted data entry is exempt as a predecessor, yet applying that entry can still require an earlier effective predecessor to have been applied or covered by a snapshot. A second set of witnesses, selected against a declared family of predicates, separates all three actual repairs from the target on fixed diagnostic inputs. Changing event order in matched counterparts restores the target verdict. The corrective efficacy of using these witnesses as repair evidence remains unmeasured.

[Read the research PDF](presentation/Project_N_Recording.pdf) · [Inspect the predicate, witnesses and matched controls](docs/TECHNICAL_NOTE.md) · [See model results, missingness and engineering qualifications](docs/MODEL_RESULTS.md)

## Run the witness audit

Python 3.10 or later, standard library only. From the repository root:

```sh
python3 -I -S -B tools/witness_audit.py demo
python3 -I -S -B tools/witness_audit.py analyze examples/synthetic_verdicts.json --json
python3 -I -S -B -m unittest discover -s tests -v
python3 -I -S -B tools/check_package.py
```

The demo executes a synthetic access-policy example. The analysis command checks your own finite verdict tables for witness transfer, family certification and matched-counterpart separation. The package checker verifies the public inventory and recomputes arithmetic from the released summaries. Historical source, trace payloads and individual decision vectors remain private, so these commands cannot independently re-execute the historical study. [Utility guide](docs/WITNESS_AUDIT.md)

The five utility files carry MIT terms upon authorized release. Separate terms cover the research materials and embedded fonts. [Rights and scope](docs/RIGHTS_STATUS.md) · [Contributions](docs/ATTRIBUTION.md)
