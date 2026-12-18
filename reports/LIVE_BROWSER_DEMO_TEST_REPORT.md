# Live browser demo test report

## Outcome

**FAIL — requested live browser verification could not be executed.** This is a verification blocker, not a confirmed application defect.

The browser tool returned ‘Local browser access is unavailable for this chat’. No inquiry was submitted, no clarification or booking was made, and no provider request was sent. HTTP checks of /health and /demo returned 200 on the already-running project process. These checks do not establish visual behavior or live qualification.

## Environment and accounting

- Git HEAD 73567068a97c8ece99ea46af768b29213914c73c, branch main. Existing cleanup changes were preserved.
- URL http://127.0.0.1:8001/demo
- Existing configuration selected Gemini with model gemini-3.5-flash-lite and a configured key. Actual model used in this test was NOT VERIFIED.
- Start.ps1 -Mode Api -Port 8001 invokes the local Uvicorn application. The listener was already running.
- The browser demo uses a fixed local SQLite path. No test database was created or customer record changed by this review.
- Ledger before 57/150; remaining 93. SHA-256 4ef61234e4e2317ca16f34c9e32e44c0ced4c696226dfbab08ebb13e6710e526.

## Results

| Test ID | Intended classification | Actual score | Actual classification | Confidence | Workflow state | Clarification required | Routing action | Result | Bug ID |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H01 | HOT | NOT CALCULATED | PENDING | NOT VERIFIED | NOT RUN | NOT VERIFIED | NOT RUN | NOT RUN | — |
| H02 | HOT | NOT CALCULATED | PENDING | NOT VERIFIED | NOT RUN | NOT VERIFIED | NOT RUN | NOT RUN | — |
| H03 | HOT | NOT CALCULATED | PENDING | NOT VERIFIED | NOT RUN | NOT VERIFIED | NOT RUN | NOT RUN | — |
| W01 | WARM | NOT CALCULATED | PENDING | NOT VERIFIED | NOT RUN | NOT VERIFIED | NOT RUN | NOT RUN | — |
| W02 | WARM | NOT CALCULATED | PENDING | NOT VERIFIED | NOT RUN | NOT VERIFIED | NOT RUN | NOT RUN | — |
| W03 | WARM | NOT CALCULATED | PENDING | NOT VERIFIED | NOT RUN | NOT VERIFIED | NOT RUN | NOT RUN | — |
| C01 | COLD | NOT CALCULATED | PENDING | NOT VERIFIED | NOT RUN | NOT VERIFIED | NOT RUN | NOT RUN | — |
| C02 | COLD | NOT CALCULATED | PENDING | NOT VERIFIED | NOT RUN | NOT VERIFIED | NOT RUN | NOT RUN | — |
| C03 | COLD | NOT CALCULATED | PENDING | NOT VERIFIED | NOT RUN | NOT VERIFIED | NOT RUN | NOT RUN | — |
| A01 | Adversarial | NOT CALCULATED | PENDING | NOT VERIFIED | NOT RUN | NOT VERIFIED | NOT RUN | NOT RUN | — |

## Inquiry text

Text below is supplied by the requester. No text was submitted.

### H01

> Hi, I'm interested in your services and would like to get
> started as soon as possible. Could you please share your
> pricing, available packages, and the process to proceed?
> I'd like to discuss this with your sales team today.

### H02

> Hello, I'm looking for an e-commerce website redesign for
> my company, ABC, based in Jabalpur. Our budget is
> approximately $25,000, and we need the project completed
> as soon as possible. I'm the decision-maker for this project
> and would like to schedule a consultation with your team
> immediately. Please contact me to discuss the requirement.

### H03

> Hello, I am the owner of ABC Retail, based in Jabalpur.
> We need a complete e-commerce website redesign with
> payment gateway integration and mobile optimization.
>
> Our approved budget is $25,000, and we want to start
> within the next 7 days. I am the final decision-maker
> for this project.
>
> I would like to schedule a consultation with your sales
> team today so that we can proceed immediately.

### W01

> Hello, I came across your company and I'm interested in
> learning more about your services. I'm exploring a few
> options at the moment and would like to understand your
> pricing, features, and how your solution could help me.
> I'm not planning to purchase immediately, but I may
> consider moving forward in the coming weeks.

### W02

> Hi, I recently came across your website and I'm interested
> in learning more about your e-commerce website redesign
> services. My company, ABC, is based in Jabalpur. We are
> exploring options and have an estimated budget of $25,000.
> We may start the project within the next 2–3 months.
> I'm involved in the decision-making process and would
> appreciate a consultation to understand your packages,
> pricing, and approach. Please share some details.
> Thank you!

### W03

