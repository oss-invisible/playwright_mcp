---
title: "Starting an online return with an AI agent"
description: "An agent can find the order, read the return rules and fill in the form. Where it must stop, which of three kinds of return you are filing, and what to keep."
parent: "Using the Agent"
nav_order: 92
---

# Starting an online return with an AI agent

Yes, as far as the last screen: an AI agent with a browser can find the order,
read the return rules and fill in the form, and you should be the one who
presses the button that submits it. Submitting is the step that commits you, so
it stays with a person.

The rest of the page is how to set that up so the agent stops in the right place.

## Three different things are called a return

Shops put them behind the same link, and they are not the same thing. Say which
one you mean, or the agent will take whichever the page offers first.

- **Withdrawal, or changing your mind.** In the EU, goods bought online can
  usually be sent back within 14 days of delivery without giving a reason, and
  the cost of sending them back is normally yours unless the seller offers to
  pay it or did not tell you that you would. There are exceptions, among them
  perishable and personalised goods, sealed items you have opened, tickets for
  dated events, and digital content once you have started it.
- **A faulty item.** Different route, different money: the cost of returning a
  defective product is the responsibility of the seller.
- **The shop's own return policy.** Often longer than the legal period, with its
  own conditions on packaging, tags and refunds as credit.

Outside the EU the rules differ, and inside it national law implements them, so
check the version that applies to you. The agent can read the shop's policy and
quote it. It cannot be trusted to decide which legal route is yours.

## What the agent can do before anything is submitted

Most of a return is clerical: finding the order in the account, matching the item
to the order line, locating the return link that moves every redesign, reading a
policy page, and typing the same reason into a form. An agent does all of that,
using the same clicks and typing a person would.

It can also attach a photo of a damaged item, with one limit worth knowing.
Uploads are off unless you list a folder in `INVISIBLE_MCP_UPLOAD_DIRS`, and the
agent can then attach files from that folder only. Put the photos there and
nothing else; [uploading a file](uploading-a-file-with-an-ai-agent.md) has the
details.

One thing it cannot do is save a file. There is no download tool, so a return
label, a QR code or a confirmation PDF stays in the browser window for you to
print or save.

## A task that works

Give it the order, the reason, and the stopping point in the same message:

```text
I want to send back one item from order 48213 on the shop account that is
already logged in.

Item: the blue jacket, size M. Reason: it does not fit (change of mind, not a
fault).

1. Open the order and confirm the item, price and delivery date.
2. Read the shop's return policy and quote the sentences about the deadline,
   who pays return shipping, and how the refund is paid.
3. Fill in the return form. Choose the reason that matches mine exactly; if no
   option matches, stop and ask me.
4. Do not press any button that submits, confirms or generates a label. Stop on
   that screen, take a screenshot, and tell me what the button says and what
   the page says will happen.
```

The fourth step is the one that matters. Without it the agent treats "return
this item" as a job that ends when the page says thank you.

## Signing in, and the draft you get back

Sign in yourself, in a window you can see, so that your password never goes into
a prompt and from there to the model provider:

```bash
# needs OPENROUTER_API_KEY in the environment
uvx invisible-playwright-mcp ui --headed --profile-dir ~/.returns-agent
```

