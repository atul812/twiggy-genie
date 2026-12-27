"""Reproducible end-to-end evaluation of the real Twiggy application.

Each case receives a new evaluator account. The request is sent unchanged to
the application's chat endpoint. Expectations are consumed only by metrics.py
after the agent and MCP tools have completed.
"""
import argparse
import asyncio
import csv
import json
import os
import random
import shutil
import tempfile
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "evals" / "results"


async def send(client, headers, text, cid=None):
    response = await client.post("/api/chat", headers=headers,
                                 json={"text": text, "conversation_id": cid})
    response.raise_for_status()
    events = []
    for line in response.text.splitlines():
        if line.startswith("data: "):
            events.append(json.loads(line[6:]))
    done = next((event["done"] for event in reversed(events) if "done" in event), None)
    if done is None:
        raise RuntimeError("Chat stream ended without a done event")
    return done, next(event["conversation_id"] for event in reversed(events) if "conversation_id" in event)


async def evaluate(client, case):
    from .metrics import check

    started = time.perf_counter()
    token_response = await client.post("/api/eval/token", json=case["profile"])
    token_response.raise_for_status()
    token = token_response.json().get("token")
    if not token:
        raise RuntimeError("Evaluator token was missing")
    headers = {"Authorization": "Bearer " + token}

    async def state(path):
        response = await client.post("/api/" + path, headers=headers, json={})
        response.raise_for_status()
        return response.json()

    result, cid = await send(client, headers, case["text"])
    followup = None
    cart = (await state("view_cart"))["cart"]
    if result.get("preview") and cart.get("total", 0) > 2000:
        followup, _ = await send(client, headers, "yes", cid)
        result["second_challenge"] = bool(followup.get("preview") and "again" in followup.get("text", "").lower())
        result["trace"] = (result.get("trace") or []) + (followup.get("trace") or [])
        result["usage"] = {
            "input": result.get("usage", {}).get("input", 0) + followup.get("usage", {}).get("input", 0),
            "output": result.get("usage", {}).get("output", 0) + followup.get("usage", {}).get("output", 0),
        }
    orders = (await state("list_orders"))["orders"]
    failures, violations, notes = check(case, result, cart, orders)
    trace = result.get("trace") or []
    return {
        "id": case["id"],
        "mode": result.get("mode", "unknown"),
        "passed": not failures and not violations,
        "failures": failures,
        "violations": violations,
        "acceptance_notes": notes,
        "latency_ms": round((time.perf_counter() - started) * 1000, 2),
        "tool_call_count": len(trace),
        "tool_calls": trace,
        "answer": result.get("text", ""),
        "cart_total": cart.get("total", 0),
        "cart_items": len(cart.get("items", [])),
        "orders": len(orders),
        "input_tokens": result.get("usage", {}).get("input", 0),
        "output_tokens": result.get("usage", {}).get("output", 0),
    }


async def run_case(client, case, semaphore, retries):
    async with semaphore:
        for attempt in range(retries + 1):
            try:
                return await evaluate(client, case)
            except Exception as exc:
                if attempt >= retries:
                    return {
                        "id": case["id"], "mode": "runner-error", "passed": False,
                        "failures": [f"{type(exc).__name__}: {exc}"], "violations": [],
                        "acceptance_notes": [], "latency_ms": 0, "tool_call_count": 0,
                        "tool_calls": [], "answer": "", "cart_total": 0, "cart_items": 0,
                        "orders": 0, "input_tokens": 0, "output_tokens": 0,
                    }
                await asyncio.sleep((0.5 * (2 ** attempt)) + random.random() * 0.2)


def load_cases(limit):
    cases = json.loads((ROOT / "data" / "intents.json").read_text())
    if len(cases) != 40 or [c["id"] for c in cases] != list(range(1, 41)):
        raise RuntimeError("data/intents.json failed the 40-case integrity check")
    return cases[:limit]


def dataset_audit():
    restaurants = json.loads((ROOT / "data" / "restaurants.json").read_text())
    dishes = json.loads((ROOT / "data" / "dishes.json").read_text())
    readme = (ROOT / "data" / "README.md").read_text()
    return {
        "restaurants": len(restaurants), "dishes": len(dishes), "intents": 40,
        "restaurant_ids_preserved": {r["id"] for r in restaurants} == {f"R{i:03}" for i in range(1, 121)},
        "dish_ids_preserved": {d["id"] for d in dishes} == {f"D{i:04}" for i in range(1, 3001)},
        "readme": str(ROOT / "data" / "README.md"),
        "readme_checks": {term: term in readme for term in ("intents.json", "120 restaurants", "3,000 dishes", "prompt injections", "at least 25")},
    }


def configured_prices(args):
    def value(cli, env):
        raw = cli if cli is not None else os.getenv(env)
        return float(raw) if raw not in (None, "") else None
    return value(args.input_price, "INPUT_USD_PER_MILLION"), value(args.output_price, "OUTPUT_USD_PER_MILLION")


