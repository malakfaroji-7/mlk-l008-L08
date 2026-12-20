#!/usr/bin/env python3
"""Run the EN -> FR -> HE -> EN translation loop plus an independent judge.

Every translator/judge call is a fresh `claude -p` process (no session
persistence), using the subscription login: ANTHROPIC_API_KEY and
ANTHROPIC_AUTH_TOKEN are removed from the child environment so no paid API
billing can be used. Prompts come from versions/<V>/translator-*.md and
versions/judge.md.

Each successful call is appended to runs/log-<V>.jsonl at once, so a rerun
skips every call that is already logged (safe resume). results/<V>.csv is
rebuilt from the log at the end of every run.

    python3 run_loop.py --only t1:none     # one loop
    python3 run_loop.py                    # all 4 texts x 5 conditions
"""
import argparse, csv, json, os, re, subprocess, sys, time
from pathlib import Path

from noise import char_noise, word_noise

ROOT = Path(__file__).resolve().parent
TEXTS = ["t1", "t2", "t3", "t4"]
CONDITIONS = [("none", 0.0), ("char", 0.2), ("char", 0.4), ("word", 0.2), ("word", 0.4)]
SEED = 42
STEPS = [("fr", "translator-fr"), ("he", "translator-he"), ("en", "translator-en")]
TRANSLATOR_MODEL, JUDGE_MODEL = "haiku", "sonnet"
CHILD_ENV = {k: v for k, v in os.environ.items()
             if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}


def cond_id(kind, level):
    return "none" if kind == "none" else f"{kind}{level}"


def claude(prompt, system, model, tools, allowed=None, timeout=300):
    """One fresh, non-persistent Claude CLI session; returns the parsed JSON result."""
    cmd = ["claude", "-p", "--model", model, "--system-prompt", system,
           "--tools", tools, "--output-format", "json", "--no-session-persistence",
           "--strict-mcp-config", "--disable-slash-commands"]
    if allowed:
        cmd += ["--allowedTools", *allowed]
    t0 = time.time()
    p = subprocess.run(cmd, input=prompt, capture_output=True, text=True,
                       cwd=ROOT, env=CHILD_ENV, timeout=timeout)
    secs = round(time.time() - t0, 2)
    try:
        d = json.loads(p.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f"CLI failed (exit {p.returncode}): {p.stderr[-500:] or p.stdout[-500:]}")
    if d.get("is_error"):
        raise RuntimeError(f"CLI error: {d.get('result')}")
    u = d.get("usage", {})
    return {"output": d["result"].strip(), "seconds": secs,
            "cost_usd": d.get("total_cost_usd", 0.0),
            "input_tokens": u.get("input_tokens", 0)
                            + u.get("cache_creation_input_tokens", 0)
                            + u.get("cache_read_input_tokens", 0),
            "output_tokens": u.get("output_tokens", 0),
            "models": list(d.get("modelUsage", {}))}


def load_log(path):
    done = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                done[(r["text"], r["condition"], r["step"])] = r
    return done


def append_log(path, rec):
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def parse_judge(text):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise RuntimeError(f"judge returned no JSON: {text[:200]}")
    return json.loads(m.group(0))


