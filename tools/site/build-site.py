"""Build the GitHub Pages site for the repository.

Run from the repository root:  python tools/site/build-site.py

What it does (idempotent - safe to re-run after any lesson changes):
  1. index.html                      landing page with one card per topic
  2. <Tema>/index.html               topic page: PDF, deck, chapters, lesson TOCs
  3. <Tema>/nastava/lekcije-uzivo/*.md -> *.html  (pandoc + callouts.lua)
  4. injects a navigation bar (home / topic / prev / next) into every lesson
     and cheat-sheet HTML, between <!-- site-nav --> markers.

Requires pandoc on PATH.
"""
import html
import pathlib
import re
import subprocess
from urllib.parse import quote

ROOT = pathlib.Path(__file__).resolve().parents[2]
LUA = pathlib.Path(__file__).with_name("callouts.lua")
REPO = "https://github.com/PetarBrajkovic/mysql-dbms"

TOPICS = [
    {
        "dir": "Tema 1. - Obrada upita (query processing) u MySQL",
        "num": 1,
        "short": "Obrada upita",
        "title": "Obrada upita (query processing) u MySQL-u",
        "desc": "Kako MySQL od deklarativnog SQL upita dolazi do plana izvršavanja i kako taj plan "
                "izvršava: serverski sloj i mehanizam skladištenja, optimizator zasnovan na ceni, "
                "EXPLAIN i EXPLAIN ANALYZE, model iteratora i mesta na kojima MySQL odstupa od "
                "udžbeničkog obrasca.",
        "pdf": "Obrada upita u MySQL.pdf",
        "pptx": "prezentacija/obrada-upita-odbrana.pptx",
        "live": {},
    },
    {
        "dir": "Tema 2. - Kontrola pristupa i sigurnosni modeli u MySQL bazi podataka",
        "num": 2,
        "short": "Kontrola pristupa",
        "title": "Kontrola pristupa i sigurnosni modeli u MySQL bazi podataka",
        "desc": "Klasični modeli kontrole pristupa (DAC, MAC, RBAC) i način na koji ih MySQL "
                "ostvaruje: sistem privilegija i uloga, fino-granularna kontrola pristupa i "
                "red-level security, sprovođenje bezbednosnih politika, audit logging i "
                "bezbednosni modeli za multi-tenant sisteme.",
        "pdf": "Kontrola pristupa i sigurnosni modeli u MySQL.pdf",
        "pptx": "prezentacija/kontrola-pristupa-odbrana.pptx",
        "live": {
            "0002": "Privilegije i uloge",
            "0003": "Fino-granularna kontrola pristupa i red-level security",
            "0004": "Sprovođenje bezbednosnih politika",
            "0005": "Audit logging",
            "0006": "Multi-tenant bezbednosni modeli",
        },
    },
    {
        "dir": "Tema 3. - Replikacija i distribuirana konzistentnost u MySQL",
        "num": 3,
        "short": "Replikacija",
        "title": "Replikacija i distribuirana konzistentnost u MySQL-u",
        "desc": "Kako MySQL replikuje podatke i šta pri tome garantuje: modeli konzistentnosti i "
                "CAP/PACELC, binarni log i GTID, semisinhrona replikacija, Group Replication, "
                "InnoDB ClusterSet i skaliranje čitanja uz kašnjenje replikacije.",
        "pdf": "Replikacija i distribuirana konzistentnost u MySQL.pdf",
        "pptx": "prezentacija/replikacija-odbrana.pptx",
        "live": {
            "0003": "Teorijski okvir: modeli konzistentnosti, CAP/PACELC",
            "0004": "Binarni log, GTID i asinhrona replikacija",
            "0005": "Postojanost: WAL, fsync i dvofazno komitovanje",
            "0006": "Semisinhrona potvrda",
            "0007": "Group Replication",
            "0008": "Geo-distribuirana replikacija i InnoDB ClusterSet",
            "0009": "Skaliranje čitanja i kašnjenje replikacije",
        },
        # cheat sheets have no numeric prefix here - order them like the lessons
        "cheat_order": ["modeli-konzistentnosti", "binarni-log-gtid-niti", "postojanost-matrica",
                        "semisinhrona-potvrda", "group-replication", "clusterset",
                        "kasnjenje-i-citanje"],
    },
]

