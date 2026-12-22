"""Compare two local Whisper model sizes on the same manifest and report WER."""
import argparse
import csv
import json
from pathlib import Path

import whisper
from jiwer import wer
from text_normalization import tokens


def normalized(text):
    return " ".join(tokens(text))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default="manifest.csv")
    parser.add_argument("--models", nargs=2, default=["base", "small"], metavar=("MODEL_A", "MODEL_B"))
    parser.add_argument("--outdir", default="results/model_comparison")
    args = parser.parse_args()

    manifest = Path(args.manifest)
    with manifest.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows or any(not r.get("reference", "").strip() for r in rows):
        raise SystemExit("Manifest must contain rows with reference transcripts.")

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    references = [normalized(r["reference"]) for r in rows]
    all_hypotheses = {}
    for model_name in args.models:
        print(f"Loading Whisper {model_name}...")
        model = whisper.load_model(model_name)
        hypotheses = []
        for row in rows:
            audio = Path(row["audio_path"])
            if not audio.is_absolute():
                audio = manifest.parent / audio
            if not audio.exists():
                raise FileNotFoundError(f"Audio not found for {row['id']}: {audio}")
            result = model.transcribe(str(audio), language=(row.get("language") or "").strip() or None)
            hypotheses.append(normalized(result["text"]))
            print(f"{model_name} {row['id']}: {result['text'].strip()}")
        all_hypotheses[model_name] = hypotheses
        del model

    detail_path = outdir / "predictions.csv"
    with detail_path.open("w", encoding="utf-8", newline="") as f:
        fields = ["id", "condition", "reference"] + [f"hypothesis_{name}" for name in args.models]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for i, row in enumerate(rows):
            writer.writerow({"id": row["id"], "condition": row.get("condition", ""),
                             "reference": row["reference"],
                             **{f"hypothesis_{name}": all_hypotheses[name][i] for name in args.models}})

    summary = {"clips": len(rows), "wer_percent": {}, "wer_percent_by_condition": {}}
    for name in args.models:
        summary["wer_percent"][name] = round(100 * wer(references, all_hypotheses[name]), 2)
        by_condition = {}
        conditions = sorted({r.get("condition", "unspecified") or "unspecified" for r in rows})
        for condition in conditions:
            indexes = [i for i, r in enumerate(rows)
                       if (r.get("condition", "unspecified") or "unspecified") == condition]
            by_condition[condition] = round(100 * wer([references[i] for i in indexes],
                                                       [all_hypotheses[name][i] for i in indexes]), 2)
        summary["wer_percent_by_condition"][name] = by_condition
    (outdir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    print(f"Saved model outputs to {outdir}")


if __name__ == "__main__":
    main()
