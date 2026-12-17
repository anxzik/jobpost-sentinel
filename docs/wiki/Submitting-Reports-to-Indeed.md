<!-- doc-meta: owner=@maintainers; last_reviewed=2026-12-17; review_every_days=60 -->

# Submitting Reports to Indeed

JobPost Sentinel **does not submit reports automatically**, by design
(constitution principle III). As far as the maintainers know, Indeed offers
no public API for fraud reports, and automated mass-reporting would be abusive
and could harm legitimate employers. A person reviews every report and sends it.

> Indeed's interface changes from time to time. This page has a short review
> interval (60 days) so that the steps below are re-checked regularly. If they
> no longer match what you see, update this page in a merge request.

## Before you submit: review checklist

- [ ] Open the posting yourself. Is it still live, and is it the same text?
- [ ] Open **every source link** in the report. Does each one say what the finding claims?
- [ ] Is the confidence *Medium* or *High*? If *Low*, re-run with network access or verify by hand.
- [ ] Could there be an innocent explanation (a new start-up, a staffing agency
      using a personal address, a non-English posting)?
- [ ] Remove anything from the text that is not about the posting itself.

## Submitting on Indeed

1. Open the posting on Indeed while signed in.
2. Find the **Report job** option on the posting page.
3. Choose the reason closest to the evidence (for example, that the job is a
   scam or fraudulent, or asks for money or personal information).
4. Paste the contents of `submission.txt` into the free-text field, if one is offered.
5. If Indeed's support team asks for more detail, send them `report.html` or
   `report.md` (or a link to where you host it).

If you were personally harmed (you paid money or shared identity documents),
also contact Indeed support directly and see "Other places to report" below.

## Other places to report (United States)

| Organisation | When |
|---|---|
| FTC – reportfraud.ftc.gov | Any job scam; feeds law-enforcement databases |
| FBI IC3 – ic3.gov | Money lost online, especially cheque, crypto or reshipping schemes |
| State attorney general | Consumer-protection complaints in your state |
| The impersonated company | When a look-alike domain imitates a real employer, tell its security or brand team |

Outside the US, use your national fraud-reporting service (e.g. Action Fraud
in the UK, the Canadian Anti-Fraud Centre in Canada).

## Record keeping

Keep `report.json` for each submission. Because reports include the model
version and retrieval timestamps, you can later show exactly what was known
and when.
