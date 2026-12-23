#!/usr/bin/env python3
"""
Finds remote, early career digital media jobs and saves them to jobs.json for the website.
GitHub runs this twice a day. Nothing personal belongs in this file: it is public.
"""

import html
import json
import os
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone

# ============================ SETTINGS YOU CAN CHANGE ============================

DAYS_BACK = 14        # days of jobs to collect
MOST_YEARS = 3        # skip ads that ask for more years of experience than this

# Words typed into the Himalayas remote job board
BOARD_SEARCHES = [
    "social media coordinator", "social media specialist", "social media manager", "social media assistant",
    "social media intern", "community manager", "influencer marketing", "content creator",
    "digital marketing coordinator", "digital marketing specialist", "marketing coordinator", "marketing assistant", "marketing intern",
    "content writer", "copywriter", "content coordinator", "email marketing specialist", "newsletter",
    "video editor", "short form video editor", "video producer", "multimedia",
    "web designer", "website content", "junior ux designer", "design intern", "junior front end developer",
    "instructional designer", "elearning developer", "course content", "learning content",
]

# Companies that publish all their openings in one public list: (name, service, name on that service)
FEEDS = [
    ("Hootsuite", "greenhouse", "hootsuite"), ("Sprout Social", "greenhouse", "sproutsocial"), ("Later", "greenhouse", "later"),
    ("Pinterest", "greenhouse", "pinterest"), ("Reddit", "greenhouse", "reddit"), ("Discord", "greenhouse", "discord"),
    ("BuzzFeed", "greenhouse", "buzzfeed"), ("Vox Media", "greenhouse", "voxmedia"), ("DEPT", "greenhouse", "dept"),
    ("Duolingo", "greenhouse", "duolingo"), ("MasterClass", "greenhouse", "masterclass"), ("Newsela", "greenhouse", "newsela"),
    ("Thinkific", "greenhouse", "thinkific"), ("Squarespace", "greenhouse", "squarespace"), ("Webflow", "greenhouse", "webflow"),
    ("Figma", "greenhouse", "figma"), ("Klaviyo", "greenhouse", "klaviyo"), ("Airbnb", "greenhouse", "airbnb"),
    ("Instacart", "greenhouse", "instacart"), ("GitLab", "greenhouse", "gitlab"), ("Lattice", "greenhouse", "lattice"),
    ("Samsara", "greenhouse", "samsara"), ("Maven Clinic", "greenhouse", "mavenclinic"), ("Omada Health", "greenhouse", "omadahealth"),
    ("Zocdoc", "greenhouse", "zocdoc"), ("Oscar Health", "greenhouse", "oscar"), ("Care Access", "greenhouse", "careaccess"),
    ("Fullscript", "lever", "fullscript"), ("Included Health", "lever", "includedhealth"), ("Vanta", "ashby", "vanta"),
]

# The areas a job can belong to, checked in this order against its TITLE
AREAS = [
    ("learning", r"e-?learning|instructional (design|technolog|media)|learning (content|experience|designer|developer|media)|"
                 r"course (content|creat|develop|design|build|produc)|curriculum (develop|design|writ)|training content"),
    ("video", r"\bvideo(s|grapher)?\b|videograph|multimedia|motion (graphic|design)|podcast|voice ?over|\breels\b|short[- ]form|\byoutube\b"),
    ("social", r"social[- ]media|\b(paid|organic) social\b|\bsocial (content|marketing|strateg|coordinator|specialist|associate|assistant|intern|manager|creative|copy|community)|"
               r"\bcommunity (manager|coordinator|associate|specialist|moderator|engagement|marketing)\b|influencer|\bcreator|tik ?tok|instagram|content creat"),
    ("web", r"\bweb ?(site)?[- ]?(design|content|produc|develop|editor|coordinator|specialist|manager|master)|\bwebsite\b|\bwix\b|wordpress|webflow|squarespace|"
            r"\b(ux|ui)\b|user experience|front[- ]?end (web )?(develop|design)|digital (design|produc)|accessibility (specialist|analyst|coordinator)|"
            r"\b(graphic|visual|content|product) design(er)?\b|\bdesign (intern|assistant)"),
    ("content", r"\bcontent (writ|coordinator|specialist|market|strateg|edit|produc|associate|assistant|intern|manager|develop)|copy ?writ|copy ?edit|\bblog|"
                r"newsletter|\beditorial (assistant|coordinator|intern|associate)|email (market|coordinator|specialist)|digital (content|media)|\bwriter\b"),
    ("marketing", r"digital marketing|\bmarketing\b.*\b(coordinator|assistant|associate|specialist|intern|internship|analyst|trainee|fellow)\b|"
                  r"\b(assistant|associate|intern|internship|junior|entry[- ]level)\b.*\bmarketing\b|communications (coordinator|assistant|associate|specialist|intern)|"
                  r"\bseo (specialist|coordinator|associate|assistant|analyst|intern)|\b(brand|campaign) (coordinator|assistant|associate|intern)"),
]