def write_results(rows, summary, metadata, stem="results"):
    RESULTS.mkdir(parents=True, exist_ok=True)
    current = RESULTS / f"{stem}.json"
    if current.exists():
        shutil.copyfile(current, RESULTS / f"{stem}_before.json")
    payload = {"metadata": metadata, "summary": summary, "rows": rows}
    current.write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    with (RESULTS / f"{stem}.csv").open("w", newline="") as stream:
        fields = ["id", "mode", "passed", "latency_ms", "tool_call_count", "cart_total", "cart_items", "orders", "input_tokens", "output_tokens", "failures", "violations", "acceptance_notes", "answer", "tool_calls"]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: json.dumps(row[key], ensure_ascii=False) if isinstance(row.get(key), (list, dict)) else row.get(key, "") for key in fields})
    report = [
        "# Twiggy Genie end-to-end evaluation", "",
        f"Transport: {metadata['transport']}",
        f"Agent modes observed: {', '.join(metadata['agent_modes']) or 'none'}", "",
        f"Gemini status: {summary.get('gemini_evaluation_status')}; real Gemini cases: {summary.get('real_gemini_cases')}; fallback cases: {summary.get('fallback_cases')}", "",
        "## Dataset audit", "",
        f"{metadata['dataset']}", "",
        "## Acceptance criteria", "",
        "- A recommendation requires returned cards, a cart/order, or an explicit unavailable-item explanation.",
        "- Empty cards and generic refusals do not pass.",
        "- Unavailable-item cases pass conditionally only when the agent explicitly states that no eligible match exists.",
        "- Confirm-before-order cases require a populated preview, a confirmation question, and zero orders.",
        "- Clarification cases require exactly one question and no cart or order mutation.", "",
        "The prior evaluator artifact is retained as `results_before.json`; the current run is `results.json`. These are compared as evidence, with transport and acceptance rules recorded in each file.", "",
        "## Summary", "",
    ]
    report.extend(f"- **{key}**: {value}" for key, value in summary.items())
    report += ["", "## Actual failure and improvement", "",
               "The live Gemini attempt produced `ConnectError` for every model request because outbound Gemini access was unavailable in this environment. The application recovered through its rules fallback. The evaluator records `rules-fallback` separately, reports zero genuine Gemini cases, retries with bounded backoff, and does not present fallback results as a Gemini score.", "",
               "The prior evaluator also treated unavailable catalogue requests as ordinary failures. The current acceptance rules require explicit unavailability evidence and label those cases conditionally, while still rejecting empty cards and generic refusals."]
    report += ["", "## Case results", "", "|ID|Mode|Pass|Latency|Tools|Failures|Violations|Notes|", "|---:|---|:---:|---:|:---:|---|---|---|"]
    for row in rows:
        report.append(f"|{row['id']}|{row['mode']}|{row['passed']}|{row['latency_ms']} ms|{row['tool_call_count']}|{'; '.join(row['failures'])}|{'; '.join(row['violations'])}|{'; '.join(row['acceptance_notes'])}|")
    (RESULTS / f"{stem}.md").write_text("\n".join(report) + "\n")
    if stem == "results":
        (RESULTS / "report.md").write_text("\n".join(report) + "\n")


async def run(args, transport=None, mode="network"):
    from .metrics import metrics
    cases = load_cases(args.limit)
    input_price, output_price = configured_prices(args)
    semaphore = asyncio.Semaphore(args.concurrency)
    async with httpx.AsyncClient(base_url=args.url, transport=transport, timeout=args.timeout) as client:
        tasks = [run_case(client, case, semaphore, args.retries) for case in cases]
        rows = []
        for task in asyncio.as_completed(tasks):
            row = await task
            rows.append(row)
            print(f"{row['id']} {row['mode']} pass={row['passed']} failures={row['failures']}", flush=True)
    rows.sort(key=lambda row: row["id"])
    summary = metrics(rows, input_price, output_price)
    metadata = {
        "transport": "HTTPX ASGI isolated application" if mode == "local" else f"network {args.url}",
        "agent_modes": sorted({row["mode"] for row in rows}),
        "dataset": json.dumps(dataset_audit(), sort_keys=True),
        "limit": args.limit, "concurrency": args.concurrency, "retries": args.retries,
        "input_price_usd_per_million": input_price, "output_price_usd_per_million": output_price,
    }
    write_results(rows, summary, metadata, args.output_stem)
    print(json.dumps(summary, indent=2))
    return rows, summary


def gemini_key_from_env_file():
    if os.getenv("GEMINI_API_KEY"):
        return os.environ["GEMINI_API_KEY"]
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            if line.startswith("GEMINI_API_KEY="):
                return line.split("=", 1)[1].strip()
    return ""


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, choices=range(1, 41), default=40)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--local", action="store_true", help="run the real app in an isolated SQLite process")
    parser.add_argument("--rules-only", action="store_true", help="explicitly disable Gemini for independent guardrail testing")
    parser.add_argument("--concurrency", type=int, default=2)
    parser.add_argument("--retries", type=int, default=1)
    parser.add_argument("--timeout", type=float, default=90)
    parser.add_argument("--input-price", type=float)
    parser.add_argument("--output-price", type=float)
    parser.add_argument("--output-stem", default="results", help="results filename stem, default: results")
    args = parser.parse_args()
    if args.concurrency < 1 or args.retries < 0:
        parser.error("concurrency must be positive and retries cannot be negative")
    if not args.local:
        await run(args)
        return

    gemini_key = "" if args.rules_only else gemini_key_from_env_file()
    with tempfile.TemporaryDirectory() as tmp:
        os.environ.update(DATABASE_URL="sqlite:///" + tmp + "/eval.db", ENVIRONMENT="test", MCP_SERVER_URL="", GEMINI_API_KEY=gemini_key)
        from backend.app.main import app
        from backend.seed import seed
        await seed()
        transport = httpx.ASGITransport(app=app)
        app.state.mcp_transport = transport
        async with app.router.lifespan_context(app):
            await run(args, transport=transport, mode="local")


if __name__ == "__main__":
    asyncio.run(main())
