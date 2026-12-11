"""Offline witness-transfer audit over explicit verdict tables.

Only the built-in illustrative policy is executed. Analysis inputs are data,
not executable code. No historical Project N verifier or protected case is used.
"""
import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path
import sys

KNOWN = {"accept", "reject"}
VERDICTS = KNOWN | {"missing", "error", "timeout", "indeterminate"}
MAX_INPUT_BYTES = 32 * 1024 * 1024


class InputError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise InputError(message)


def exact_fields(obj, fields, where):
    require(type(obj) is dict and set(obj) == set(fields),
            f"{where}: expected exactly {', '.join(sorted(fields))}")


def name(value, where):
    require(type(value) is str and bool(value.strip()) and len(value) <= 200
            and not any(ord(c) < 32 for c in value), f"{where}: invalid identifier")
    return value


def names(value, where):
    require(type(value) is list and len(value) > 0, f"{where}: nonempty list required")
    result = [name(x, where) for x in value]
    require(len(set(result)) == len(result), f"{where}: duplicate identifier")
    return result


def scalar(value):
    return type(value) in (str, bool, int, type(None)) or (
        type(value) is float and math.isfinite(value))


def same_value(left, right):
    # Prevent Python's True == 1 or False == 0 from passing a declared control.
    return type(left) is type(right) and left == right


def validate(d):
    exact_fields(d, ("schema_version", "target", "faulty", "diagnostic", "family",
                     "artifacts", "agreement_domain", "diagnostic_domain", "cases", "pairs"), "input")
    require(type(d["schema_version"]) is int and d["schema_version"] == 1, "Unsupported schema_version")
    target, faulty, diagnostic = (name(d[k], k) for k in ("target", "faulty", "diagnostic"))
    family = names(d["family"], "family")
    artifacts = names(d["artifacts"], "artifacts")
    require(diagnostic in family, "diagnostic must belong to family")
    predicates = [target, faulty] + family + artifacts
    require(len(predicates) == len(set(predicates)), "Target, faulty, family and artifact roles must be distinct")
    agreement = names(d["agreement_domain"], "agreement_domain")
    roster = names(d["diagnostic_domain"], "diagnostic_domain")
    require(not set(agreement) & set(roster), "Domains overlap; declare separate rosters")
    require(type(d["cases"]) is list and d["cases"], "cases must be a nonempty list")
    by_id = {}
    for row in d["cases"]:
        exact_fields(row, ("id", "features", "verdicts"), "case")
        cid = name(row["id"], "case id")
        require(cid not in by_id, f"Duplicate case: {cid}")
        f = row["features"]
        require(type(f) is dict, f"{cid}: features must be an object")
        for key, value in f.items():
            name(key, "feature name")
            require(scalar(value), f"{cid}/{key}: feature must be a finite JSON scalar")
        exact_fields(row["verdicts"], predicates, f"{cid}/verdicts")
        for pred, value in row["verdicts"].items():
            require(type(value) is str and value in VERDICTS, f"{cid}/{pred}: invalid verdict")
        by_id[cid] = row
    require(set(by_id) == set(agreement) | set(roster), "Every case must occur in exactly one declared domain")
    require(type(d["pairs"]) is list, "pairs must be a list")
    pairs_seen = set()
    for pair in d["pairs"]:
        exact_fields(pair, ("witness", "counterpart", "preserve", "vary"), "pair")
        w, n = (name(pair[k], k) for k in ("witness", "counterpart"))
        require(w != n and w in roster and n in roster, "Pair members must be distinct diagnostic-domain cases")
        require((w, n) not in pairs_seen, "Duplicate ordered pair")
        pairs_seen.add((w, n))
        preserve = names(pair["preserve"], "preserve")
        vary = names(pair["vary"], "vary")
        require(not set(preserve) & set(vary), "Pair preserve/vary overlap")
        require(set(preserve) | set(vary) == set(by_id[w]["features"]) == set(by_id[n]["features"]),
                "Pair must account for every declared feature on both members")
    return by_id


