#!/usr/bin/env python3
"""One-off broader search after the CV update (Dec 2026). Ignores seen-jobs state, relaxes the
negative filter to admit finance-data/BI/systems roles, and ranks all live in-range postings by fit.
Read-only against LinkedIn. Writes data/refind-<date>.md."""
import re, json, time, html, subprocess, urllib.parse, datetime, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = datetime.date.today().isoformat()
KW = ["Senior FP&A","FP&A Manager","Financial Planning and Analysis","Finance Business Partner","Business Analyst finance","MIS Analyst","Financial Analyst","Management Reporting","Commercial Finance","Financial Planning Analyst","Senior Financial Analyst","Business Finance",
 "Finance Business Intelligence","Finance Data Analyst","Reporting Analyst finance","MIS Reporting Automation","Power BI Finance","Finance Systems Analyst","Business Systems Analyst finance","Financial Reporting Analyst","Revenue Analyst","Pricing Analyst","Finance Analytics","Credit Control Analyst","Receivables Analyst","Financial Modelling","Finance Transformation","Finance Automation"]
LOCS = ["New Delhi, Delhi, India","Gurugram, Haryana, India"]
POS = re.compile(r"fp&a|fpa|financial planning|business partner|financial analyst|finance analyst|business analyst|\bmis\b|management report|financial report|reporting|commercial finance|business finance|planning|budget|forecast|finance manager|analyst|finance|financial model|pricing|revenue|receivable|credit control|automation|systems", re.I)
NEG = re.compile(r"intern\b|internship|trainee|fresher|junior|jr\b|data scientist|software|engineer|developer|sales|marketing|\bhr\b|recruit|devops|scrum|salesforce|security|\bqa\b|\btax\b|audit|accounts payable|payroll|delivery operations|investment|equity|portfolio|banking|actuar|legal|supply chain|logistics|clinical|hr |talent", re.I)
ABOVE = re.compile(r"senior manager|\bavp\b|vice president|\bvp\b|director|head of|general manager|\bdgm\b|\bagm\b|associate director|controller|\blead\b.*manager", re.I)
LOC = re.compile(r"delhi|gurgaon|gurugram", re.I)
TOOLS = ["SQL","Power BI","Tableau","Hyperion","Anaplan","SAP","Oracle","Python","Excel","Workday","Adaptive","Power Query","VBA","PostgreSQL","Looker"]
def curl(u): return subprocess.run(["curl","-sS","-m","25","-A","Mozilla/5.0",u],capture_output=True,text=True).stdout
def search():
    out = {}
    for loc in LOCS:
        for kw in KW:
            for start in (0, 25):
                u = "https://www.linkedin.com/jobs/search/?" + urllib.parse.urlencode({"keywords":kw,"location":loc,"f_TPR":"r2592000","start":start})
                for c in re.split(r'<li>\s*<div class="base-card', curl(u))[1:]:
                    g = lambda p: (re.search(p, c, re.S) or [None, ""])[1]
                    link = g(r'href="(https://[a-z.]*linkedin.com/jobs/view/[^"?]*)')
                    if link: out[link] = dict(title=html.unescape(g(r'base-search-card__title">\s*(.*?)\s*<').strip()), company=html.unescape(re.sub(r'<.*?>','',g(r'base-search-card__subtitle">(.*?)</h4>')).strip()), location=html.unescape(g(r'job-search-card__location">\s*(.*?)\s*<').strip()), url=link, posted=g(r'datetime="([^"]*)"'))
                time.sleep(1.2)
    return out