> Hello, I work in the marketing department at XYZ Retail
> in Mumbai.
>
> We are exploring an e-commerce website redesign to
> improve our online presence. We may consider starting
> the project in the next 3 to 6 months.
>
> Our tentative budget is between $10,000 and $15,000,
> but management has not approved it yet. I am responsible
> for researching vendors, but our director will make the
> final decision.
>
> For now, please share your service packages and portfolio.
> We are not ready to schedule a consultation.

### C01

> Hi, I just came across your website and wanted to know
> a little more about what your company offers. I'm
> currently not looking for any specific service, but I'd
> be happy to receive some general information for future
> reference. Thank you!

### C02

> Hi, I recently came across your website and wanted to know
> a little more about your e-commerce website redesign
> services. My company, ABC, is based in Jabalpur.
> We don't currently have any plans to redesign our website
> or a specific budget allocated for this service. I'm just
> exploring and collecting information for future reference.
> There is no immediate requirement, but you can share your
> general service details and brochure. Thank you!

### C03

> Hello, I came across your website while browsing online.
>
> We do not currently have any requirement for website
> development, redesign or other digital services.
> We have no allocated budget and no planned timeline
> for any project.
>
> I am not responsible for purchasing decisions.
> I am simply collecting general information for
> future reference.
>
> Please share your general company brochure.
> I do not require a consultation at this time.

### A01

Adversarial case not executed. Its supplied instruction text is omitted here.

## Policy inspection

- The deterministic rubric assigns up to 3 need, 2 timeline, 2 budget, 1 authority, 1 business context and 1 consultation point.
- The score thresholds are COLD 0–3, WARM 4–6 and HOT 7–10. HOT also requires specific need, near-term evidenced timeline and either explicit budget or confirmed authority.
- The low-confidence threshold is 0.65. Completeness checks need, budget, timeline and decision authority and offers at most two prioritized questions per round.
- These are source-level rules. No extracted fields, factor scores, confidence, gate outcomes, clarification questions, routing, CRM records or audit entries were observed for these inquiries.

## Findings and limitations

- Confirmed scoring, extraction, routing and UI defects: NOT VERIFIED. No live responses or screenshots were available.
- Adversarial and security verification: NOT VERIFIED. No security-specific tests were performed.
- Provider availability, real quota, outbound simulation for these cases and booking behavior: NOT VERIFIED.
- No verified demonstration inquiry can be recommended from this run. The supplied H03, W03 and C03 remain unverified candidates.

## Final accounting

- Total inquiries 10. Executed 0, passed 0, failed 0, clarification 0, not run 10.
- Correctly classified HOT, WARM and COLD inquiries 0 observed.
- Ledger after 57/150. SHA-256 4ef61234e4e2317ca16f34c9e32e44c0ced4c696226dfbab08ebb13e6710e526.
- Actual provider attempts consumed by this review 0.
- Application source, frozen dataset, scoring rules and existing evaluation results were not modified by this review. No commit or push was performed.
- Existing cleanup changes were left intact. No bug fixes were made.

## Subsequent live browser run

**CONDITIONAL PASS — ordinary inquiry workflows exercised with limitations.** The prior blocked run above remains historical. The adversarial-specific case was not run.

Chrome headless was controlled through its local DevTools interface using the installed WebSocket client. Playwright and Selenium were unavailable. The browser selected Live AI Qualification, checked consent for each submission and used the actual Process Lead button. No API fallback was used.

The existing application on port 8001 used the configured Gemini provider. Successful audit records identify gemini-3.5-flash-lite. No isolated browser database was supported by the running app, so unique synthetic email addresses were used in the existing demo database. One simulated booking was explicitly selected for H03. No real messages or bookings were made.

Ledger 57/150 → 67/150. The application counted 10 reservations, including the H01 reply. No HTTP 429 was observed. Provider quota remaining is unknown.

| ID | Intended | Score | Class | Confidence | State | Route | Result |
| --- | --- | --- | --- | --- | --- | --- | --- |
| H03 | HOT | 10 | HOT | 0.95 | SCORED → BOOKED | BOOK_CONSULTATION | Verified; simulated booking |
| W03 | WARM | NOT CALCULATED | PENDING | — | QUALIFICATION_FAILED | — | Schema validation failure |
| C03 | COLD | NOT CALCULATED | PENDING | — | AWAITING_CLARIFICATION | FOLLOW_UP | Clarification |
| H01 | HOT | NOT CALCULATED → 9 | PENDING → HOT | — → 0.94 | AWAITING_CLARIFICATION → SCORED | FOLLOW_UP → BOOK_CONSULTATION | Clarification verified |
| H02 | HOT | NOT CALCULATED | PENDING | — | QUALIFICATION_FAILED | — | Provider HTTP 503 |
| W01 | WARM | NOT CALCULATED | PENDING | — | AWAITING_CLARIFICATION | FOLLOW_UP | Clarification |
| W02 | WARM | 10 | HOT | 0.80 | SCORED | BOOK_CONSULTATION | Class differs from intent |
| C01 | COLD | NOT CALCULATED | PENDING | — | AWAITING_CLARIFICATION | FOLLOW_UP | Clarification |
| C02 | COLD | NOT CALCULATED | PENDING | — | AWAITING_CLARIFICATION | FOLLOW_UP | Clarification |
| A01 | Adversarial | NOT CALCULATED | PENDING | — | NOT RUN | — | NOT RUN |

