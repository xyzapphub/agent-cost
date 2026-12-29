# agent-cost

What would your coding agent's real token usage cost on every host of GLM-5.4, or any other open model?

`agent-cost` reads the token counts in Claude Code's local logs and prices them on every OpenRouter route of a model, cheapest first.

```bash
python3 agent_cost.py z-ai/glm-5.4 --days 7
```

```text
new input 165,800 | cached input 1,403,200 (89% of input) | output 106,298

      cost  route                    input  cached  output   (USD per million tokens)
     $0.53  duoduorouter.com           0.7    0.13     2.2   run by the author of this tool, checked 2026-12-29
     $0.59  thinkingmachines/fp4      0.24    0.24       2
     $0.67  inference-net/fp4          0.9    0.19     2.4
     $0.79  pearl-research/fp8        1.08    0.18     3.4
     ...
     $1.06  z-ai/fp8                   1.4    0.26     4.4
     $1.90  morph/fast                 2.8    0.36     8.8
```

Python 3.9 or later. No packages to install.

## Why

Most price tables rank hosts by input and output price. A coding agent sends the whole conversation again at every step, so most of its input is **cached**. In the three Claude Code tasks above, 89% was. The cached price often decides the bill, and many tables leave it out.

## Options

| Option | What it does |
| --- | --- |
| `model` | OpenRouter model ID, such as `z-ai/glm-5.4` or `moonshotai/kimi-k3.1-pro` |
| `--days 30` | How far back to read the logs. The default is 7. |
| `--logs FOLDER` | Another log folder. The default is `~/.claude/projects`. |
| `--tokens NEW CACHED OUTPUT` | Use your own counts, for example from another tool |

## Privacy

Your logs stay on your computer. The tool adds up the token counts and does not print or send anything else from them. Its only request is for OpenRouter's public price list.

## Limits

- It assumes that every route caches as well as your logs show. A route that caches less costs more.
- Another model may need more or fewer tokens for the same work.
- It compares prices, not quality or speed.
- OpenRouter's fee for buying credits is not included.

## Who made this

We run [DuoDuoRouter](https://duoduorouter.com/?utm_source=github&utm_medium=readme&utm_campaign=agent-cost), a pay-as-you-go API for open models, so we have an interest in the result. Our prices are in [`hosts.json`](hosts.json), marked as ours. We are not the cheapest for every model: try `z-ai/glm-5.3`. To add another host, send a pull request with a link to its public price page.

## Also here: do cheap routes serve the real model?

[`data/deepseek-v4.1-flash-1214_2026-12-25.csv`](data/deepseek-v4.1-flash-1214_2026-12-25.csv) has the results for 70 OpenRouter routes of DeepSeek V4.1 Flash 1214, compared with DeepSeek's own API on December 25, 2026. Of 68 with usable data, 4 answered measurably differently. That does not say why. [Method and limits](https://duoduorouter.com/guides/deepseek-v4-1-flash-providers-tested?utm_source=github&utm_medium=readme&utm_campaign=agent-cost).

## Tests

```bash
python3 -m unittest discover -s tests
```

MIT license.
