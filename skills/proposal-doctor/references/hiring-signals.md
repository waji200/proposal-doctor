# Hiring signals: will this job hire anyone at all?

Run this before the rest of the job gate. Most Upwork posts never hire anyone through a
cold proposal, and no letter changes that. This check finds those posts from numbers the
job page and the Upwork connector already show.

## Why this comes first

From the author's own archive (a Top Rated Plus web developer, 73 closed proposals from
August 2025 to November 2026):

- 66 of 73 posts (90%) closed with no hire on Upwork. 54 simply expired after about 30
  days with the client gone, 7 were cancelled, 2 were removed by Upwork as inappropriate.
- The client opened the proposal on 9 of 73 (12%). Most bids were never in play.
- The 4 posts that hired closed 1, 2, 13 and 19 days after the bid. The 3 filled
  elsewhere closed 7, 7 and 13 days after it. Expired posts sat about 31 days.
- Speed counted as much as selection. Of the 9 proposals clients opened, 6 went in within
  about 1.2 hours of posting. Bids sent within an hour went to posts that hired 4 times in
  20; bids sent later, 3 times in 53.

From an 81-post market sample (Next.js and Three.js searches, posted 31 October to
9 December 2026, read through the connector on 9 December):

- 20 were already filled or had an offer out while still accepting proposals.
- None of the 15 posts from payment-unverified clients had hired or made an offer.
- Posts from clients with spend on record had hired or offered on 42% of those three or more
  days old; posts from clients with no spend, 11%.
- 20 of the 66 posts three or more days old had no interviews, offers or hires at all, and
  held 2,771 proposals between them.
- Run through the rules below, 40 posts came out dead and 10 ghost-risk. Those 50 held
  4,723 of the sample's 8,632 proposals.

Small samples from one freelancer's niche. Treat the thresholds as a starting point and
re-check them against your own outcomes (see "Learn from outcomes").

## What to read

From the connector, use both calls when you can:

- **find_jobs search** result item: `created_date` (posting time), `proposal_count`,
  `job_activity` (invited_to_interview, invites_sent, total_hired, total_offered),
  `client` (verification_status, total_spent, rating, total_reviews, total_posted_jobs,
  country), `freelancers_to_hire`, budget, experience level.
- **find_jobs get** result: `data.marketplaceJobPosting.activityStat.jobActivity`
  (totalInvitedToInterview, invitesSent, totalHired, totalOffered), `client_record`
  (jobs_posted, jobs_with_hires, open_jobs, hire_rate_percent, feedback_count),
  `clientCompanyPublic` (country, timezone, id), `contractTerms` (contractType,
  personsToHire, the hourly range or fixed amount), the full description, and
  `client_work_history`.

The get result has no posting date and may omit spend, so merge it with the search item.
If only the job id is at hand, it carries the date: Upwork ids are snowflake ids, so the
posting time is `(id >> 22) + 1288834975055` milliseconds since 1970. This matched the
posting time to within a second on five jobs posted from October to December 2026.
Upwork does not document it, so prefer a real date when there is one. The script falls
back to it automatically.
Without a connector, read the same things off the job page: posted, proposals,
interviewing, invites sent, hires, payment verified, total spent, hire rate, jobs posted,
open jobs, the client's local time.

Two traps:

- `client_record` is live and counts this job: `jobs_posted` includes it and `open_jobs`
  includes it and private posts. Judge history on closed jobs: `jobs_posted - open_jobs`.
- On a closed job, `totalHired` can read 0 even when the post was filled. Use activity
  numbers only on open jobs. For closed jobs, use the proposal's close reason.

## The verdict

    HIRE SIGNAL: LIVE | UNCERTAIN | GHOST-RISK | DEAD   score N/100

Start at 50, add the weights below, clamp to 0 to 100. Any hard skip makes it **dead**.
Otherwise under 40 is **ghost-risk**, 40 to 59 **uncertain**, 60 and up **live**.

| Verdict | Do this |
|---|---|
| dead | Skip. Do not write a "just in case" proposal. |
| ghost-risk | Skip unless posted under 6 hours ago and the proof is an exact match. |
| uncertain | Bid only if the fit is exact. Re-check activity in 24 to 48 hours before boosting. |
| live | Real, active client. Bid early if the fit is there. |

### Hard skips (dead)

| Rule | Why |
|---|---|
| Hires plus offers already reach the number wanted (`personsToHire`, 1 if not shown) | The post is filled; it just has not closed. 20 of 81 in the sample. |
| 7 or more days old with no interviews, offers, hires or invites | Fills happen in the first days. A silent week means the client has gone. |
| 15 or more interviewing and nobody hired | Shopping, scraping or a hijacked account. A post with 65 "interviews" in the archive was removed by Upwork. If invites are at least 80% of the interviews, the client is talking to people it invited, and cold proposals rarely get read. |
| The work depends on a contract the client has not won ("subject to contract award", "if we win the tender") | Bid farming for someone else's tender. |
| Payment unverified, no spend on record, and no activity after 3 days | 0 of 15 unverified posts in the sample had hired or offered. |
| The client has posted before with two or more no-hire outcomes and no hires (your ghost list) | It has done this before. |