SECTIONS = {  # folder -> (label, singular for the pager)
    "lekcije": "Lekcije",
    "lekcije-uzivo": "Lekcije uživo",
    "podsetnici": "Podsetnici",
}

NAV_START, NAV_END = "<!-- site-nav -->", "<!-- /site-nav -->"
CSS_TAG = '<link rel="stylesheet" href="../../../assets/site.css"> <!-- site-css -->'
MERMAID = """<script type="module">
import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
document.querySelectorAll("pre.mermaid").forEach(p => { p.textContent = p.textContent; });
mermaid.initialize({ startOnLoad: false, theme: "neutral" });
await mermaid.run({ querySelector: "pre.mermaid" });
</script>"""

e = html.escape


def gh_tree(*parts):
    return f"{REPO}/tree/master/" + "/".join(quote(p) for p in parts)


def chapters(topic):
    rad = (ROOT / topic["dir"] / "rad.md").read_text(encoding="utf-8")
    return [m for m in re.findall(r"^# (\d+\. .+)$", rad, re.M)]


def html_title(path):
    m = re.search(r"<title>(.*?)</title>", path.read_text(encoding="utf-8"), re.S)
    t = html.unescape(m.group(1).strip()) if m else path.stem
    # drop "Lekcija 01 — ", "Referentna kartica 02 — ", "Referentni list · " ...
    t = re.sub(r"^(Lekcija|Referenca|Referentna kartica|Referentni list|Kartica)\s*\d*\s*[—·-]\s*",
               "", t).strip()
    return t[:1].upper() + t[1:]


def section_items(topic, section):
    """Ordered list of (filename.html, title) for one section of a topic."""
    folder = ROOT / topic["dir"] / "nastava" / section
    if not folder.is_dir():
        return []
    if section == "lekcije-uzivo":
        return [(f"{md.stem}.html", topic["live"].get(md.stem[:4], md.stem))
                for md in sorted(folder.glob("*.md"))]
    files = sorted(folder.glob("*.html"))
    order = topic.get("cheat_order") if section == "podsetnici" else None
    if order:
        files.sort(key=lambda p: order.index(p.stem) if p.stem in order else 99)
    return [(p.name, html_title(p)) for p in files]


def nav_html(topic, section, items, idx, bottom=False):
    prev_ = items[idx - 1] if idx > 0 else None
    next_ = items[idx + 1] if idx + 1 < len(items) else None
    sec = SECTIONS[section]
    anchor = {"lekcije": "lekcije", "lekcije-uzivo": "uzivo", "podsetnici": "podsetnici"}[section]
    crumbs = (f'<span class="crumbs"><a href="../../../index.html">Početna</a>'
              f'<span class="sep">›</span><a href="../../index.html">Tema {topic["num"]}: {e(topic["short"])}</a>'
              f'<span class="sep">›</span><a href="../../index.html#{anchor}">{sec}</a></span>')
    p = (f'<a href="{e(prev_[0])}" title="{e(prev_[1])}">← Prethodna</a>' if prev_
         else '<span class="off">← Prethodna</span>')
    n = (f'<a href="{e(next_[0])}" title="{e(next_[1])}">Sledeća →</a>' if next_
         else '<span class="off">Sledeća →</span>')
    cls = "site-nav site-nav-bottom" if bottom else "site-nav"
    return f'<nav class="{cls}">{crumbs}<span class="pager">{p}{n}</span></nav>'


def inject_nav(path, nav_top, nav_bottom):
    s = path.read_text(encoding="utf-8")
    s = re.sub(re.escape(NAV_START) + r".*?" + re.escape(NAV_END) + r"\n?", "", s, flags=re.S)
    if "<!-- site-css -->" not in s:
        s = s.replace("</head>", CSS_TAG + "\n</head>", 1)
    s = re.sub(r"(<body[^>]*>)", lambda m: f"{m.group(1)}\n{NAV_START}{nav_top}{NAV_END}", s, count=1)
    s = s.replace("</body>", f"{NAV_START}{nav_bottom}{NAV_END}\n</body>", 1)
    path.write_text(s, encoding="utf-8", newline="")


