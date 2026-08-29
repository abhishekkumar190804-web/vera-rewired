# Vera Rewired — magicpin Merchant AI Assistant (Challenge Submission)

## Approach

A **deterministic, rule-based composer** that dispatches on `trigger.kind` and
builds each message from the four contexts (category, merchant, trigger,
customer) following the case-study quality shapes from the brief:

- **Specificity** — every message anchors on real numbers/dates/sources from
  the contexts (batching, deltas, offer prices, milestone counts, deadline
  dates, source citations). When a trigger payload is thin (the generated
  non-seed triggers carry only `{"placeholder": true, ...}`), the composer
  falls back to *real* merchant performance deltas and customer relationship
  data rather than inventing anything.
- **Category fit** — voice adapts by `category.slug`: clinical-peer for
  dentists, operator-to-operator for restaurants, coach for gyms, trustworthy
  for pharmacies, warm for salons.
- **Merchant fit** — uses owner first-name, locality, active offers, customer
  aggregate, language preference (Hindi-English code-mix where the merchant
  prefers `hi`).
- **Trigger relevance** — each composer explicitly names *why now* (the
  digest, the recall window, the IbL dip, the expiry, etc.).
- **Engagement compulsion** — single binary CTA (YES/STOP or multi-choice for
  booking flows), reciprocity ("I'll draft it"), effort externalization
  ("5-min draft, you edit"), loss aversion.

## Tradeoffs

1. **No external LLM at runtime.** A frontier-model composer would write more
   fluid prose, but a deterministic composer is (a) fully reproducible across
   judge runs, (b) immune to API outages/latency during the 30s tick budget,
   (c) deterministic given identical inputs as the brief requires. The
   tradeoff is less creative variety; I compensate with curated, category-aware
   prompts per trigger kind.
2. **Data-poor robustness.** ~75% of triggers/customers are auto-generated
   with placeholder payloads. I prioritized *graceful degradation* — fall back
   to merchant performance deltas, customer `last_visit`, category offer
   catalog — over forcing generic text.
3. **Human-saluting over verbosity.** Messages stay concise so the CTA lands
   in the last sentence (per anti-pattern guidance).

## Multi-turn handling (`conversation_handlers.py`)

- **Auto-reply detection**: canned-phrase markers + consecutive-verbatim
  counting → flag once, then back off, then end.
- **Intent transition**: on "yes / let's do it / go ahead" it switches to
  action mode immediately (never re-qualifies).
- **Hostile / opt-out**: one-line apology + 30-day suppression for that
  merchant; `end` on confirmation.
- **Off-topic**: politely declines (GST/finance) and redirects to the
  in-flight action.

## Run

```bash
# Serve the judge-harness endpoints
uvicorn bot:app --host 0.0.0.0 --port 8080

# Regenerate submission.jsonl for the 30 canonical test pairs
python -X utf8 make_submission.py
```

## What would have helped most

- Real, rich payloads for all 100 triggers (most generated triggers carry no
  per-kind data, forcing fallbacks).
- A canonical merchant offer source-of-truth so "welcome-back offer" framing
  can always cite a live price.
- The merchant's actual GBP post/review state per merchant for sharper content
  drafting.
