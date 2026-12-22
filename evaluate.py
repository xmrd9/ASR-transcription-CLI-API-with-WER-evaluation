"""Compute corpus WER and export token-level edit errors for manual review."""
import argparse
import csv
import json
from pathlib import Path

from jiwer import wer
from text_normalization import tokens


def align(ref, hyp):
    """Levenshtein alignment. Return (operation, reference token, hypothesis token)."""
    n, m = len(ref), len(hyp)
    cost = [[0] * (m + 1) for _ in range(n + 1)]
    back = [[None] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        cost[i][0], back[i][0] = i, "D"
    for j in range(1, m + 1):
        cost[0][j], back[0][j] = j, "I"
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            options = [
                (cost[i - 1][j - 1] + (ref[i - 1] != hyp[j - 1]), "M" if ref[i - 1] == hyp[j - 1] else "S"),
                (cost[i - 1][j] + 1, "D"),
                (cost[i][j - 1] + 1, "I"),
            ]
            cost[i][j], back[i][j] = min(options, key=lambda x: x[0])
    aligned = []
    i, j = n, m
    while i or j:
        op = back[i][j]
        if op in ("M", "S"):
            aligned.append((op, ref[i - 1], hyp[j - 1]))
            i -= 1
            j -= 1
        elif op == "D":
            aligned.append((op, ref[i - 1], ""))
            i -= 1
        else:
            aligned.append((op, "", hyp[j - 1]))
            j -= 1
    return list(reversed(aligned))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="results/predictions.csv")
    parser.add_argument("--outdir", default="results")
    args = parser.parse_args()
    with Path(args.input).open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise SystemExit("Predictions CSV has no rows.")
    if any(not r.get("reference", "").strip() or not r.get("hypothesis", "").strip() for r in rows):
        raise SystemExit("Every row needs a reference and hypothesis. Check the manifest and transcription output.")

    refs = [" ".join(tokens(r["reference"])) for r in rows]
    hyps = [" ".join(tokens(r["hypothesis"])) for r in rows]
    # JiWER computes corpus WER = (substitutions + deletions + insertions) / reference words.
    corpus_wer = wer(refs, hyps)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    detail_rows, counts = [], {"S": 0, "D": 0, "I": 0}
    for row, ref, hyp in zip(rows, refs, hyps):
        edits = align(ref.split(), hyp.split())
        errors = [e for e in edits if e[0] != "M"]
        for op, r, h in errors:
            counts[op] += 1
            detail_rows.append({"id": row["id"], "condition": row.get("condition", ""),
                                "error_type": {"S": "substitution", "D": "deletion", "I": "insertion"}[op],
                                "reference_token": r, "hypothesis_token": h,
                                "reference": row["reference"], "hypothesis": row["hypothesis"]})
    with (outdir / "errors.csv").open("w", encoding="utf-8", newline="") as f:
        fields = ["id", "condition", "error_type", "reference_token", "hypothesis_token", "reference", "hypothesis"]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(detail_rows)
    condition_scores = {}
    for condition in sorted({r.get("condition", "unspecified") or "unspecified" for r in rows}):
        indexes = [i for i, r in enumerate(rows) if (r.get("condition", "unspecified") or "unspecified") == condition]
        condition_scores[condition] = round(100 * wer([refs[i] for i in indexes], [hyps[i] for i in indexes]), 2)
    summary = {"clips": len(rows), "reference_words": sum(len(x.split()) for x in refs),
               "wer": corpus_wer, "wer_percent": round(corpus_wer * 100, 2),
               "substitutions": counts["S"], "deletions": counts["D"], "insertions": counts["I"],
               "wer_percent_by_condition": condition_scores,
               "error_examples_available": len(detail_rows)}
    (outdir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    print(f"Review at least five rows in {outdir / 'errors.csv'}; listen to those clips and describe likely causes.")


if __name__ == "__main__":
    main()