def page(title, body, css_prefix, extra_head="", body_class="site-page"):
    return f"""<!DOCTYPE html>
<html lang="sr-Latn">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<link rel="stylesheet" href="{css_prefix}assets/lesson.css">
<link rel="stylesheet" href="{css_prefix}assets/site.css">
{extra_head}</head>
<body class="{body_class}">
{body}
<footer class="site-footer">Petar Brajković · Sistemi baza podataka · Elektronski fakultet, Univerzitet u Nišu ·
<a href="{REPO}">izvorni kod na GitHub-u</a></footer>
</body>
</html>
"""


def build_live(topic, items):
    folder = ROOT / topic["dir"] / "nastava" / "lekcije-uzivo"
    for i, (name, title) in enumerate(items):
        md = folder / (name[:-5] + ".md")
        frag = subprocess.run(
            ["pandoc", str(md), "-f", "markdown-tex_math_dollars-yaml_metadata_block-blank_before_blockquote",
             "-t", "html5", "--lua-filter", str(LUA), "--wrap=none"],
            check=True, capture_output=True, text=True, encoding="utf-8").stdout
        body = (f"{NAV_START}{nav_html(topic, 'lekcije-uzivo', items, i)}{NAV_END}\n"
                f'<p class="kicker">Lekcija uživo · Tema {topic["num"]}</p>\n'
                f"<h1>{e(title)}</h1>\n"
                f'<p class="subtitle live-intro">Zapis sesije sa AI tutorom, onako kako se odvijala: '
                f"pitanja, objašnjenja, kvizovi i odgovori. Uvodni deo sadrži uputstva tutoru na "
                f"engleskom.</p>\n<div class=\"live\">\n{frag}\n</div>\n"
                f"{NAV_START}{nav_html(topic, 'lekcije-uzivo', items, i, bottom=True)}{NAV_END}")
        (folder / name).write_text(page(f"{title} — lekcija uživo", body, "../../../", MERMAID, "live-page"),
                                   encoding="utf-8", newline="")


def toc(items, section, note=""):
    lis = "\n".join(f'<li><a href="nastava/{section}/{quote(n)}">{e(t)}</a></li>' for n, t in items)
    return f"{note}<ol class=\"toc\">\n{lis}\n</ol>"


def build_topic(topic):
    d = topic["dir"]
    secs = {s: section_items(topic, s) for s in SECTIONS}

    if secs["lekcije-uzivo"]:
        build_live(topic, secs["lekcije-uzivo"])
    for s in ("lekcije", "podsetnici"):
        items = secs[s]
        for i, (name, _) in enumerate(items):
            inject_nav(ROOT / d / "nastava" / s / name,
                       nav_html(topic, s, items, i), nav_html(topic, s, items, i, bottom=True))

    ch = "\n".join(f"<li>{e(c.split('. ', 1)[1])}</li>" for c in chapters(topic))
    parts = [
        f'<nav class="site-nav"><span class="crumbs"><a href="../index.html">Početna</a>'
        f'<span class="sep">›</span>Tema {topic["num"]}</span></nav>',
        f'<p class="kicker">Tema {topic["num"]}</p>',
        f'<h1>{e(topic["title"])}</h1>',
        f'<p class="lead">{e(topic["desc"])}</p>',
        '<div class="downloads">'
        f'<a class="btn primary" href="{quote(topic["pdf"])}">Rad (PDF)</a>'
        f'<a class="btn" href="{quote(topic["pptx"])}" download>Prezentacija (PPTX)</a>'
        f'<a class="btn" href="{gh_tree(d, "examples")}">Primeri (SQL)</a>'
        f'<a class="btn" href="{gh_tree(d)}">Izvorni fajlovi</a>'
        "</div>",
        f'<h2>Sadržaj rada</h2>\n<ol class="chapters">\n{ch}\n</ol>',
        '<h2 id="lekcije">Lekcije</h2>',
        toc(secs["lekcije"], "lekcije",
            '<p class="muted">Interaktivne stranice sa objašnjenjima, slikama i kvizovima. '
            "Za svako poglavlje lekcija je urađena pre pisanja.</p>"),
    ]
    if secs["lekcije-uzivo"]:
        parts += ['<h2 id="uzivo">Lekcije uživo</h2>',
                  toc(secs["lekcije-uzivo"], "lekcije-uzivo",
                      '<p class="muted">Zapisi sesija sa AI tutorom iz kojih su lekcije nastale.</p>')]
    parts += ['<h2 id="podsetnici">Podsetnici</h2>',
              toc(secs["podsetnici"], "podsetnici",
                  '<p class="muted">Sažete kartice za brzo ponavljanje, po jedna uz svaku lekciju.</p>')]
    (ROOT / d / "index.html").write_text(
        page(f"Tema {topic['num']}: {topic['title']}", "\n".join(parts), "../"),
        encoding="utf-8", newline="")
    return secs