# A job is skipped if its TITLE contains any of these
SKIP_TITLES = [
    r"\b(director|head|vp|chief|principal|staff|lead|leader|partner)\b", r"vice president", r"\b(senior|sr|mid[- ]senior)\b(?!\.? (coordinator|assistant|associate))",
    r"\bsales\b|account executive|business development|appointment|telemarket|call cent", r"social (work|serv|sec|ins|sci)", r"\bnurse|physician|clinical|therap|\bmedical (writ|science)",
    r"(?<!front end )(?<!front-end )(?<!frontend )(software|machine learning|data|security|backend|full[- ]?stack) (engineer|develop)", r"scientist|\bengineer(ing)? manager",
    r"\bvolunteer|unpaid|work[- ]study", r"professor|\bteacher\b|\btutor\b", r"content moderat|annotat|\brater\b|\badult\b", r"grant writ|proposal writ|technical writ|\battorney|paralegal",
    r"\b(ii|iii|iv)\b",
]

# Skills to look for in each ad: the first list is what the job seeker offers, the second is common extras
HAVE = [
    ("Social media platforms", r"instagram|tik ?tok|youtube"), ("Hootsuite", r"hootsuite"), ("Adobe", r"adobe|photoshop|premiere|illustrator|after effects"),
    ("Social strategy", r"social media (strateg|market|manag|calendar|campaign)|content calendar"), ("Video editing", r"video (edit|produc|content)|short[- ]form|\breels\b"),
    ("Copywriting", r"copy ?writ|writ\w+ (copy|captions|content|blog)|\bblog"), ("Email newsletters", r"newsletter|email (market|campaign)"),
    ("Analytics", r"analytics|\bkpis?\b|engagement metrics"), ("Website building", r"\bwix\b|website (update|content|design|manag|build)|\bcms\b"),
    ("Front-end web", r"\bhtml|\bcss\b|javascript|front[- ]?end"), ("UX design", r"\bux\b|user[- ](cent|exper)|prototyp|wirefram"),
    ("Accessibility", r"accessib|caption(s|ing)|\bwcag"), ("eLearning", r"e-?learning|instructional design|course (content|develop|creat)|learning management"),
    ("AI tools", r"generative ai|\bai[- ](tools|powered|assisted|generated)|chatgpt|prompt"), ("Voiceover", r"voice ?over|narrat"),
    ("Digital assets", r"asset (manag|librar)|digital assets"), ("Google Workspace", r"google (workspace|docs|suite|drive)"), ("Project management", r"project management|agile|multiple projects"),
]
EXTRAS = [
    ("Canva", r"\bcanva\b"), ("CapCut", r"capcut"), ("Figma", r"\bfigma\b"), ("HubSpot", r"hubspot"), ("Google Analytics", r"google analytics|\bga4\b"), ("SEO", r"\bseo\b"),
    ("WordPress", r"wordpress"), ("Meta Ads", r"meta ads|ads manager|facebook ads|paid social"), ("Google Ads", r"google ads|adwords"), ("Mailchimp", r"mailchimp"), ("Klaviyo", r"klaviyo"),
    ("Sprout Social", r"sprout social"), ("Articulate", r"articulate|storyline"), ("Asana", r"\basana\b"), ("Shopify", r"shopify"), ("Salesforce", r"salesforce"),
]

# ========================== END OF SETTINGS ======================================

HERE = os.path.dirname(os.path.abspath(__file__))
JOBS_FILE = os.path.join(HERE, "jobs.json")
SEARCHES_FILE = os.path.join(HERE, "searches.txt")

STATES = (
    "Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|Florida|"
    "Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|"
    "Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|"
    "New Hampshire|New Jersey|New Mexico|New York|North Carolina|North Dakota|Ohio|"
    "Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|"
    "Texas|Utah|Vermont|Virginia|Washington|West Virginia|Wisconsin|Wyoming")


# ------------------------------ reading web pages --------------------------------

class SourceError(Exception):
    pass


