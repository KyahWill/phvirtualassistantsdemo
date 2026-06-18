---
name: project-billing
description: Billing page for VA subscriptions — plans, payment, and what's unlocked
metadata:
  type: project
---

VA-only subscription model. Business Owners browse for free; VAs must subscribe to have their profiles visible to BOs.

**Why:** Profile visibility is the core value prop — it's the subscription gate.

**Plans:** Basic ($9.99/mo), Pro ($19.99/mo, most popular), Elite ($29.99/mo). Annual billing saves ~20%.

**Features unlocked by any paid plan:** profile visibility to BOs, AI resume builder. Pro adds AI profile optimizer + cover letter generator. Elite adds all of Pro + priority listing.

**Payment processor:** PayPal (user has their own subscribe button code — placeholder comments mark where to paste in `/static/routes/billing/page.html`).

**Route:** `/billing` → `static/routes/billing/index.html` + `page.html`. VA-only page; no BO billing view.

**How to apply:** When touching subscription gating, profile visibility logic, or AI feature access, remember only subscribed VAs are discoverable.
