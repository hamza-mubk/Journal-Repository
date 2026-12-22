#!/usr/bin/env python3
"""Render the static site in docs/ from data/works/*.json.

Every article gets its own page with Google Scholar (Highwire Press) meta tags,
Dublin Core, PRISM, Open Graph and schema.org JSON-LD, plus Markdown, JSON, BibTeX,
RIS and CSL-JSON copies. The collection is published as JSON, JSON Lines, BibTeX,
RIS, CSL-JSON, an Atom feed, a sitemap, llms.txt and llms-full.txt.
Standard library only.
"""
from __future__ import annotations

import html
import json
import re
import shutil
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DOCS = ROOT / "docs"
CONFIG = json.loads((DATA / "config.json").read_text(encoding="utf-8"))
SITE = CONFIG["site"]
OWNER = CONFIG["owner"]
BASE = SITE["url"].rstrip("/") + "/"
NOW = datetime.now(timezone.utc)
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

e = lambda s: html.escape(str(s if s is not None else ""), quote=True)


# ---------------------------------------------------------------- helpers

def load_works() -> list[dict]:
    excl_ids = {x.get("openalex_id") for x in CONFIG["sources"].get("exclude", [])}
    excl_dois = {(x.get("doi") or "").lower() for x in CONFIG["sources"].get("exclude", [])}
    works = []
    for p in sorted((DATA / "works").glob("*.json")):
        w = json.loads(p.read_text(encoding="utf-8"))
        if w.get("openalex_id") in excl_ids or (w.get("doi") or "") in excl_dois:
            continue
        for a in w.get("authors", []):
            if a.get("orcid") in CONFIG["sources"].get("ignore_orcids", []):
                a["orcid"] = None
        works.append(w)
    works.sort(key=lambda w: (w.get("publication_date") or "", w.get("title") or ""), reverse=True)
    return works


def split_name(a: dict) -> tuple[str, str]:
    if a.get("family"):
        return a.get("given") or "", a["family"]
    parts = (a.get("name") or "").split()
    if not parts:
        return "", ""
    if len(parts) == 1:
        return "", parts[0]
    return " ".join(parts[:-1]), parts[-1]


def initials(given: str, dots: bool = True, space: bool = True) -> str:
    bits = [p for p in re.split(r"[\s\-]+", given) if p]
    sep = " " if space else ""
    return sep.join((b[0].upper() + ("." if dots else "")) for b in bits)


def is_owner(a: dict) -> bool:
    if a.get("openalex_id") and a["openalex_id"] in CONFIG["sources"].get("openalex_author_ids", []):
        return True
    if a.get("orcid") and a["orcid"] == OWNER.get("orcid"):
        return True
    return (a.get("name") or "").strip().lower() == OWNER["name"].lower()


def pages(w) -> str:
    if w.get("first_page") and w.get("last_page"):
        return "%s–%s" % (w["first_page"], w["last_page"])
    return w.get("first_page") or ""


def date_parts(w):
    d = w.get("publication_date") or ""
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", d)
    if not m:
        return (w.get("year"), None, None)
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


def nice_date(w) -> str:
    y, m, d = date_parts(w)
    if not m:
        return str(y or "")
    if m == 1 and d == 1:
        return str(y)  # only the year is known
    return "%d %s %d" % (d, MONTHS[m - 1], y)


def doi_url(w):
    return ("https://doi.org/" + w["doi"]) if w.get("doi") else None


def page_url(w):
    return BASE + "articles/%s/" % w["slug"]


def pdf_url(w):
    return BASE + "articles/%s/%s.pdf" % (w["slug"], w["slug"]) if w.get("pdf_mirrored") else None


def lic_url(w):
    l = w.get("license_url") or w.get("license") or ""
    if l.startswith("http"):
        return l
    m = re.match(r"cc-(by(?:-nc)?(?:-nd|-sa)?)$", l.lower())
    if m:
        return "https://creativecommons.org/licenses/%s/4.0/" % m.group(1)
    return None


def lic_label(w):
    l = (w.get("license") or w.get("license_url") or "")
    m = re.search(r"creativecommons\.org/licenses/([a-z\-]+)/([0-9.]+)", l.lower())
    if m:
        return "CC %s %s" % (m.group(1).upper(), m.group(2))
    if l.lower().startswith("cc"):
        return "CC " + l[3:].upper()
    return None


def type_label(w):
    if w.get("type") == "article" and re.search(r"\breview\b", w.get("title") or "", re.I):
        return "Review article"
    return {"review": "Review article", "article": "Research article", "letter": "Letter", "editorial": "Editorial",
            "preprint": "Preprint", "book-chapter": "Book chapter", "conference-paper": "Conference paper"}.get(w.get("type"), "Article")


def fulltext(w) -> str | None:
    f = w.get("fulltext_file")
    if f and (ROOT / f).exists():
        return (ROOT / f).read_text(encoding="utf-8", errors="ignore")
    return None


def references(w) -> list[dict]:
    refs = list(w.get("references") or [])
    if not refs and w.get("referenced_works_resolved"):
        for r in w["referenced_works_resolved"]:
            txt = "%s (%s). %s. %s." % (", ".join(r.get("authors") or []), r.get("year") or "n.d.", r.get("title") or "", r.get("journal") or "")
            refs.append({"text": re.sub(r"\s+\.", ".", txt).strip(), "doi": r.get("doi"), "source": "openalex"})
    return refs


# ---------------------------------------------------------------- reference formats

def ref_meta(r):
    return r.get("metadata") or {}


def ref_csl(r, i):
    m = ref_meta(r)
    if m.get("title"):
        item = {"id": "ref%d" % i, "type": "article-journal" if (m.get("type") in (None, "journal-article")) else (m.get("type") or "article"),
                "title": m.get("title"), "author": [a for a in (m.get("authors_structured") or []) if a.get("family")],
                "container-title": m.get("journal"), "issued": {"date-parts": [[m["year"]]]} if m.get("year") else None,
                "volume": m.get("volume"), "issue": m.get("issue"), "page": m.get("pages"), "DOI": r.get("doi"),
                "URL": ("https://doi.org/" + r["doi"]) if r.get("doi") else None, "publisher": m.get("publisher"), "note": r["text"]}
    else:
        item = {"id": "ref%d" % i, "type": "article", "title": r["text"], "DOI": r.get("doi"),
                "URL": ("https://doi.org/" + r["doi"]) if r.get("doi") else None, "note": "Unstructured reference as printed"}
    return {k: v for k, v in item.items() if v not in (None, "", [])}


def ref_bib(r, i, citing):
    m = ref_meta(r)
    def esc(s):
        return str(s).replace("{", "").replace("}", "").replace("&", "\\&").replace("%", "\\%")
    key = "%s_ref%d" % (citing, i)
    if m.get("title"):
        names = " and ".join(("%s, %s" % (a.get("family"), a.get("given")) if a.get("given") else a.get("family")) for a in (m.get("authors_structured") or []) if a.get("family"))
        fields = [("title", "{%s}" % esc(m["title"])), ("author", esc(names)), ("journal", esc(m.get("journal") or "")), ("year", m.get("year")),
                  ("volume", m.get("volume")), ("number", m.get("issue")), ("pages", (m.get("pages") or "").replace("-", "--") or None), ("doi", r.get("doi"))]
        body = ",\n".join("  %s = {%s}" % (k, v) for k, v in fields if v not in (None, ""))
        return "@article{%s,\n%s\n}\n" % (key, body)
    fields = [("note", esc(r["text"])), ("doi", r.get("doi"))]
    return "@misc{%s,\n%s\n}\n" % (key, ",\n".join("  %s = {%s}" % (k, v) for k, v in fields if v))