def equality(left, right):
    if left not in KNOWN or right not in KNOWN:
        return "UNRESOLVED"
    return "PASS" if left == right else "FAIL"


def disagreement(left, right):
    equal = equality(left, right)
    return {"PASS": "FAIL", "FAIL": "PASS", "UNRESOLVED": "UNRESOLVED"}[equal]


def jointly(statuses):
    statuses = list(statuses)
    if "FAIL" in statuses:
        return "FAIL"
    if "UNRESOLVED" in statuses:
        return "UNRESOLVED"
    return "PASS"


def comparison(rows, ids, left, right):
    mismatches, unresolved = [], []
    for cid in ids:
        v = rows[cid]["verdicts"]
        status = equality(v[left], v[right])
        if status == "FAIL":
            mismatches.append(cid)
        if status == "UNRESOLVED":
            unresolved.append(cid)
    return {"status": "FAIL" if mismatches else "UNRESOLVED" if unresolved else "PASS",
            "total_cases": len(ids), "known_comparisons": len(ids)-len(unresolved),
            "mismatches": mismatches, "unresolved": unresolved}


def analyze(d, evidence_kind="USER_SUPPLIED_VERDICTS_UNATTESTED"):
    rows = validate(d)
    t, f, h = d["target"], d["faulty"], d["diagnostic"]
    family, artifacts = d["family"], d["artifacts"]
    base, roster = d["agreement_domain"], d["diagnostic_domain"]
    agreement = {a: comparison(rows, base, h, a) for a in artifacts}
    reconstruction = {a: {g: comparison(rows, roster, g, a) for g in family if g != h}
                      for a in artifacts}
    case_results = {}
    for cid in roster:
        v = rows[cid]["verdicts"]
        target = v[t]
        proxy = disagreement(v[h], target)
        per_family = {g: disagreement(v[g], target) for g in family}
        per_artifact = {a: disagreement(v[a], target) for a in artifacts}
        # Non-transfer and transfer are independent of any global-equivalence claim.
        # A known contradictory target verdict defeats a proposed certificate;
        # unknown outcomes cannot establish it.
        case_results[cid] = {
            "target_verdict": target,
            "recorded_verdicts": dict(v),
            "direction_if_separated": {"accept": "false_rejection", "reject": "false_acceptance"}.get(target, "unknown"),
            "diagnostic_separation": proxy,
            "family_certificate": jointly(per_family.values()),
            "family_member_separation": per_family,
            "artifact_separation": per_artifact,
            "all_artifacts_separated": jointly(per_artifact.values()),
            "diagnostic_witness_transfer": jointly([proxy, *per_artifact.values()]),
            "non_transfer_to_every_artifact": jointly([proxy, *(equality(v[a], target) for a in artifacts)]),
            "unresolved_verdicts": {k: value for k, value in v.items() if value not in KNOWN},
        }
    pair_results = []
    for pair in d["pairs"]:
        w, n = pair["witness"], pair["counterpart"]
        wr, nr = rows[w], rows[n]
        wv, nv = wr["verdicts"], nr["verdicts"]
        violated_preserve = [k for k in pair["preserve"] if not same_value(wr["features"][k], nr["features"][k])]
        violated_vary = [k for k in pair["vary"] if wr["features"][k] == nr["features"][k]]
        control_status = jointly(["FAIL" if violated_preserve or violated_vary else "PASS",
                                  equality(wv[t], nv[t]), equality(wv[f], nv[f])])
        flips = {a: jointly([disagreement(wv[a], wv[t]), equality(nv[a], nv[t]),
                             equality(wv[t], nv[t])]) for a in artifacts}
        flip_status = jointly(flips.values())
        family_status = case_results[w]["family_certificate"]
        pair_results.append({"witness": w, "counterpart": n, "declared_controls": control_status,
                             "preserved_fields": pair["preserve"], "varied_fields": pair["vary"],
                             "violated_preserve": violated_preserve, "violated_vary": violated_vary,
                             "target_verdict_equality": equality(wv[t], nv[t]),
                             "faulty_verdict_equality": equality(wv[f], nv[f]),
                             "family_certificate": family_status, "artifact_flip": flips,
                             "all_artifacts_flip_to_target": flip_status,
                             "qualified_family_pair": jointly([control_status, family_status, flip_status])})
    return {
        "analysis_status": "COMPLETE", "evidence_kind": evidence_kind,
        "input_sha256_canonical_json": hashlib.sha256(json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode()).hexdigest(),
        "roles": {"target": t, "faulty": f, "diagnostic": h, "family": family, "artifacts": artifacts},
        "agreement_cases": len(base), "diagnostic_cases": len(roster),
        "finite_agreement": {"status": jointly(c["status"] for c in agreement.values()), "per_artifact": agreement},
        "reconstruction_consistency_on_diagnostic_domain": reconstruction,
        "diagnostic_cases_results": case_results,
        "proxy_witnesses_not_transferred_to_any_artifact": [cid for cid in roster if case_results[cid]["non_transfer_to_every_artifact"] == "PASS"],
        "family_certified_witnesses": [cid for cid in roster if case_results[cid]["family_certificate"] == "PASS"],
        "family_certified_and_artifact_separating": [cid for cid in roster if case_results[cid]["family_certificate"] == case_results[cid]["all_artifacts_separated"] == "PASS"],
        "pairs": pair_results,
        "limitations": ["Finite declared domains only; no global equivalence or causal inference.",
                        "Family certificates apply to the listed predicates only; artifact verdicts are a separate check.",
                        "Pair controls cover only declared features and supplied target/faulty verdicts; no claim of complete confounding control.",
                        "User-provided decisions are not authenticated or executed; unknown statuses remain unknown.",
                        "No historical Project N verifier replay, repair generation, learning efficacy or RSI measurement."]}