Once per machine, run `uvx invisible-playwright-mcp key` first: the browser takes commands only with your
personal key, and a key turns [tracking](https://github.com/oss-invisible/playwright/blob/main/docs/tracking.md) on.

Ask the agent to open the shop's sign-in page, type your password there, and then
send the task. The profile directory keeps the session for the next time. The
reasons to be careful about which accounts you do this with are in
[should you log your AI agent into your accounts](should-you-log-your-ai-agent-into-accounts.md).
The page text the agent reads is sent to the model too, so an order page with your
address on it goes with it.

Ask for the draft in a fixed shape, which makes it quick to check:

```text
Order:            48213, delivered <date>
Item:             name, variant, price paid
Route:            change of mind / faulty / shop policy
Deadline:         <date>, counted from <what>
Return shipping:  who pays, how much
Refund to:        original payment / credit / unknown
Button on screen: "<exact label>"
Unclear:          anything the page did not say
```

"Unknown" is an allowed answer. An agent that has to fill every line will invent
one.

## Where it has to stop

Since 19 June 2026, EU rules require a seller whose contracts are concluded
through an online interface to offer a withdrawal function, labelled "withdraw
from contract here" or with an equivalent wording, available for the whole
withdrawal period. The statement is then sent with a second step, a confirmation
button labelled "confirm withdrawal". The seller has to acknowledge receipt on a
durable medium, with the date and time.

That design is convenient for an agent setup, because the line is visible. The
first button opens the form and the agent may press it. The second one sends
your decision, and that one is yours. Elsewhere the labels differ, so give the
rule by what a button does, not by what it is called: anything that submits,
confirms, cancels a line or prints a label is a stop.

Use `browser_snapshot` to see which buttons are on the screen before anything is
pressed, and keep the general pattern from
[keeping an AI browser agent out of destructive actions](keeping-an-ai-agent-out-of-destructive-actions.md):
the agent proposes, you act.

## The deadlines that start when you press it

Pressing submit is not the end. Under the EU rules the goods must be sent back
within 14 days of the day you told the seller, and you bear the direct cost of
that unless the seller agreed to pay or did not inform you. The seller has to
refund within 14 days of being informed, but for goods may hold the money back
until the parcel arrives or you show proof that you sent it.

So keep three things: the acknowledgement, the carrier's receipt and the date you
handed the parcel over. A task run a week later can read the account page and
report whether the refund shows, which is ordinary
[order status checking](check-an-order-status-with-an-ai-agent.md) with one more
field. Keep that task read only; chasing a late refund is a message you send.

## Conclusion

Let the agent do the finding, the reading and the typing, and keep the
submission. Name the route you mean, require the policy sentences quoted rather
than summarised, sign in yourself, and accept "unclear" as an answer. The last
screen is quick work when the draft already tells you what the button does.

## Short answers to the questions that lead here

**Can an AI agent return an item for me?** It can prepare the whole return and
should stop before the button that submits it.

**Do I have to give a reason for an online return?** In the EU, not for a
withdrawal within the period. A shop's own policy or a fault claim may ask for
one.

**Who pays to send it back?** For a change of mind in the EU, normally you,
unless the seller offers to pay or failed to tell you. For a defective product,
the seller.

**Can it download the return label?** No. It has no download tool, so you print
or save the label from the window.

**Is it safe to give the agent my password?** Do not. Type it yourself in a
visible window and let the profile keep the session.

## Sources

- [Your Europe: returns and withdrawals](https://europa.eu/youreurope/citizens/consumers/shopping/returns/index_en.htm), the EU's plain-language page: the 14 days, who pays for return shipping, faulty goods and the exceptions. Checked 2026-12-26.
- [Directive (EU) 2023/2673](https://eur-lex.europa.eu/eli/dir/2023/2673/oj), Article 11a: the withdrawal function, its two labels, the acknowledgement, and application from 19 June 2026. Checked 2026-12-26.
- [Directive 2011/83/EU, Article 13](https://www.legislation.gov.uk/eudr/2011/83/article/13) and [Article 14](https://www.legislation.gov.uk/eudr/2011/83/article/14), as adopted: the two 14-day periods, the seller's right to wait for the goods, and the cost of sending them back. Checked 2026-12-26.
- Tool behaviour (uploads off unless `INVISIBLE_MCP_UPLOAD_DIRS` is set, no download tool) is from the server's own source. No retailer is named on this page. Order number and item in the example are made up.

**See also:**
[checking order and delivery status](check-an-order-status-with-an-ai-agent.md),
[filling out forms with an AI agent](ai-agent-fill-out-forms.md),
[cancelling a subscription](ai-agent-cancel-a-subscription.md), where the same
rule about the last click applies, and
[giving an AI browser agent a stopping condition](giving-an-ai-agent-a-stopping-condition.md).

---

*Ask for the sentences from the policy, not a summary of it. The summary is
where the deadline gets lost.*