def run_one(version, text_id, kind, level, done, log_path):
    cid = cond_id(kind, level)
    original = (ROOT / "texts" / f"{text_id}.txt").read_text(encoding="utf-8").strip()
    noisy = {"none": lambda t, l, s: t, "char": char_noise, "word": word_noise}[kind](original, level, SEED)
    current = noisy
    for step, agent in STEPS:
        key = (text_id, cid, step)
        if key not in done:
            system = (ROOT / "versions" / version / f"{agent}.md").read_text(encoding="utf-8")
            r = claude(current, system, TRANSLATOR_MODEL, "")
            rec = {"text": text_id, "condition": cid, "step": step, "agent": agent,
                   "input": current, **r}
            append_log(log_path, rec)
            done[key] = rec
            print(f"  {text_id} {cid} {step}: {r['seconds']}s ${r['cost_usd']:.4f}", flush=True)
        current = done[key]["output"]
    key = (text_id, cid, "judge")
    if key not in done:
        work = ROOT / "runs" / f"work-{version}" / f"{text_id}-{cid}"
        work.mkdir(parents=True, exist_ok=True)
        (work / "original.txt").write_text(original + "\n", encoding="utf-8")
        (work / "final.txt").write_text(current + "\n", encoding="utf-8")
        o, f = work.relative_to(ROOT) / "original.txt", work.relative_to(ROOT) / "final.txt"
        prompt = (f"ORIGINAL_FILE: {o}\nFINAL_FILE: {f}\n\n"
                  f"ORIGINAL:\n{original}\n\nFINAL:\n{current}\n")
        system = (ROOT / "versions" / "judge.md").read_text(encoding="utf-8")
        r = claude(prompt, system, JUDGE_MODEL, "Bash,Read",
                   allowed=["Bash(uv run judge_tools.py:*)", "Read"])
        rec = {"text": text_id, "condition": cid, "step": "judge", "agent": "judge",
               "noisy_input": noisy, "final": current, **r, "verdict": parse_judge(r["output"])}
        append_log(log_path, rec)
        done[key] = rec
        print(f"  {text_id} {cid} judge: score {rec['verdict'].get('score')} "
              f"{r['seconds']}s ${r['cost_usd']:.4f}", flush=True)


def write_csv(version, done, csv_path):
    fields = ["text", "noise_type", "noise_level", "condition", "score", "meaning_preserved",
              "names_ok", "numbers_ok", "negation_ok", "invented", "cosine_sim",
              "levenshtein_sim", "input_tokens", "output_tokens", "cost_usd", "seconds", "reason"]
    rows = []
    for t in TEXTS:
        for kind, level in CONDITIONS:
            cid = cond_id(kind, level)
            recs = [done.get((t, cid, s)) for s, _ in STEPS] + [done.get((t, cid, "judge"))]
            if None in recs:
                continue
            v = recs[-1]["verdict"]
            rows.append({"text": t, "noise_type": kind, "noise_level": level, "condition": cid,
                         **{k: v.get(k) for k in fields[4:12]}, "reason": v.get("reason"),
                         "input_tokens": sum(r["input_tokens"] for r in recs),
                         "output_tokens": sum(r["output_tokens"] for r in recs),
                         "cost_usd": round(sum(r["cost_usd"] for r in recs), 5),
                         "seconds": round(sum(r["seconds"] for r in recs), 2)})
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", default="A")
    ap.add_argument("--only", help="run a single loop, e.g. t1:none or t2:char0.4")
    args = ap.parse_args()
    log_path = ROOT / "runs" / f"log-{args.version}.jsonl"
    csv_path = ROOT / "results" / f"{args.version}.csv"
    done = load_log(log_path)
    jobs = [(t, k, l) for t in TEXTS for k, l in CONDITIONS]
    if args.only:
        jobs = [j for j in jobs if f"{j[0]}:{cond_id(j[1], j[2])}" == args.only]
        if not jobs:
            sys.exit(f"no such loop: {args.only}")
    failures = 0
    for t, k, l in jobs:
        print(f"[{t} {cond_id(k, l)}]", flush=True)
        try:
            run_one(args.version, t, k, l, done, log_path)
        except Exception as e:  # keep going; a rerun retries only what is missing
            failures += 1
            print(f"  FAILED: {e}", file=sys.stderr, flush=True)
            with (ROOT / "runs" / f"errors-{args.version}.log").open("a", encoding="utf-8") as fh:
                fh.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {t} {cond_id(k, l)}: {e}\n")
            if re.search(r"usage limit|rate limit|limit reached|quota|credit", str(e), re.I):
                print("  usage limit reached: stopping; rerun later to resume", file=sys.stderr)
                break
    rows = write_csv(args.version, done, csv_path)
    print(f"\n{len(rows)} complete loops in {csv_path.relative_to(ROOT)}; "
          f"total ${sum(r['cost_usd'] for r in rows):.4f}, "
          f"{sum(r['seconds'] for r in rows):.0f}s, failures this run: {failures}")


if __name__ == "__main__":
    main()