class OutOfTime(SourceError):
    pass


def make_ssl_context():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


SSL_CONTEXT = make_ssl_context()


# Seconds between requests, kept apart for each service. They grow if a site says to slow down.
PACES = {"feeds": {"gap": 0.7, "last": 0.0}, "himalayas": {"gap": 2.0, "last": 0.0}}
STARTED = time.time()
TIME_LIMIT = 30 * 60               # stop before GitHub's one hour limit so the results are saved


def take_turn(url):
    """Wait until it is polite to ask this service again."""
    host = urllib.parse.urlsplit(url).netloc
    pace = PACES["himalayas" if "himalayas" in host else "feeds"]
    if time.time() - STARTED > TIME_LIMIT:
        raise OutOfTime("the search ran out of time")
    wait = pace["last"] + pace["gap"] - time.time()
    if wait > 0:
        time.sleep(wait)
    pace["last"] = time.time()
    return pace


def get_json(url, body=None, tries=4):
    headers = {"Accept": "application/json", "User-Agent": "DigitalJobFinder/1.0 (personal job search)"}
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    problem = "unknown problem"
    for attempt in range(tries):
        wait = 3 * (attempt + 1)
        pace = take_turn(url)
        try:
            request = urllib.request.Request(url, data=data, headers=headers)
            with urllib.request.urlopen(request, timeout=30, context=SSL_CONTEXT) as reply:
                return json.loads(reply.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            problem = "the site answered with error %s" % error.code
            if error.code == 429:
                pace["gap"] = min(pace["gap"] * 1.5, 6)
                try:
                    wait = min(max(int(error.headers.get("Retry-After") or 0), 30 * (attempt + 1)), 180)
                except ValueError:
                    wait = 30 * (attempt + 1)
                problem = "the site asked the search to slow down"
            elif error.code < 500:
                break
        except (urllib.error.URLError, OSError) as error:
            problem = str(getattr(error, "reason", error))
            if "CERTIFICATE_VERIFY_FAILED" in problem:
                problem = ("Python is missing its security certificates. On a Mac, open "
                           "Applications > Python and double-click 'Install Certificates.command'")
                break
        except ValueError:
            problem = "the site sent something that is not job data"
            break
        if attempt < tries - 1:
            time.sleep(wait)
    raise SourceError(problem)


def plain_text(markup):
    text = html.unescape(html.unescape(markup or ""))
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def extra_searches():
    """Your own searches, one per line in searches.txt."""
    try:
        with open(SEARCHES_FILE, encoding="utf-8-sig") as saved:
            lines = [re.sub(r"\s+", " ", line).strip().lower() for line in saved]
    except OSError:
        return []
    return [line for line in lines if line and not line.startswith("#")][:15]


EXTRA = extra_searches()


# ------------------------------- deciding on jobs --------------------------------

def find_area(title):
    """Return the area a title belongs to, or None if it does not fit."""
    t = title.lower()
    if any(re.search(pattern, t) for pattern in SKIP_TITLES):
        return None
    for area, pattern in AREAS:
        if re.search(pattern, t):
            return area
    if any(all(word in t for word in line.split()) for line in EXTRA):
        return "marketing"
    return None


def required_part(text):
    """Leave out anything that is only preferred."""
    part = re.split(r"preferred (?:qualifications|skills|education|experience|requirements)|nice to have|bonus points|\bpreferred:", text, maxsplit=1, flags=re.I)[0]
    return part if len(part) > 400 else text


def years_asked(text):
    """The most years of experience the ad requires, or None if it does not say."""
    found = []
    for m in re.finditer(r"(?<![\d$,.])(\d{1,2})\s?(?:\+|plus)?\s?(?:(?:-|–|—|to)\s?\d{1,2}\s?\+?)?\s?(?:years?|yrs?)\b(?=([^.;]{0,90}))", required_part(text), re.I):
        around = text[max(0, m.start() - 45):m.start()].lower()
        if not re.search(r"experience|background|working in|in (a |an )?(similar|marketing|social|content|video|design)", m.group(2), re.I):
            continue
        if re.search(r"\b(over|our|we have|we've|combined|founded|company)\b", around) or re.search(r"preferred|ideal|a plus", m.group(2), re.I):
            continue
        if int(m.group(1)) <= 15:
            found.append(int(m.group(1)))
    return max(found) if found else None


def find_type(title, kind, text):
    """Return internship, contract, part time or full time."""
    low = (title + " " + (kind or "")).lower()
    if re.search(r"\bintern(ship)?s?\b|\bco-?op\b", low):
        return "Internship"
    if re.search(r"contract|freelance|temporary|\btemp\b", low):
        return "Contract"
    if re.search(r"part[- ]time", low):
        return "Part time"
    if kind:
        return "Full time"
    start = text[:1500].lower()
    if re.search(r"\bpart[- ]time (position|role|opportunity|job)|this is a part[- ]time", start):
        return "Part time"
    if re.search(r"(contract|freelance|temporary) (position|role|opportunity)|this is a (\w+[- ]){0,2}contract", start):
        return "Contract"
    return "Full time"


def find_pay(text):
    """Return (low, high, 'hour' or 'year') from the ad's text, or None."""
    money = r"\$\s?(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)\s?(k\b)?"
    unit = r"(?:\s?(?:/|per|an)?\s?(?:hour|hr|year|yr|annum|annually|hourly|usd))*"
    ranges = []
    for match in re.finditer(money + unit + r"\s?(?:-|–|—|to|and)\s?(?:usd\s?)?" + money, text, re.I):
        thousands = match.group(2) or match.group(4)
        pair = [float(n.replace(",", "")) for n in (match.group(1), match.group(3))]
        low, high = sorted(v * 1000 if thousands and v < 1000 else v for v in pair)
        ranges.append((low, high))
    for match in re.finditer(money + r"\s?(?:usd\s?)?(?:/|per|an)\s?(?:hour|hr|year|yr|annum)", text, re.I):
        value = float(match.group(1).replace(",", "")) * (1000 if match.group(2) else 1)
        ranges.append((value, value))
    hourly = [r for r in ranges if 7 <= r[0] and r[1] <= 150]
    yearly = [r for r in ranges if 18000 <= r[0] and r[1] <= 400000 and r[1] <= r[0] * 4]
    for group, name in ((yearly, "year"), (hourly, "hour")):
        if group:
            return min(r[0] for r in group), max(r[1] for r in group), name
    return None


def listed_pay(low, high, currency, period):
    if not (low or high) or (currency or "USD") != "USD":
        return None
    low, high, period = float(low or high), float(high or low), (period or "annual").lower()
    if period.startswith("hour"):
        return low, high, "hour"
    times = {"daily": 260, "weekly": 52, "biweekly": 26, "monthly": 12}.get(period, 1)
    return (low * times, high * times, "year") if high * times >= 10000 else None


def judge(job, text, pay, remote, kind, level_words):
    """Fill in and return the job if it passes every rule, otherwise None."""
    title, low = job["title"], text.lower()
    area = find_area(title)
    if remote == "no" or not area or job["posted"] < (date.today() - timedelta(days=DAYS_BACK)).isoformat():
        return None
    if re.search(r"commission[- ]only|100% commission|door[- ]to[- ]door|work[- ]study", low) or re.search(r"volunteer", kind or "", re.I):
        return None
    job["area"], job["type"] = area, find_type(title, kind, text)
    intern = job["type"] == "Internship"
    if intern and re.search(r"\bunpaid\b|without compensation|not a paid", low):
        return None
    credit = re.search(r"for (college |academic |course )?credit only|(ability|able|eligible) to receive (college|academic|course) credit", low)
    if intern and credit and not pay and not re.search(r"stipend|\bpaid internship", low):
        return None
    years = years_asked(text)
    if years is not None and years > MOST_YEARS:
        return None
    t = title.lower()
    starter = intern or bool(re.search(r"\b(junior|jr|assistant|coordinator|associate|entry|trainee|apprentice|fellow|graduate)\b", t))
    early = starter or bool(re.search(r"entry|junior|intern", level_words, re.I))
    if years is None and not early and re.search(r"senior|manager|lead|director|executive", level_words, re.I):
        return None   # the job board rates it above early career and the ad gives no years
    if re.search(r"engineer|developer", t) and not re.search(r"\b(junior|jr|intern|entry|associate)\b|e-?learning|content|course|curriculum", t):
        return None
    job["level"] = "Entry level" if intern or (early and (years or 0) <= 2) or (years is not None and years <= 1) else "Early career"
    job["years"] = years
    job["pay_low"], job["pay_high"], job["pay_unit"] = (pay[0], pay[1], pay[2]) if pay else (None, None, "")
    job["skills"] = [name for name, pattern in HAVE if re.search(pattern, low)]
    job["extras"] = [name for name, pattern in EXTRAS if re.search(pattern, low)][:6]

    notes = []
    if intern and credit:
        notes.append("Needs college credit. Check with your school and ask about pay")
    elif intern and not pay and not re.search(r"\bpaid (summer |spring |fall )?intern|stipend", low):
        notes.append("Pay is not listed, so ask if this internship is paid")
    if intern and re.search(r"return(ing)? to (school|campus|college|university|a degree|your studies|full-time)", low):
        notes.append("Ad wants students who go back to school after the internship")
    found = re.search(r"((?:expected |anticipated )?graduat\w+ (?:date )?(?:between|in|by|after|before|no earlier than)[^.;]{0,20}20\d\d[^.;]{0,30})", text, re.I)
    if found:
        notes.append("Graduation rule: " + found.group(1).strip())
    if not intern and re.search(r"(bachelor[^.;]{0,60}|degree )(is )?required|must have an? (completed |four[- ]year )?(bachelor|degree)", required_part(text), re.I):
        notes.append("Ad asks for a finished bachelor's degree")
    if years:
        notes.append("Asks for %d year%s of experience" % (years, "" if years == 1 else "s"))
    if remote == "maybe":
        notes.append("Ad mentions office days for some people. Check that fully remote is allowed")
    if re.search(r"\b(based|live|lives|located|candidates|reside)\b[^.]{0,30}\b(PST|MST|Pacific|Mountain)\b", text) and not re.search(r"\bEastern\b|\bEST\b|\bET\b", text):
        notes.append("Ad asks for Pacific or Mountain time zones")
    if re.search(r"\b(outbound|inbound|cold) call", low):
        notes.append("Ad mentions phone calls")
    if re.search(r"portfolio|work samples|links to (your )?(work|social)", low):
        notes.append("Have a portfolio or work samples ready")
    job["notes"] = notes
    job["out"], job["only"], job["listed"] = state_rules(job.pop("places", []), text)
    job["match"] = len(job["skills"]) >= 5 and (years or 0) <= 2
    return job


# ------------------------------------ remote and states ------------------------------------

REMOTE_PLACE = re.compile(r"\bremote\b|work (at|from) home|\bvirtual\b|telecommut|telework", re.I)
REMOTE_TEXT = re.compile(
    r"\b(100%|fully|full[- ]time) remote\b|work virtually full[- ]time|"
    r"\b(is|as) (a |an )?(\w+[- ]){0,2}(remote|work[- ](at|from)[- ]home)\b|"
    r"\bremote (position|role|opportunity|job)\b|\bremote[- ]eligible\b|may be performed remotely|"
    r"\b(position|role|job) (is|will be) (\w+ )?remote\b", re.I)
OFFICE_TEXT = re.compile(
    r"requires associates to be in[- ]office|this (is a|role is|position is)( a)? hybrid|"
    r"\bnot (a )?remote\b|remote (work )?is not|work location assignment:? ?(hybrid|on)", re.I)
HYBRID_DAYS = re.compile(
    r"\b(hybrid|onsite|on-site|in[- ]office)[^.]{0,60}\b(\d|two|three|four|five)\b[^.]{0,15} days", re.I)


def remote_status(places, remote_type, title, text):
    """Return 'yes', 'maybe' (hybrid near an office) or 'no'."""
    kind = remote_type or ""
    if kind:
        has_remote = REMOTE_PLACE.search(kind)
        if re.search("hybrid", kind, re.I):
            return "maybe" if has_remote else "no"
        if has_remote:
            return "yes"
        return "no"
    if OFFICE_TEXT.search(text):
        return "no"
    if REMOTE_PLACE.search(places + " " + title) or REMOTE_TEXT.search(text):
        return "maybe" if HYBRID_DAYS.search(text) else "yes"
    return "no"


CODES = ("AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|"
         "NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY")


CODE_OF = dict(zip(STATES.split("|"), (
    "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY "
    "NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY").split()))


def states_in(text):
    """Two-letter codes of the states named in some text."""
    # Longest names first, so "West Virginia" is not also read as "Virginia"
    names = re.findall(r"\b(%s)\b" % "|".join(sorted(CODE_OF, key=len, reverse=True)), text)
    return sorted({CODE_OF[n] for n in names})


def state_rules(places, text):
    """Return (states ruled out, only states allowed, states listed) for the website to use."""
    out, only, listed = set(), [], set()
    for found in re.finditer(r"\b(?:excluding|except(?: for)?|not (?:available|eligible|open) (?:in|to)(?: residents of)?) "
                             r"((?:%s)[^.]{0,160})" % STATES, text):
        out.update(states_in(found.group(1)))
    found = re.search(r"\b(?:must (?:\w+ )?|open to candidates who )(?:reside|live) (?:in|within)([^.]{0,200})", text, re.I)
    if found and not re.search(r"\b(or|unless|prefer\w*) [^.]*remote", found.group(1), re.I):
        only = states_in(found.group(1))
    commute = re.search(r"candidates not within a (?:reasonable )?commuting distance", text, re.I)
    for place in places:
        here = set(states_in(place)) | set(re.findall(r"\b(%s)\b" % CODES, place))
        if not here:
            listed = set()  # a nationwide listing
            break
        listed |= here
    if commute and listed and not only:
        only = sorted(listed)  # this employer only considers people near the offices it lists
    return sorted(out), only, sorted(listed)


# ------------------------------------ sources ------------------------------------

ABROAD = re.compile(
    r"\b(canada|toronto|vancouver|montreal|ottawa|united kingdom|uk|england|london|ireland|dublin|germany|berlin|munich|"
    r"france|paris|spain|madrid|barcelona|portugal|lisbon|netherlands|amsterdam|italy|poland|warsaw|krakow|romania|hungary|"
    r"budapest|czech\w*|prague|switzerland|sweden|denmark|israel|tel aviv|india|bengaluru|bangalore|mumbai|pune|hyderabad|delhi|"
    r"china|beijing|shanghai|japan|tokyo|korea|seoul|singapore|philippines|manila|australia|sydney|melbourne|new zealand|brazil|"
    r"mexico(?<!new mexico)|colombia|argentina|costa rica|latam|emea|apac|europe|serbia|ukraine|turkey|dubai|uae|taiwan|malaysia|"
    r"vietnam|thailand|indonesia|south africa|kenya|nigeria|egypt)\b", re.I)


def in_us(place):
    if re.search(r"\b(US|USA|U\.S\.|United States|North America)(?!\w)|\b(%s)\b|, (?!CA\b)(%s)\b" % (STATES, CODES), place):
        return True
    return not ABROAD.search(place)


def read_greenhouse(token):
    reply = get_json("https://boards-api.greenhouse.io/v1/boards/%s/jobs?content=true" % token)
    for item in reply["jobs"]:
        yield {"id": item["id"], "title": item.get("title"), "link": item.get("absolute_url"),
               "posted": item.get("first_published") or item.get("updated_at"),
               "places": [(item.get("location") or {}).get("name")] + [o.get("location") or o.get("name") for o in item.get("offices") or []
                          if REMOTE_PLACE.search(o.get("name") or "")],
               "text": item.get("content")}


def read_ashby(token):
    reply = get_json("https://api.ashbyhq.com/posting-api/job-board/%s?includeCompensation=true" % token)
    for item in reply["jobs"]:
        if item.get("isListed") is False:
            continue
        pay = None
        for part in (item.get("compensation") or {}).get("summaryComponents") or []:
            if (part.get("compensationType"), part.get("interval"), part.get("currencyCode")) == ("Salary", "1 YEAR", "USD"):
                low, high = part.get("minValue"), part.get("maxValue")
                pay = (low or high, high or low) if low or high else None
        kind = item.get("workplaceType") or ""
        yield {"id": item["id"], "title": item.get("title"), "link": item.get("jobUrl"), "posted": item.get("publishedAt"),
               "places": [item.get("location")] + [p.get("location") for p in item.get("secondaryLocations") or []],
               "kind": kind, "text": item.get("descriptionHtml") or item.get("descriptionPlain"), "pay": pay}


def read_lever(token):
    for item in get_json("https://api.lever.co/v0/postings/%s?mode=json" % token):
        if item.get("country") not in (None, "", "US"):
            continue
        groups, kind, salary = item.get("categories") or {}, item.get("workplaceType") or "", item.get("salaryRange") or {}
        pay = None
        if salary.get("currency") == "USD" and (salary.get("min") or 0) >= 40000 and salary.get("max"):
            pay = (salary["min"], salary["max"])
        text = " ".join([item.get("description") or ""] + ["%s %s" % (part.get("text"), part.get("content")) for part in item.get("lists") or []]
                        + [item.get("additional") or ""])
        yield {"id": item["id"], "title": item.get("text"), "link": item.get("hostedUrl"),
               "posted": datetime.fromtimestamp((item.get("createdAt") or 0) / 1000).date().isoformat(),
               "places": groups.get("allLocations") or [groups.get("location")],
               "kind": "" if kind == "unspecified" else kind, "text": text, "pay": pay}


READERS = {"greenhouse": read_greenhouse, "ashby": read_ashby, "lever": read_lever}


def oldest_day():
    return (date.today() - timedelta(days=DAYS_BACK)).isoformat()


def search_feed(name, service, token):
    listed = set()
    for item in READERS[service](token):
        title, posted = re.sub(r"\s+", " ", html.unescape(item["title"] or "")).strip(), (item["posted"] or "")[:10]
        if posted < oldest_day() or not find_area(title) or not item["link"]:
            continue
        places = [p for p in dict.fromkeys(item["places"]) if p]
        near = [p for p in places if in_us(p)]
        if places and not near:
            continue
        text = plain_text(item["text"])
        same = (title.lower(), text[:600])
        remote = remote_status(" ".join(near), item.get("kind"), title, text)
        if remote == "yes" and HYBRID_DAYS.search(text):
            remote = "maybe"
        if remote == "no" or same in listed:   # one opening is often repeated for each city
            continue
        listed.add(same)
        job = {"title": title, "company": name, "place": "; ".join(near[:3]) or "Remote", "posted": posted, "link": item["link"],
               "source": name, "via": "Company careers site", "req": str(item["id"]), "places": near}
        pay = item.get("pay")
        job = judge(job, text, (pay[0], pay[1], "year") if pay else find_pay(text), remote, "", "")
        if job:
            yield job


def board_remote(text):
    """These boards list only remote jobs, but some ads still describe office days."""
    return "no" if OFFICE_TEXT.search(text) else "maybe" if HYBRID_DAYS.search(text) else "yes"


def search_himalayas():
    seen, problems, searches = set(), [], BOARD_SEARCHES + EXTRA
    for words in searches:
        for page in range(1, 7):
            try:
                reply = get_json("https://himalayas.app/jobs/api/search?" + urllib.parse.urlencode(
                    {"q": words, "country": "US", "sort": "recent", "page": page}))
            except OutOfTime:
                raise
            except SourceError as error:
                problems.append(str(error))
                break
            found, newest = reply.get("jobs") or [], ""
            for item in found:
                posted = datetime.fromtimestamp(item.get("pubDate") or 0).date().isoformat()
                newest = max(newest, posted)
                title, link = plain_text(item.get("title")), item.get("applicationLink") or item.get("guid")
                key = item.get("guid") or link
                if not link or key in seen:
                    continue
                seen.add(key)
                if posted < oldest_day() or not find_area(title) or (item.get("expiryDate") or 9e12) < time.time():
                    continue
                text = plain_text(item.get("description"))
                job = {"title": title, "company": plain_text(item.get("companyName")) or "Unknown company",
                       "place": "Remote: " + ", ".join((item.get("locationRestrictions") or ["United States"])[:4]), "posted": posted,
                       "link": link, "source": "Himalayas", "via": "Himalayas"}
                pay = listed_pay(item.get("minSalary"), item.get("maxSalary"), item.get("currency"), item.get("salaryPeriod")) or find_pay(text)
                job = judge(job, text, pay, board_remote(text), item.get("employmentType"), " ".join(item.get("seniority") or []))
                if job:
                    yield job
            if len(found) < 20 or newest < oldest_day():
                break
    if problems:
        raise SourceError("%d of %d searches failed (%s)" % (len(problems), len(searches), problems[0]))


def search_jobicy():
    """Jobicy asks that it is credited and that links go to its own listing, which the website does."""
    seen = set()
    for wanted in ({"industry": "marketing,copywriting,design-multimedia"}, {"tag": "social media,instructional design,elearning,video editor"}):
        cursor = None
        for _ in range(6):
            query = dict(wanted, count=100, geo="usa", **({"cursor": cursor} if cursor else {}))
            reply = get_json("https://jobicy.com/api/jobs?" + urllib.parse.urlencode(query))
            for item in reply["jobs"]:
                title, posted = plain_text(item.get("jobTitle")), (item.get("pubDate") or "")[:10]
                if item["id"] in seen or posted < oldest_day() or not find_area(title):
                    continue
                seen.add(item["id"])
                text = plain_text(item.get("jobDescription"))
                job = {"title": title, "company": plain_text(item.get("companyName")) or "Unknown company",
                       "place": "Remote: " + (item.get("jobGeo") or "USA"), "posted": posted, "link": item["url"],
                       "source": "Jobicy", "via": "Jobicy"}
                pay = listed_pay(item.get("salaryMin"), item.get("salaryMax"), item.get("salaryCurrency"), item.get("salaryPeriod")) or find_pay(text)
                level = item.get("jobLevel") or ""
                job = judge(job, text, pay, board_remote(text), " ".join(item.get("jobType") or []), level if isinstance(level, str) else " ".join(level))
                if job:
                    yield job
            cursor = reply.get("nextCursor")
            if not cursor:
                break


def company_id(name):
    """Bring different spellings of one company together."""
    low = name.lower()
    for pattern, common in (
            (r"united ?health|\buhg\b|optum", "unitedhealth"), (r"\bcvs\b|aetna", "cvs"),
            (r"\bfl blue|florida blue|guidewell", "floridablue"), (r"\babb?ott?\b", "abbott"),
            (r"cigna|evernorth", "cigna"), (r"elevance|anthem|carelon", "elevance"),
            (r"\bhca\b", "hca"), (r"\bsana\b", "sana"), (r"met ?life", "metlife")):
        if re.search(pattern, low):
            return common
    low = re.sub(r"\b(the|inc|llc|corp\w*|company|group|health|healthcare|solutions)\b", " ", low)
    return re.sub(r"[^a-z0-9]", "", low) or re.sub(r"[^a-z0-9]", "", name.lower())


def job_key(job):
    """Company sites give a job ID, so two openings with one title stay separate."""
    key = company_id(job["company"]) + "|" + re.sub(r"[^a-z0-9]", "", job["title"].lower())
    return key + "|" + job["req"] if job.get("req") else key


def load_saved():
    try:
        with open(JOBS_FILE, encoding="utf-8") as saved:
            data = json.load(saved)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


# -------------------------------------- run --------------------------------------

def main():
    saved = load_saved()
    before, checks = saved.get("jobs") or {}, saved.get("sources") or {}
    clock = datetime.now(timezone.utc)
    now = clock.isoformat(timespec="seconds")
    began = saved.get("began") or now
    # Earlier jobs stay listed until their source has been checked again
    jobs = {k: j for k, j in before.items() if j["posted"] >= oldest_day()}
    found_now, worked = set(), 0
    sources = [(f[0], lambda f=f: search_feed(*f)) for f in FEEDS] + [("Jobicy", search_jobicy), ("Himalayas", search_himalayas)]
    waiting = [(name, search, True) for name, search in sources]
    while waiting:
        name, search, again = waiting.pop(0)
        print("Checking %s..." % name, flush=True)
        note = checks.setdefault(name, {})
        try:
            for job in search():
                key = job_key(job)
                plain = key.rsplit("|", 1)[0] if job.get("req") else key
                if key in found_now or not job.get("req") and any(k == plain or k.startswith(plain + "|") for k in found_now):
                    continue   # a job board repeating a job already found
                if job.get("req"):
                    jobs.pop(plain, None)
                found_now.add(key)
                job["found"] = before.get(key, {}).get("found") or now
                jobs[key] = job
                print("   %s | %s\n      %s" % (job["title"], job["company"], job["link"]), flush=True)
            jobs = {k: j for k, j in jobs.items() if j["source"] != name or k in found_now}  # drop jobs no longer listed
            worked += 1
            note.update(ok=now, why="")
        except OutOfTime:
            note["why"] = "the search ran out of time"
            break
        except SourceError as error:
            note["why"] = str(error)
            print("   %s: %s" % ("Will try again at the end" if again else "Not fully checked", error), flush=True)
            if again:
                waiting.append((name, search, False))
        except (KeyError, TypeError, AttributeError, ValueError) as error:
            note["why"] = "its job data has changed"
            print("   Skipped: this site's data has changed (%r)" % error, flush=True)
    names = [name for name, _ in sources]
    checks = {name: checks.get(name) or {} for name in names}
    late = (clock - timedelta(hours=30)).isoformat(timespec="seconds")
    problems = [{"name": n, "why": checks[n].get("why") or "not checked yet"} for n in names if (checks[n].get("ok") or "") < late]
    with open(JOBS_FILE, "w", encoding="utf-8") as out:
        json.dump({"searched": now, "began": began, "days": DAYS_BACK, "problems": problems, "sources": checks, "jobs": jobs}, out, indent=1)
    print("\nDone: %d jobs. %d of %d sources checked." % (len(jobs), worked, len(sources)))


if __name__ == "__main__":
    main()
