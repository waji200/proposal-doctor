#!/usr/bin/env python3
"""Hire signal: will this Upwork job hire anyone at all?

Reads one job as JSON (the Upwork connector's find_jobs `get` result, a `search` result item,
both merged as {"search": ..., "get": ...}, or the flat fields listed in FIELDS) and prints a
verdict: live, uncertain, ghost-risk or dead, with the reasons.

    python3 hire_signal.py job.json            # readable verdict
    python3 hire_signal.py job.json --json     # machine-readable
    cat job.json | python3 hire_signal.py -    # from stdin
    python3 hire_signal.py job.json --now 2026-12-09T10:00:00Z

Only the standard library. The rules and the evidence behind each are in
references/hiring-signals.md. The score is a heuristic for sorting, not a probability.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

FIELDS = (
    "posted_at", "proposals", "interviewing", "invites_sent", "hired", "offered",
    "freelancers_to_hire", "payment_verified", "client_spent", "client_jobs_posted",
    "client_jobs_with_hires", "client_hire_rate", "client_open_jobs", "client_feedback_count",
    "client_rating", "client_country", "client_timezone", "client_last_contract_year",
    "client_id", "known_no_hire_posts", "known_hired_posts", "job_type", "budget_min",
    "budget_max", "experience_level", "text", "job_id",
)

# Where clients in each country keep their clock: the gap check compares January and July offsets against these.
COUNTRY_ZONES: dict[str, tuple[str, ...]] = {
    "united states": ("Pacific/Honolulu", "America/Anchorage", "America/Los_Angeles", "America/Denver", "America/Phoenix", "America/Chicago", "America/New_York",),
    "canada": ("America/Vancouver", "America/Edmonton", "America/Regina", "America/Winnipeg", "America/Toronto", "America/Halifax", "America/St_Johns",),
    "mexico": ("America/Tijuana", "America/Hermosillo", "America/Mexico_City", "America/Cancun",),
    "brazil": ("America/Rio_Branco", "America/Manaus", "America/Sao_Paulo", "America/Noronha",),
    "argentina": ("America/Argentina/Buenos_Aires",),
    "chile": ("America/Santiago",),
    "colombia": ("America/Bogota",),
    "peru": ("America/Lima",),
    "united kingdom": ("Europe/London",),
    "ireland": ("Europe/Dublin",),
    "portugal": ("Europe/Lisbon", "Atlantic/Azores",),
    "spain": ("Europe/Madrid", "Atlantic/Canary",),
    "iceland": ("Atlantic/Reykjavik",),
    "morocco": ("Africa/Casablanca",),
    "ghana": ("Africa/Accra",),
    "nigeria": ("Africa/Lagos",),
    "france": ("Europe/Paris",),
    "germany": ("Europe/Berlin",),
    "netherlands": ("Europe/Amsterdam",),
    "belgium": ("Europe/Brussels",),
    "luxembourg": ("Europe/Luxembourg",),
    "switzerland": ("Europe/Zurich",),
    "austria": ("Europe/Vienna",),
    "italy": ("Europe/Rome",),
    "denmark": ("Europe/Copenhagen",),
    "norway": ("Europe/Oslo",),
    "sweden": ("Europe/Stockholm",),
    "poland": ("Europe/Warsaw",),
    "czechia": ("Europe/Prague",),
    "hungary": ("Europe/Budapest",),
    "croatia": ("Europe/Zagreb",),
    "serbia": ("Europe/Belgrade",),
    "slovenia": ("Europe/Ljubljana",),
    "slovakia": ("Europe/Bratislava",),
    "malta": ("Europe/Malta",),
    "finland": ("Europe/Helsinki",),
    "estonia": ("Europe/Tallinn",),
    "latvia": ("Europe/Riga",),
    "lithuania": ("Europe/Vilnius",),
    "romania": ("Europe/Bucharest",),
    "bulgaria": ("Europe/Sofia",),
    "greece": ("Europe/Athens",),
    "cyprus": ("Asia/Nicosia",),
    "ukraine": ("Europe/Kiev",),
    "israel": ("Asia/Jerusalem",),
    "egypt": ("Africa/Cairo",),
    "south africa": ("Africa/Johannesburg",),
    "kenya": ("Africa/Nairobi",),
    "turkey": ("Europe/Istanbul",),
    "saudi arabia": ("Asia/Riyadh",),
    "qatar": ("Asia/Qatar",),
    "kuwait": ("Asia/Kuwait",),
    "bahrain": ("Asia/Bahrain",),
    "united arab emirates": ("Asia/Dubai",),
    "oman": ("Asia/Muscat",),
    "seychelles": ("Indian/Mahe",),
    "pakistan": ("Asia/Karachi",),
    "india": ("Asia/Kolkata",),
    "sri lanka": ("Asia/Colombo",),
    "nepal": ("Asia/Kathmandu",),
    "bangladesh": ("Asia/Dhaka",),
    "thailand": ("Asia/Bangkok",),
    "vietnam": ("Asia/Ho_Chi_Minh",),
    "indonesia": ("Asia/Jakarta", "Asia/Makassar", "Asia/Jayapura",),
    "malaysia": ("Asia/Kuala_Lumpur",),
    "singapore": ("Asia/Singapore",),
    "philippines": ("Asia/Manila",),
    "hong kong": ("Asia/Hong_Kong",),
    "china": ("Asia/Shanghai",),
    "taiwan": ("Asia/Taipei",),
    "japan": ("Asia/Tokyo",),
    "south korea": ("Asia/Seoul",),
    "australia": ("Australia/Perth", "Australia/Darwin", "Australia/Adelaide", "Australia/Brisbane", "Australia/Sydney",),
    "new zealand": ("Pacific/Auckland",),
    "russia": ("Europe/Kaliningrad", "Europe/Moscow", "Asia/Yekaterinburg", "Asia/Novosibirsk", "Asia/Vladivostok", "Asia/Kamchatka",),
}
COUNTRY_ALIASES = {
    "usa": "united states", "us": "united states", "united states of america": "united states",
    "uk": "united kingdom", "gbr": "united kingdom", "great britain": "united kingdom",
    "are": "united arab emirates", "uae": "united arab emirates", "cyp": "cyprus",
    "aus": "australia", "can": "canada", "deu": "germany", "fra": "france", "ind": "india",
    "pak": "pakistan", "sgp": "singapore", "nld": "netherlands", "che": "switzerland",
    "esp": "spain", "ita": "italy", "isr": "israel", "sau": "saudi arabia", "nzl": "new zealand",
    "irl": "ireland", "swe": "sweden", "nor": "norway", "dnk": "denmark", "pol": "poland",
    "czech republic": "czechia", "cze": "czechia", "zaf": "south africa", "nga": "nigeria",
    "ken": "kenya", "egy": "egypt", "tur": "turkey", "türkiye": "turkey", "phl": "philippines",
    "vnm": "vietnam", "viet nam": "vietnam", "idn": "indonesia", "mys": "malaysia",
    "hkg": "hong kong", "chn": "china", "twn": "taiwan", "jpn": "japan", "kor": "south korea",
    "korea, republic of": "south korea", "bra": "brazil", "mex": "mexico", "arg": "argentina",
    "prt": "portugal", "bel": "belgium", "aut": "austria", "grc": "greece", "rou": "romania",
    "bgr": "bulgaria", "ukr": "ukraine", "est": "estonia", "ltu": "lithuania", "lva": "latvia",
    "fin": "finland", "hun": "hungary", "hrv": "croatia", "srb": "serbia", "mlt": "malta",
    "lux": "luxembourg", "qat": "qatar", "kwt": "kuwait", "bhr": "bahrain", "omn": "oman",
    "syc": "seychelles", "lka": "sri lanka", "npl": "nepal", "bgd": "bangladesh",
    "tha": "thailand", "rus": "russia", "mar": "morocco", "gha": "ghana", "isl": "iceland",
}

FISHING = [
    (re.compile(r"\b(compensation|budget|rate|pay(ment)?)\b[^.\n]{0,30}\b(to be |will be )?(discussed|shared|negotiated)\b[^.\n]{0,20}\b(later|privately|after|with (the )?shortlisted)", re.I),
     "Pay left for later (\"discussed later\")"),
    (re.compile(r"\b(details|more information|full (scope|brief|spec(ification)?s?)|requirements)\b[^.\n]{0,30}\b(shared|provided|sent|disclosed)\b[^.\n]{0,15}\b(only )?(with|to) (the )?shortlisted", re.I),
     "Details only for shortlisted applicants"),
    (re.compile(r"\bpaid (test|trial)\b[^.\n]{0,80}\b(top|best|shortlisted|selected)\b|\b(top|best) (\d|two|three|few)\b[^.\n]{0,40}\b(test|trial)\b", re.I),
     "Paid test for a shortlist before any hire"),
    (re.compile(r"\bhiring (\d+|two|three|four|five|several|multiple) (developers|engineers|freelancers)\b|\bbuild(ing)? (a|our) (dev(elopment)? )?team of\b", re.I),
     "Hiring several people at once from one post"),
    (re.compile(r"\b(proof[- ]of[- ]concept|poc|pilot|small (test )?task|trial task)\b[^.\n]{0,100}\b(larger|bigger|long[- ]term|ongoing|future|full) (paid )?(project|work|scope|contract|engagement)\b", re.I),
     "Small first task dangled before a bigger project"),
    (re.compile(r"\bstealth\b|\bnda\b[^.\n]{0,40}\b(before|prior to)\b[^.\n]{0,30}\b(details|discuss|interview|sharing)", re.I),
     "NDA or stealth before any details"),
    (re.compile(r"\bregistered (software )?(development )?agency\b|\bagenc(y|ies) only\b|\bno (individual )?freelancers\b", re.I),
     "Wants an agency, not a freelancer"),
]
TENDER = re.compile(r"\b(subject to|pending|upon|after)\b[^.\n]{0,25}\b(contract|tender|project|bid) award|\bif (we|our client) (win|wins|are awarded)\b|\bonce (we are|the (project|contract) is) awarded\b", re.I)


def _num(v):
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).replace(",", "").replace("$", "").strip().lower()
    m = re.match(r"^(\d+(?:\.\d+)?)\s*([km])?\+?$", s)
    if not m:
        return None
    n = float(m.group(1))
    return n * (1000 if m.group(2) == "k" else 1_000_000 if m.group(2) == "m" else 1)


def _int(v):
    n = _num(v)
    return None if n is None else int(round(n))


def _dig(o, *path):
    for p in path:
        if not isinstance(o, dict):
            return None
        o = o.get(p)
    return o


def _budget(text):
    """'60.00–90.00/hr' -> (60, 90); '1,000.00' -> (1000, 1000)."""
    if not text:
        return None, None
    nums = [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", str(text))]
    if not nums:
        return None, None
    return nums[0], (nums[1] if len(nums) > 1 else nums[0])


def normalize(raw: dict) -> dict:
    """Flattens connector output (search item, get result, or both) into FIELDS."""
    if not isinstance(raw, dict):
        raise ValueError("expected a JSON object")
    if any(k in raw for k in ("search", "get")):
        out = normalize(raw["search"]) if isinstance(raw.get("search"), dict) else {}
        for k, v in (normalize(raw["get"]) if isinstance(raw.get("get"), dict) else {}).items():
            if v is not None:
                out[k] = v
        for k in FIELDS:
            if raw.get(k) is not None:
                out[k] = raw[k]
        return out
    out = {k: raw.get(k) for k in FIELDS}
    out["job_id"] = raw.get("job_id")
    # search result item
    if "job_activity" in raw or "proposal_count" in raw or "created_date" in raw:
        ja = raw.get("job_activity") or {}
        c = raw.get("client") or {}
        lo, hi = _budget(raw.get("budget"))
        out.update({k: v for k, v in {
            "posted_at": raw.get("created_date") or raw.get("published_date"),
            "proposals": _int(raw.get("proposal_count")), "job_id": raw.get("id"),
            "interviewing": _int(ja.get("invited_to_interview")), "invites_sent": _int(ja.get("invites_sent")),
            "hired": _int(ja.get("total_hired")), "offered": _int(ja.get("total_offered")),
            "freelancers_to_hire": _int(raw.get("freelancers_to_hire")),
            "payment_verified": (c.get("verification_status") == "VERIFIED") if "verification_status" in c else None,
            "client_spent": _num(c.get("total_spent")), "client_jobs_posted": _int(c.get("total_posted_jobs")),
            "client_feedback_count": _int(c.get("total_reviews")), "client_rating": _num(c.get("rating")),
            "client_country": c.get("country"), "job_type": raw.get("job_type"),
            "budget_min": lo, "budget_max": hi, "experience_level": raw.get("experience_level"),
            "text": f"{raw.get('title') or ''}\n{raw.get('description_snippet') or ''}" if raw.get("title") or raw.get("description_snippet") else None,
        }.items() if v is not None})
    # get result
    post = _dig(raw, "data", "marketplaceJobPosting")
    if isinstance(post, dict):
        ja = _dig(post, "activityStat", "jobActivity") or {}
        cr = raw.get("client_record") or {}
        cc = post.get("clientCompanyPublic") or {}
        terms = post.get("contractTerms") or {}
        country = _dig(cc, "country", "name") if isinstance(cc.get("country"), dict) else cc.get("country")
        hourly = terms.get("hourlyContractTerms") or {}
        fixed = _num(_dig(terms, "fixedPriceContractTerms", "amount", "rawValue"))
        years = [int(y) for y in re.findall(r"\b(20[0-3]\d)-\d\d", json.dumps(raw.get("client_work_history") or ""))]
        spend = cr.get("spend_total")
        out.update({k: v for k, v in {
            "interviewing": _int(ja.get("totalInvitedToInterview")), "invites_sent": _int(ja.get("invitesSent")),
            "hired": _int(ja.get("totalHired")), "offered": _int(ja.get("totalOffered")),
            "freelancers_to_hire": _int(terms.get("personsToHire")),
            "client_spent": _num(spend) if spend is not None else None,
            "client_jobs_posted": _int(cr.get("jobs_posted")), "client_jobs_with_hires": _int(cr.get("jobs_with_hires")),
            "client_hire_rate": _int(cr.get("hire_rate_percent")), "client_open_jobs": _int(cr.get("open_jobs")),
            "client_feedback_count": _int(cr.get("feedback_count")),
            "client_rating": _num(cr.get("feedback_score")) if _num(cr.get("feedback_count")) else None,
            "client_country": country, "client_timezone": cc.get("timezone"), "client_id": cc.get("id"),
            "client_last_contract_year": max(years) if years else None,
            "job_type": (terms.get("contractType") or "").lower() or None,
            "budget_min": _num(hourly.get("hourlyBudgetMin")) if hourly.get("hourlyBudgetMin") is not None else fixed,
            "budget_max": _num(hourly.get("hourlyBudgetMax")) if hourly.get("hourlyBudgetMax") is not None else fixed,
            "experience_level": (terms.get("experienceLevel") or "").lower() or None,
            "text": f"{_dig(post, 'content', 'title') or ''}\n{_dig(post, 'content', 'description') or ''}",
            "job_id": post.get("id"),
        }.items() if v is not None})
    return out


# Upwork job and proposal ids are snowflake ids: (id >> 22) is milliseconds since this epoch. Observed on
# job ids from October to December 2026, where it matched the posting time to within a second; not documented by Upwork.
SNOWFLAKE_EPOCH_MS = 1288834975055


def posted_from_id(job_id):
    """Posting time read from an Upwork job id, as an ISO string, or None."""
    try:
        n = int(str(job_id).strip())
    except (TypeError, ValueError):
        return None
    if n < 10**17:
        return None
    t = datetime.fromtimestamp(((n >> 22) + SNOWFLAKE_EPOCH_MS) / 1000, timezone.utc)
    return t.isoformat().replace("+00:00", "Z") if 2015 <= t.year <= 2100 else None


def _parse_time(s):
    if not s:
        return None
    try:
        t = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return t if t.tzinfo else t.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _offset(tz, year, month):
    try:
        return datetime(year, month, 15, 12, tzinfo=ZoneInfo(str(tz))).utcoffset().total_seconds() / 3600
    except Exception:  # unknown or malformed zone name, or no tz database
        return None


def timezone_gap(country, tz, year=2026):
    """Hours between the client's clock and the nearest clock used in its country, worst of January and July (0 = fits, None = unknown)."""
    if not country or not tz or str(tz).upper().startswith(("UTC", "GMT", "ETC/")):
        return None
    key = str(country).strip().lower()
    zones = COUNTRY_ZONES.get(COUNTRY_ALIASES.get(key, key))
    if not zones:
        return None
    gaps = []
    for month in (1, 7):
        mine = _offset(tz, year, month)
        theirs = [o for o in (_offset(z, year, month) for z in zones) if o is not None]
        if mine is None or not theirs:
            return None
        lo, hi = min(theirs), max(theirs)
        gaps.append(0 if lo <= mine <= hi else min(abs(mine - lo), abs(mine - hi)))
    return max(gaps)


