---
title: "Browserbase pricing"
description: "What Browserbase costs, plan by plan: Free, Developer at $20, Startup at $99 and Scale, plus the browser-hour, proxy and fetch charges on top, with a script for your own bill."
parent: "Alternatives and Comparisons"
nav_order: 38
---

# Browserbase pricing

Browserbase costs nothing on its Free plan, $20 a month on Developer, $99 a
month on Startup and a custom amount on Scale, and on the paid plans you also pay
for what you use beyond the included browser hours, proxy traffic and calls, as
[its pricing page](https://www.browserbase.com/pricing) listed them on 26
December 2026.

Prices of hosted services change often. Treat every number here as dated, and
read the pricing page again before you commit money to a plan.

## The four plans

| | Free | Developer | Startup | Scale |
|---|---|---|---|---|
| Price a month | $0 | $20 | $99 | custom |
| Browsers at once | 3 | 25 | 100 | 250 or more |
| Browser hours included | 1 | 100 | 500 | 500 or more |
| Extra browser hour | none listed | $0.12 | $0.10 | usage based |
| Proxy traffic included | none listed | 1 GB | 5 GB | 5 GB or more |
| Agent runs included | 3 | 15 | 50 | custom |
| Data retention | 7 days | 7 days | 30 days | 30 days or more |

The Free plan also caps a session at 15 minutes and does not include captcha
solving. The paid plans list automatic captcha solving and what Browserbase calls
Verified browser features, at a basic level on Developer and Startup and an
advanced one on Scale. Those are the company's claims about its own service, and
this page does not test them.

Scale is where the enterprise paperwork lives: the page lists HIPAA, a data
processing agreement and single sign-on there.

## What a browser hour really buys

On Developer and Startup, browser time is metered by the millisecond. A task that
keeps a browser open for two minutes costs two minutes, not a rounded-up hour. At
$0.12 an hour that is $0.004 for each two-minute task beyond the included hours.

Browserbase gives its own rule of thumb on the page: "A typical web scrape runs
in under 2 minutes. 100 hours is roughly 3,000 page-level tasks." That holds for
a scripted scrape. An agent that asks a model what to do before every click keeps
the browser open while the model thinks, so its sessions can run much longer.

The number worth having is your own median session length. Run your real task
twenty times, take the middle value, multiply by your monthly volume, and use
that as the browser hours in the estimate below.

## What is billed on top

- **Proxy traffic** beyond the included gigabytes costs $12 a GB on Developer
  and $10 a GB on Startup.
- **Bigger browsers** have their own hourly rate: $0.24 for Large and $0.48 for
  X-Large on Developer, $0.20 and $0.40 on Startup.
- **Search calls**: 1,000 are included on both paid plans, then $5 per 1,000 with
  the default provider, with other providers listed at other prices.
- **Fetch calls**: Developer includes 1,000 and then charges $1 per 1,000;
  Startup includes 10,000 and then charges $0.50 per 1,000. Proxies or structured
  extraction raise the price of a fetch.
- **Agent runs** beyond the included 15 or 50 are paid per token through the
  company's model gateway, at what the page calls market price.

There is also a way in without a plan: the page describes sessions that an agent
can create and pay for per use, with no account and no API key, at $0.12 a
browser hour through the x402 or MPP payment protocols.

## Estimate your own bill

This script reproduces the two paid plans for browser hours and proxy traffic,
the two items that usually decide the total. It leaves out search, fetch, agent
runs and larger browser sizes.

```python
PLANS = {
    "Developer": {"base": 20, "hours": 100, "hour": 0.12, "gb": 1, "per_gb": 12},
    "Startup": {"base": 99, "hours": 500, "hour": 0.10, "gb": 5, "per_gb": 10},
}

def monthly(plan, browser_hours, proxy_gb):
    p = PLANS[plan]
    extra_hours = max(0, browser_hours - p["hours"])
    extra_gb = max(0, proxy_gb - p["gb"])
    return p["base"] + extra_hours * p["hour"] + extra_gb * p["per_gb"]

for hours, gb in [(20, 0), (300, 1), (1000, 1), (500, 20)]:
    print(hours, gb, {n: round(monthly(n, hours, gb)) for n in PLANS})
```

It prints:

```
20 0 {'Developer': 20, 'Startup': 99}
300 1 {'Developer': 44, 'Startup': 99}
1000 1 {'Developer': 128, 'Startup': 149}
500 20 {'Developer': 296, 'Startup': 249}
```

Two things follow from the arithmetic, and neither is obvious from the plan
cards. With 1 GB of proxy traffic or less, Developer stays cheaper than Startup
until about 2,050 browser hours a month, so the reason to move to Startup is more
likely the limit of 25 browsers at once, or the 7-day retention, than the price
of an hour.

Proxy traffic changes the picture. At 500 hours a month, Startup is cheaper once
you pass about 4 GB. At 100 hours, it only wins above about 20 GB. Estimate your
gigabytes before you pick a plan: pages with video or large images use them fast.

## The open-source part costs nothing

Browserbase maintains [Stagehand](https://github.com/browserbase/stagehand), an
MIT-licensed library for driving a browser with a model. The library has no fee,
and it can drive a browser on your own machine. What the monthly plan buys is the
hosted side: browsers somebody else runs, more of them at once, and the proxy and
captcha features listed above. The model you call is billed either way.

## When the bill is worth it

A hosted browser earns its price when you need many browsers at the same time,
when the browser lives inside a product or a continuous integration job with no
machine of yours behind it, or when you would rather pay than keep servers up.

It is harder to justify for one person on one computer. A browser that runs
locally has no meter per hour. [invisible_playwright_mcp](https://github.com/oss-invisible/playwright_mcp),
for instance, is an MCP server that drives a patched Firefox on your own machine
and hosts nothing: you pay for the model your client uses, and for a proxy if you
want one. It does not give you a fleet, and it does not promise that a given site
will let you in.

## Conclusion

Budget for the plan plus the meter. The Free plan is enough to try the service,
Developer at $20 covers 100 browser hours, and Startup at $99 is mostly a step up
in concurrency and retention. Proxy gigabytes are the line that can overtake the
subscription, so measure them early.

## Short answers to the questions that lead here

**Is Browserbase free?** It has a Free plan with 3 browsers at once, 1 browser
hour and a 15-minute session limit, as read on 26 December 2026.

**How much is a browser hour on Browserbase?** Beyond the included hours, $0.12
on Developer and $0.10 on Startup for the regular browser size. Larger sizes cost
two or four times as much.

**What is the cheapest paid plan?** Developer, at $20 a month.

**Does Browserbase charge for proxies?** Yes, beyond the included traffic: $12 a
GB on Developer and $10 a GB on Startup.

**Do I need a subscription to create one session?** The pricing page describes a
pay-per-use route for agents with no account, at $0.12 a browser hour.

## Sources

All retrieved 2026-12-26.

- [Browserbase pricing](https://www.browserbase.com/pricing), for the plans,
  included amounts, overage rates and the quoted rule of thumb.
- [browserbase/stagehand](https://github.com/browserbase/stagehand), for the
  library and its license.

**See also:**
[Browserbase alternatives](browserbase-alternatives.md) for other places to run
browsers,
[cloud browser infrastructure for AI agents](cloud-browser-infrastructure-for-ai-agents.md)
for what this category is,
[Browser Use pricing](browser-use-pricing.md) for a pay-as-you-go comparison, and
[browser-use alternatives](browser-use-alternatives.md) for the agent layer.

---

*Written while maintaining [invisible_playwright_mcp](https://github.com/oss-invisible/playwright_mcp),
which runs a browser on your own machine and so competes with part of what is
priced on this page.*
