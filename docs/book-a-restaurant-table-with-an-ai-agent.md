---
title: "Booking a restaurant table with an AI agent"
description: "An agent can check availability and fill in the booking form. Why the platform's terms come first, what to tell it, and why the confirm button stays yours."
parent: "Using the Agent"
nav_order: 94
---

# Booking a restaurant table with an AI agent

Yes, for finding a table and filling in the form, where the site's terms allow
automated tools, and you confirm the booking yourself: a reservation commits you
to turning up, sometimes with a card held against it.

The first condition is the one people skip, so it comes first here.

## Read the platform's terms before you point an agent at it

Many restaurants do not take bookings themselves. They use a reservation
platform, and the platform has its own rules. One large one, SevenRooms, says in
its terms (updated 17 April 2026) that users may not "use any robot, spider,
scraper, or other automated means to access or scrape the Service", with an
exception for search engines indexing the site. Reading a page is access, so
that covers an agent that only looks.

Others word it differently and some say nothing. Find the terms link at the foot
of the booking page and read the part on automated use. Where it says no, that
settles it: book with your own hands, or call. An agent can still help from
outside the platform, by reading the restaurant's own site for hours and the
phone number, or by drafting what you will say.

Where the restaurant's own page takes the booking and nothing forbids it, the
rest of this page applies.

## Give it the constraints, not just the date

A booking request with only a date gets the first slot the page shows. State
what matters and what may bend:

```text
Restaurant: <name>, booking page: <address>.

Party: 4. Date: Friday 8 January. Time: 20:00, anything from 19:30 to 20:30 is
fine. Indoors. One person cannot eat gluten: note it if the form has a field.

First, read me the booking page's rules: deposit or card hold, cancellation
deadline, no-show fee, maximum time at the table.

Then fill in the form as far as the last step. Do not press the button that
confirms. If a card is asked for, stop before that field and tell me.
```

Writing the date with its weekday catches an easy mistake in any booking: a
calendar widget that moved to the next month while the agent was not looking. Have it repeat the selected date back from the page, not from your
message.

## Looking without holding

Checking availability is harmless. Holding it is not. Tell the agent not to book
a second table as a backup, and not to start a booking it will abandon if the
page reserves the slot while you decide. An unused reservation is an empty table
for the restaurant.

The same goes for polling. If the night you want is full, asking once a day is
reasonable and asking every minute is not, and the platform's terms may forbid
any of it. Many booking pages offer a waitlist. That is the designed route, and
it needs no agent.

When the page shows several times, ask for all of them in one reply:

```text
List every time available for 4 people on Friday 8 January between 19:00 and
21:30, exactly as the page shows them. Select nothing.
```

Use `browser_snapshot` for the slot buttons; `browser_read_text` for the rules
text around them.

## Where you take over

Run the browser where you can see it:

```bash
# needs OPENROUTER_API_KEY in the environment
uvx invisible-playwright-mcp ui --headed --profile-dir ~/.table-agent
```

Once per machine, run `uvx invisible-playwright-mcp key` first: the browser takes commands only with your
personal key, and a key turns [tracking](https://github.com/oss-invisible/playwright/blob/main/docs/tracking.md) on.

With a visible window you finish the booking yourself. Type the card number there
and nowhere else, and do not ask the agent to look at the page again while the
number is in it: the page reads mask password fields, not an ordinary card
number field, and what the agent reads goes to the model provider. Give the form only what it asks for.

The confirm button is yours for the same reason any commitment is, and the
general form of that rule is
[keeping an AI browser agent out of destructive actions](keeping-an-ai-agent-out-of-destructive-actions.md).
Say it as a stop, not as a preference.

## What the confirmation should say

Ask for a fixed summary at the stop, before you type anything into the page
yourself, so you compare rather than skim:

```text
Restaurant and address:
Date (with weekday), time, party size:
Name the booking is under:
Card hold or deposit:        amount, or none
Cancel without charge until: date and time
No-show fee:                 amount per person, or none
Button on screen:            "<exact label>"
Not stated on the page:
```

The venue's rules decide what you owe. SevenRooms' terms, for instance, leave
"the final determination of a no-show" to the venue at its sole discretion, and
require at least 30 minutes' notice to cancel where the venue has published no
policy of its own. So the line to read most carefully is the cancellation
deadline, and the thing to keep is the confirmation email.

## When a phone call is the right answer

Large parties, a private room, a serious allergy, a birthday cake, or a full
night with a possible cancellation: these go better on the phone, where someone
can say yes to an exception a form cannot express. The agent's useful output then
is three lines to read aloud and the opening hours, so you do not call during
service.

An agent that places calls or chats with staff on your behalf is a different
thing from one that fills in a form, and this page does not cover it.

## Conclusion

Check the terms, give the constraints, require the rules read back, stop before
the card and the confirm button. Where a platform forbids automation, book the
table yourself. It is a small chore next to losing an account.

## Short answers to the questions that lead here

**Can an AI agent make a dinner reservation for me?** It can prepare one where
the site allows automated tools. You confirm it.

**Do restaurant booking sites allow agents?** Some forbid automated access
outright. Read the terms of the one you are on.

**Should it enter my card details?** No. Type them yourself in the visible
window.

**Can it watch for a cancellation?** Only where the terms allow it, and rarely.
Prefer the site's waitlist.

**Why did it book the wrong day?** Look at the calendar widget first. Require the
selected date and weekday to be read back from the page.

## Sources

- [SevenRooms terms of service](https://sevenrooms.com/en/terms-of-service/), last updated 17 April 2026: the ban on automated access, the venue's decision on no-shows and the 30 minute default. Checked 2026-12-26. It is one platform's wording and says nothing about the terms of others.
- Booking rules such as deposits and cancellation windows are set by each venue; read them on the page you are using.
- The restaurant, date and party in the examples are made up.

**See also:**
[cancelling a subscription with an AI agent](ai-agent-cancel-a-subscription.md),
[filling out forms with an AI agent](ai-agent-fill-out-forms.md),
[appointment bots explained](appointment-bots-explained.md), on where
availability watching goes wrong, and
[giving an AI browser agent a stopping condition](giving-an-ai-agent-a-stopping-condition.md).

---

*Read the terms before the booking page. They decide whether the rest of this
applies.*
