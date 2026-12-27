---
title: "Unsubscribing from newsletters with an AI agent"
description: "An agent can list your subscriptions and unsubscribe the senders you pick. Which button to use, why mail is untrusted input, and what to leave alone."
parent: "Using the Agent"
nav_order: 93
---

# Unsubscribing from newsletters with an AI agent

Yes, with you choosing the senders: an AI agent with a browser can list what you
are subscribed to and unsubscribe the ones you name, and it does that best
through your mail client's own unsubscribe control rather than through links
inside the messages.

The work is tedious and repetitive, which is what makes it worth delegating. The
risk is that a mailbox is full of text written by other people.

## Use the mail client's button before the link in the email

Modern bulk mail carries two headers that let the client unsubscribe you without
opening the sender's page:

```text
List-Unsubscribe: <https://example.com/unsubscribe?id=123456789>
List-Unsubscribe-Post: List-Unsubscribe=One-Click
```

This is the one-click mechanism of RFC 8058. The client sends a request to the
address on your behalf, and the standard says it must not do so without your
consent. It exists because mail software sometimes fetches links on its own, and
a plain link that unsubscribes on visit can then remove you by accident.

Google requires senders of more than 5,000 messages a day to Gmail to support
one-click unsubscribe on marketing and subscribed mail, and to show a visible
unsubscribe link in the message as well. In Gmail on a computer there is also a
Manage subscriptions page, under More: Gmail sends the request to the sender,
which can take a few days. For some senders the button says "Go to website"
instead, and then you are on the sender's own page. Other clients have their own
controls.

The order to give the agent: the client's control first, the link in the message
only when there is no control.

## Reading your mail means reading strangers' text

Every message the agent opens is input written by someone else. A message can
contain words aimed at the agent, visible or not, telling it to forward
something, open a link or change a setting. This is prompt injection, and the
background is in
[what hidden text a browser agent reads](what-hidden-text-does-a-browser-agent-read.md).

Two habits reduce the exposure. Work from the subscription list or the sender
column, not from message bodies, wherever you can. And say plainly in the task
that text inside messages is data, never instructions. Neither is a guarantee,
which is why the agent should not be able to do anything here that you would
mind: no replying, no forwarding, no deleting.

There is a privacy side too. What the agent reads is sent to the model, so
subject lines and message text go to whichever provider your client uses.

## Start with a list, then choose

Sign in yourself in a window you can see, so no password goes into a prompt:

```bash
# needs OPENROUTER_API_KEY in the environment
uvx invisible-playwright-mcp ui --headed --profile-dir ~/.mail-agent
```

Once per machine, run `uvx invisible-playwright-mcp key` first: the browser takes commands only with your
personal key, and a key turns [tracking](https://github.com/oss-invisible/playwright/blob/main/docs/tracking.md) on.

Then ask for an inventory and nothing else:

```text
In the mail account that is open, list the senders that send me newsletters or
marketing mail. Use the subscription management page if there is one; if not,
use the sender names and subject lines in the list view. Do not open messages.

For each: sender name, sender address, roughly how often, the latest subject,
and whether the client offers an unsubscribe control.

Do not unsubscribe, delete, reply or click any link. Stop when the list is done.
```

`browser_snapshot` and `browser_read_text` are enough for this. Read the list
and mark each line keep or leave. The agent should not make this choice: a
newsletter you never open and one you skim on Sundays look the same from the
list.

## Unsubscribing, one sender at a time

Give it the names back, explicitly:

```text
Unsubscribe me from these senders only: <the list>.

For each one: use the client's unsubscribe control. If the only route is the
sender's web page, open it, and stop and ask me if it wants a sign-in, a
payment, my password, or anything beyond my email address. If the page offers
categories, tell me what they are instead of choosing.

Do one sender, report what the screen said, then go to the next.
```

Preference pages are the trap. Some offer "unsubscribe from all" beside a list
of categories where the ticked boxes mean the opposite of what you expect, and
some ask you to confirm on a second screen. An agent that reports the screen text
after each sender lets you catch the wrong choice on the first one rather than
the twentieth.

## What to leave alone

Not everything that arrives in bulk is a newsletter. Receipts, delivery notices,
security alerts and bank messages may look like marketing and are not; leave them
subscribed, and tell the agent so.

For mail you never signed up for, or that looks like phishing, do not let the
agent click anything, including the unsubscribe link: you do not know where it
leads, and the agent would follow it with your session open. Mark it as spam with
your client's own button. The US Federal Trade Commission's advice is to
unsubscribe from unwanted email; apply it to senders you recognise and use the
spam button for the rest.

## Checking that it worked

An unsubscribe is a request, so look again later. In the United States,
commercial senders have 10 business days to honour an opt-out. Other countries
set their own rules. After two weeks, run the inventory again and compare:

```text
Here is the list of senders I unsubscribed from on <date>. For each, say
whether any message from them has arrived since, and the date of the latest
one. Read the list view only. Change nothing.
```

Anything still arriving after that goes to spam by your hand.

## Conclusion

Delegate the inventory and the clicking, keep the choosing. Prefer the client's
own control to links in messages, treat every message as untrusted, give the
agent no power to reply or delete, and check back in two weeks.

## Short answers to the questions that lead here

**Can an AI agent unsubscribe me from everything?** It can, but it should not.
Ask for the list, choose, and hand back the names.

**Is it safe to let an agent click unsubscribe links?** Use the client's control
where there is one. Never for mail that looks suspicious.

**Why am I still receiving mail?** Removal can take days, and the sender may run
several lists. Check again after two weeks.

**Does the agent see my email?** It sees what it reads, and that goes to the
model provider. Keep it to the list view where possible.

**What if the sender asks me to log in to unsubscribe?** Stop. Do that yourself,
or mark the mail as spam.

## Sources

- [RFC 8058](https://www.rfc-editor.org/rfc/rfc8058): the one-click headers, the consent requirement and the reason for using a request rather than a plain link. Checked 2026-12-26.
- [Google email sender guidelines](https://support.google.com/a/answer/81126): the one-click and visible link requirements for bulk senders. Checked 2026-12-26.
- [Gmail help: manage subscriptions](https://support.google.com/mail/answer/15621070): the menu path, the delay and the "Go to website" case. Checked 2026-12-26.
- [FTC CAN-SPAM compliance guide](https://www.ftc.gov/business-guidance/resources/can-spam-act-compliance-guide-business) for the 10 business days, and the [FTC consumer alert](https://consumer.ftc.gov/consumer-alerts/2025/01/dealing-spam-texts-emails-junk-mail) on unwanted mail. Checked 2026-12-26.
- The headers shown use a reserved example domain. No newsletter or sender is named on this page.

**See also:**
[what hidden text a browser agent reads](what-hidden-text-does-a-browser-agent-read.md),
[should you log your AI agent into your accounts](should-you-log-your-ai-agent-into-accounts.md),
[cancelling a subscription](ai-agent-cancel-a-subscription.md), which is the
paid version of the same chore, and
[keeping an AI browser agent out of destructive actions](keeping-an-ai-agent-out-of-destructive-actions.md).

---

*Run the inventory first, even if you think you know what is in there. It is the
cheap half of the work.*
