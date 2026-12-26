---
title: "Browser Use pricing"
description: "What Browser Use costs: the MIT library is free, Browser Use Cloud has no subscription and bills browser time, proxy traffic and model tokens. With a script for a month."
parent: "Alternatives and Comparisons"
nav_order: 39
---

# Browser Use pricing

The Browser Use library is free under the MIT license, and Browser Use Cloud has
no subscription: you top up from $5, browser time costs $0.06 an hour, proxy
traffic $5 a GB, and the model is billed per token, as
[the pricing page](https://browser-use.com/pricing) listed them on 26 December
2026.

Prices change often, and this vendor's model list changes even faster. Read the
page again before you rely on a number.

## Two things with one name

"Browser Use" is both an [open-source agent library](https://github.com/browser-use/browser-use)
and a paid hosted service. The library costs nothing. The service charges for
whatever it runs for you: the browser, the network and the model.

The catch is the default. Since version 1.0 the library, run as its quickstart
shows, uses the Browser Use model gateway and a Browser Use Cloud browser. So the
free library spends money out of the box, and you have to choose the local path
if you do not want it to.

## The cloud price list

| Item | Price |
|---|---|
| Subscription and concurrency fees | none |
| Free credit | $1 once, for a Google, GitHub, Microsoft or Apple sign-up |
| Top-up | from $5, never expires, 1 credit is $1 |
| Browser time | $0.06 an hour, billed per minute, 1 minute minimum |
| Proxy traffic through their home connections | $5 a GB |
| Traffic with their proxy off (your own proxy is an enterprise option) | $0.20 a GB |
| Model tokens | per model, per million tokens |

An email and password sign-up starts with no free credit. The page also says the
browsers include stealth features and captcha solving; that is the vendor's claim
about its service, and this page does not test it.

How many browsers you can run at once is bought with what you have paid in total,
not with a plan: 10 to start, 50 once you have paid $100, 250 at $1,000, 500 at
$5,000 and 1,000 at $25,000. Above that it is an enterprise contract.

## The model is usually the larger half

An agent reads the page and decides what to do, many times per task, so tokens
add up faster than browser minutes. The prices per million tokens differ by more
than an order of magnitude across the list:

| Model | Input | Cached input | Output |
|---|---|---|---|
| BU 4.0 | $1.80 | $0.09 | $9.00 |
| BU 4.0 Mini | $0.20 | $0.02 | $1.00 |
| GPT-6 Luna | $0.12 | $0.012 | $0.60 |
| Claude Sonnet 5.5 | $2.40 | $0.12 | $12.00 |
| Claude Opus 5.5 | $4.80 | $0.24 | $24.00 |

The default matters here. The page says BU 4.0 is the default for projects in the
US region created on or after 16 November 2026, while EU projects and older ones
default to GPT-6 Luna. For fresh input and for output, BU 4.0 costs fifteen times as much as Luna. If
you bring your own model key, the service charges the provider's cost plus 20%,
and that option does not apply to the BU 4.0 models.

The vendor's own figures: a median task of about $0.006 on its BU Ultrafast
model, and a typical task on GPT-6 Luna of about $0.03 to $0.05.

## Work out a month

The script below adds the three items. The token counts per task are an
assumption chosen for illustration, not a measurement: replace them with the
numbers from your own runs.

```python
# dollars per million tokens: fresh input, cached input, output
MODELS = {
    "BU 4.0": (1.80, 0.09, 9.00),
    "BU 4.0 Mini": (0.20, 0.02, 1.00),
    "GPT-6 Luna": (0.12, 0.012, 0.60),
}

def month(model, tasks, fresh, cached, out, minutes, proxy_gb):
    i, c, o = MODELS[model]
    llm = tasks * (fresh * i + cached * c + out * o) / 1_000_000
    browser = tasks * minutes / 60 * 0.06
    return llm + browser + proxy_gb * 5

for name in MODELS:
    total = month(name, 1000, 60_000, 240_000, 8_000, 3, 2)
    print(f"{name:12} ${total:,.2f}")
```

For 1,000 tasks of three minutes each, with 2 GB of proxy traffic, it prints:

```
BU 4.0       $214.60
BU 4.0 Mini  $37.80
GPT-6 Luna   $27.88
```

In all three rows the browser is $3 and the proxy $10. The rest is the model, and
it decides the bill: the same work costs about $15 in tokens on Luna and about
$200 on BU 4.0. A cheaper model that fails and retries can still cost more than a
dearer one that finishes, so compare cost per finished task, not per token.

## Running it without the cloud

The library can drive a Chromium on your machine with a model key of your own.
This is the local example from the project's README:

```python
from browser_use import Agent, Browser, ChatOpenAI

agent = Agent(
    'Find the number of stars of the browser-use repo',
    llm=ChatOpenAI('gpt-6-luna'),
    browser=Browser('chromium'),
)
print(agent.run_sync().final_result())
```

No browser hour is billed, and you pay your model provider directly. The
project's `MIGRATING.md` also shows pointing `ChatOpenAI` at a local Ollama
server, which removes the token bill too, at the price of running the model
yourself. What you give up
is the hosted side: somebody else's machines, their proxy network and their
captcha handling.

## The part that is easy to miss

- **Failed tasks cost money.** A run that loops on a page it cannot read is
  billed for every token and every minute.
- **The minimum is one minute.** Many very short sessions cost more than their
  seconds suggest.
- **Model names move.** The list on the page had over twenty entries when read,
  so pin the model in your code instead of taking the default.

For a different shape of bill, [Browserbase pricing](browserbase-pricing.md)
sells plans with included hours. If what you want is an agent on your own
computer, [invisible_playwright_mcp](https://github.com/oss-invisible/playwright_mcp)
is an MCP server that drives a patched Firefox locally and leaves the model to
your client: there is no browser meter, and no promise that a given site lets you
in.

## Conclusion

The library is free and the cloud is pay as you go, with no monthly fee. Before
estimating anything, fix the model: it moves the total far more than browser
time does. Then measure twenty real tasks and multiply.

## Short answers to the questions that lead here

**Is Browser Use free?** The library is, under the MIT license. Its default
configuration uses the paid cloud, and the local path needs your own model.

**Does Browser Use have a monthly subscription?** No. The pricing page says there
is no subscription and no concurrency fee; you top up credit.

**How much is a browser hour?** $0.06, billed per minute with a one-minute
minimum, as read on 26 December 2026.

**Is there free credit?** $1, once, for sign-ups through Google, GitHub,
Microsoft or Apple.

**How much does one task cost?** The vendor gives about $0.03 to $0.05 for a
typical task on GPT-6 Luna. Yours depends on the model and on how long the task
is.

## Sources

All retrieved 2026-12-26.

- [Browser Use pricing](https://browser-use.com/pricing), for every price,
  concurrency tier, model rate and task estimate.
- [browser-use/browser-use](https://github.com/browser-use/browser-use), for the
  license, the default configuration and the local example.
- [MIGRATING.md](https://github.com/browser-use/browser-use/blob/main/MIGRATING.md),
  for the local Ollama line.

**See also:**
[Browserbase pricing](browserbase-pricing.md) for a plan-based bill,
[browser-use alternatives](browser-use-alternatives.md) for other agents,
[browser-use on GitHub](browser-use-github.md) for what the library is, and
[AI browser agents vs traditional scraping](ai-browser-agents-vs-traditional-scraping.md)
for when a script is cheaper than a model.

---

*Written while maintaining [invisible_playwright_mcp](https://github.com/oss-invisible/playwright_mcp),
a local browser agent that competes with part of what is priced on this page.*