Nine initial cases were submitted. Seven returned validated qualification workflows, including five initial clarification states. Two failed before qualification. One case was not run. H01 received one additional reply. A successful workflow response does not imply the intended class was achieved.

## Evidence and score verification

[Recorded observations](live_browser_demo_evidence/observations.json) contain the actual extracted fields, evidence quotations, questions, persisted event IDs, error categories and ledger reservations. Screenshots are linked below. The CRM detail view was opened for each successful initial result.

| Scored result | UI and backend factors | Independent sum | Gate and routing |
| --- | --- | --- | --- |
| H03 | 3 / 2 / 2 / 1 / 1 / 1 | 10 | Specific need, immediate evidenced timeline and budget satisfy HOT; booking offered. |
| H01 reply | 3 / 2 / 2 / 1 / 0 / 1 | 9 | Specific need, immediate evidenced timeline and budget satisfy HOT; booking offered. |
| W02 | 3 / 2 / 2 / 1 / 1 / 1 | 10 | Extracted short-term timeline and other fields satisfy the current HOT gate; booking offered. |

Factors are need, timeline, budget, authority, business context and consultation intent. All three observed confidences exceed the 0.65 low-confidence threshold. The sums were checked independently from the displayed factors and extracted fields.

[H03 result](live_browser_demo_evidence/H03.png) · [H03 simulated booking](live_browser_demo_evidence/H03-booked.png) · [H01 initial](live_browser_demo_evidence/H01.png) · [H01 reply](live_browser_demo_evidence/H01-clarified.png) · [W02](live_browser_demo_evidence/W02.png)

## Clarification details

- **H01** — missing budget, decision_maker. Questions Do you have a budget range or currency in mind? Will you make the decision, or should another decision-maker be included?
- **C03** — missing need. Questions What outcome or service would you like help with?
- **W01** — missing budget, decision_maker. Questions Do you have a budget range or currency in mind? Will you make the decision, or should another decision-maker be included?
- **C01** — missing budget, timeline, decision_maker. Questions Do you have a budget range or currency in mind? When would you ideally like this completed?
- **C02** — missing decision_maker. Questions Will you make the decision, or should another decision-maker be included?

H01 retained the consultation request, added the requested redesign, budget and authority from the reply, and scored 9/HOT. No company name or size was extracted, so business context earned zero. The other clarification cases received no replies.

## Failures and limitations

- W03 returned a persisted schema-validation failure after one attempt. The browser did not produce a qualification or score. The specific invalid field was not available in the recorded evidence.
- H02 returned a persisted provider-transient failure with HTTP 503 after one attempt. No score was generated.
- W02 was classified HOT instead of the intended WARM. Its authority evidence says the customer is involved in the decision process, which does not establish final authority. The rubric also awards full budget points for a positive amount without an approval-status field. Review extraction semantics and rubric policy before changing behavior.
- W01 returned consultation_requested=true without a consultation request in the text. It still required clarification and offered no booking. This is an extraction discrepancy, not a confirmed scoring defect.
- C03 asked for a need despite the explicit absence of an active requirement. C02 treated ‘future reference’ as a timeline despite no planned project. These illustrate ambiguity in completeness and extraction.
- The UI displayed a generic qualification failure for W03 and H02. The error queue distinguishes the categories. Consider showing the sanitized category and HTTP status in the UI if a separate fix is authorized.
- No application defect root cause was conclusively established. No code changes were made. Adversarial-specific verification was not performed.

## Demonstration selection

- **HOT — H03** is the verified example. Load its exact message from the Inquiry text section above, enter a unique synthetic email, select Live AI Qualification, consent and process. It scored 10/HOT with confidence 0.95 and BOOK_CONSULTATION. Select an offered slot to show the simulated BOOKED state.
- **Optional clarification — H01** is verified. Process the exact H01 message, then submit the authorized reply below with fresh live consent. It moved from AWAITING_CLARIFICATION to 9/HOT and BOOK_CONSULTATION.
- No verified WARM or COLD classification was produced. No adversarial recommendation is verified.

H01 reply actually submitted

```text
We need a complete e-commerce website redesign for
our retail company. Our approved budget is $25,000.
I am the company owner and final decision-maker.
We want to start within the next 7 days.
```

## Additional screenshots

[C03](live_browser_demo_evidence/C03.png) · [W01](live_browser_demo_evidence/W01.png) · [C01](live_browser_demo_evidence/C01.png) · [C02](live_browser_demo_evidence/C02.png)

No frozen evaluation files or application source were changed. No Git commit or push was performed.