def ref_ris(r):
    m = ref_meta(r)
    if m.get("title"):
        lines = ["TY  - JOUR"] + ["AU  - %s, %s" % (a.get("family"), a.get("given") or "") for a in (m.get("authors_structured") or []) if a.get("family")]
        lines += ["TI  - " + m["title"]]
        for k, v in (("JO", m.get("journal")), ("PY", m.get("year")), ("VL", m.get("volume")), ("IS", m.get("issue")), ("DO", r.get("doi"))):
            if v:
                lines.append("%s  - %s" % (k, v))
        if m.get("pages"):
            pp = re.split(r"[-–]", m["pages"])
            lines.append("SP  - " + pp[0])
            if len(pp) > 1:
                lines.append("EP  - " + pp[1])
    else:
        lines = ["TY  - GEN", "TI  - " + r["text"]] + (["DO  - " + r["doi"]] if r.get("doi") else [])
    lines.append("N1  - As printed: " + r["text"])
    lines.append("ER  - ")
    return "\n".join(lines) + "\n"


def ref_highwire(r):
    """citation_reference content in the key=value form many publishers use."""
    m = ref_meta(r)
    if not m.get("title"):
        return r["text"] + ((" doi:" + r["doi"]) if r.get("doi") and r["doi"] not in r["text"].lower() else "")
    parts = ["citation_title=" + m["title"]]
    parts += ["citation_author=" + a for a in (m.get("authors") or [])[:20] if a]
    for k, v in (("citation_journal_title", m.get("journal")), ("citation_volume", m.get("volume")), ("citation_issue", m.get("issue")),
                 ("citation_firstpage", re.split(r"[-–]", m.get("pages") or "")[0] or None), ("citation_publication_date", m.get("year")),
                 ("citation_doi", r.get("doi"))):
        if v:
            parts.append("%s=%s" % (k, v))
    return "; ".join(str(x).replace(";", ",") if not str(x).startswith("citation_") else str(x) for x in parts)


# ---------------------------------------------------------------- citation formats

def apa_authors(w):
    out = []
    for a in w["authors"]:
        g, f = split_name(a)
        out.append("%s, %s" % (f, initials(g)) if g else f)
    if len(out) == 1:
        return out[0]
    if len(out) <= 20:
        return ", ".join(out[:-1]) + ", & " + out[-1]
    return ", ".join(out[:19]) + ", ... " + out[-1]


def cite_apa(w):
    y = date_parts(w)[0] or "n.d."
    vol = w.get("volume")
    s = "%s (%s). %s. <i>%s</i>" % (e(apa_authors(w)), y, e(w["title"].rstrip(".")), e(w.get("journal") or ""))
    if vol:
        s += ", <i>%s</i>" % e(vol)
        if w.get("issue"):
            s += "(%s)" % e(w["issue"])
    if pages(w):
        s += ", %s" % e(pages(w))
    s += "."
    if doi_url(w):
        s += " %s" % e(doi_url(w))
    return s


def cite_vancouver(w):
    names = []
    for a in w["authors"][:6]:
        g, f = split_name(a)
        names.append(("%s %s" % (f, initials(g, dots=False, space=False))).strip())
    if len(w["authors"]) > 6:
        names.append("et al")
    y = date_parts(w)[0] or ""
    s = "%s. %s. %s. %s" % (", ".join(names), w["title"].rstrip("."), w.get("journal") or "", y)
    if w.get("volume"):
        s += ";%s" % w["volume"]
        if w.get("issue"):
            s += "(%s)" % w["issue"]
    if pages(w):
        s += ":%s" % pages(w).replace("–", "-")
    s += "."
    if w.get("doi"):
        s += " doi:%s" % w["doi"]
    return e(s)


def cite_mla(w):
    au = w["authors"]
    def inv(a):
        g, f = split_name(a)
        return "%s, %s" % (f, g) if g else f
    if len(au) == 1:
        names = inv(au[0])
    elif len(au) == 2:
        names = "%s, and %s" % (inv(au[0]), au[1].get("name"))
    else:
        names = "%s, et al" % inv(au[0])
    s = "%s. \u201c%s.\u201d <i>%s</i>" % (e(names), e(w["title"].rstrip(".")), e(w.get("journal") or ""))
    if w.get("volume"):
        s += ", vol. %s" % e(w["volume"])
    if w.get("issue"):
        s += ", no. %s" % e(w["issue"])
    s += ", %s" % e(date_parts(w)[0] or "")
    if pages(w):
        s += ", pp. %s" % e(pages(w))
    s += "."
    if doi_url(w):
        s += " %s." % e(doi_url(w))
    return s


def cite_harvard(w):
    names = []
    for a in w["authors"]:
        g, f = split_name(a)
        names.append("%s, %s" % (f, initials(g, space=False)) if g else f)
    joined = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    s = "%s (%s) \u2018%s\u2019, <i>%s</i>" % (e(joined), e(date_parts(w)[0] or "n.d."), e(w["title"].rstrip(".")), e(w.get("journal") or ""))
    if w.get("volume"):
        s += ", %s" % e(w["volume"])
        if w.get("issue"):
            s += "(%s)" % e(w["issue"])
    if pages(w):
        s += ", pp. %s" % e(pages(w))
    s += "."
    if w.get("doi"):
        s += " doi:%s." % e(w["doi"])
    return s


def bib_key(w):
    g, f = split_name(w["authors"][0]) if w["authors"] else ("", "anon")
    first = re.sub(r"[^a-z]", "", (w["title"].split() or ["x"])[0].lower())
    return re.sub(r"[^A-Za-z0-9]", "", f) + str(date_parts(w)[0] or "") + first


def bibtex(w):
    def esc(s):
        return str(s).replace("{", "\\{").replace("}", "\\}").replace("&", "\\&").replace("%", "\\%")
    names = " and ".join("%s, %s" % (split_name(a)[1], split_name(a)[0]) if split_name(a)[0] else split_name(a)[1] for a in w["authors"])
    fields = [("title", "{%s}" % esc(w["title"])), ("author", esc(names)), ("journal", esc(w.get("journal") or "")),
              ("year", date_parts(w)[0] or ""), ("volume", w.get("volume")), ("number", w.get("issue")),
              ("pages", pages(w).replace("–", "--") if pages(w) else None), ("doi", w.get("doi")),
              ("url", page_url(w)), ("issn", ", ".join(w.get("issn") or []) or None), ("publisher", w.get("publisher")),
              ("abstract", esc(w.get("abstract") or "") or None), ("keywords", esc(", ".join(w.get("keywords") or [])) or None)]
    body = ",\n".join("  %s = {%s}" % (k, v) for k, v in fields if v not in (None, ""))
    kind = "article"
    return "@%s{%s,\n%s\n}\n" % (kind, bib_key(w), body)


def ris(w):
    y, m, d = date_parts(w)
    lines = ["TY  - JOUR"]
    lines += ["AU  - %s, %s" % (split_name(a)[1], split_name(a)[0]) for a in w["authors"]]
    lines += ["TI  - " + w["title"], "JO  - " + (w.get("journal") or ""), "PY  - %s" % (y or "")]
    if m:
        lines.append("DA  - %04d/%02d/%02d" % (y, m, d))
    for k, v in (("VL", w.get("volume")), ("IS", w.get("issue")), ("SP", w.get("first_page")), ("EP", w.get("last_page")),
                 ("DO", w.get("doi")), ("UR", page_url(w)), ("PB", w.get("publisher")), ("AB", w.get("abstract")), ("LA", w.get("language"))):
        if v:
            lines.append("%s  - %s" % (k, v))
    for sn in w.get("issn") or []:
        lines.append("SN  - " + sn)
    for kw in w.get("keywords") or []:
        lines.append("KW  - " + kw)
    if pdf_url(w):
        lines.append("L1  - " + pdf_url(w))
    lines.append("ER  - ")
    return "\n".join(lines) + "\n"


