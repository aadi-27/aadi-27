"""Fetch public GitHub telemetry; update only the generated README block."""
from __future__ import annotations
import argparse, collections, datetime as dt, html, json, os, re, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
START, END = "<!-- PROFILE:START -->", "<!-- PROFILE:END -->"
BASE = "https://api.github.com"
PALETTE = ["#b57aff", "#60a5fa", "#e879f9", "#2dd4bf", "#fbbf24", "#f472b6", "#818cf8"]
QUERY = """query($login:String!) {
 user(login:$login) {
   contributionsCollection {
     startedAt endedAt restrictedContributionsCount totalCommitContributions
     totalPullRequestContributions totalIssueContributions totalPullRequestReviewContributions
     contributionCalendar { totalContributions weeks { contributionDays { date contributionCount weekday } } }
   }
 }
}"""

def request(token, path, params=None, body=None):
    url = BASE + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
               "User-Agent": "profile-telemetry", "Authorization": f"Bearer {token}"}
    data = None if body is None else json.dumps(body).encode()
    if data: headers["Content-Type"] = "application/json"
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data, headers), timeout=45) as res:
                return json.load(res)
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as error:
            status = getattr(error, "code", None)
            if attempt == 2 or (status is not None and status not in (429, 500, 502, 503, 504)):
                raise RuntimeError(f"GitHub API request failed: {path} ({status or type(error).__name__})") from None
            time.sleep(2 ** attempt)
    raise AssertionError("unreachable")

def fetch(token, username):
    def get(path, params=None):
        return request(token, path, params)
    repos = []
    page = 1
    while True:
        batch = get(f"/users/{username}/repos", {"type":"owner", "sort":"pushed", "per_page":100, "page":page})
        repos.extend(r for r in batch if not r["private"] and r["owner"]["login"].lower() == username.lower())
        if len(batch) < 100: break
        page += 1
    original = [r for r in repos if not r["fork"] and r["name"].lower() != username.lower()]
    languages = collections.Counter()
    for r in original:
        path = "/repos/" + urllib.parse.quote(r["full_name"], safe="/") + "/languages"
        languages.update(get(path))
    byte_total = sum(languages.values())
    langs = [{"name": n, "bytes": b, "percentage": round(b / byte_total * 100, 1)}
             for n,b in languages.most_common() if byte_total]
    def repo_row(r):
        return {"name": r["name"], "url": r["html_url"], "description": r["description"] or "",
                "language": r["language"] or "—", "stars":r["stargazers_count"], "forks":r["forks_count"],
                "pushed_at": r["pushed_at"], "fork":r["fork"], "archived":r["archived"]}
    original.sort(key=lambda r: r.get("pushed_at") or "", reverse=True)
    query = f"is:pr is:public author:{username} -user:{username}"
    def search(q, per_page=1):
        result = get("/search/issues", {"q":q, "sort":"updated", "order":"desc", "per_page":per_page})
        if result.get("incomplete_results"):
            raise RuntimeError("GitHub PR search returned incomplete results; leaving prior data unchanged")
        return result
    recent = search(query, 20)
    merged = search(query + " is:merged")["total_count"]
    opened = search(query + " is:open")["total_count"]
    closed = search(query + " is:closed")["total_count"]
    prs = []
    for p in recent["items"]:
        repo_name = p["repository_url"].split("/repos/",1)[1]
        if repo_name.split("/")[0].lower() == username.lower():
            raise RuntimeError("GitHub search did not honor external PR filter")
        pr = p["pull_request"]
        if p["state"] == "open": status = "open"
        else:
            if "merged_at" not in pr:
                pr = get("/repos/" + urllib.parse.quote(repo_name,safe="/") + "/pulls/" + str(p["number"]))
            status = "merged" if pr.get("merged_at") else "closed"
        prs.append({"title":p["title"],"repo":repo_name,"url":p["html_url"],"number":p["number"],
                    "status":status,"updated_at":p["updated_at"]})
    graphql = request(token, "/graphql", body={"query":QUERY,"variables":{"login":username}})
    if graphql.get("errors") or not graphql.get("data",{}).get("user"):
        raise RuntimeError("GitHub GraphQL contributions unavailable. See SETUP.md for token permissions.")
    c = graphql["data"]["user"]["contributionsCollection"]
    cal = c["contributionCalendar"]
    return {"ready": True, "username": username, "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "stats":{"repositories":len(repos),"original_repositories":len(original),
                     "stars":sum(r["stargazers_count"] for r in original),"forks":sum(r["forks_count"] for r in original),
                     "contributions":cal["totalContributions"], "commits":c["totalCommitContributions"],
                     "issues":c["totalIssueContributions"],"pull_requests":c["totalPullRequestContributions"],
                     "reviews":c["totalPullRequestReviewContributions"],
                     "external_open":opened,"external_merged":merged,"external_closed":max(0,closed-merged),
                     "external_total":recent["total_count"]},
            "period":{"start":c["startedAt"][:10],"end":c["endedAt"][:10]},
            "calendar":cal["weeks"],"languages":langs,"repos":[repo_row(r) for r in original],
            "all_repos":[repo_row(r) for r in repos], "prs":prs, "pr_limit":20}

