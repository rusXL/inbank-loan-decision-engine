# Inbank Loan Decision Engine

![demo-1](./demo1.png)

Clone and run with Docker, that's all it takes:

```bash
git clone https://github.com/rusxl/inbank-loan-decision-engine.git
docker compose up --build
```

Then open `localhost:3000` and try different applicants with different loan amounts and periods.

The backend is a FastAPI app, the frontend is a mobile-first Next.js app styled with Tailwind and shadcn. The decision logic lives in a single Python function, covered by pytest.

---

## How the engine works

Please find the core function at [./api/decision_engine.py](./api/decision_engine.py)

The main idea from the task description is that the requested loan amount doesn't actually drive the decision. The spec puts it well:

> if a person applies for 4000 €, but we determine that we would approve a larger sum then the result should be the maximum sum which we would approve. Also, in reverse, if a person applies for 4000 € and we would not approve it then we want to return the largest sum which we would approve, for example 2500 €

So the engine is always finding the *maximum* it can offer for a given person and period, regardless of what the applicant asked for. That said, the input amount still needs to be validated against the allowed range (2000-10000 €), since it represents a real user intention and the constraints apply to both input and output as requested in task description constraints.

The period, on the other hand, I do care about. The applicant chose it, so I respect it - I'll extend it if needed, but I'll never shrink it.

The scoring formula is `(credit_modifier / loan_amount) * loan_period >= 1`. A score >= 1 means approval. Rearranging to find the maximum approvable amount gives `loan_amount <= credit_modifier * loan_period`. So the max amount I can offer is `credit_modifier * loan_period`.

### Finding the right period

The spec says:

> If a suitable loan amount is not found within the selected period, the decision engine should also try to find a new suitable period

So if the calculated amount for the requested period falls below 2000 €, I need to extend the period until it doesn't. I initially thought about looping from the input period up to 60 months, then considered binary search - but actually you can skip all of that. The minimum period that yields at least 2000 € is just `ceil(2000 / credit_modifier)`, derivable directly in O(1).

So the approved period becomes `max(requested_period, min_valid_period)`. The `max` is important - I already validated the input period is within 12-60 months, so `min_valid_period` might be lower than what the applicant asked for. Taking the max ensures I never shrink the period below their request. If the result still exceeds 60 months, I can't help them.

Otherwise the amount I can offer is `credit_modifier * approved_period` - but notice this can easily exceed 10000 €, so I clamp it:

```python
approved_amount = min(credit_modifier * approved_period, 10000)
```

That's the offer.

It's a short function, but it covers four distinct outcomes: debt rejection, period-exceeded rejection, normal approval, and approval with period extension. The tests cover all of them, including some tricky edge cases around the boundaries.

---

## The interesting cases



`demo2.png` shows an applicant requesting 5000 € over 15 months with a credit modifier of 100. The engine can only offer 2000 € (which takes 20 months to unlock at that modifier), so I extend the period to 20 and offer the minimum. The applicant asked for more than I can give, so I give the most I can at an extended term. It makes total sense, later they can apply for more with a potentially improved credit score after paying off this offer.

![demo-2](./demo2.png)


`demo3.png` is similar but opposite: a high credit modifier, but the applicant only wants 5000 € over 15 months. Since 1000 x 15 = 15000 exceeds the 10000 € cap, the offer gets clamped. They asked for less than they could theoretically get, so I offer 10000 - the max, exactly for the 15 months they requested.

![demo-3](./demo3.png)

Also, I initially thought there could be a problem when some super rich client asks for 1M € for 50 months, but I can offer only 10000 € - I'd offer him 10000 over 50 months, and if you think about it he could repay it much faster. But this is actually not the case because the input amount is validated at the very beginning to be at most 10000 €.

---

## One thing I'd improve about the assignment

![thoughts](./thoughts.png)

My thoughts (to be discussed during the interview)


The current scoring formula `(credit_modifier / loan_amount) * loan_period >= 1` rearranges trivially to `loan_amount <= credit_modifier * loan_period`, which means the maximum approvable amount is derivable in O(1) with no real algorithmic thinking required. I'd make the scoring non-linear - for example, introduce a risk curve where the credit score depends on the ratio of loan amount to period in a non-monotonic way, or add multiple constraints that need to be satisfied simultaneously (e.g. monthly payment burden relative to estimated income segment). This would turn the "find the maximum approvable amount" problem into an actual optimization or binary search problem, which may be more interesting. 

And also I will be willing to make a short video overview of my solution is requested.