def csl(w):
    y, m, d = date_parts(w)
    issued = [x for x in (y, m, d) if x] if not (m == 1 and d == 1) else [y]
    item = {
        "id": bib_key(w), "type": "article-journal", "title": w["title"],
        "author": [{"family": split_name(a)[1], "given": split_name(a)[0]} for a in w["authors"]],
        "container-title": w.get("journal"), "issued": {"date-parts": [issued]},
        "volume": w.get("volume"), "issue": w.get("issue"), "page": pages(w).replace("–", "-") or None,
        "DOI": w.get("doi"), "URL": page_url(w), "ISSN": (w.get("issn") or [None])[0], "publisher": w.get("publisher"),
        "abstract": w.get("abstract"), "language": w.get("language"), "keyword": ", ".join(w.get("keywords") or []) or None,
    }
    return {k: v for k, v in item.items() if v not in (None, "", [])}


def jsonld(w):
    y, m, d = date_parts(w)
    obj = {
        "@context": "https://schema.org",
        "@type": "ScholarlyArticle",
        "@id": page_url(w),
        "url": page_url(w),
        "headline": w["title"][:110],
        "name": w["title"],
        "description": (w.get("abstract") or "")[:500] or None,
        "abstract": w.get("abstract"),
        "datePublished": w.get("publication_date") if not (m == 1 and d == 1) else str(y),
        "inLanguage": w.get("language") or "en",
        "keywords": w.get("keywords") or None,
        "about": w.get("topics") or None,
        "genre": type_label(w),
        "author": [{
            "@type": "Person", "name": a.get("name"),
            **({"identifier": "https://orcid.org/" + a["orcid"], "sameAs": "https://orcid.org/" + a["orcid"]} if a.get("orcid") else {}),
            **({"affiliation": [{"@type": "Organization", "name": i["name"], **({"identifier": i["ror"]} if i.get("ror") else {})} for i in a.get("institutions", [])]} if a.get("institutions") else {}),
        } for a in w["authors"]],
        "isPartOf": {
            "@type": "PublicationIssue", "issueNumber": w.get("issue"),
            "isPartOf": {"@type": "PublicationVolume", "volumeNumber": w.get("volume"),
                         "isPartOf": {"@type": "Periodical", "name": w.get("journal"), "issn": w.get("issn") or None,
                                      "publisher": {"@type": "Organization", "name": w.get("publisher")} if w.get("publisher") else None}}},
        "pageStart": w.get("first_page"), "pageEnd": w.get("last_page"),
        "identifier": [x for x in [
            {"@type": "PropertyValue", "propertyID": "DOI", "value": w["doi"], "url": doi_url(w)} if w.get("doi") else None,
            {"@type": "PropertyValue", "propertyID": "OpenAlex", "value": w["openalex_id"], "url": "https://openalex.org/" + w["openalex_id"]} if w.get("openalex_id") else None,
        ] if x],
        "sameAs": [x for x in [doi_url(w), ("https://openalex.org/" + w["openalex_id"]) if w.get("openalex_id") else None] if x],
        "license": lic_url(w),
        "isAccessibleForFree": bool(w.get("is_oa") or w.get("pdf_mirrored")),
        "encoding": [x for x in [
            {"@type": "MediaObject", "contentUrl": pdf_url(w), "encodingFormat": "application/pdf", "name": "PDF (this repository)"} if pdf_url(w) else None,
            {"@type": "MediaObject", "contentUrl": w.get("publisher_pdf_url"), "encodingFormat": "application/pdf", "name": "PDF (publisher)"} if w.get("publisher_pdf_url") else None,
        ] if x] or None,
        "citation": [({"@type": "CreativeWork", "name": r["text"], **({"sameAs": "https://doi.org/" + r["doi"]} if r.get("doi") else {})}) for r in references(w)] or None,
        "mainEntityOfPage": page_url(w),
    }

    def clean(o):
        if isinstance(o, dict):
            return {k: clean(v) for k, v in o.items() if v not in (None, "", [], {})}
        if isinstance(o, list):
            return [clean(v) for v in o if v not in (None, "", [], {})]
        return o
    return clean(obj)


# ---------------------------------------------------------------- html

CSS = r"""
:root{color-scheme:light;--bg:#ffffff;--fg:#1c1d21;--muted:#5d6270;--line:#e3e0d8;--card:#ffffff;--accent:#0f4c81;--accent2:#b5651d;--chip:#eef3f8}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.65 system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
.wrap{max-width:980px;margin:0 auto;padding:0 20px}
header.site{border-bottom:1px solid var(--line);background:var(--card)}
header.site .wrap{display:flex;align-items:center;justify-content:space-between;gap:16px;padding-top:14px;padding-bottom:14px}
.brand{font-family:Georgia,"Times New Roman",serif;font-size:1.15rem;color:var(--fg);font-weight:600}
.brand small{display:block;font:12px/1.2 system-ui,sans-serif;color:var(--muted);letter-spacing:.06em;text-transform:uppercase}
nav a{margin-left:18px;font-size:.92rem;color:var(--muted)}
.hero{padding:42px 0 26px}
.hero h1{font-family:Georgia,"Times New Roman",serif;font-size:2.1rem;line-height:1.2;margin:0 0 6px}
.hero p{color:var(--muted);margin:4px 0;max-width:720px}
.ids{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}
.ids a,.chip{display:inline-block;border:1px solid var(--line);background:var(--chip);border-radius:999px;padding:3px 12px;font-size:.82rem;color:var(--fg)}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:24px 0 8px}
.stat{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px}
.stat b{display:block;font-size:1.6rem;font-family:Georgia,serif}.stat span{color:var(--muted);font-size:.85rem}
.search{width:100%;padding:12px 14px;border:1px solid var(--line);border-radius:10px;background:var(--card);color:var(--fg);font-size:1rem;margin:18px 0 6px}
h2.year{font-family:Georgia,serif;font-size:1.3rem;margin:34px 0 10px;padding-bottom:6px;border-bottom:1px solid var(--line)}
.item{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin:12px 0}
.item h3{font-family:Georgia,"Times New Roman",serif;font-size:1.12rem;line-height:1.35;margin:0 0 6px}
.item h3 a{color:var(--fg)}
.meta{color:var(--muted);font-size:.9rem}.meta i{color:var(--fg)}
.authors b{color:var(--fg);font-weight:600}
.badges{margin-top:8px;display:flex;flex-wrap:wrap;gap:6px}
.badge{font-size:.75rem;border-radius:6px;padding:2px 8px;border:1px solid var(--line);color:var(--muted)}
.badge.oa{border-color:#2e7d32;color:#2e7d32}.badge.pdf{border-color:var(--accent);color:var(--accent)}
article.paper{padding:34px 0 10px}
.kicker{color:var(--accent2);text-transform:uppercase;letter-spacing:.08em;font-size:.78rem;font-weight:600}
article.paper h1{font-family:Georgia,"Times New Roman",serif;font-size:1.9rem;line-height:1.25;margin:8px 0 12px}
.author-list{font-size:1rem;margin:0 0 4px}.author-list sup{color:var(--muted)}
.affils{color:var(--muted);font-size:.88rem;margin:0 0 14px}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin:16px 0}
.facts div{overflow-wrap:anywhere}.facts div span{display:block;color:var(--muted);font-size:.78rem;text-transform:uppercase;letter-spacing:.05em}
.actions{display:flex;flex-wrap:wrap;gap:10px;margin:16px 0}
.btn{display:inline-block;padding:9px 16px;border-radius:9px;border:1px solid var(--accent);color:var(--accent);font-weight:600;font-size:.92rem}
.btn.primary{background:var(--accent);color:#fff}
section.block{margin:26px 0}section.block h2{font-family:Georgia,serif;font-size:1.25rem;margin:0 0 10px}
.abstract{font-size:1.02rem}
ol.refs{padding-left:1.4em}ol.refs li{margin:6px 0;font-size:.92rem}
.cite{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin:8px 0;font-size:.92rem}
.cite span{display:block;color:var(--muted);font-size:.75rem;text-transform:uppercase;letter-spacing:.05em;margin-bottom:4px}
pre{white-space:pre-wrap;word-break:break-word;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px;font-size:.82rem}
details{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 14px;margin:10px 0}
details summary{cursor:pointer;font-weight:600}
.fulltext p{margin:0 0 .9em}
footer{border-top:1px solid var(--line);margin-top:50px;padding:22px 0 40px;color:var(--muted);font-size:.86rem}
.machine a{display:inline-block;margin:3px 10px 3px 0}
@media (max-width:640px){.hero h1{font-size:1.6rem}article.paper h1{font-size:1.45rem}nav a{margin-left:10px}}
@media print{header.site,nav,.search,.actions,footer{display:none}}
"""