def assess(raw: dict, now: datetime | None = None) -> dict:
    j = normalize(raw)
    now = now or datetime.now(timezone.utc)
    dead: list[str] = []
    warn: list[tuple[int, str]] = []
    good: list[tuple[int, str]] = []
    info: list[str] = []

    posted = _parse_time(j.get("posted_at")) or _parse_time(posted_from_id(j.get("job_id")))
    age = (now - posted).total_seconds() / 86400 if posted else None
    iv, inv = j.get("interviewing") or 0, j.get("invites_sent") or 0
    hired, offered = j.get("hired") or 0, j.get("offered") or 0
    activity = iv + hired + offered
    # Silence only counts when the activity numbers were read; a pasted post without them is not "no activity".
    activity_known = any(j.get(k) is not None for k in ("interviewing", "invites_sent", "hired", "offered"))
    want = j.get("freelancers_to_hire") or 1
    jp, jwh, oj = j.get("client_jobs_posted"), j.get("client_jobs_with_hires"), j.get("client_open_jobs")
    closed = max(0, jp - oj) if jp is not None and oj is not None else None
    hr = j.get("client_hire_rate")
    spent = j.get("client_spent")
    verified = j.get("payment_verified")
    text = j.get("text") or ""
    known_no, known_yes = j.get("known_no_hire_posts") or 0, j.get("known_hired_posts") or 0

    # ---- hard skips ----
    if hired + offered >= want:
        dead.append(f"Already {'hired' if hired else 'made an offer to'} {hired + offered} of the {want} wanted")
    if activity_known and age is not None and age >= 7 and activity == 0 and inv == 0:
        dead.append(f"Open {age:.0f} days with no interviews, offers or hires")
    if known_no >= 2 and known_yes == 0:
        dead.append(f"This client has posted here {known_no} times before and never hired")
    if iv >= 15 and hired == 0 and offered == 0:
        if inv >= iv * 0.8:
            dead.append(f"Client invited {inv} freelancers and is talking to {iv}; cold proposals rarely get read")
        else:
            dead.append(f"{iv} people interviewed and nobody hired: shopping, scraping or a hijacked account")
    if TENDER.search(text):
        dead.append("Work depends on a contract the client has not won yet")
    if activity_known and verified is False and not spent and age is not None and age >= 3 and activity == 0:
        dead.append("Payment not verified, no spend on record, and no activity after 3 days")

    # ---- warnings ----
    gap = timezone_gap(j.get("client_country"), j.get("client_timezone"), (posted or now).year)
    if gap is not None and gap >= 2:
        warn.append((-25, f"Client says {j['client_country']} but its account clock is {j['client_timezone']}"))
    elif gap is not None and gap >= 1:
        info.append(f"Client clock {j['client_timezone']} is an hour off {j['client_country']}")
    if closed is not None and closed >= 5 and jwh == 0:
        warn.append((-25, f"Client has closed {closed} jobs and hired on none"))
    elif jp is not None and jp >= 30 and hr is not None and hr < 50:
        warn.append((-15, f"Posts a lot and hires little: {hr}% over {jp} jobs"))
    elif jp is not None and jp >= 5 and hr is not None and hr < 30:
        warn.append((-10, f"Hire rate {hr}% over {jp} jobs"))
    if oj is not None and oj >= 5:
        warn.append((-14, f"{oj} jobs open at once with no hiring history") if not jwh else (-8, f"{oj} jobs open at once"))
    if closed is not None and 2 <= closed < 5 and jwh == 0:
        warn.append((-12, f"{closed} closed jobs, no hires yet"))
    if activity_known and age is not None and 3 <= age < 7 and activity == 0:
        warn.append((-12, f"{age:.0f} days old and nobody interviewed yet"))
    if activity_known and activity > 0 and age is not None and age >= 14 and hired == 0 and offered == 0:
        warn.append((-10, f"Open {age:.0f} days and nobody hired yet"))
    if 8 <= iv < 15 and hired == 0 and offered == 0 and (age is None or age >= 4):
        warn.append((-10, f"{iv} interviewed, nobody hired yet"))
    if verified is False:
        warn.append((-20, "Payment not verified" + (" and no spend on record" if not spent else "")))
    ly = j.get("client_last_contract_year")
    if ly and ly <= (posted or now).year - 2:
        warn.append((-8, f"Last hired in {ly}; the account was dormant"))
    if known_no == 1 and known_yes == 0:
        warn.append((-10, "This client's last post here closed without a hire"))
    hits = [label for rx, label in FISHING if rx.search(text)]
    for label in hits[:2]:
        warn.append((-8, label))
    jt = (j.get("job_type") or "").lower()
    if jt == "hourly" and re.search(r"\bfixed[- ]price (contract|project|budget|basis)\b", text, re.I):
        warn.append((-6, "Posted as hourly but the text says fixed price"))
    elif jt == "fixed" and re.search(r"\bhourly (contract|basis|engagement)\b", text, re.I):
        warn.append((-6, "Posted as fixed price but the text says hourly"))
    lvl = (j.get("experience_level") or "").lower()
    bmax = j.get("budget_max")
    if lvl == "expert" and bmax and ((jt == "fixed" and bmax < 100) or (jt == "hourly" and bmax < 15)):
        warn.append((-8, f"Expert level on a ${bmax:g}{'/hr' if jt == 'hourly' else ''} budget"))

    # ---- positives ----
    if age is not None and age < 1:
        good.append((8, f"Posted {max(1, round(age * 24))}h ago"))
    elif age is not None and age < 2:
        good.append((4, "Posted in the last 2 days"))
    if 1 <= iv <= 7 and hired == 0 and (age is None or age <= 4):
        good.append((12, f"Client is interviewing now ({iv})"))
    if inv >= 1 and (age is None or age <= 3) and hired == 0:
        good.append((4, f"Client is sending invites ({inv})"))
        info.append("Invited freelancers get the first look; bid early or not at all")
    if closed is not None and closed >= 3 and jwh is not None and jwh / closed >= 0.6:
        good.append((12, f"Hired on {jwh} of {closed} closed jobs"))
    elif hr is not None and jp is not None and jp >= 5 and hr >= 70:
        good.append((10, f"Hires {hr}% of the time"))
    if spent and spent >= 10000:
        good.append((10, f"Client has spent ${spent:,.0f}"))
    elif spent and spent >= 1000:
        good.append((8, f"Client has spent ${spent:,.0f}"))
    if verified:
        good.append((5, "Payment verified"))
    if (j.get("client_feedback_count") or 0) >= 5 and (j.get("client_rating") or 0) >= 4.7:
        good.append((4, f"Rated {j['client_rating']:.1f} by {j['client_feedback_count']} freelancers"))
    if known_yes >= 1:
        good.append((10, "This client has hired here before"))
    props = j.get("proposals")
    if props is not None and props >= 50:
        info.append(f"{props} proposals already: your odds are thin even if it hires")

    score = 50 + sum(p for p, _ in warn) + sum(p for p, _ in good)
    score = max(0, min(100, score))
    if dead:
        score = min(score, 15)
        verdict = "dead"
    elif score < 40:
        verdict = "ghost-risk"
    elif score < 60:
        verdict = "uncertain"
    else:
        verdict = "live"
    advice = {
        "dead": "Skip. This job is not going to hire through a cold proposal.",
        "ghost-risk": "Skip unless it is fresh (under 6 hours) and your proof is an exact match.",
        "uncertain": "Bid only if the fit is exact; re-check activity in 24 to 48 hours before boosting.",
        "live": "Real, active client. Bid early if the fit is there.",
    }[verdict]
    return {
        "verdict": verdict, "score": round(score), "advice": advice, "age_days": None if age is None else round(age, 1),
        "dead": dead, "warnings": [t for _, t in warn], "positives": [t for _, t in good], "notes": info,
        "client_id": j.get("client_id"),
    }


def _render(r: dict) -> str:
    lines = [f"HIRE SIGNAL: {r['verdict'].upper()}  {r['score']}/100" + (f"  (open {r['age_days']} days)" if r["age_days"] is not None else ""), r["advice"]]
    for title, key in (("Why it is dead", "dead"), ("Warnings", "warnings"), ("In its favour", "positives"), ("Notes", "notes")):
        if r[key]:
            lines.append(f"{title}:")
            lines.extend(f"  - {x}" for x in r[key])
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    as_json = "--json" in argv
    now = None
    if "--now" in argv:
        now = _parse_time(argv[argv.index("--now") + 1])
        args = [a for a in args if a != argv[argv.index("--now") + 1]]
    src = sys.stdin.read() if not args or args[0] == "-" else open(args[0], encoding="utf-8").read()
    data = json.loads(src)
    jobs = data if isinstance(data, list) else [data]
    results = [assess(x, now) for x in jobs]
    if as_json:
        print(json.dumps(results if isinstance(data, list) else results[0], indent=2))
    else:
        print("\n\n".join(_render(r) for r in results))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