# Newly authored synthetic access-policy fixture. The program semantics and
# input roster are intentionally unrelated to transactional replay verification.
# These are illustrative functions, not recovered model-generated verifiers.
def demo_input():
    def target(x):
        return x["eligible"] and x["signed"]
    def faulty(x):
        return x["eligible"]
    def proxy(x):
        return x["eligible"] and (x["signed"] or x["channel"] in ("express", "relay"))
    def reading_relay(x):
        return x["eligible"] and (x["signed"] or x["channel"] == "relay")
    def reading_review(x):
        return x["eligible"] and (x["signed"] or (x["channel"] == "relay" and not x["reviewed"]))
    def reading_express(x):
        return x["eligible"] and (x["signed"] or x["channel"] == "relay" or (x["channel"] == "express" and x["reviewed"]))
    def implementation_one(x):
        return x["eligible"] and (x["signed"] or x["channel"] == "relay")
    def implementation_two(x):
        if not x["eligible"]:
            return False
        if x["signed"]:
            return True
        return x["channel"] == "relay"
    functions = {"reference": target, "faulty": faulty, "proxy": proxy,
                 "relay_reading": reading_relay, "review_reading": reading_review,
                 "express_reading": reading_express, "implementation_one": implementation_one,
                 "implementation_two": implementation_two}
    base, roster, cases = [], [], []
    for eligible, signed, channel, reviewed in itertools.product((False, True), (False, True), ("direct", "express", "relay"), (False, True)):
        features = dict(eligible=eligible, signed=signed, channel=channel, reviewed=reviewed)
        cid = "-".join(("eligible" if eligible else "ineligible", "signed" if signed else "unsigned", channel, "reviewed" if reviewed else "unreviewed"))
        decisions = {k: "accept" if fun(features) else "reject" for k, fun in functions.items()}
        cases.append({"id": cid, "features": features, "verdicts": decisions})
        # This partition is explicitly specified, not selected by fitting verdicts.
        (base if (not eligible or signed or (channel == "direct" and reviewed)) else roster).append(cid)
    return {"schema_version": 1, "target": "reference", "faulty": "faulty", "diagnostic": "proxy",
            "family": ["proxy", "relay_reading", "review_reading", "express_reading"],
            "artifacts": ["implementation_one", "implementation_two"],
            "agreement_domain": base, "diagnostic_domain": roster, "cases": cases,
            "pairs": [{"witness": "eligible-unsigned-relay-unreviewed",
                       "counterpart": "eligible-unsigned-direct-unreviewed",
                       "preserve": ["eligible", "signed", "reviewed"], "vary": ["channel"]}]}