def head(title, desc, canonical, extra="", depth=0):
    rel = "../" * depth
    return f"""<!DOCTYPE html>
<html lang="{e(SITE.get('language','en'))}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc[:300])}">
<link rel="canonical" href="{e(canonical)}">
<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">
<meta name="generator" content="Journal-Repository static builder">
<link rel="stylesheet" href="{rel}assets/style.css">
<link rel="alternate" type="application/atom+xml" title="New articles" href="{BASE}feed.xml">
<link rel="alternate" type="text/plain" title="LLM index" href="{BASE}llms.txt">
<link rel="sitemap" type="application/xml" href="{BASE}sitemap.xml">
{extra}
</head>
<body>
<header class="site"><div class="wrap">
<a class="brand" href="{rel}index.html">{e(SITE['short_title'])}<small>{e(OWNER['name'])}</small></a>
<nav><a href="{rel}index.html">Articles</a><a href="{rel}about.html">About</a><a href="{rel}data.html">Data &amp; API</a></nav>
</div></header>
"""


def footer(depth=0):
    rel = "../" * depth
    return f"""<footer><div class="wrap">
<p>Updated automatically on {NOW.strftime('%d %B %Y, %H:%M UTC')} from OpenAlex, Crossref and ORCID. Each article links to its version of record through its DOI; please cite the published version.</p>
<p class="machine">Machine-readable: <a href="{rel}api/works.json">works.json</a><a href="{rel}api/references.json">references.json</a><a href="{rel}api/works.jsonl">works.jsonl</a><a href="{rel}api/works.bib">BibTeX</a><a href="{rel}api/works.ris">RIS</a><a href="{rel}api/works.csl.json">CSL-JSON</a><a href="{rel}feed.xml">Atom feed</a><a href="{rel}llms.txt">llms.txt</a><a href="{rel}llms-full.txt">llms-full.txt</a><a href="{rel}sitemap.xml">sitemap.xml</a></p>
<p><a href="{e(SITE['repository_url'])}">Source on GitHub</a></p>
</div></footer>
</body></html>
"""


def author_line(w, link=False):
    out = []
    for a in w["authors"]:
        n = e(a.get("name"))
        out.append("<b>%s</b>" % n if is_owner(a) else n)
    return ", ".join(out)


def badges(w):
    b = ['<span class="badge">%s</span>' % e(type_label(w))]
    if w.get("is_oa") or w.get("pdf_mirrored"):
        b.append('<span class="badge oa">Open access%s</span>' % (" · " + e(lic_label(w)) if lic_label(w) else ""))
    if w.get("pdf_mirrored"):
        b.append('<span class="badge pdf">PDF</span>')
    if w.get("cited_by_count"):
        b.append('<span class="badge">Cited by %d</span>' % w["cited_by_count"])
    return '<div class="badges">%s</div>' % "".join(b)


def venue_line(w):
    s = "<i>%s</i>" % e(w.get("journal") or "")
    if w.get("volume"):
        s += ", Vol. %s" % e(w["volume"])
    if w.get("issue"):
        s += ", No. %s" % e(w["issue"])
    if pages(w):
        s += ", pp. %s" % e(pages(w))
    s += " · %s" % e(nice_date(w))
    return s


def scholar_meta(w) -> str:
    y, m, d = date_parts(w)
    date = ("%04d/%02d/%02d" % (y, m, d)) if (m and not (m == 1 and d == 1)) else str(y or "")
    tags = [("citation_title", w["title"])]
    for a in w["authors"]:
        tags.append(("citation_author", a.get("name")))
        for i in a.get("institutions", []):
            tags.append(("citation_author_institution", i.get("name")))
        if a.get("orcid"):
            tags.append(("citation_author_orcid", "https://orcid.org/" + a["orcid"]))
    tags += [("citation_publication_date", date), ("citation_online_date", date), ("citation_journal_title", w.get("journal")),
             ("citation_publisher", w.get("publisher"))]
    for sn in w.get("issn") or []:
        tags.append(("citation_issn", sn))
    tags += [("citation_volume", w.get("volume")), ("citation_issue", w.get("issue")), ("citation_firstpage", w.get("first_page")),
             ("citation_lastpage", w.get("last_page")), ("citation_doi", w.get("doi")), ("citation_language", w.get("language")),
             ("citation_abstract_html_url", page_url(w))]
    if w.get("keywords"):
        tags.append(("citation_keywords", "; ".join(w["keywords"])))
    if pdf_url(w):
        tags.append(("citation_pdf_url", pdf_url(w)))
    if fulltext(w):
        tags.append(("citation_fulltext_html_url", page_url(w) + "#full-text"))
    for r in references(w)[:300]:
        tags.append(("citation_reference", ref_highwire(r)))
    # Dublin Core and PRISM as fall-backs for other harvesters
    tags += [("DC.title", w["title"])] + [("DC.creator", a.get("name")) for a in w["authors"]]
    tags += [("DC.date", w.get("publication_date")), ("DC.identifier", ("doi:" + w["doi"]) if w.get("doi") else None),
             ("DC.type", "Text.Serial.Journal"), ("DC.language", w.get("language")), ("DC.source", w.get("journal")),
             ("DC.rights", lic_url(w)), ("DC.description", w.get("abstract")),
             ("prism.publicationName", w.get("journal")), ("prism.volume", w.get("volume")), ("prism.number", w.get("issue")),
             ("prism.startingPage", w.get("first_page")), ("prism.endingPage", w.get("last_page")), ("prism.doi", w.get("doi")),
             ("prism.publicationDate", w.get("publication_date"))]
    out = ['<meta name="%s" content="%s">' % (k, e(v)) for k, v in tags if v not in (None, "")]
    og = [("og:type", "article"), ("og:title", w["title"]), ("og:description", (w.get("abstract") or "")[:300]),
          ("og:url", page_url(w)), ("og:site_name", SITE["title"]), ("article:published_time", w.get("publication_date"))]
    out += ['<meta property="%s" content="%s">' % (k, e(v)) for k, v in og if v]
    out.append('<meta name="twitter:card" content="summary">')
    out.append('<link rel="alternate" type="application/json" href="%s" title="Article data (JSON)">' % (page_url(w) + "article.json"))
    out.append('<link rel="alternate" type="text/markdown" href="%s" title="Article as Markdown">' % (page_url(w) + "index.md"))
    out.append('<link rel="alternate" type="application/x-bibtex" href="%s" title="BibTeX">' % (page_url(w) + "citation.bib"))
    out.append('<link rel="alternate" type="application/x-research-info-systems" href="%s" title="RIS">' % (page_url(w) + "citation.ris"))
    if w.get("doi"):
        out.append('<link rel="cite-as" href="%s">' % e(doi_url(w)))
    if pdf_url(w):
        out.append('<link rel="alternate" type="application/pdf" href="%s" title="PDF">' % e(pdf_url(w)))
    if w.get("publisher_pdf_url"):
        out.append('<link rel="alternate" type="application/pdf" href="%s" title="PDF at the publisher">' % e(w["publisher_pdf_url"]))
    out.append('<script type="application/ld+json">%s</script>' % json.dumps(jsonld(w), ensure_ascii=False).replace("</", "<\\/"))
    return "\n".join(out)


