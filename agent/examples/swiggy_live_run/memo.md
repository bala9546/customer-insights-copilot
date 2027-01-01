# Swiggy: customer insights memo

**Question:** What should we fix first to keep customers?  
**Data:** 99 usable reviews from 250 rows, 2026-11-03 to 2026-11-04  
**Model:** openai/gpt-oss-120b · **Run:** 20270101-222739

> **Directional only:** fewer than 100 reviews, so shares have wide intervals.

## Answer

Elevate support and delivery to keep Swiggy customers loyal

Recent feedback shows a strong concentration of very low ratings tied to unhelpful customer support interactions and incomplete or delayed order fulfillment. These issues appear frequently and are described as severe, with several reviewers saying they would abandon the service. Smaller but still notable clusters of complaints involve mismatched pricing, frustrating refund or cancellation handling, and occasional app technical glitches. On the brighter side, a sizable share of reviewers praise the overall experience, describing the service as good and enjoyable.

Sentiment: 68% negative, 1% mixed, 31% positive.

## Priority ranking

| # | Theme | Mentions | Share (95% interval) | Avg rating | Says leaving | Trend | Type | Confidence | Priority |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Customer Support Experience | 21 | 21% (14%–30%) | 1.0 | 14% | n/a | Quick win | High | 0.53 |
| 2 | Delivery & Order Fulfillment | 25 | 25% (18%–35%) | 1.8 | 12% | n/a | Major project | High | 0.34 |
| 3 | Pricing & Extra Charges | 11 | 11% (6%–19%) | 2.1 | 0% | n/a | Quick win | High | 0.22 |
| 4 | Refund & Cancellation Policies | 11 | 11% (6%–19%) | 1.0 | 0% | n/a | Major project | High | 0.19 |
| 5 | App Usability & Technical Issues | 4 | 4% (2%–10%) | 1.2 | 0% | n/a | Major project | Medium | 0.05 |
| 6 | Positive Feedback | 29 | 29% (21%–39%) | 4.7 | 0% | n/a | Strength | High | – |

Priority = share × impact × confidence ÷ effort. Impact comes from ratings and churn; effort is a judgment to validate with the team.

## Themes

### 1. Customer Support Experience

- Evidence: “poor customer support when the food is not delivered” (f857548a-ce9c-47c6-bb02-bd4394f64023)
- Evidence: “I have uninstalled the app!!” (41fd9507-ec12-4133-86b1-86782dd40dee)
- Why (hypothesis): Support agents may lack clear guidelines and authority, leading to delayed or incorrect resolutions
- Business impact: Likely to reduce churn intent, lift overall satisfaction and improve net promoter score

### 2. Delivery & Order Fulfillment

- Evidence: “what I ordered didn't even arrive in full” (7bd26cab-8c2b-4465-8b71-515782078507)
- Evidence: “never use this platform” (556187ad-42a1-427c-a3b3-28589ed1cc06)
- Why (hypothesis): Gaps in partner accountability and limited visibility into order progress cause missed or partial deliveries
- Business impact: May curb order abandonment, increase repeat purchase frequency and protect brand reputation

### 3. Pricing & Extra Charges

- Evidence: “listed product price is not not matching with real price of product in store” (e8136eca-fc4c-47ec-9335-a988c9afff94)
- Evidence: “extra charges very bad application” (25c24383-3042-4b5f-a860-f9854f498834)
- Why (hypothesis): Inconsistent price updates and hidden fees create confusion and distrust
- Business impact: Expected to improve perceived value, lower complaint volume and support tickets related to pricing

### 4. Refund & Cancellation Policies

- Evidence: “refund request was rejected” (bb699fe0-79a7-4281-a71c-7c77a4eb4293)
- Evidence: “There is a lot of refund issues in this app 🤐” (55601b11-2282-4ede-a2d9-dd7f2167727d)
- Why (hypothesis): Complex opaque refund procedures and delayed payouts frustrate customers
- Business impact: Likely to restore confidence after a bad experience, reducing negative sentiment and potential churn

### 5. App Usability & Technical Issues

