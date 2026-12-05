"""Ask the local model about low site-days and save its raw answers.

    ollama serve                              # in another terminal
    python -m scripts.run_agent --unlabeled   # plumbing check on days that have no hand label
    python -m scripts.run_agent               # all low days -> agent/outputs.json
"""
import argparse
import json
import time

from agent.pipeline import MODEL, OPTIONS, ROOT, SYSTEM, classify, gather, load_data, low_days, ollama, verify


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--unlabeled", action="store_true",
                        help="only low days without a hand label; print raw answers, save nothing")
    args = parser.parse_args()

    data = load_data()
    keys = low_days(data)
    if args.unlabeled:
        labels = json.loads((ROOT / "data" / "labels.json").read_text())
        labeled = {(x["site_id"], x["date"]) for x in labels}
        keys = [k for k in keys if k not in labeled]

    digest = next(m["digest"] for m in ollama("/api/tags")["models"] if m["name"] == MODEL)
    answers, started = {}, time.time()
    for n, key in enumerate(keys, 1):
        case = gather(data, *key)
        raw = classify(case)
        answers["|".join(key)] = raw
        checked = verify(case, raw)
        print(f"{n:>2}/{len(keys)} {key[0]} {key[1]} {checked['label']:<18} {'; '.join(checked['problems'])}",
              flush=True)
        if args.unlabeled:
            print("      ", " ".join(raw.split()))
    print(f"{time.time() - started:.0f}s for {len(keys)} site-days")
    if not args.unlabeled:
        saved = {"model": MODEL, "digest": digest, "options": OPTIONS, "system_prompt": SYSTEM,
                 "answers": answers}
        (ROOT / "agent" / "outputs.json").write_text(json.dumps(saved, indent=1) + "\n")


if __name__ == "__main__":
    main()