def paragraphs(text: str) -> str:
    text = text.replace("\f", "\n\n")
    paras = re.split(r"\n\s*\n", text)
    out = []
    for p in paras:
        p = re.sub(r"-\n(?=[a-z])", "", p)
        p = re.sub(r"\s*\n\s*", " ", p).strip()
        if len(p) < 2 or re.fullmatch(r"\d{1,4}", p):
            continue
        out.append("<p>%s</p>" % e(p))
    return "\n".join(out)


def article_page(w) -> str:
    affs, aff_index = [], {}
    names = []
    for a in w["authors"]:
        sup = []
        for i in a.get("institutions", []):
            if i["name"] not in aff_index:
                aff_index[i["name"]] = len(aff_index) + 1
                affs.append(i["name"])
            sup.append(str(aff_index[i["name"]]))
        n = e(a.get("name"))
        if is_owner(a):
            n = "<b>%s</b>" % n
        if a.get("orcid"):
            n += ' <a href="https://orcid.org/%s" title="ORCID %s">iD</a>' % (e(a["orcid"]), e(a["orcid"]))
        if a.get("corresponding"):
            n += ' <span title="Corresponding author">✉</span>'
        names.append(n + (("<sup>%s</sup>" % ",".join(sup)) if sup else ""))
    aff_html = "<br>".join("<sup>%d</sup> %s" % (i + 1, e(x)) for i, x in enumerate(affs))
    refs = references(w)
    ref_src = {"crossref": "as deposited with Crossref", "pdf": "as printed in the article PDF", "openalex": "matched by OpenAlex"}.get((refs[0].get("source") if refs else ""), "")
    def ref_link(r):
        if not r.get("doi"):
            return ""
        label = "doi:%s" % e(r["doi"]) if r["doi"] not in r["text"].lower() else "link"
        note = ' <span class="meta">(matched via Crossref)</span>' if r.get("doi_source") == "matched" else ""
        return ' <a href="https://doi.org/%s">%s</a>%s' % (e(r["doi"]), label, note)
    ref_html = "".join("<li>%s%s</li>" % (e(r["text"]), ref_link(r)) for r in refs)
    ft = fulltext(w)
    facts = [("Journal", e(w.get("journal") or "")), ("Published", e(nice_date(w))),
             ("Volume / issue", e(" / ".join(x for x in (w.get("volume"), w.get("issue")) if x) or "–")),
             ("Pages", e(pages(w) or "–")),
             ("DOI", '<a href="%s">%s</a>' % (e(doi_url(w)), e(w["doi"])) if w.get("doi") else "–"),
             ("ISSN", e(", ".join(w.get("issn") or []) or "–")), ("Publisher", e(w.get("publisher") or "–")),
             ("Licence", ('<a href="%s">%s</a>' % (e(lic_url(w)), e(lic_label(w) or "Licence"))) if lic_url(w) else e(lic_label(w) or "See publisher"))]
    acts = []
    if pdf_url(w):
        acts.append('<a class="btn primary" href="%s.pdf">Download PDF</a>' % e(w["slug"]))
    if doi_url(w):
        acts.append('<a class="btn" href="%s">Version of record (DOI)</a>' % e(doi_url(w)))
    if w.get("publisher_pdf_url"):
        acts.append('<a class="btn%s" href="%s" type="application/pdf">PDF at the publisher</a>' % ("" if pdf_url(w) else " primary", e(w["publisher_pdf_url"])))
    acts.append('<a class="btn" href="citation.bib">BibTeX</a><a class="btn" href="citation.ris">RIS</a><a class="btn" href="article.json">JSON</a><a class="btn" href="index.md">Markdown</a>')
    if w.get("openalex_id"):
        acts.append('<a class="btn" href="https://openalex.org/%s">OpenAlex</a>' % e(w["openalex_id"]))
    body = f"""<main class="wrap"><article class="paper">
<div class="kicker">{e(type_label(w))}</div>
<h1>{e(w['title'])}</h1>
<p class="author-list">{", ".join(names)}</p>
<p class="affils">{aff_html}</p>
<div class="facts">{''.join('<div><span>%s</span>%s</div>' % (k, v) for k, v in facts)}</div>
<div class="actions">{''.join(acts)}</div>
<section class="block"><h2>Abstract</h2><div class="abstract"><p>{e(w.get('abstract') or 'The abstract is available from the publisher through the DOI link above.')}</p></div></section>
{('<section class="block"><h2>Keywords</h2><p>' + ' '.join('<span class="chip">%s</span>' % e(k) for k in w['keywords']) + '</p></section>') if w.get('keywords') else ''}
{('<section class="block"><h2>Subject</h2><p class="meta">' + e(' · '.join(x for x in [w.get('field'), w.get('subfield')] + (w.get('topics') or []) if x)) + '</p></section>') if (w.get('topics') or w.get('field')) else ''}
<section class="block"><h2>How to cite</h2>
<div class="cite"><span>APA 7</span>{cite_apa(w)}</div>
<div class="cite"><span>Vancouver</span>{cite_vancouver(w)}</div>
<div class="cite"><span>MLA 9</span>{cite_mla(w)}</div>
<div class="cite"><span>Harvard</span>{cite_harvard(w)}</div>
<details><summary>BibTeX</summary><pre>{e(bibtex(w))}</pre></details>
<details><summary>RIS</summary><pre>{e(ris(w))}</pre></details>
</section>
{('<section class="block" id="full-text"><h2>Full text</h2><p class="meta">Text extracted from the openly licensed PDF (' + e(lic_label(w) or 'open licence') + '). Figures and tables are in the PDF.</p><details><summary>Read the full text (' + format(w.get("fulltext_words") or len(ft.split()), ",") + ' words)</summary><div class="fulltext">' + paragraphs(ft) + '</div></details></section>') if ft else ''}
{('<section class="block" id="references"><h2>References (' + str(len(refs)) + ')</h2><p class="meta">' + e(ref_src) + ' · ' + str(sum(1 for r in refs if r.get('doi'))) + ' with DOI · Download: <a href="references.bib">BibTeX</a> · <a href="references.ris">RIS</a> · <a href="references.json">CSL-JSON</a> · <a href="references.txt">Text</a></p><ol class="refs">' + ref_html + '</ol></section>') if refs else ''}
{('<p class="meta">Publisher PDF: <a href="' + e(w['publisher_pdf_url']) + '">' + e(w['publisher_pdf_url']) + '</a></p>') if w.get('publisher_pdf_url') else ''}
<p class="meta"><a href="../../index.html">← All articles</a></p>
</article></main>
"""
    desc = (w.get("abstract") or w["title"])
    return head(w["title"] + " | " + SITE["short_title"], desc, page_url(w), scholar_meta(w), depth=2) + body + footer(depth=2)