def esc(value):
    return html.escape(str(value), quote=True)

def text(x,y,t,size=13,color="#b4a1c3",weight="normal",anchor="start"):
    return f'<text x="{x}" y="{y}" font-family="monospace" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{esc(t)}</text>'

def rect(x,y,w,h,fill,rx=4,stroke=None):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"'+(f' stroke="{stroke}"' if stroke else '')+'/>'

def dashboard(data):
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="370" viewBox="0 0 900 370" role="img"><title>GitHub telemetry dashboard</title>']
    out += [rect(1,1,898,368,"#000000",12,"#352044"),text(24,30,"GITHUB / TELEMETRY",15,"#b57aff","bold"),
            text(876,30,"PUBLIC SNAPSHOT" if data["ready"] else "AWAITING SYNC",11,"#b57aff",anchor="end")]
    stats=data.get("stats",{})
    for i,(label,key) in enumerate([("PUBLIC REPOS","repositories"),("STARS / ORIGINALS","stars"),("CONTRIBUTIONS / YEAR","contributions"),("EXTERNAL PRS MERGED","external_merged")]):
        x=24+i*216
        out += [rect(x,47,204,77,"#080709",7,"#352044"),text(x+13,69,label,10,"#b09ac2"),
                text(x+13,105,stats.get(key,"—"),29,"#cca4ff","bold")]
    out += [text(24,148,"CONTRIBUTION CALENDAR",12,"#b57aff","bold"),text(876,148,"Rolling year · GitHub calendar",11,"#ad98be",anchor="end")]
    levels=["#160c20","#36134e","#6626a2","#9646db","#d5a3ff"]
    weeks=data.get("calendar",[])
    if weeks:
        maximum=max((d["contributionCount"] for w in weeks for d in w["contributionDays"]),default=0)
        step=min(15.8, 846/max(1,len(weeks))); x0=27
        for i,w in enumerate(weeks):
            for d in w["contributionDays"]:
                count=d["contributionCount"]
                level=0 if count==0 else min(4,1+int(3*count/max(1,maximum)))
                x=round(x0+i*step,2); y=160+d["weekday"]*14
                out.append(f'<g><title>{esc(d["date"])}: {count}</title>{rect(x,y,12,12,levels[level],2)}</g>')
        out.append(text(24,274,"Less",10))
        for i,col in enumerate(levels):out.append(rect(64+i*15,264,11,11,col,2))
        out.append(text(145,274,"More",10))
        out.append(text(876,274,f'{data["period"]["start"]} — {data["period"]["end"]}',10,anchor="end"))
    else:
        out += [rect(24,160,852,112,"#080709",6),text(450,218,"No data yet — run the profile workflow",15,"#b09ac2",anchor="middle")]
    out += [text(24,300,"LANGUAGE MIX",12,"#b57aff","bold"),text(876,300,"Bytes · original repositories only",11,"#ad98be",anchor="end")]
    langs=data.get("languages",[])
    top=langs[:5]
    if len(langs)>5: top=top+[{"name":"Other","bytes":sum(l["bytes"] for l in langs[5:])}]
    if top:
        total=sum(l["bytes"] for l in top)
        x=24
        for i,l in enumerate(top):
            w=852*l["bytes"]/total
            out.append(rect(round(x,2),312,round(w,2),10,PALETTE[i],1))
            x+=w
            lx=24+(i%3)*288; ly=340+(i//3)*17
            out += [rect(lx,ly-9,9,9,PALETTE[i],2),text(lx+15,ly,f'{l["name"]} {l["bytes"]/total*100:.1f}%',11)]
    else: out += [rect(24,312,852,10,"#160c20"),text(24,345,"No language data available",12)]
    out.append("</svg>")
    return "".join(out)

def md(value):
    # Escape untrusted repository descriptions/titles for a Markdown table.
    s=" ".join(str(value).split())
    s=html.escape(s,quote=True)
    for c in ("\\","|","[","]","*","_","`","~"):
        s=s.replace(c,"\\"+c)
    return s

def github_link(url):
    parsed=urllib.parse.urlsplit(url)
    if parsed.scheme!="https" or parsed.netloc!="github.com":
        raise ValueError("Unexpected GitHub URL")
    return urllib.parse.quote(url,safe=":/?#=&%+-._~")

def command_block(command, content, opened=False):
    """GitHub-supported disclosure: native click-to-expand, not JavaScript."""
    return "\n".join([
        "<details open>" if opened else "<details>",
        f"<summary><code>visitor@{esc(command[0])}:~$ {esc(command[1])}</code></summary>",
        "", *content, "", "</details>", ""
    ])

def render_block(data):
    username = data.get("username", "aadi-27")
    plot = ['<img src="assets/dashboard.svg" width="100%" alt="Live GitHub telemetry dashboard"/>']
    commands = []
    def add(cmd, contents, opened=False):
        commands.append(command_block((username, cmd), contents, opened))
    if not data["ready"]:
        add("stats", plot + ["", "*Live data will appear after the first successful profile workflow.*"], True)
        for cmd in ("repos", "languages", "prs", "activity"):
            add(cmd, ["*Awaiting the next GitHub sync.*"])
        return "\n".join(commands)
    st = data["stats"]
    add("stats", plot + ["", "```text",
        f'Public repositories     {st["repositories"]}',
        f'Original repositories   {st["original_repositories"]}',
        f'Stars on originals      {st["stars"]}',
        f'Forks of originals      {st["forks"]}',
        f'Contribution count      {st["contributions"]}',
        f'Commit contributions    {st["commits"]}',
        f'External PRs merged     {st["external_merged"]}',
        "```", "", f'*Public snapshot · {data["updated_at"][:10]} UTC. Contribution counts cover the GitHub calendar period.*'], True)
    repos = data.get("all_repos", data["repos"])
    repo_lines = [f'**{len(repos)} public owned repositories**', "", "| Repository | Language | Stars |", "| :-- | :-- | --: |"]
    for r in repos:
        tag = " (fork)" if r.get("fork") else ""
        repo_lines.append(f'| [{md(r["name"])}]({github_link(r["url"])}){tag} | {md(r["language"])} | {r["stars"]} |')
    if not repos: repo_lines.append("| No public repositories | — | — |")
    add("repos", repo_lines)
    langs = ["| Language | Source bytes (%) |", "| :-- | --: |"]
    for l in data["languages"]:
        langs.append(f'| {md(l["name"])} | {l["percentage"]:.1f}% |')
    if not data["languages"]: langs.append("| No measured languages | — |")
    add("languages", langs + ["", "*Original public repositories only; forks and profile repository excluded.*"])
    for status in ("all", "open", "merged", "closed"):
        prs = data["prs"] if status=="all" else [p for p in data["prs"] if p["status"]==status]
        lines = [f'**External pull requests:** {st["external_open"]} open · {st["external_merged"]} merged · {st["external_closed"]} closed unmerged.',
                 "", "| Pull request | Status |", "| :-- | :-- |"]
        for p in prs:
            lines.append(f'| [{md(p["repo"])} #{p["number"]}: {md(p["title"])}]({github_link(p["url"])}) | {p["status"].upper()} |')
        if not prs: lines.append("| No matching PRs in the recent snapshot | — |")
        lines += ["", "*Latest 20 updated external PRs; totals use all matching public PRs.*"]
        add("prs" if status=="all" else "prs "+status, lines)
    active = [d for w in data["calendar"] for d in w["contributionDays"] if d["contributionCount"] > 0]
    add("activity", ["```text", f'Calendar:      {data["period"]["start"]} → {data["period"]["end"]}',
        f'Contributions: {st["contributions"]}', f'Active days:   {len(active)}',
        f'Peak day:      {max((d["contributionCount"] for d in active), default=0)}',
        f'Issues opened: {st["issues"]}', f'PRs opened:    {st["pull_requests"]}', f'PR reviews:    {st["reviews"]}',
        "```", "", "*The heatmap appears in the stats command above.*"])
    return "\n".join(commands)

def replace_block(readme,block):
    if readme.count(START)!=1 or readme.count(END)!=1 or readme.index(START)>readme.index(END):
        raise ValueError("Expected one ordered pair of README update markers")
    return readme[:readme.index(START)+len(START)]+"\n"+block+"\n"+readme[readme.index(END):]

def write(data):
    # Calculate everything before writing so API/format failures cannot overwrite good data.
    readme_file=ROOT/"README.md"
    new_readme=replace_block(readme_file.read_text(),render_block(data))
    svg=dashboard(data)
    config=json.loads((ROOT/"profile.json").read_text())
    payload=json.dumps({"profile":config,"github":data},indent=2,ensure_ascii=False)+"\n"
    (ROOT/"assets/dashboard.svg").write_text(svg)
    (ROOT/"docs/dashboard.svg").write_text(svg)
    (ROOT/"docs/data.json").write_text(payload)
    # A local offline fallback for opening index.html directly; text JSON is escaped for JS safety.
    (ROOT/"docs/data.js").write_text("window.PROFILE_DATA = "+json.dumps({"profile":config,"github":data},ensure_ascii=True)+";\n")
    readme_file.write_text(new_readme)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--initialize",action="store_true",help="Create explicit empty placeholder; no API calls")
    parser.add_argument("--from-snapshot",action="store_true",help="Render from existing docs/data.json without fetching or resetting telemetry")
    args=parser.parse_args()
    config=json.loads((ROOT/"profile.json").read_text())
    username=config["username"]
    if not re.fullmatch(r"[A-Za-z0-9-]{1,39}",username):raise ValueError("Invalid username")
    if args.initialize and args.from_snapshot: raise SystemExit("Choose one mode")
    if args.from_snapshot:
        data=json.loads((ROOT/"docs/data.json").read_text())["github"]
        if data.get("username") != username: raise SystemExit("Snapshot username mismatch")
    elif args.initialize:
        data={"ready":False,"username":username,"stats":{},"calendar":[],"languages":[],"repos":[],"all_repos":[],"prs":[]}
    else:
        token=os.environ.get("GITHUB_TOKEN")
        if not token:raise SystemExit("GITHUB_TOKEN is required; run via GitHub Actions or export a read-only token locally")
        data=fetch(token,username)
    write(data)
    print("Profile generated:", "GitHub snapshot" if data["ready"] else "awaiting first sync")

if __name__=="__main__":main()
