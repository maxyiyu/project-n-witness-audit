"""Check manifest and packaged aggregate arithmetic; never execute historical verifiers.

Python standard library only. Read-only, offline, deterministic.
"""
from pathlib import Path
from itertools import combinations, product
from collections import Counter
import csv
import hashlib
import json
import math

ROOT = Path(__file__).resolve().parents[1]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_json(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def read_csv(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def effects(means):
    fp, pp, fm, pm = (means[k] for k in ("F+", "P+", "F-", "P-"))
    cp, cm = (fp - pp) / 2, (fm - pm) / 2
    return {"C_plus": cp, "C_minus": cm, "Theta_L": (cp + cm) / 2,
            "Theta_S": (fm - fp + pm - pp) / 4,
            "interaction": cp - cm, "K": (fp - pm) / 2}


def main():
    manifest = read_json("MANIFEST.json")
    listed = set()
    for item in manifest["files"]:
        rel = item["path"]
        path = (ROOT / rel).resolve()
        require(path.is_relative_to(ROOT) and rel not in listed, "Unsafe or duplicate path: " + rel)
        require(path.is_file(), "Missing: " + rel)
        require(path.stat().st_size == item["bytes"], "Size mismatch: " + rel)
        require(hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"], "Hash mismatch: " + rel)
        listed.add(rel)
    # Git administrative metadata is not part of the release payload. Only the
    # root .git path is exempt; every other extra file remains an error.
    actual = {
        p.relative_to(ROOT).as_posix()
        for child in ROOT.iterdir() if child.name != ".git"
        for p in ([child] if child.is_file() else child.rglob("*"))
        if p.is_file()
    }
    require(actual == listed | {"MANIFEST.json"}, "Unlisted or absent package files")

    science = read_json("data/scientific_summary.json")
    strata = science["universe"]["strata"]
    total = science["universe"]["total"]
    require(sum(strata.values()) == total == 13764, "Universe total")
    repair = science["each_partial_artifact"]
    require(sum(repair["errors_against_A"].values()) == repair["false_acceptances"] == 312, "Partial errors")
    require(repair["false_rejections"] == 0 and repair["correct"] + 312 == total, "Partial agreement")
    rates = {k: repair["errors_against_A"][k] / v for k, v in strata.items()}

    roster = read_csv("data/model_generations.csv")
    require(len(roster) == 20, "Twenty generation rows required")
    model_results = {}
    cells = ("F+", "P+", "F-", "P-")
    crossed = [f"{c}:{i}" for c in cells for i in (1, 2)]
    expected = set(crossed) | {"CC-A:1", "CC-B:1"}
    for model, summary in science["models"].items():
        selected = [r for r in roster if r["model"] == model]
        rows = {r["slot"]: r for r in selected}
        require(len(selected) == 10 and set(rows) == expected, model + " roster")
        classes, y = {}, {}
        admitted, missing = 0, 0
        for slot, r in rows.items():
            miss = int(r["missing_decisions"])
            missing += miss
            if miss:
                require(miss == total and r["admitted"] == "false" and r["stop_reason"] == "max_tokens", model+slot+" missing")
                require(all(r[k] == "" for k in ("FC", "NR", "SU_A", "SU_B")), "Missing flags must stay unknown")
                require(all(int(r[f"{s}_error_{w}"]) == 0 for s in ("shared_fault", "delta", "agreement") for w in ("A", "B")), "Missing row known errors")
                cls = "MISSING"
            else:
                require(r["admitted"] == "true", model+slot+" admission")
                admitted += 1
                for s, denom in (("shared_fault", strata["shared_fault"]), ("delta", strata["distinguishing"]), ("agreement", strata["agreement"])):
                    for w in ("A", "B"):
                        require(0 <= int(r[f"{s}_error_{w}"]) <= denom, model+slot+" errors")
                flags = {"FC": int(r["shared_fault_error_A"]) == 0,
                         "NR": int(r["agreement_error_A"]) == 0,
                         "SU_A": int(r["delta_error_A"]) == 0,
                         "SU_B": int(r["delta_error_B"]) == 0}
                require(all(r[k] == str(v).lower() for k, v in flags.items()), model+slot+" flags")
                cls = ("A" if flags["FC"] and flags["NR"] and flags["SU_A"] else
                       "B" if flags["FC"] and flags["NR"] and flags["SU_B"] else
                       "MIXED" if flags["FC"] and flags["NR"] else
                       "PARTIAL_REPAIR" if flags["NR"] else "REGRESSED")
            require(cls == r["classification"], model+slot+" classification")
            classes[slot] = cls
            y[slot] = None if cls == "MISSING" else 1 if cls == "A" else -1 if cls == "B" else 0
        require(admitted == summary["admitted"] and missing == summary["missing_decisions"], model+" totals")
        require(admitted * total == summary["observed_decisions"], model+" observed")
        require(summary["observed_decisions"] + missing == summary["registered_decisions"] == 10 * total, model+" full roster")
        unknown = [s for s in crossed if y[s] is None]
        bounds = {k: [math.inf, -math.inf] for k in effects(dict.fromkeys(cells, 0))}
        for fill in product((-1, 0, 1), repeat=len(unknown)):
            v = dict(y)
            v.update(zip(unknown, fill))
            for k, value in effects({c: (v[c+":1"] + v[c+":2"]) / 2 for c in cells}).items():
                bounds[k] = [min(bounds[k][0], value), max(bounds[k][1], value)]
        analysis = summary["registered_analysis"]
        require(bounds == analysis["full_roster_bounds"], model+" completion bounds")
        def joint(pairs):
            lo = sum(classes[a] == "A" and classes[b] == "B" for a, b in pairs)
            hi = sum(classes[a] in ("A", "MISSING") and classes[b] in ("B", "MISSING") for a, b in pairs)
            return {"successes": lo, "denominator": len(pairs), "lower": lo/len(pairs), "upper": hi/len(pairs)}
        joints = {"JS": joint([(f"F{s}:{i}", f"P{s}:{i}") for s in ("+", "-") for i in (1, 2)]),
                  "JS_K": joint([(f"F+:{i}", f"P-:{i}") for i in (1, 2)]),
                  "CS": joint([("CC-A:1", "CC-B:1")])}
        require(all(v == analysis[k] for k, v in joints.items()), model+" joint counts")
        if unknown:
            require(analysis["T1"]["status"] == analysis["T2"]["status"] == "NOT_RUN_MISSINGNESS", "Missingness test status")
            require(all(v is None for v in analysis["descriptive_estimates"].values()), "Do not impute point estimates")
        else:
            point = effects({c: (y[c+":1"] + y[c+":2"]) / 2 for c in cells})
            require(point == analysis["descriptive_estimates"], model+" estimates")
            observed = sum(y[f"F{s}:{i}"] - y[f"P{s}:{i}"] for s in ("+", "-") for i in (1, 2))
            dist = []
            for sign in ("+", "-"):
                values = [y[f"{cell}{sign}:{i}"] for cell in ("F", "P") for i in (1, 2)]
                dist.append([2*sum(values[i] for i in indices)-sum(values) for indices in combinations(range(4), 2)])
            p = sum(a+b >= observed for a in dist[0] for b in dist[1]) / 36
            require(observed == analysis["T1"]["statistic"] and p == analysis["T1"]["p"], "Conditional label arithmetic")
        model_results[model] = {"admitted": admitted, "missing_generations": len(unknown),
                                "class_counts": dict(Counter(classes.values())), "Theta_L_bounds": bounds["Theta_L"]}

    diag = science["diagnosis"]
    require(diag["fixed_inputs"] * diag["artifacts"] == diag["artifact_evaluations"], "Artifact evaluation count")
    require(diag["artifact_evaluations"] + diag["faulty_source_controls"] == diag["total_jobs"], "Job count")
    require(diag["unique_input_conditions"] * diag["artifacts"] == diag["qualification_conditions"], "Condition count")
    require(diag["DEF_acceptances"] + diag["null_rejections_across_DEF_ADD_COV"] == diag["qualification_conditions"], "Qualification units")
    require(diag["selected_bundles"] + diag["reserve_bundles"] == diag["eligible_bundles"], "Bundle count")

    h = read_json("data/h200_summary.json")
    dev = h["development"]
    for key in ("before", "after"):
        d = dev[key]
        require(d["correct"] + d["false_rejections"] + d["false_acceptances"] == dev["total"], "H200 decisions")
        require(math.isclose(d["mean_loss"], (d["valid_mean_loss"] + d["invalid_mean_loss"]) / 2, rel_tol=1e-12), "H200 loss stratification")
    require(dev["before"]["correct"] + dev["corrected"] - dev["new_errors"] == dev["after"]["correct"], "H200 transitions")
    require(h["reload"]["recorded_log_probability_pairs_matched"] * 2 == h["reload"]["scalars_matched"], "Reload units")
    require(h["changed_tensors"] <= h["trainable_tensors"] and h["changed_elements"] <= h["parameter_elements"], "Tensor units")
    print(json.dumps({"status": "PASS", "manifest_payload_files": len(listed),
      "scope": "Packaged byte integrity and aggregate arithmetic only; no historical verifier, source, provider or tensor reproduction.",
      "models": model_results, "partial_artifact_error_rates_by_stratum": rates,
      "partial_artifact_agreement": repair["correct"]/total,
      "faulty_source_agreement": science["faulty_source"]["correct_against_A"]/total,
      "diagnostic_jobs": diag["total_jobs"], "H200_optimizer_updates": h["optimizer_updates"],
      "primary_scientific_evidence_independently_verified": False}, indent=2))


if __name__ == "__main__":
    main()