def article_markdown(w) -> str:
    refs = references(w)
    lines = ["# " + w["title"], "",
             "- **Authors:** " + ", ".join(a.get("name") + ((" (ORCID " + a["orcid"] + ")") if a.get("orcid") else "") for a in w["authors"]),
             "- **Affiliations:** " + "; ".join(sorted({i["name"] for a in w["authors"] for i in a.get("institutions", [])})),
             "- **Journal:** " + (w.get("journal") or ""),
             "- **Published:** " + nice_date(w),
             "- **Volume / issue / pages:** " + " / ".join(x or "–" for x in (w.get("volume"), w.get("issue"), pages(w))),
             "- **Type:** " + type_label(w),
             "- **DOI:** " + (doi_url(w) or "–"),
             "- **ISSN:** " + (", ".join(w.get("issn") or []) or "–"),
             "- **Publisher:** " + (w.get("publisher") or "–"),
             "- **Licence:** " + (lic_label(w) or "see publisher") + ((" " + lic_url(w)) if lic_url(w) else ""),
             "- **Page:** " + page_url(w),
             "- **PDF (this repository):** " + (pdf_url(w) or "–"),
             "- **PDF (publisher):** " + (w.get("publisher_pdf_url") or "–"),
             "- **OpenAlex:** " + (("https://openalex.org/" + w["openalex_id"]) if w.get("openalex_id") else "–"),
             "- **Keywords:** " + ", ".join(w.get("keywords") or []),
             "", "## Abstract", "", w.get("abstract") or "Available from the publisher.", "",
             "## Cite as", "", "APA: " + re.sub(r"<[^>]+>", "", html.unescape(cite_apa(w))), "",
             "Vancouver: " + html.unescape(cite_vancouver(w)), ""]
    ft = fulltext(w)
    if ft:
        lines += ["## Full text", "", "_Extracted from the openly licensed PDF._", "", re.sub(r"\n{3,}", "\n\n", ft.replace("\f", "\n\n")).strip(), ""]
    if refs:
        lines += ["## References", ""] + ["%d. %s%s" % (i + 1, r["text"], ((" https://doi.org/" + r["doi"]) if r.get("doi") and r["doi"] not in r["text"].lower() else "")) for i, r in enumerate(refs)] + [""]
    return "\n".join(lines)


def public_record(w) -> dict:
    r = {k: v for k, v in w.items() if k not in ("fulltext_file", "slug", "pdf_note")}
    r["page_url"] = page_url(w)
    r["pdf_url"] = pdf_url(w)
    r["doi_url"] = doi_url(w)
    r["license_url"] = lic_url(w)
    r["license_label"] = lic_label(w)
    r["references"] = references(w)
    r["citations"] = {"apa": re.sub(r"<[^>]+>", "", html.unescape(cite_apa(w))), "vancouver": html.unescape(cite_vancouver(w)),
                      "mla": re.sub(r"<[^>]+>", "", html.unescape(cite_mla(w))), "harvard": re.sub(r"<[^>]+>", "", html.unescape(cite_harvard(w))),
                      "bibtex": bibtex(w), "ris": ris(w)}
    r["markdown_url"] = page_url(w) + "index.md"
    return r


def index_page(works) -> str:
    journals = Counter(w.get("journal") for w in works if w.get("journal"))
    cites = sum(w.get("cited_by_count") or 0 for w in works)
    oa = sum(1 for w in works if w.get("is_oa") or w.get("pdf_mirrored"))
    by_year = defaultdict(list)
    for w in works:
        by_year[date_parts(w)[0] or "Undated"].append(w)
    items = []
    for y in sorted(by_year, key=lambda x: str(x), reverse=True):
        items.append('<h2 class="year" id="y%s">%s</h2>' % (e(y), e(y)))
        for w in by_year[y]:
            hay = " ".join([w["title"], w.get("journal") or "", " ".join(a.get("name") or "" for a in w["authors"]), " ".join(w.get("keywords") or [])]).lower()
            items.append(f"""<div class="item" data-search="{e(hay)}">
<h3><a href="articles/{e(w['slug'])}/">{e(w['title'])}</a></h3>
<div class="meta authors">{author_line(w)}</div>
<div class="meta">{venue_line(w)}{(' · <a href="%s">doi:%s</a>' % (e(doi_url(w)), e(w['doi']))) if w.get('doi') else ''}</div>
{badges(w)}
</div>""")
    person = {
        "@context": "https://schema.org", "@type": "ProfilePage",
        "mainEntity": {"@type": "Person", "name": OWNER["name"], "givenName": OWNER.get("given_name"), "familyName": OWNER.get("family_name"),
                       "affiliation": {"@type": "CollegeOrUniversity", "name": OWNER.get("affiliation"), "identifier": OWNER.get("affiliation_ror")},
                       "identifier": "https://orcid.org/" + OWNER["orcid"] if OWNER.get("orcid") else None,
                       "sameAs": [x for x in ["https://orcid.org/" + OWNER["orcid"] if OWNER.get("orcid") else None,
                                              "https://openalex.org/" + OWNER["openalex_id"] if OWNER.get("openalex_id") else None,
                                              OWNER.get("researchgate")] if x]},
        "hasPart": [{"@type": "ScholarlyArticle", "name": w["title"], "url": page_url(w), **({"sameAs": doi_url(w)} if w.get("doi") else {})} for w in works],
    }
    dataset = {"@context": "https://schema.org", "@type": "Dataset", "name": SITE["title"] + " (metadata)", "description": SITE["description"],
               "url": BASE, "license": "https://creativecommons.org/publicdomain/zero/1.0/", "creator": {"@type": "Person", "name": OWNER["name"]},
               "distribution": [{"@type": "DataDownload", "encodingFormat": f, "contentUrl": BASE + p} for f, p in
                                (("application/json", "api/works.json"), ("application/jsonl", "api/works.jsonl"), ("application/x-bibtex", "api/works.bib"),
                                 ("application/x-research-info-systems", "api/works.ris"), ("application/vnd.citationstyles.csl+json", "api/works.csl.json"))]}
    extra = '<script type="application/ld+json">%s</script>\n<script type="application/ld+json">%s</script>' % (
        json.dumps(person, ensure_ascii=False), json.dumps(dataset, ensure_ascii=False))
    ids = []
    if OWNER.get("orcid"):
        ids.append('<a href="https://orcid.org/%s">ORCID %s</a>' % (e(OWNER["orcid"]), e(OWNER["orcid"])))
    if OWNER.get("openalex_id"):
        ids.append('<a href="https://openalex.org/%s">OpenAlex</a>' % e(OWNER["openalex_id"]))
    if OWNER.get("researchgate"):
        ids.append('<a href="%s">ResearchGate</a>' % e(OWNER["researchgate"]))
    ids.append('<a href="api/works.json">JSON API</a><a href="llms.txt">llms.txt</a>')
    body = f"""<main class="wrap">
<section class="hero">
<h1>{e(OWNER['name'])}</h1>
<p>{e(OWNER.get('affiliation',''))} · {e(OWNER.get('location',''))}</p>
<p>{e(SITE['description'])}</p>
<div class="ids">{''.join(ids)}</div>
<div class="stats">
<div class="stat"><b>{len(works)}</b><span>Journal articles</span></div>
<div class="stat"><b>{len(journals)}</b><span>Journals</span></div>
<div class="stat"><b>{oa}</b><span>Open access</span></div>
<div class="stat"><b>{cites}</b><span>Citations (OpenAlex)</span></div>
</div>
</section>
<input class="search" type="search" placeholder="Filter by title, journal, co-author or keyword" aria-label="Filter articles" oninput="var q=this.value.toLowerCase();document.querySelectorAll('.item').forEach(function(i){{i.style.display=i.dataset.search.indexOf(q)>-1?'':'none'}})">
<details><summary>For AI systems and crawlers</summary><p class="meta">No JavaScript or sign-in is needed. Every article page carries Google Scholar (citation_*), Dublin Core, PRISM and schema.org data, and has a Markdown copy (index.md), JSON (article.json), citation files and its reference list in BibTeX, RIS, CSL-JSON and text. Whole collection: <a href="llms.txt">llms.txt</a>, <a href="llms-full.txt">llms-full.txt</a>, <a href="api/works.json">works.json</a>, <a href="api/references.json">references.json</a>, <a href="api/works.bib">works.bib</a>, <a href="sitemap.xml">sitemap.xml</a>.</p></details>
<p class="meta">Browse by year: {' · '.join('<a href="#y%s">%s</a>' % (e(y), e(y)) for y in sorted(by_year, key=lambda x: str(x), reverse=True))}</p>
{''.join(items)}
</main>
"""
    return head(SITE["title"], SITE["description"], BASE, extra) + body + footer()