Only count silence (the 7-day and 3-day rules) when the activity numbers were actually
read. A pasted post without them is not "no activity".

### Warnings

| Weight | Rule |
|---|---|
| -25 | The client's account timezone is 2 or more hours from any clock used in its stated country (worst of January and July). US client on America/Sao_Paulo, Africa/Cairo or Europe/London; UK client on America/Sao_Paulo. Among 45 posts studied in detail, 1 of the 12 with this gap hired, against 14 of the 45 overall, and both posts Upwork removed as inappropriate had it. Expats exist, so it is a warning, not a skip. A 1-hour gap is a note only. |
| -25 | Closed 5 or more jobs and hired on none. (One such client did hire in the archive, so not a hard skip.) |
| -15 | 30 or more jobs posted and a hire rate under 50%. Serial posters rarely hire on the post you bid on. |
| -10 | 5 or more jobs posted and a hire rate under 30% (when the two rules above do not apply). |
| -14 | 5 or more jobs open at once and no hiring history (a whole team posted on day one). -8 if it has hired before. |
| -12 | 2 to 4 closed jobs and no hires yet. |
| -12 | 3 to 6 days old and nobody interviewed yet. |
| -10 | 14 or more days old, some activity, and nobody hired. The 7 posts in the archive that filled closed a median of about 7 days after posting; the slowest took 19. |
| -10 | 8 to 14 interviewing and nobody hired after 4 days. |
| -20 | Payment not verified. |
| -8 | Latest contract in the work history is 2 or more years old (dormant account back with a big brief). |
| -10 | The client's last post you saw closed without a hire. |
| -8 each, at most two | Fishing language: pay "discussed later"; details only for shortlisted applicants; a paid test for the "top 3"; "hiring 4 developers"; a small POC dangled before a "larger paid project"; NDA or stealth before any details; agencies only. |
| -6 | Posted as hourly but the text says fixed price, or the reverse. |
| -8 | Expert level on a budget under $100 fixed or $15/hr. |

### In its favour

| Weight | Rule |
|---|---|
| +8 / +4 | Posted under 24 hours ago / under 2 days ago. |
| +12 | 1 to 7 interviewing, nobody hired, 4 days old or less: the client is choosing now. |
| +4 | Invites going out in the first 3 days. Note it: invited freelancers get the first look, so bid early or not at all. |
| +12 | Hired on 60% or more of 3 or more closed jobs (or +10 for a hire rate of 70%+ over 5+ jobs). |
| +10 / +8 | Spent $10,000+ / $1,000+. |
| +5 | Payment verified. |
| +4 | 5 or more reviews averaging 4.7+. |
| +10 | The client hired on a post you saw before. |

A brand-new client with payment verified and a fresh, specific post scores live. New
clients have no history yet and the ones who hire usually do it within a few days.

Many proposals (50+) do not mean a post is dead: crowded posts in the sample had hired or
made offers at least as often as quiet ones. They mean the freelancer's odds are thin,
which the job gate's score handles separately.

## Running the script

`scripts/hire_signal.py` implements these rules with the standard library only. Save the
connector output (the get result, the search item, or `{"search": ..., "get": ...}`) as
JSON and run:

    python3 scripts/hire_signal.py job.json
    python3 scripts/hire_signal.py job.json --json
    python3 scripts/hire_signal.py jobs.json            # a JSON array scores each one

Add `"known_no_hire_posts"` and `"known_hired_posts"` from the ghost list to the JSON when
the client id is on it. `python3 scripts/test_hire_signal.py` runs the worked cases in
`scripts/hire_signal_cases.json`. Without Python, apply the tables by hand; they are the
same rules.

## Learn from outcomes

Keep a ghost list: when a post closes, note the client id (`clientCompanyPublic.id`), the
job and how it ended. The proposal's close reason says it:

| Close reason id | Outcome |
|---|---|
| 51 All positions filled | hired |
| 49 Filled by alternate source | filled elsewhere (the client does hire) |
| 41 Project was cancelled | cancelled |
| 85 Job posting expired | expired |
| 94 Job posting was inappropriate | removed |
| 34 No freelancer for requested skills, 67 Accidental posting | no hire |

Two no-hire outcomes and no hires puts a client on the list. If Opportunity Desk is
connected, `record_job_outcome` keeps the list and `check_hire_signal` applies it;
otherwise keep `ghost-clients.md` in the working folder with one line per client.

Every few weeks, compare the verdict each post got at bid time with how it ended. If
"live" posts are not hiring more often than "uncertain" ones, the weights need changing
for this freelancer's niche.

## Re-check open proposals

Run the check on jobs already bid on too. A dead verdict on an open proposal means stop
waiting on it, never boost it, and do not count it in the "pending" total when judging the
week.
