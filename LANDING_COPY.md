# Landing copy

This is the copy used on the live landing page ([`frontend/src/pages/LandingPage.tsx`](frontend/src/pages/LandingPage.tsx)).

## Hero

**Headline (9 words):** Find out what your LLM API bill should be.

**Subheadline (21 words):** Describe your workload. See which cheaper models meet your quality bar, what caching and batching would save, and every price's source.

**Eyebrow:** Free LLM API cost audit · no signup

**Reassurance line under the buttons:** Takes about two minutes. Results appear before we ask for anything.

## Primary CTA

**Audit my LLM spend**

Secondary CTA: **Try an example**. It loads the brief's own scenario (a GPT-4o support bot plus a nightly ticket-tagging job), so a visitor arriving from a tweet can see a real result without typing anything.

Why these words: the visitor's job is "audit my bill", and "LLM spend" matches what they'd type into search. "Free" and "no signup" are in the eyebrow, not the button, so the button stays short.

## Social proof (mocked)

> **Mocked placeholder: illustrative quotes, not real customers.** The page shows this label in amber above the quotes.

- "We were sending every ticket-tagging call to our chat model. Moving it to a small model on batch cut that line by over 90%." (Mock: CTO, Series A support-automation startup)
- "I liked that it told us our coding agent should stay where it was, and showed why." (Mock: Staff engineer, developer-tools company)

These will be replaced with real quotes, with permission, once real users have tried the tool. The 90% figure matches what the engine actually calculates for the brief's ticket-tagging example (GPT-4o → GPT-6 Luna on batch: $440 → $9 a month).

## FAQ

**Is my data stored?**
Your draft stays in your own browser. When you calculate, the workload and its results are saved under a random link so the report can be shared; that record has no name or email, only a salted hash of your IP address for rate limiting. If you enter your email (to get the report, a call or price alerts), it's stored separately with any company, role and spend band you add, and never appears on the public page. Text in the plain-English box is sent to Groq to fill in the form and is not stored by us.

**How accurate is this?**
The arithmetic is exact for the numbers you enter, using list prices read from each provider's official page on 16 Dec 2026. Your real bill will differ by as much as your averages and traffic patterns do. Assumptions (cache hit rate, routing share) are shown on every report.

**Do you use AI to calculate my savings?**
No. Costs and recommendations come from deterministic code you can read on GitHub. An LLM is only used, optionally, to turn a plain-English description into form fields you review first.

**Why should I trust the model recommendations?**
A model is only suggested if a public benchmark (Artificial Analysis, Arena) places it at or above the quality you asked for on your task type. Models without evidence are never recommended.

**What is Meterline?**
Meterline (fictional, for this assignment) sells committed-use LLM capacity and runs a routing gateway. Reports show what a 20% committed-capacity discount would add, separately from the savings you can capture yourself.

> The "Is my data stored?" answer was updated on 18 Dec 2026 when report saving and lead capture shipped. It matches the `reports` and `leads` tables described in ARCHITECTURE.md.