- Evidence: “unable to open my cart 😞 it's been 2 day's” (613449c3-731b-4142-be61-0567e579a1d6)
- Evidence: “can't login, it's frustrating” (40c9cdf4-f780-4cb6-9579-76cb037115b7)
- Why (hypothesis): Under tested releases and fragmented device support lead to occasional crashes and navigation problems
- Business impact: May prevent loss of orders at the critical checkout stage and lift overall app rating

### 6. Positive Feedback

- Evidence: “good nice 👍👏👏😊😊 ❤❤❤” (e5bf4134-6007-4ffd-8401-b02b86dfe240)
- Evidence: “very good app nd kind responsible for costumer” (64669e47-fa2a-4b07-9e59-ebf496ca8536)
- Why (hypothesis): Existing strengths are not being systematically leveraged for brand building
- Business impact: Reinforces brand advocates, boosts word of mouth referrals and overall brand sentiment

## Recommendations

| Theme | Action | Owner | KPI | Effort (validate) |
|---|---|---|---|---|
| Customer Support Experience | Build a fast track support channel, train agents on empathy and accurate resolution, and introduce a clear escalation path with guaranteed response times | Customer Support Team | Support satisfaction score and reduction in negative support mentions | 2/5 |
| Delivery & Order Fulfillment | Strengthen partner delivery monitoring, enforce stricter delivery time service level agreements, and create a real time order status dashboard for customers | Operations and Logistics Team | On time delivery rate and percentage of orders completed in full | 3/5 |
| Pricing & Extra Charges | Conduct a price audit to align listed prices with actual charges, and add transparent surcharge explanations at checkout | Product and Pricing Team | Incidence of pricing related complaints and average rating for price fairness | 2/5 |
| Refund & Cancellation Policies | Simplify the refund workflow, shorten processing time, and communicate status updates automatically to users | Finance and Customer Care Team | Refund completion time and refund related complaint rate | 3/5 |
| App Usability & Technical Issues | Prioritise fixing cart opening bugs, improve app stability on all platforms, and run regular usability testing before releases | Engineering and Product Team | Crash free sessions and cart completion rate | 3/5 |
| Positive Feedback | Capture recurring praise themes, amplify them in marketing, and use them to train frontline staff on what works well | Marketing and Customer Experience Team | Share of positive mentions and net promoter score uplift | 1/5 |

## Churn signals

6 of 99 reviews (6%) say the customer will leave, uninstall or switch.

Reviews: f857548a-ce9c-47c6-bb02-bd4394f64023, 7bd26cab-8c2b-4465-8b71-515782078507, 41fd9507-ec12-4133-86b1-86782dd40dee, 70d79119-0bf5-464e-af32-56a536a8a9fe, a6243eb6-2c7c-43d3-931f-22e46161a521, 556187ad-42a1-427c-a3b3-28589ed1cc06. The 'Says leaving' column shows which themes they sit in.

## Evaluation report

| Check | Type | Result | Detail |
|---|---|---|---|
| Quotes match their reviews word for word | hard | pass | all verified |
| Cited review IDs exist | hard | pass | all exist |
| No numbers written by the model | hard | pass | none |
| No financial claims | hard | pass | none |
| Action, owner and KPI for every issue | hard | pass | complete |
| No invented themes | hard | pass | none |
| Answer-first headline | hard | pass | present |
| Coverage: reviews in a named theme | soft | pass | 86% (target 85% or more) |
| 'Other' share | soft | pass | 14% (target 15% or less) |
| Reviews labelled | soft | pass | 99 of 99 (0 dropped) |
| Causes worded as hypotheses | soft | below target | t2: root cause is not worded as a hypothesis; t3: root cause is not worded as a hypothesis; t5: root cause is not worded as a hypothesis; t4: root cause is not worded as a hypothesis; t6: root cause is not worded as a hypothesis |
| Sample size | soft | below target | 99 reviews (100 or more for firm results) |

## Data notes

- Removed 0 empty, 0 duplicate, 0 near-duplicate and 151 too-short rows.
- Masked 0 emails or phone numbers.
- Labels rejected by verification and redone: 18.

## Agent steps

| Step | Tool | Result |
|---|---|---|
| 1 | profile_data | ok |
| 2 | sample_reviews | ok |
| 3 | propose_codebook | ok |
| 4 | label_reviews | ok |
| 5 | compute_metrics | ok |
| 6 | read_theme_reviews | ok |
| 8 | submit_brief | ok |