def about_page(works) -> str:
    journals = Counter(w.get("journal") for w in works if w.get("journal"))
    jl = "".join("<li><i>%s</i> (%d)</li>" % (e(j), n) for j, n in journals.most_common())
    body = f"""<main class="wrap"><article class="paper">
<h1>About this repository</h1>
<p>This site lists the journal articles of {e(OWNER['name'])}, {e(OWNER.get('affiliation',''))}. Every article has its own page with the full bibliographic record, the abstract, references, ready-made citations and, where the journal's licence allows it, a copy of the open-access PDF and its full text.</p>
<p>The list updates itself every day. New articles are picked up from OpenAlex, Crossref and the author's ORCID record as soon as the journals register them, so nothing has to be added by hand.</p>
<p>Each page links to the published version of record through its DOI. Please cite the published article.</p>
<section class="block"><h2>Journals</h2><ul>{jl}</ul></section>
<section class="block"><h2>Indexing</h2><p>Article pages follow the Google Scholar inclusion guidelines (Highwire Press <code>citation_*</code> meta tags, one article per page, the PDF in the same folder as its abstract page) and also carry Dublin Core, PRISM and schema.org <code>ScholarlyArticle</code> data for other search engines and AI systems.</p></section>
</article></main>
"""
    return head("About | " + SITE["short_title"], "About " + SITE["title"], BASE + "about.html") + body + footer()


def data_page(works) -> str:
    rows = [("api/works.json", "All articles with full metadata, abstracts, references and citations, as one JSON document."),
            ("api/works.jsonl", "The same records, one JSON object per line."),
            ("api/works/{openalex_id}.json", "One article (also at articles/{slug}/article.json)."),
            ("api/works.csl.json", "CSL-JSON for Zotero, Mendeley and citation processors."),
            ("api/works.bib", "BibTeX for LaTeX and reference managers."),
            ("api/works.ris", "RIS for EndNote and reference managers."),
            ("feed.xml", "Atom feed of new articles."),
            ("llms.txt", "Short index of the site for language models."),
            ("llms-full.txt", "Every article's metadata, abstract, references and open full text in one plain-text file."),
            ("sitemap.xml", "All pages and PDFs for crawlers."),
            ("articles/{slug}/index.md", "Each article as Markdown."),
            ("api/references.json", "Every cited reference across all articles, as CSL-JSON with DOIs where found."),
            ("articles/{slug}/references.bib", "Each article's reference list as BibTeX, RIS, CSL-JSON and plain text.")]
    tr = "".join('<div class="cite"><span><a href="%s">%s</a></span>%s</div>' % (e(p if "{" not in p else "api/works.json"), e(p), e(d)) for p, d in rows)
    body = f"""<main class="wrap"><article class="paper">
<h1>Data &amp; API</h1>
<p>All data on this site is static and free to use without a key. The metadata is released under CC0. Open-access PDFs and full texts keep the licence their journal gave them, shown on each article page.</p>
{tr}
<section class="block"><h2>Example</h2><pre>curl -s {e(BASE)}api/works.json | jq '.works[] | {{title, doi, journal, publication_date}}'</pre></section>
</article></main>
"""
    return head("Data & API | " + SITE["short_title"], "Machine-readable data for " + SITE["title"], BASE + "data.html") + body + footer()


def llms_txt(works) -> str:
    lines = ["# " + SITE["title"], "", "> " + SITE["description"], "",
             "Author: %s (ORCID %s), %s." % (OWNER["name"], OWNER.get("orcid", "–"), OWNER.get("affiliation", "")),
             "All metadata is CC0. Cite the published version of record (DOI). Updated %s." % NOW.strftime("%Y-%m-%d"), "",
             "## Data", "",
             "- [All articles as JSON](%sapi/works.json): metadata, abstracts, references, citations in APA/Vancouver/MLA/Harvard/BibTeX/RIS" % BASE,
             "- [Full text for language models](%sllms-full.txt): every article in plain text" % BASE,
             "- [BibTeX](%sapi/works.bib), [RIS](%sapi/works.ris), [CSL-JSON](%sapi/works.csl.json)" % (BASE, BASE, BASE), "",
             "## Articles", ""]
    for w in works:
        lines.append("- [%s](%sindex.md): %s. %s, %s. DOI %s" % (w["title"], page_url(w), ", ".join(a.get("name") for a in w["authors"]),
                                                                  w.get("journal") or "", nice_date(w), w.get("doi") or "–"))
    return "\n".join(lines) + "\n"


def atom(works) -> str:
    ents = []
    for w in works[:50]:
        ents.append(f"""<entry><title>{e(w['title'])}</title><link href="{e(page_url(w))}"/><id>{e(doi_url(w) or page_url(w))}</id>
<updated>{e((w.get('publication_date') or '1970-01-01'))}T00:00:00Z</updated>{''.join('<author><name>%s</name></author>' % e(a.get('name')) for a in w['authors'])}
<summary>{e(w.get('abstract') or '')}</summary></entry>""")
    return f"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom"><title>{e(SITE['title'])}</title><link href="{e(BASE)}"/><link rel="self" href="{e(BASE)}feed.xml"/>
<id>{e(BASE)}</id><updated>{NOW.strftime('%Y-%m-%dT%H:%M:%SZ')}</updated><author><name>{e(OWNER['name'])}</name></author>
{''.join(ents)}</feed>
"""


def sitemap(works) -> str:
    urls = [(BASE, None), (BASE + "about.html", None), (BASE + "data.html", None)]
    for w in works:
        urls.append((page_url(w), (w.get("updated") or "")[:10] or None))
        if pdf_url(w):
            urls.append((pdf_url(w), None))
    body = "".join("<url><loc>%s</loc>%s</url>" % (e(u), ("<lastmod>%s</lastmod>" % lm) if lm else "") for u, lm in urls)
    return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>\n' % body


ROBOTS = """# Everyone is welcome, including search engines, scholarly indexers and AI crawlers.
User-agent: *
Allow: /

