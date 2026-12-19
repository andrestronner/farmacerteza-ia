"""Run fixed synthetic cases against the current tree or a pristine Git snapshot."""
import argparse
from hashlib import sha256
import gc
import json
from pathlib import Path
import re
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
import unicodedata

CASES = Path(__file__).with_name("cases.json")
ROOT = CASES.parents[1]
BASE = "4f0be3d5e3080a73f37cc45dd2760293cd7e47d0"


def normalized(text):
    return " ".join(re.findall(
        r"[a-z0-9]+",
        unicodedata.normalize("NFKD", text.casefold()).encode("ascii", "ignore").decode(),
    ))


def p95(values):
    return sorted(values)[(len(values) * 95 + 99) // 100 - 1]


def run(source):
    sys.path.insert(0, str(source))
    from app.inventory import seed
    from app.service import Assistant

    cases = json.loads(CASES.read_text(encoding="utf-8"))
    training = json.loads((source / "data/training.json").read_text(encoding="utf-8"))
    training_texts = {normalized(item) for examples in training.values() for item in examples}
    duplicates = [case["id"] for case in cases if normalized(case["query"]) in training_texts]
    assert not duplicates, f"Cases overlapping training: {duplicates}"
    assert len({normalized(case["query"]) for case in cases}) == len(cases)
    with TemporaryDirectory(prefix="farma-eval-db-") as folder:
        path = Path(folder) / "synthetic.sqlite"
        seed(path)
        assistant = Assistant(path)
        before = sha256(path.read_bytes()).hexdigest()
        results = []
        for case in cases:
            result = assistant.answer(case["query"])
            correct = (result.status, result.quantity) == (case["status"], case["quantity"])
            results.append({
                **case,
                "observed": result.status,
                "observed_quantity": result.quantity,
                "correct": correct,
                "attempts": result.attempts,
                "latency_ms": result.latency_ms,
                "input_lexical_tokens": result.model_input_tokens,
                "output_lexical_tokens": result.model_output_tokens,
                "api_cost_usd": result.api_cost_usd,
            })
        unchanged = sha256(path.read_bytes()).hexdigest() == before
        gc.collect()  # The original checkout leaves SQLite closure to garbage collection.

    groups = {}
    for name in dict.fromkeys(row["group"] for row in results):
        rows = [row for row in results if row["group"] == name]
        groups[name] = {"total": len(rows), "correct": sum(row["correct"] for row in rows)}
    times = [row["latency_ms"] for row in results]
    cost = sum(row["api_cost_usd"] for row in results)
    return {
        "dataset_sha256": sha256(CASES.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
        "total": len(results),
        "correct": sum(row["correct"] for row in results),
        "by_group": groups,
        "input_lexical_tokens": sum(row["input_lexical_tokens"] for row in results),
        "output_lexical_tokens": sum(row["output_lexical_tokens"] for row in results),
        "billable_tokens": 0,
        "api_cost_usd_per_1000": cost * 1000 / len(results),
        "latency_ms": {"p50": round(median(times), 3), "p95": p95(times)},
        "db_bytes_unchanged": unchanged,
        "cases": results,
    }


def run_comparison():
    with TemporaryDirectory(prefix="farma-eval-base-") as folder:
        source = Path(folder)
        archive = subprocess.run(
            ["git", "archive", "--format=tar", BASE], cwd=ROOT, check=True, capture_output=True
        ).stdout
        import io
        import tarfile
        with tarfile.open(fileobj=io.BytesIO(archive)) as files:
            files.extractall(source, filter="data")
        baseline = subprocess.run(
            [sys.executable, "-X", "utf8", str(Path(__file__).resolve()), "--source", str(source)],
            cwd=ROOT, capture_output=True, encoding="utf-8",
        )
        if baseline.returncode:
            raise RuntimeError(baseline.stderr.strip())
        old = json.loads(baseline.stdout)
    new = run(ROOT)
    assert old["dataset_sha256"] == new["dataset_sha256"]
    return {
        "baseline_commit": BASE,
        "baseline": old,
        "candidate": new,
        "fixed": [right["id"] for left, right in zip(old["cases"], new["cases"])
                  if not left["correct"] and right["correct"]],
        "regressions": [right["id"] for left, right in zip(old["cases"], new["cases"])
                        if left["correct"] and not right["correct"]],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path)
    parser.add_argument("--compare", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = run_comparison() if args.compare else run(args.source or ROOT)
    data = json.dumps(report, indent=2, ensure_ascii=True)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(data + "\n", encoding="utf-8")
    else:
        print(data)

if __name__ == "__main__":
    main()