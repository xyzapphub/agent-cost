#!/usr/bin/env python3
"""What would your coding agent's real token usage cost on every host of an open model?

Reads the token counts in Claude Code's local logs (or counts you pass in) and prices
them on every OpenRouter route of a model, cheapest first. Python 3.9+, no packages.

Only two things leave your computer: a request for OpenRouter's public price list and
the name of the model in it. Your logs are read locally, and only their token counts.
"""
import argparse
import json
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

LOGS = Path.home() / ".claude" / "projects"
HOSTS = Path(__file__).with_name("hosts.json")
MODEL = re.compile(r"^[\w.-]+/[\w.:-]+$")


def read_usage(folder, since):
    """Sum the usage of every distinct response. One response spans several log lines."""
    responses = {}
    for path in folder.rglob("*.jsonl"):
        with open(path, encoding="utf-8", errors="replace") as lines:
            for line in lines:
                if '"usage"' not in line:
                    continue
                try:
                    entry = json.loads(line)
                    message = entry["message"]
                    usage = message["usage"]
                    when = datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00"))
                except (ValueError, KeyError, TypeError):
                    continue
                if when < since or message.get("model") == "<synthetic>":
                    continue
                new = (usage.get("input_tokens") or 0) + (usage.get("cache_creation_input_tokens") or 0)
                counts = (new, usage.get("cache_read_input_tokens") or 0, usage.get("output_tokens") or 0)
                key = message.get("id") or entry.get("uuid")
                responses[key] = max(responses.get(key, (0, 0, 0)), counts, key=lambda c: c[2])
    return tuple(sum(column) for column in zip(*responses.values())) or (0, 0, 0), len(responses)


def openrouter_routes(model):
    url = f"https://openrouter.ai/api/v1/models/{urllib.parse.quote(model, safe='/:')}/endpoints"
    request = urllib.request.Request(url, headers={"User-Agent": "agent-cost"})
    with urllib.request.urlopen(request, timeout=30) as response:
        endpoints = json.load(response)["data"]["endpoints"]
    for endpoint in endpoints:
        price = endpoint["pricing"]
        new = float(price["prompt"]) * 1e6
        # A route without a cache price bills repeated input as new input.
        cached = float(price["input_cache_read"]) * 1e6 if price.get("input_cache_read") else new
        yield endpoint["tag"], new, cached, float(price["completion"]) * 1e6, ""


def other_hosts(model):
    for host in json.loads(HOSTS.read_text(encoding="utf-8")) if HOSTS.exists() else []:
        if model in host["models"]:
            yield (host["name"], *host["models"][model], f"{host['note']}, checked {host['checked']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("model", nargs="?", default="z-ai/glm-5.4", help="OpenRouter model ID (default: %(default)s)")
    parser.add_argument("--days", type=int, default=7, help="how far back to read the logs (default: %(default)s)")
    parser.add_argument("--logs", type=Path, default=LOGS, help="folder with Claude Code logs (default: ~/.claude/projects)")
    parser.add_argument("--tokens", type=int, nargs=3, metavar=("NEW", "CACHED", "OUTPUT"), help="use these counts instead of the logs")
    args = parser.parse_args()
    if not MODEL.match(args.model):
        parser.error("the model must look like z-ai/glm-5.4")

    if args.tokens:
        new, cached, output = args.tokens
        print("Tokens you passed in")
    else:
        if not args.logs.is_dir():
            parser.error(f"no logs in {args.logs}; pass --logs or --tokens")
        (new, cached, output), count = read_usage(args.logs, datetime.now(timezone.utc) - timedelta(days=args.days))
        if not count:
            sys.exit(f"No Claude Code usage in the last {args.days} days. Try --days 30 or --tokens.")
        print(f"{count:,} Claude Code responses in the last {args.days} days")
    share = cached / (new + cached) if new + cached else 0
    print(f"new input {new:,} | cached input {cached:,} ({share:.0%} of input) | output {output:,}\n")

    try:
        routes = [*openrouter_routes(args.model), *other_hosts(args.model)]
    except (OSError, KeyError, ValueError) as error:
        sys.exit(f"Could not read OpenRouter's prices for {args.model}: {error}")
    priced = sorted(((new * i + cached * c + output * o) / 1e6, name, i, c, o, note) for name, i, c, o, note in routes)
    width = max(len(row[1]) for row in priced)
    print(f"{'cost':>10}  {'route':<{width}}  {'input':>7} {'cached':>7} {'output':>7}   (USD per million tokens)")
    for cost, name, i, c, o, note in priced:
        print(f"{'$' + format(cost, ',.2f'):>10}  {name:<{width}}  {i:>7.4g} {c:>7.4g} {o:>7.4g}   {note}".rstrip())
    print("\nAssumes every route caches as well as your logs show. A route that caches less costs more.")


if __name__ == "__main__":
    main()