def build_home(counts):
    cards = "\n".join(
        f'<a class="card" href="{quote(t["dir"])}/index.html"><span class="num">Tema {t["num"]}</span>'
        f'<h3>{e(t["title"])}</h3><p>{e(t["desc"])}</p>'
        f'<p class="muted" style="margin-top:.5rem">{c}</p></a>'
        for t, c in zip(TOPICS, counts))
    body = f"""<div class="brand"><img src="assets/logo-univerzitet-nis.png" alt="Univerzitet u Nišu">
<img src="assets/logo-elektronski-fakultet.png" alt="Elektronski fakultet u Nišu">
<span>Univerzitet u Nišu<br>Elektronski fakultet</span></div>
<p class="kicker">Sistemi baza podataka · seminarski radovi</p>
<h1>MySQL iznutra: obrada upita, kontrola pristupa i replikacija</h1>
<p class="subtitle">Petar Brajković</p>
<p class="lead">Tri seminarska rada o MySQL-u. Uz svaki rad nalaze se prezentacija za odbranu,
SQL primeri kojima su dobijeni rezultati iz rada i lekcije kroz koje je gradivo savladano pre pisanja.</p>
<div class="cards">
{cards}
</div>
<h2>Kako su radovi nastajali</h2>
<p>Svako poglavlje nastalo je u istom ciklusu. Prvo je gradivo savladano kroz <strong>lekciju</strong>:
interaktivnu HTML stranicu sa objašnjenjima, slikama i kvizovima, urađenu sa AI tutorom.
<strong>Lekcije uživo</strong> su zapisi tih sesija, a <strong>podsetnici</strong> su sažete kartice za
ponavljanje. Tek posle toga pisano je poglavlje. Primeri iz radova pokrenuti su na lokalnom
MySQL 8.4 serveru, a skripte se nalaze u folderu <code>examples/</code> svake teme.</p>
<p>Ceo izvorni kod, uključujući Markdown izvore radova i alate za izvoz u Word, nalazi se u
<a href="{REPO}">GitHub repozitorijumu</a>.</p>"""
    (ROOT / "index.html").write_text(
        page("Sistemi baza podataka — seminarski radovi o MySQL-u", body, ""), encoding="utf-8", newline="")


def count_label(secs):
    # all counts are 5+, so the genitive plural is always right
    s = f"{len(secs['lekcije'])} lekcija"
    if secs["lekcije-uzivo"]:
        s += f" · {len(secs['lekcije-uzivo'])} sesija uživo"
    s += f" · {len(secs['podsetnici'])} podsetnika"
    return s


if __name__ == "__main__":
    counts = [count_label(build_topic(t)) for t in TOPICS]
    build_home(counts)
    (ROOT / ".nojekyll").write_text("", encoding="utf-8")
    print("site built:", ", ".join(counts))
