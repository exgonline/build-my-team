"""START-HERE.html: the page for the person, to open in a browser. One file, nothing from the internet, no text without escaping."""
from __future__ import annotations

import re
from html import escape

from formats import start_lines
from render import HOME, checker_of, size, team_title, tidy, to_remove, tools_of

STYLE = """
:root{--ink:#16302b;--soft:#52685f;--paper:#f4f7f3;--card:#fff;--line:#cfdad2;--go:#0b6b50;--go-ink:#fff;--mark:#ffcf4a;--mark-ink:#3b2c00}
@media(prefers-color-scheme:dark){:root{--ink:#e8f0ea;--soft:#a5b8ad;--paper:#0f1a17;--card:#182622;--line:#30443d;--go:#6fd3ae;--go-ink:#07231a;--mark:#ffcf4a;--mark-ink:#3b2c00}}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:17px/1.55 ui-rounded,"SF Pro Rounded","Segoe UI",Roboto,system-ui,sans-serif}
main{max-width:1040px;margin:auto;padding:clamp(1.25rem,4vw,3.5rem)}
h1{font-size:clamp(2rem,6vw,3.4rem);line-height:1.05;letter-spacing:-.02em;margin:0 0 .75rem;text-wrap:balance}
h2{font-size:1.3rem;margin:0 0 .75rem}h3{font-size:1.02rem;margin:0}p{margin:0 0 .75rem;max-width:65ch}ul,ol{margin:0;padding-left:1.2rem}li{margin:.35rem 0;overflow-wrap:anywhere}
.lead{font-size:1.2rem;color:var(--soft)}section{margin-top:clamp(2rem,5vw,3.25rem)}
.start{background:var(--go);color:var(--go-ink);border-radius:20px;padding:clamp(1.25rem,3vw,2rem)}
.say{display:flex;gap:.75rem;align-items:center;flex-wrap:wrap;margin:.6rem 0}
.say code{background:var(--card);color:var(--ink);padding:.65rem .9rem;border-radius:10px;flex:1 1 16rem;overflow-wrap:anywhere}
button{font:inherit;font-weight:600;border:0;border-radius:10px;padding:.65rem 1.1rem;background:var(--mark);color:var(--mark-ink);cursor:pointer}
button:focus-visible{outline:3px solid var(--ink);outline-offset:2px}.start button:focus-visible{outline-color:var(--go-ink);outline-offset:2px}small{color:var(--soft)}.start small{color:inherit}
.people{margin-top:1.75rem;display:grid;gap:1rem;justify-items:center;text-align:center}
.row{display:flex;flex-wrap:wrap;gap:1rem;justify-content:center;width:100%}
.who{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:1rem 1.15rem;flex:0 1 15.5rem;text-align:left}
.who p{font-size:.95rem;color:var(--soft);margin:.35rem 0 0}.who.you{background:var(--ink);color:var(--paper);border:0;text-align:center}
.who.checks{border:2px dashed var(--go)}.who small{display:block;margin-top:.5rem}code{font-size:.92em}.link{color:var(--soft);font-size:.95rem}
.two{display:grid;gap:clamp(1.5rem,4vw,3rem);grid-template-columns:repeat(auto-fit,minmax(min(100%,19rem),1fr))}
details{border-top:1px solid var(--line);padding:1rem 0}summary{font-weight:600;cursor:pointer}details>*:not(summary){margin-top:.75rem}
.unseen{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
@media print{details::details-content{content-visibility:visible;display:block}button{display:none}.start{background:none;color:var(--ink);border:2px solid var(--ink)}body{background:#fff}}
""".strip()

SCRIPT = """
document.querySelectorAll('button').forEach(function(b){b.addEventListener('click',function(){
var c=b.parentNode.querySelector('code'),tell=function(t){b.textContent=t;document.getElementById('said').textContent=t},done=function(){tell('Copied')},pick=function(){var r=document.createRange();r.selectNodeContents(c);
var s=getSelection();s.removeAllRanges();s.addRange(r);try{if(document.execCommand('copy'))done();else tell('Now press copy')}catch(e){tell('Now press copy')}};
if(navigator.clipboard&&window.isSecureContext)navigator.clipboard.writeText(c.textContent).then(done,pick);else pick()})});
""".strip()


