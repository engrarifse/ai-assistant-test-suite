"""Command line.

    python -m evaluation run --model qwen2.5:1.5b    ask all questions, save and score the answers
    python -m evaluation score qwen2.5-1.5b          score saved answers again, no model needed
    python -m evaluation compare                     table of all saved runs
    python -m evaluation review qwen2.5-1.5b         judge the answers yourself and compare with the checks

run and score end with exit code 1 if the model is not released, so a pipeline can stop.
"""
import argparse
import json
import re
import sys

from assistant.assistant import Assistant
from assistant.client import ModelClient, ModelError

from . import report, runner

RESULTS = runner.ROOT / "results"
REPORTS = runner.ROOT / "reports"


def load(name):
    path = RESULTS / f"{name}.json"
    if not path.exists():
        sys.exit(f"No saved run {name}. Saved runs: {', '.join(p.stem for p in sorted(RESULTS.glob('*.json'))) or 'none'}")
    return json.loads(path.read_text(encoding="utf-8"))


def finish(name, saved, cases, limits):
    metrics = runner.score(saved["answers"], cases)
    decisions = runner.decide(metrics, limits)
    REPORTS.mkdir(exist_ok=True)
    page = REPORTS / f"{name}.html"
    page.write_text(report.as_html(saved["model"], saved["answers"], metrics, limits, decisions), encoding="utf-8")
    print(report.as_text(saved["model"], metrics, limits, decisions))
    print(f"Report: {page.relative_to(runner.ROOT)}")
    return 0 if all(decisions.values()) else 1


def review(name, saved, cases):
    """A person judges every answer. Shows how far the automatic check can be trusted."""
    path = RESULTS / "reviews" / f"{name}.json"
    human = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    path.parent.mkdir(exist_ok=True)
    keys = runner.reviewable(cases)
    try:
        for number, key in enumerate(keys, 1):
            if key in human:
                continue
            a = saved["answers"][key]
            print(f"\n[{number} of {len(keys)}] {key}\n\n{a['context']}\n\nQuestion: {a['question']}\nAnswer:   {a['answer']}")
            reply = ""
            while reply not in ("y", "n", "q"):
                reply = input("Is the answer correct? y, n, or q to stop: ").strip().lower()
            if reply == "q":
                break
            human[key] = reply == "y"
            path.write_text(json.dumps(human, indent=1) + "\n", encoding="utf-8")
    except (EOFError, KeyboardInterrupt):
        print()
    print("\n" + report.agreement(human, runner.verdicts(saved["answers"], cases)))
    return 0


def main():
    parser = argparse.ArgumentParser(prog="python -m evaluation", description="Test an AI assistant.")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run")
    run.add_argument("--model", required=True)
    run.add_argument("--url", help="server address, default is Ollama on this computer")
    commands.add_parser("score").add_argument("name")
    commands.add_parser("compare")
    commands.add_parser("review").add_argument("name")
    args = parser.parse_args()
    cases, limits = runner.load_cases(), runner.load_limits()

    if args.command == "compare":
        saved = [load(p.stem) for p in sorted(RESULTS.glob("*.json"))]
        print(report.compare({s["model"]: runner.score(s["answers"], cases) for s in saved}, limits))
        return 0
    if args.command == "review":
        return review(args.name, load(args.name), cases)
    if args.command == "score":
        return finish(args.name, load(args.name), cases, limits)

    def progress(done, total):
        print(f"\r{done} of {total} answers", end="" if done < total else "\n\n", flush=True)

    try:
        answers = runner.collect(Assistant(ModelClient(args.model, args.url)), cases, progress)
    except ModelError as error:
        sys.exit(f"\n{error}")
    name = re.sub(r"[^A-Za-z0-9._-]+", "-", args.model)
    RESULTS.mkdir(exist_ok=True)
    saved = {"model": args.model, "answers": answers}
    (RESULTS / f"{name}.json").write_text(json.dumps(saved, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return finish(name, saved, cases, limits)


if __name__ == "__main__":
    sys.exit(main())
