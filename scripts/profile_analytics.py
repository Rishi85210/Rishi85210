import os, json, urllib.request, html, datetime, pathlib, collections
USER = "Rishi85210"
OUT = pathlib.Path("generated")
OUT.mkdir(exist_ok=True)
def api(path, query=None):
    url = "https://api.github.com/" + path
    req = urllib.request.Request(url, data=json.dumps({"query":query}).encode() if query else None, headers={"Authorization":"Bearer "+os.environ["GH_TOKEN"],"Accept":"application/vnd.github+json","Content-Type":"application/json","User-Agent":"profile-analytics"})
    with urllib.request.urlopen(req, timeout=45) as response:
        return json.load(response)
def svg(name,title,body,w=480,h=180):
    (OUT/(name+".svg")).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="8" fill="#0d1117" stroke="#30363d"/><g font-family="Arial,sans-serif" font-size="14" fill="#e6edf3"><text x="20" y="30" font-size="19" fill="#58a6ff">{html.escape(title)}</text>{body}</g></svg>')
def lines(name,title,items):
    svg(name,title,"".join(f'<text x="20" y="{58+i*23}">{html.escape(str(v))}</text>' for i,v in enumerate(items)),h=max(120,75+23*len(items)))
u=api("users/"+USER)
repos=[]
for page in range(1,101):
    batch=api(f"users/{USER}/repos?per_page=100&page={page}&type=owner")
    repos.extend(x for x in batch if not x["fork"])
    if len(batch)<100: break
q='''{user(login:"Rishi85210"){contributionsCollection{totalCommitContributions totalPullRequestContributions totalIssueContributions contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}'''
result=api("graphql",q)
c=result["data"]["user"]["contributionsCollection"]
days=[d for w in c["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
lines("stats","GitHub statistics · past year",[f'Commits: {c["totalCommitContributions"]}',f'Pull requests: {c["totalPullRequestContributions"]}',f'Issues: {c["totalIssueContributions"]}',f'Public repositories: {u["public_repos"]}',f'Stars on owned non-fork repositories: {sum(x["stargazers_count"] for x in repos)}'])
langs=collections.Counter()
for repo in repos:
    langs.update(api("repos/"+repo["full_name"]+"/languages"))
total=sum(langs.values())
lines("languages","Top languages · repository bytes",[f"{k}: {v/total:.1%}" for k,v in langs.most_common(6)] or ["No language data"])
longest=run=0
for d in days:
    run=run+1 if d["contributionCount"] else 0
    longest=max(longest,run)
current=0
for i,d in enumerate(reversed(days)):
    if i==0 and not d["contributionCount"]: continue
    if not d["contributionCount"]: break
    current+=1
lines("streak","Contribution streak · past year",[f'Contributions: {c["contributionCalendar"]["totalContributions"]}',f'Current streak: {current} days',f'Longest streak: {longest} days'])
recent=days[-30:]
peak=max([d["contributionCount"] for d in recent]+[1])
points=" ".join(f'{25+i*30},{170-120*d["contributionCount"]/peak}' for i,d in enumerate(recent))
svg("activity","Contribution activity · last 30 days",f'<polyline points="{points}" fill="none" stroke="#39d353" stroke-width="2"/><text x="25" y="195">Daily contributions · peak {peak}</text>',930,210)
events=api("users/"+USER+"/events/public?per_page=30")
activity=[]
for e in events:
    if e.get("actor",{}).get("login","").endswith("[bot]"): continue
    name=e["repo"]["name"]
    activity.append(f'- {e["created_at"][:10]} — {e["type"].removesuffix("Event")} in [{name}](https://github.com/{name})')
    if len(activity)==8: break
projects=[]
for repo in sorted(repos,key=lambda x:(x["stargazers_count"],x["pushed_at"]),reverse=True):
    if repo["name"].lower()==USER.lower(): continue
    projects.append(f'- [{repo["name"]}]({repo["html_url"]}) — {repo["language"] or "Repository"} · ⭐ {repo["stargazers_count"]}')
    if len(projects)==4: break
p=pathlib.Path("README.md")
s=p.read_text()
for key,items in [("ACTIVITY",activity),("PROJECTS",projects)]:
    start=f"<!-- {key}:START -->"
    end=f"<!-- {key}:END -->"
    a,rest=s.split(start,1)
    _,z=rest.split(end,1)
    s=a+start+"\n"+"\n".join(items or ["No public data available."])+"\n"+end+z
p.write_text(s)