def rich(text: str) -> str:
    """Escaped first. Then `this` is shown as a file name, and nothing else is ever markup."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", escape(text))


def items(texts: list[str]) -> str:
    return "<ul>" + "".join(f"<li>{rich(text)}</li>" for text in texts) + "</ul>"


def say(text: str, label: str = "") -> str:
    return f'{f"<small>{escape(label)}</small>" if label else ""}<div class="say"><code>{escape(text)}</code><button type="button" aria-label="Copy: {escape(text)}">Copy</button></div>'


def person(plan: dict, role: dict) -> str:
    titles = {other["id"]: other["title"] for other in plan["roles"]}
    checker = checker_of(plan, role)
    looks_after = "; ".join(role.get("owns", [])) or role["mission"]
    tools = set(tools_of(role)) if role["kind"] != "lead" else set()
    notes = [f"Checked by: {titles[checker]}"] if checker in titles else []
    notes += ["May look things up on the internet"] if tools & {"WebSearch", "WebFetch"} else []
    notes += ["May run programs on this computer"] if "Bash" in tools else []
    notes += ["May use a connected service"] if any(tool.startswith("mcp__") for tool in tools) else []
    if role["kind"] == "reviewer":
        notes.append("Changes nothing itself")
    return (
        f'<div class="who{" checks" if role["kind"] == "reviewer" else ""}"><h3>{escape(role["title"])}</h3><p>{rich(looks_after)}</p>'
        + "".join(f"<small>{escape(note)}</small>" for note in notes) + "</div>"
    )


def picture(plan: dict) -> str:
    lead = next(role for role in plan["roles"] if role["kind"] == "lead")
    workers = [role for role in plan["roles"] if role["kind"] in ("maker", "helper")]
    checkers = [role for role in plan["roles"] if role["kind"] == "reviewer"]
    owner = plan["owner"][:1].upper() + plan["owner"][1:]
    rows = [f'<div class="who you"><h3>{escape(owner)}</h3></div>', '<div class="link">asks for work, and decides</div>', person(plan, lead)]
    if workers:
        rows += ['<div class="link">hands out the work</div>', f'<div class="row">{"".join(person(plan, role) for role in workers)}</div>']
    if checkers:
        rows += ['<div class="link">the work is checked by</div>', f'<div class="row">{"".join(person(plan, role) for role in checkers)}</div>']
    return f'<div class="people">{"".join(rows)}</div>'


def render_webpage(plan: dict, made: list[str], look_first: tuple[str, ...] = ()) -> str:
    plan = tidy(plan)
    name, title = plan["name"], team_title(plan)
    starts = [line.split(": ", 1) for line in start_lines(plan)]
    commands = "".join(say(command.strip("`"), "" if len(starts) == 1 else f"In {tool}") for tool, command in starts)
    jobs = "".join(say(job["title"]) for job in plan.get("first_jobs", []))
    mine, others = to_remove(plan, made, look_first)
    private = [*plan.get("private", []), "Health, money and family matters of any person, also when you didn't mention them"]
    originals = f"<div><h2>Never changed</h2>{items(plan['originals'])}</div>" if plan.get("originals") else ""
    why = f"<p>{rich(plan['why_this_size'])}</p>" if plan.get("why_this_size") else ""
    look = f"<p>These were here before, or somebody changed them. Look at them before you delete them:</p>{items(others)}" if others else ""
    heading = title[4:].replace("-", " ")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>{escape(heading[:1].upper() + heading[1:])}</title><style>{STYLE}</style></head><body><main>
<header><h1>{escape(heading[:1].upper() + heading[1:])}</h1><p class="lead">{rich(plan["purpose"])}</p></header>
<section class="start"><h2>Start</h2><p>Open your AI tool in this project's folder, start a new chat, and type:</p>{commands}
{f"<p>Then say what you want. For example:</p>{jobs}" if jobs else "<p>Then say what you want, in your own words.</p>"}</section>
<section><h2>Who does what</h2>{why}{picture(plan)}</section>
<section class="two"><div><h2>The AI never does or decides this: you do</h2>{items(plan["owner_only"])}</div>
<div><h2>Kept private</h2>{items(private)}</div>{originals}</section>
<section><details open><summary>What to know</summary><ul>
<li>These limits are instructions to an AI, not locks. Keep a copy of files you can't lose.</li>
<li>What the AI reads goes to the company behind it, as with anything you type.</li>
<li>Wrong or missing something? Say so, and ask the AI to write it down.</li></ul></details>
<details><summary>Change it</summary><p>Tell your AI, and finish the sentence:</p>{say(f"Use the skill build-my-team from {HOME} to change my team in team/{name}/. I want ...")}
<p>Not sure what to change? Ask:</p>{say(f"Use the skill build-my-team from {HOME} to tell me how my team in team/{name}/ is doing.")}</details>
<details><summary>Stop using it</summary><p>Delete the folder <code>team/{name}/</code>, which holds the AI's own notes, and these pages. Your own files stay.</p>{items(mine)}{look}</details></section>
<p id="said" role="status" class="unseen"></p></main><script>{SCRIPT}</script></body></html>
"""
