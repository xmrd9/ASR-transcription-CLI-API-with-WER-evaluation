"""Transcribe every audio file listed in manifest.csv with local OpenAI Whisper."""
import argparse
import csv
from pathlib import Path

import whisper


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default="manifest.csv")
    parser.add_argument("--model", default="base", help="tiny, base, small, medium, or large")
    parser.add_argument("--output", default="results/predictions.csv")
    args = parser.parse_args()

    manifest_path = Path(args.manifest)
    with manifest_path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise SystemExit("Manifest has no data rows.")

    model = whisper.load_model(args.model)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as f:
        fields = ["id", "audio_path", "reference", "language", "condition", "hypothesis"]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            audio = Path(row["audio_path"])
            if not audio.is_absolute():
                audio = manifest_path.parent / audio
            if not audio.exists():
                raise FileNotFoundError(f"Audio not found for {row['id']}: {audio}")
            language = (row.get("language") or "").strip()
            result = model.transcribe(str(audio), language=language or None)
            writer.writerow({**row, "hypothesis": result["text"].strip()})
            print(f"{row['id']}: {result['text'].strip()}")
    print(f"Saved predictions to {output_path}")


if __name__ == "__main__":
    main()