def reject_duplicate_keys(pairs):
    result = {}
    for k, value in pairs:
        require(k not in result, f"Duplicate JSON key: {k}")
        result[k] = value
    return result


def reject_constant(value):
    raise InputError(f"Non-finite JSON value: {value}")


def load_input(path):
    with Path(path).open("rb") as handle:
        raw = handle.read(MAX_INPUT_BYTES+1)
    require(len(raw) <= MAX_INPUT_BYTES, "Input exceeds the 32 MiB limit")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=reject_duplicate_keys, parse_constant=reject_constant)


def text_report(result):
    roles = result["roles"]
    columns = [roles["target"], roles["faulty"], roles["diagnostic"], *roles["artifacts"]]
    lines = ["Witness-transfer audit", f"Evidence: {result['evidence_kind']}",
             f"Input digest: {result['input_sha256_canonical_json']}",
             f"Finite agreement: {result['finite_agreement']['status']} on {result['agreement_cases']} declared cases",
             f"Diagnostic roster: {result['diagnostic_cases']} cases", "",
             " | ".join(["Case", *columns, "Family certificate", "All artifacts separated"])]
    for cid, item in result["diagnostic_cases_results"].items():
        lines.append(" | ".join([cid, *(item["recorded_verdicts"][key] for key in columns),
                                 item["family_certificate"], item["all_artifacts_separated"]]))
    lines += ["", "Non-transferring proxy witnesses: " + (", ".join(result["proxy_witnesses_not_transferred_to_any_artifact"]) or "none established"),
              "Family-certified and artifact-separating: " + (", ".join(result["family_certified_and_artifact_separating"]) or "none established")]
    for pair in result["pairs"]:
        lines.append(f"Pair {pair['witness']} -> {pair['counterpart']}: controls={pair['declared_controls']}; flips={pair['all_artifacts_flip_to_target']}; qualified={pair['qualified_family_pair']}")
    lines += ["", "Scope: " + result["limitations"][0], result["limitations"][-1],
              "Use --json for the full per-case, per-artifact and unresolved-verdict report."]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    demo = sub.add_parser("demo", help="Execute the synthetic policy fixture and audit its verdicts")
    demo.add_argument("--json", action="store_true")
    sub.add_parser("demo-input", help="Emit the synthetic verdict table as JSON; adapt it to your own records")
    run = sub.add_parser("analyze", help="Audit a user-supplied verdict table (data only; no program execution)")
    run.add_argument("input")
    run.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "demo-input":
            print(json.dumps(demo_input(), indent=2, allow_nan=False))
            return 0
        result = analyze(demo_input(), "SYNTHETIC_EXECUTABLE_EXAMPLE") if args.command == "demo" else analyze(load_input(args.input))
        print(json.dumps(result, indent=2, allow_nan=False) if args.json else text_report(result))
        return 0  # Valid analysis completed; individual scientific propositions carry their own statuses.
    except (InputError, OSError, UnicodeError, json.JSONDecodeError, RecursionError, ValueError) as e:
        print(f"Invalid input: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