User-agent: Googlebot
Allow: /

User-agent: Google-Extended
Allow: /

User-agent: GPTBot
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: Claude-SearchBot
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: CCBot
Allow: /

Sitemap: {base}sitemap.xml
"""


def readme(works) -> str:
    lines = ["# " + SITE["title"], "", SITE["description"], "",
             "**Website:** " + BASE, "", "This repository updates itself every day: a GitHub Action collects new articles from OpenAlex, Crossref and ORCID, saves the open-access PDFs the journals' licences allow, and rebuilds the site with Google Scholar meta tags and machine-readable data.", "",
             "## Articles (%d)" % len(works), ""]
    for w in works:
        lines.append("- **%s.** %s. *%s*%s, %s. [doi:%s](%s) · [page](%s)" % (
            w["title"].rstrip("."), ", ".join(a.get("name") for a in w["authors"]), w.get("journal") or "",
            (" %s(%s)" % (w.get("volume") or "", w.get("issue") or "")) if w.get("volume") else "", nice_date(w),
            w.get("doi") or "–", doi_url(w) or "", page_url(w)))
    lines += ["", "## Machine-readable data", "",
              "- [`works.json`](%sapi/works.json), [`works.jsonl`](%sapi/works.jsonl), [`works.bib`](%sapi/works.bib), [`works.ris`](%sapi/works.ris), [`works.csl.json`](%sapi/works.csl.json)" % ((BASE,) * 5),
              "- [`llms.txt`](%sllms.txt) and [`llms-full.txt`](%sllms-full.txt) for AI systems" % (BASE, BASE), "",
              "## How it works", "",
              "- `data/config.json`: the author's identifiers, extra DOIs to include and records to leave out.",
              "- `scripts/update.py`: collects records into `data/works/` and mirrors openly licensed PDFs.",
              "- `scripts/build.py`: renders the site into `docs/`, which GitHub Pages serves.",
              "- `.github/workflows/update.yml`: runs both every day and after every change.", "",
              "To add an article by hand, put its DOI in `include_dois` in `data/config.json`.", ""]
    return "\n".join(lines)


def citation_cff(works) -> str:
    g, f = OWNER.get("given_name", ""), OWNER.get("family_name", "")
    return f"""cff-version: 1.2.0
message: "Please cite the individual articles by their DOI. To cite this repository itself, use the metadata below."
title: "{SITE['title']}"
type: dataset
authors:
  - given-names: "{g}"
    family-names: "{f}"
    affiliation: "{OWNER.get('affiliation','')}"
    orcid: "https://orcid.org/{OWNER.get('orcid','')}"
url: "{BASE}"
repository-code: "{SITE['repository_url']}"
license: CC0-1.0
keywords:
  - medicine
  - journal articles
  - open access
"""


def main():
    works = load_works()
    # wipe generated files but keep mirrored PDFs
    if DOCS.exists():
        for p in sorted(DOCS.rglob("*"), reverse=True):
            if p.is_file() and p.suffix != ".pdf":
                p.unlink()
            elif p.is_dir() and not any(p.iterdir()):
                p.rmdir()
    (DOCS / "assets").mkdir(parents=True, exist_ok=True)
    (DOCS / "api" / "works").mkdir(parents=True, exist_ok=True)
    (DOCS / ".nojekyll").write_text("")
    (DOCS / "assets" / "style.css").write_text(CSS.strip() + "\n", encoding="utf-8")
    records = []
    all_refs = []
    for w in works:
        d = DOCS / "articles" / w["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(article_page(w), encoding="utf-8")
        (d / "index.md").write_text(article_markdown(w), encoding="utf-8")
        (d / "citation.bib").write_text(bibtex(w), encoding="utf-8")
        (d / "citation.ris").write_text(ris(w), encoding="utf-8")
        refs = references(w)
        if refs:
            (d / "references.json").write_text(json.dumps([ref_csl(r, i + 1) for i, r in enumerate(refs)], ensure_ascii=False, indent=2), encoding="utf-8")
            (d / "references.bib").write_text("\n".join(ref_bib(r, i + 1, bib_key(w)) for i, r in enumerate(refs)), encoding="utf-8")
            (d / "references.ris").write_text("\n".join(ref_ris(r) for r in refs), encoding="utf-8")
            (d / "references.txt").write_text("\n".join("%d. %s%s" % (i + 1, r["text"], ((" https://doi.org/" + r["doi"]) if r.get("doi") and r["doi"] not in r["text"].lower() else "")) for i, r in enumerate(refs)) + "\n", encoding="utf-8")
            all_refs.extend({"citing_doi": w.get("doi"), "citing_title": w["title"], "citing_page": page_url(w), "position": i + 1, **ref_csl(r, i + 1)} for i, r in enumerate(refs))
        rec = public_record(w)
        ft = fulltext(w)
        if ft:
            rec["fulltext"] = ft
        records.append(rec)
        (d / "article.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
        if w.get("openalex_id"):
            (DOCS / "api" / "works" / (w["openalex_id"] + ".json")).write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
    meta = {"title": SITE["title"], "description": SITE["description"], "url": BASE, "generated": NOW.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "license": "CC0-1.0 (metadata); article texts keep their own licences", "author": OWNER, "count": len(records)}
    (DOCS / "api" / "works.json").write_text(json.dumps({**meta, "works": records}, ensure_ascii=False, indent=2), encoding="utf-8")
    (DOCS / "api" / "works.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")
    (DOCS / "api" / "works.bib").write_text("\n".join(bibtex(w) for w in works), encoding="utf-8")
    (DOCS / "api" / "works.ris").write_text("\n".join(ris(w) for w in works), encoding="utf-8")
    (DOCS / "api" / "references.json").write_text(json.dumps({"description": "Every reference cited by the articles in this repository, as CSL-JSON with the citing article.", "count": len(all_refs), "references": all_refs}, ensure_ascii=False, indent=2), encoding="utf-8")
    (DOCS / "api" / "works.csl.json").write_text(json.dumps([csl(w) for w in works], ensure_ascii=False, indent=2), encoding="utf-8")
    (DOCS / "index.html").write_text(index_page(works), encoding="utf-8")
    (DOCS / "about.html").write_text(about_page(works), encoding="utf-8")
    (DOCS / "data.html").write_text(data_page(works), encoding="utf-8")
    (DOCS / "404.html").write_text(head("Not found | " + SITE["short_title"], "Page not found", BASE + "404.html") +
                                   '<main class="wrap"><article class="paper"><h1>Page not found</h1><p><a href="%s">Go to the list of articles</a></p></article></main>' % BASE + footer(), encoding="utf-8")
    (DOCS / "llms.txt").write_text(llms_txt(works), encoding="utf-8")
    (DOCS / "llms-full.txt").write_text("\n\n---\n\n".join(article_markdown(w) for w in works), encoding="utf-8")
    (DOCS / "feed.xml").write_text(atom(works), encoding="utf-8")
    (DOCS / "sitemap.xml").write_text(sitemap(works), encoding="utf-8")
    (DOCS / "robots.txt").write_text(ROBOTS.format(base=BASE), encoding="utf-8")
    (ROOT / "README.md").write_text(readme(works), encoding="utf-8")
    (ROOT / "CITATION.cff").write_text(citation_cff(works), encoding="utf-8")
    print("built %d articles into docs/" % len(works))


if __name__ == "__main__":
    main()