def detail(u):
    t = curl(u)
    m = re.search(r'show-more-less-html__markup[^>]*>(.*?)</div>', t, re.S)
    d = html.unescape(re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',m.group(1)))) if m else ""
    yrs = [int(a) for a,b in re.findall(r'(\d{1,2})\s*(?:\+|-|to|–)?\s*(\d{1,2})?\s*\+?\s*(?:years|yrs)', d, re.I) if int(a) <= 15][:3]
    must = bool(re.search(r'(must have|mandatory|required|essential)[^.]{0,60}\b(CA|CPA|ACCA|CMA|MBA|chartered)\b|\b(CA|CPA|ACCA|CMA|MBA|chartered accountant)\b[^.]{0,40}(required|must|mandatory)', d, re.I))
    quals = sorted(set(k.upper() for k in re.findall(r'\b(CA|CPA|ACCA|CMA|MBA|CFA|Chartered Accountant)\b', d, re.I)))
    tools = sorted(set(k for k in TOOLS if re.search(r'\b'+re.escape(k)+r'\b', d, re.I)))
    return dict(yrs=yrs, quals=quals, qual_required=must, tools=tools, jd=d)
def score(j):
    s = 0; t = j["title"].lower()
    if re.search(r"fp&a|financial planning|business finance|finance business partner|commercial finance", t): s += 4
    elif re.search(r"mis|management report|financial analyst|finance analyst|reporting|business analyst|finance", t): s += 2
    s += min(3, len(set(j["tools"]) & {"SQL","Power BI","Excel","Power Query","VBA","Python","PostgreSQL","Tableau"}))
    if j["qual_required"]: s -= 6
    elif j["quals"]: s -= 2
    ys = j["yrs"]
    if ys:
        lo = min(ys)
        if 4 <= lo <= 8: s += 2
        elif lo <= 3: s -= 1
        elif lo >= 10: s -= 3
    return s
def main():
    found = search()
    cand = {u:j for u,j in found.items() if LOC.search(j["location"]) and not re.search("noida", j["location"], re.I) and POS.search(j["title"]) and not NEG.search(j["title"])}
    seen_k = {}; 
    for u,j in cand.items():
        k = (re.sub(r"\W+","",j["company"]).lower(), re.sub(r"\W+","",j["title"]).lower()); seen_k.setdefault(k, j)
    uniq = list(seen_k.values()); ir = [j for j in uniq if not ABOVE.search(j["title"])]; ab = [j for j in uniq if ABOVE.search(j["title"])]
    for j in ir: j.update(detail(j["url"])); time.sleep(1.0); j["score"] = score(j)
    ir.sort(key=lambda j:(-j["score"], j["posted"]), reverse=False)
    L = [f"# Refind {TODAY}: broader search with the updated CV (Delhi and Gurgaon, Noida excluded)\n", f"{len(found)} postings from the last 30 days, {len(cand)} passed the title filters, {len(uniq)} unique company and title pairs, {len(ir)} in range, {len(ab)} above band.\nRanked by title fit, tool overlap with the CV, qualification flags and years asked. LinkedIn only: confirm each on the employer's careers page. No salary stated in most.\n", f"## In range ({len(ir)})\n", "| Score | Role | Company | Where | Posted | Years | Quals | Tools | Link |", "|---|---|---|---|---|---|---|---|---|"]
    for j in ir:
        q = (("**REQUIRED** " if j["qual_required"] else "") + ", ".join(j["quals"])) if j["quals"] else "none seen"
        L.append(f"| {j['score']} | {j['title']} | {j['company']} | {j['location']} | {j['posted']} | {', '.join(map(str,j['yrs'])) or 'n/s'} | {q} | {', '.join(j['tools']) or '-'} | {j['url']} |")
    L.append(f"\n## Above your band ({len(ab)})\n")
    for j in ab: L.append(f"- {j['title']} | {j['company']} | {j['location']} | {j['posted']} | {j['url']}")
    open(f"{ROOT}/data/refind-{TODAY}.md","w").write("\n".join(L)+"\n")
    json.dump(ir, open(f"{ROOT}/data/refind-{TODAY}.json","w"), indent=1)
    print(json.dumps(dict(found=len(found), matched=len(cand), unique=len(uniq), in_range=len(ir), above=len(ab))))
main()
