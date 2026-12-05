import os, json, time, secrets
from flask import Flask, request, redirect, render_template_string, flash

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DB_PATH", os.path.join(BASE, "releases.json"))
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "Kyerg")
SITE_TITLE = os.environ.get("SITE_TITLE", "Strike Zone:Blitz")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "Kyerg123")

def load():
    try:
        with open(DB_PATH) as f:
            return json.load(f)
    except Exception:
        return []

def save(rows):
    with open(DB_PATH, "w") as f:
        json.dump(rows, f)

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{{ title }}</title>
<style>
:root{--bg:#f6f7f9;--card:#fff;--text:#14171c;--muted:#6a7380;--line:#e1e5ea;--accent:#2f6fed;--at:#fff}
@media(prefers-color-scheme:dark){:root{--bg:#12141a;--card:#1b1e26;--text:#eceff4;--muted:#98a2b3;--line:#2c313c;--accent:#6c9bff;--at:#0c1220}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:16px/1.5 system-ui,sans-serif}
main{max-width:720px;margin:0 auto;padding:24px 16px 48px}h1{margin:0 0 4px;font-size:24px}.sub{color:var(--muted);margin:0 0 20px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px;margin-bottom:16px}
label{display:block;font-size:13px;color:var(--muted);margin:12px 0 4px}
input,textarea{width:100%;padding:10px 12px;border:1px solid var(--line);border-radius:10px;background:var(--bg);color:var(--text);font:inherit}
textarea{min-height:110px}button,.btn{background:var(--accent);color:var(--at);border:0;border-radius:10px;padding:10px 16px;font:inherit;font-weight:600;cursor:pointer;text-decoration:none;display:inline-block}
.ghost{background:transparent;color:var(--muted);border:1px solid var(--line);font-weight:500;padding:6px 10px;font-size:13px}
.head{display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px}.ver{font-size:18px;font-weight:700}
.tag{font-size:12px;background:var(--accent);color:var(--at);border-radius:99px;padding:2px 10px;margin-left:8px}
.meta{color:var(--muted);font-size:13px}.log{white-space:pre-wrap;margin:10px 0 14px}.row{display:flex;gap:8px}
.flash{padding:10px 14px;border-radius:10px;margin-bottom:14px;background:var(--card);border:1px solid var(--line)}
summary{cursor:pointer;font-weight:600}
</style></head><body><main>
<h1>{{ title }}</h1><p class="sub">Newest version is always on top.</p>
{% for m in get_flashed_messages() %}<div class="flash">{{ m }}</div>{% endfor %}
<details class="card"><summary>Add new release (admin)</summary>
<form method="post" action="/add">
<label>Admin password</label><input type="password" name="password" required>
<label>Version name</label><input name="version" placeholder="e.g. 1.0.4" required>
<label>APK download link</label><input type="url" name="url" placeholder="https://..." required>
<label>Changelog</label><textarea name="changelog" required placeholder="- Fixed login bug"></textarea>
<p><button>Publish release</button></p></form></details>
{% if not rows %}<div class="card meta">No releases yet.</div>{% endif %}
{% for r in rows %}<div class="card"><div class="head"><div><span class="ver">v{{ r.version }}</span>
{% if loop.first %}<span class="tag">Latest</span>{% endif %}</div><div class="meta">{{ r.date }}</div></div>
<div class="log">{{ r.changelog }}</div>
<div class="row"><a class="btn" href="{{ r.url }}" target="_blank" rel="noopener">Download APK</a>
<form method="post" action="/delete/{{ r.id }}" onsubmit="var p=prompt('Admin password');if(!p)return false;this.password.value=p">
<input type="hidden" name="password"><button class="ghost">Delete</button></form></div></div>{% endfor %}
</main></body></html>"""

def check_pw():
    return secrets.compare_digest(request.form.get("password", ""), ADMIN_PASSWORD)

@app.route("/")
def index():
    return render_template_string(PAGE, rows=load(), title=SITE_TITLE)

@app.post("/add")
def add():
    if not check_pw():
        flash("Wrong password."); return redirect("/")
    version = request.form.get("version", "").strip().lstrip("vV")
    url = request.form.get("url", "").strip()
    log = request.form.get("changelog", "").strip()
    if not (version and log and url.startswith(("https://", "http://"))):
        flash("Need a version, a changelog and a valid link."); return redirect("/")
    rows = load()
    rows.append({"id": str(int(time.time() * 1000)), "version": version, "changelog": log, "url": url,
                 "date": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())})
    rows.sort(key=lambda r: r["id"], reverse=True)
    save(rows); flash(f"Release v{version} published."); return redirect("/")

@app.post("/delete/<rid>")
def delete(rid):
    if not check_pw():
        flash("Wrong password."); return redirect("/")
    save([r for r in load() if r["id"] != rid]); flash("Release deleted."); return redirect("/")
