#!/usr/bin/env python3
"""Collect the owner's articles and store one normalized JSON record per article.

Sources, all public and free:
  * OpenAlex (by OpenAlex author id and by ORCID)
  * ORCID public record (DOIs the owner adds or that ORCID auto-imports)
  * Crossref (publisher metadata, licence, deposited references)
  * the journal's own open-access PDF, mirrored only when the licence is Creative Commons

Records already stored are kept when a source is unreachable, so a failed run never
removes an article. Standard library only, plus the `pdftotext` command if present.
"""
from __future__ import annotations

import json
import os
from collections import Counter
import re
import shutil
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
WORKS = DATA / "works"
FULLTEXT = DATA / "fulltext"
DOCS = ROOT / "docs"
CONFIG = json.loads((DATA / "config.json").read_text(encoding="utf-8"))
UA = "journal-repository-bot/1.0 (+%s)" % CONFIG["site"]["repository_url"]
OPENALEX_KEY = os.environ.get("OPENALEX_API_KEY", "").strip()


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def http_get(url: str, accept: str = "application/json", tries: int = 3, raw: bool = False, max_bytes: int | None = None):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
            with urllib.request.urlopen(req, timeout=60) as r:
                if max_bytes is not None:
                    data = r.read(max_bytes + 1)
                    if len(data) > max_bytes:
                        raise ValueError("file larger than %d bytes" % max_bytes)
                else:
                    data = r.read()
                return data if raw else json.loads(data.decode("utf-8"))
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (404, 410, 400):
                break
            time.sleep(2 * (i + 1))
        except Exception as e:  # network trouble, bad JSON
            last = e
            time.sleep(2 * (i + 1))
    log("  ! could not fetch", url, "->", last)
    return None


def oa_url(path: str, params: dict | None = None) -> str:
    params = dict(params or {})
    if OPENALEX_KEY:
        params["api_key"] = OPENALEX_KEY
    q = ("?" + urllib.parse.urlencode(params)) if params else ""
    return "https://api.openalex.org/" + path + q


def norm_doi(doi: str | None) -> str | None:
    if not doi:
        return None
    d = doi.strip()
    d = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)", "", d, flags=re.I)
    return d.lower() or None


def short_id(openalex_id: str | None) -> str | None:
    if not openalex_id:
        return None
    return openalex_id.rstrip("/").split("/")[-1]


def slugify(text: str, year) -> str:
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-zA-Z0-9]+", " ", t).lower().split()
    stop = {"a", "an", "the", "of", "in", "on", "and", "for", "to", "with", "its", "as", "via", "by", "using"}
    words = [w for w in t if w not in stop][:8]
    return "-".join(words + [str(year or "")]).strip("-")


def inverted_to_text(inv: dict | None) -> str | None:
    if not inv:
        return None
    pos = []
    for word, idxs in inv.items():
        for i in idxs:
            pos.append((i, word))
    return " ".join(w for _, w in sorted(pos)) or None


def strip_jats(s: str | None) -> str | None:
    if not s:
        return None
    s = re.sub(r"<jats:title>.*?</jats:title>", " ", s, flags=re.S)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", s).strip() or None


def is_open_licence(lic: str | None) -> bool:
    if not lic:
        return False
    l = lic.lower()
    return l.startswith("cc") or "creativecommons.org" in l or l in ("public-domain", "pd")


def licence_label(lic: str | None) -> str | None:
    if not lic:
        return None
    l = lic.lower()
    m = re.search(r"creativecommons\.org/licenses/([a-z\-]+)/([0-9.]+)", l)
    if m:
        return "CC " + m.group(1).upper() + " " + m.group(2)
    if l.startswith("cc"):
        return l.upper().replace("CC-", "CC ").replace("-", "-")
    return lic


def licence_url(lic: str | None) -> str | None:
    if not lic:
        return None
    if lic.startswith("http"):
        return lic
    m = re.match(r"cc-(by(?:-nc)?(?:-nd|-sa)?)$", lic.lower())
    if m:
        return "https://creativecommons.org/licenses/%s/4.0/" % m.group(1)
    if lic.lower() == "cc0":
        return "https://creativecommons.org/publicdomain/zero/1.0/"
    return None


# ---------------------------------------------------------------- discovery

def discover() -> dict:
    """Return {key: {"openalex": raw_or_None, "doi": doi}} for every candidate work."""
    found: dict[str, dict] = {}

    def add_raw(w):
        if not w:
            return
        key = short_id(w.get("id")) or norm_doi(w.get("doi"))
        if key and key not in found:
            found[key] = {"openalex": w, "doi": norm_doi(w.get("doi"))}

    src = CONFIG["sources"]
    filters = ["author.id:" + a for a in src.get("openalex_author_ids", [])]
    if src.get("use_orcid") and CONFIG["owner"].get("orcid"):
        filters.append("author.orcid:" + CONFIG["owner"]["orcid"])
    for f in filters:
        cursor = "*"
        while cursor:
            res = http_get(oa_url("works", {"filter": f, "per-page": 200, "cursor": cursor}))
            if not res:
                break
            for w in res.get("results", []):
                add_raw(w)
            cursor = res.get("meta", {}).get("next_cursor")
            if not res.get("results"):
                break
        log("OpenAlex", f, "->", len(found), "works so far")

    dois = set(norm_doi(d) for d in src.get("include_dois", []) if d)
    if src.get("use_orcid") and CONFIG["owner"].get("orcid"):
        rec = http_get("https://pub.orcid.org/v3.0/%s/works" % CONFIG["owner"]["orcid"])
        for g in (rec or {}).get("group", []):
            for ext in g.get("external-ids", {}).get("external-id", []):
                if ext.get("external-id-type") == "doi":
                    dois.add(norm_doi(ext.get("external-id-value")))
        log("ORCID record ->", len(dois), "DOIs (with manual ones)")

    known = {v["doi"] for v in found.values() if v["doi"]}
    for d in sorted(x for x in dois if x and x not in known):
        w = http_get(oa_url("works/doi:" + urllib.parse.quote(d, safe="/")))
        if w and w.get("id"):
            add_raw(w)
        else:
            found.setdefault(d, {"openalex": None, "doi": d})
    return found


def owner_name_ok(raw: dict | None) -> bool:
    """Guard against namesakes merged into the OpenAlex profile."""
    need = (CONFIG["sources"].get("owner_name_must_contain") or "").lower()
    if not need or not raw:
        return True
    ids = set(CONFIG["sources"].get("openalex_author_ids", []))
    for a in raw.get("authorships", []):
        if short_id((a.get("author") or {}).get("id")) in ids:
            name = (a.get("raw_author_name") or (a.get("author") or {}).get("display_name") or "").lower()
            return need in name
    return True  # owner not matched by id (manual DOI): trust the list


def excluded(key: str, doi: str | None) -> bool:
    for e in CONFIG["sources"].get("exclude", []):
        if e.get("openalex_id") and e["openalex_id"] == key:
            return True
        if e.get("doi") and doi and norm_doi(e["doi"]) == doi:
            return True
    return False


# ---------------------------------------------------------------- normalize

def from_openalex(w: dict) -> dict:
    loc = w.get("primary_location") or {}
    src = loc.get("source") or {}
    best = w.get("best_oa_location") or {}
    biblio = w.get("biblio") or {}
    authors = []
    for a in w.get("authorships", []):
        au = a.get("author") or {}
        orcid = (au.get("orcid") or "").replace("https://orcid.org/", "") or None
        if orcid in CONFIG["sources"].get("ignore_orcids", []):
            orcid = None
        authors.append({
            "name": au.get("display_name") or a.get("raw_author_name"),
            "raw_name": a.get("raw_author_name"),
            "openalex_id": short_id(au.get("id")),
            "orcid": orcid,
            "position": a.get("author_position"),
            "corresponding": bool(a.get("is_corresponding")),
            "institutions": [{"name": i.get("display_name"), "ror": i.get("ror")} for i in a.get("institutions", []) if i.get("display_name")],
        })
    lic = loc.get("license") or best.get("license")
    pdf = loc.get("pdf_url") or best.get("pdf_url")
    topic = w.get("primary_topic") or {}
    return {
        "openalex_id": short_id(w.get("id")),
        "doi": norm_doi(w.get("doi")),
        "title": w.get("display_name") or w.get("title"),
        "type": w.get("type"),
        "language": w.get("language"),
        "publication_date": w.get("publication_date"),
        "year": w.get("publication_year"),
        "authors": authors,
        "journal": src.get("display_name"),
        "journal_openalex_id": short_id(src.get("id")),
        "issn_l": src.get("issn_l"),
        "issn": src.get("issn") or [],
        "publisher": src.get("host_organization_name"),
        "volume": (biblio.get("volume") or "").lstrip("0") or biblio.get("volume"),
        "issue": (biblio.get("issue") or "").lstrip("0") or biblio.get("issue"),
        "first_page": biblio.get("first_page"),
        "last_page": biblio.get("last_page"),
        "abstract": inverted_to_text(w.get("abstract_inverted_index")),
        "keywords": [k.get("display_name") for k in w.get("keywords", []) if k.get("display_name")],
        "topics": [t.get("display_name") for t in w.get("topics", []) if t.get("display_name")],
        "field": (topic.get("field") or {}).get("display_name"),
        "subfield": (topic.get("subfield") or {}).get("display_name"),
        "is_oa": (w.get("open_access") or {}).get("is_oa"),
        "oa_status": (w.get("open_access") or {}).get("oa_status"),
        "license": lic,
        "landing_page_url": loc.get("landing_page_url") or (("https://doi.org/" + norm_doi(w.get("doi"))) if w.get("doi") else None),
        "publisher_pdf_url": pdf,
        "cited_by_count": w.get("cited_by_count", 0),
        "referenced_works": [short_id(x) for x in w.get("referenced_works", [])],
        "related_works": [short_id(x) for x in w.get("related_works", [])],
    }


def merge_crossref(rec: dict, cr: dict) -> None:
    m = cr.get("message") or {}
    if not rec.get("title") and m.get("title"):
        rec["title"] = m["title"][0]
    if m.get("container-title") and not rec.get("journal"):
        rec["journal"] = m["container-title"][0]
    rec["publisher"] = rec.get("publisher") or m.get("publisher")
    if m.get("ISSN"):
        rec["issn"] = sorted(set((rec.get("issn") or []) + m["ISSN"]))
    for k_rec, k_cr in (("volume", "volume"), ("issue", "issue")):
        if not rec.get(k_rec) and m.get(k_cr):
            rec[k_rec] = str(m[k_cr]).lstrip("0") or m[k_cr]
    if m.get("page") and not rec.get("first_page"):
        p = re.split(r"[-–]", m["page"])
        rec["first_page"] = p[0]
        rec["last_page"] = p[1] if len(p) > 1 else None
    if not rec.get("abstract"):
        rec["abstract"] = strip_jats(m.get("abstract"))
    for l in m.get("license", []):
        if l.get("URL") and (not rec.get("license") or not rec["license"].startswith("http")):
            if l.get("content-version") in (None, "vor", "unspecified", "am") or not rec.get("license"):
                rec["license_url"] = l["URL"]
                if not rec.get("license"):
                    rec["license"] = l["URL"]
    if not rec.get("publication_date"):
        for k in ("published-online", "published-print", "issued", "published"):
            dp = (m.get(k) or {}).get("date-parts")
            if dp and dp[0] and dp[0][0]:
                parts = dp[0] + [1, 1]
                rec["publication_date"] = "%04d-%02d-%02d" % (parts[0], parts[1], parts[2])
                rec["year"] = parts[0]
                break
    if not rec.get("authors") and m.get("author"):
        rec["authors"] = [{
            "name": " ".join(x for x in (a.get("given"), a.get("family")) if x),
            "orcid": (a.get("ORCID") or "").split("/")[-1] or None,
            "institutions": [{"name": f.get("name")} for f in a.get("affiliation", []) if f.get("name")],
        } for a in m["author"]]
    # given/family names help citation formats
    if m.get("author") and rec.get("authors") and len(m["author"]) == len(rec["authors"]):
        for a, c in zip(rec["authors"], m["author"]):
            if c.get("family"):
                a["family"] = c.get("family")
                a["given"] = c.get("given")
    refs = []
    for r in m.get("reference", []) or []:
        text = r.get("unstructured") or ", ".join(str(x) for x in (r.get("author"), r.get("article-title"), r.get("journal-title"), r.get("year")) if x)
        refs.append({"text": text, "doi": norm_doi(r.get("DOI")), "source": "crossref"})
    if refs:
        rec["references"] = refs
    if not rec.get("publisher_pdf_url"):
        for l in m.get("link", []) or []:
            if "pdf" in (l.get("content-type") or ""):
                rec["publisher_pdf_url"] = l.get("URL")
                break


def resolve_referenced(rec: dict) -> None:
    ids = [i for i in rec.get("referenced_works", []) if i]
    out = []
    for i in range(0, len(ids), 50):
        chunk = ids[i:i + 50]
        res = http_get(oa_url("works", {"filter": "openalex:" + "|".join(chunk), "per-page": 50,
                                         "select": "id,doi,display_name,publication_year,authorships,primary_location"}))
        for w in (res or {}).get("results", []):
            names = [((a.get("author") or {}).get("display_name") or "") for a in w.get("authorships", [])]
            src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name")
            out.append({
                "openalex_id": short_id(w.get("id")),
                "doi": norm_doi(w.get("doi")),
                "title": w.get("display_name"),
                "year": w.get("publication_year"),
                "authors": names[:6] + (["et al."] if len(names) > 6 else []),
                "journal": src,
            })
    if out:
        rec["referenced_works_resolved"] = out


# ---------------------------------------------------------------- pdf + full text

REF_HEAD = re.compile(r"^\s*(references|reference list|bibliography|literature cited|daftar pustaka|referensi)\s*:?\s*$", re.I | re.M)
DOI_RE = re.compile(r"\b(10\.\d{4,9}/[^\s\"<>]+[^\s\"<>.,;)\]])", re.I)


PARSER_VERSION = 2
AUTHOR_START = re.compile(r"^(?:[A-Z][A-Za-z'\u2019\-]+(?:\s(?:van|de|der|von|da|del|[A-Z][a-z]+))?,\s?(?:[A-Z]\.|[A-Z][a-z]+)|[A-Z][A-Za-z'\u2019\-]+\s[A-Z]{1,3}[,.])")


def parse_references(text: str) -> list[dict]:
    heads = list(REF_HEAD.finditer(text))
    if not heads:
        return []
    freq = Counter(l.strip() for l in text.splitlines() if len(l.strip()) > 15)
    block = text[heads[-1].end():].replace("\f", "\n")
    lines = [l.strip() for l in block.splitlines()]
    lines = [l for l in lines if l and not re.fullmatch(r"(page\s*)?\d{1,4}", l, flags=re.I) and freq.get(l, 0) < 2]
    numbered = sum(1 for l in lines if re.match(r"^(\[\d{1,3}\]|\d{1,3}[.)])\s+", l)) >= 3
    start_num = re.compile(r"^(\[\d{1,3}\]|\d{1,3}[.)])\s+")
    entries: list[str] = []
    cur = ""
    for s in lines:
        if numbered:
            new_entry = bool(start_num.match(s))
            s2 = start_num.sub("", s)
        else:
            looks_done = bool(re.search(r"(\(?(19|20)\d{2}[a-z]?\)?)", cur)) and (cur.endswith(".") or re.search(r"(doi\.org/|doi:)\S+$", cur, re.I) or re.search(r"\d$", cur))
            new_entry = bool(AUTHOR_START.match(s)) and (not cur or looks_done)
            s2 = s
        if new_entry:
            if cur:
                entries.append(cur)
            cur = s2
        elif cur:
            cur = cur[:-1] + s2 if (cur.endswith("-") and not re.search(r"(doi|https?)\S*-$", cur)) else cur + ("" if cur.endswith("/") else " ") + s2
        else:
            cur = s2
    if cur:
        entries.append(cur)
    out = []
    for e in entries:
        e = re.sub(r"\s+", " ", e).strip()
        if len(e) < 25 or len(e) > 1500:
            continue
        m = DOI_RE.search(e) or DOI_RE.search(e.replace(" ", ""))
        out.append({"text": e, "doi": norm_doi(m.group(1)) if m else None, "source": "pdf"})
    return out[:400]


def manual_pdf(rec: dict) -> Path | None:
    """A PDF the owner put in data/pdfs/, named by OpenAlex id or by DOI with / replaced by _."""
    folder = DATA / "pdfs"
    for n in (rec.get("openalex_id"), (rec.get("doi") or "").replace("/", "_")):
        if n and (folder / (n + ".pdf")).exists():
            return folder / (n + ".pdf")
    return None


def pdf_matches(data: bytes, title: str) -> bool:
    """True when the PDF's text contains most words of the article title."""
    if not data or not data[:5].startswith(b"%PDF") or not shutil.which("pdftotext"):
        return False
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        src, out = Path(td) / "a.pdf", Path(td) / "a.txt"
        src.write_bytes(data)
        try:
            subprocess.run(["pdftotext", "-l", "2", "-enc", "UTF-8", str(src), str(out)], check=True, timeout=60)
        except Exception:
            return False
        text = re.sub(r"\s+", " ", out.read_text(encoding="utf-8", errors="ignore").lower())
    words = [w for w in re.findall(r"[a-z]{4,}", title.lower())]
    return bool(words) and sum(1 for w in words if w in text) / len(words) >= 0.8


def find_publisher_pdf(rec: dict) -> None:
    """Try the journal's own PDF address pattern (config) and keep it only if the PDF really is this article."""
    if rec.get("publisher_pdf_url") or not rec.get("doi"):
        return
    pats = CONFIG.get("pdf_url_patterns", {}).get(rec.get("journal_openalex_id") or "", [])
    fields = {"year": rec.get("year") or "", "volume": rec.get("volume") or "", "issue": rec.get("issue") or "",
              "doi": rec["doi"], "doi_last": re.split(r"[./]", rec["doi"])[-1]}
    for pat in pats:
        try:
            url = pat.format(**fields)
        except Exception:
            continue
        data = http_get(url, accept="application/pdf,*/*", raw=True, tries=1, max_bytes=20000000)
        if pdf_matches(data, rec.get("title") or ""):
            rec["publisher_pdf_url"] = url
            rec["publisher_pdf_checked"] = True
            log("  found the publisher PDF at", url)
            return


def read_references_only(rec: dict, pdf_url: str) -> None:
    """Read a free PDF only to extract its reference list; the PDF and its text are not published."""
    if not shutil.which("pdftotext"):
        return
    data = http_get(pdf_url, accept="application/pdf,*/*", raw=True, max_bytes=20000000)
    if not data or not data[:5].startswith(b"%PDF"):
        return
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        src, out = Path(td) / "a.pdf", Path(td) / "a.txt"
        src.write_bytes(data)
        try:
            subprocess.run(["pdftotext", "-enc", "UTF-8", str(src), str(out)], check=True, timeout=120)
        except Exception as e:
            log("  ! pdftotext failed", e)
            return
        refs = parse_references(out.read_text(encoding="utf-8", errors="ignore"))
    if refs:
        rec["references"] = refs
        log("  read %d references from the publisher PDF (PDF not stored)" % len(refs))


def mirror_pdf(rec: dict) -> None:
    lic = rec.get("license") or rec.get("license_url")
    pdf_url = rec.get("publisher_pdf_url")
    rec["pdf_mirrored"] = False
    own = manual_pdf(rec)
    if own:
        target_dir = DOCS / "articles" / rec["slug"]
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / (rec["slug"] + ".pdf")
        if not target.exists() or target.read_bytes() != own.read_bytes():
            shutil.copyfile(own, target)
            log("  using PDF supplied in", own.relative_to(ROOT))
        rec["pdf_source"] = "supplied by the author"
        pdf_url = None
    if not pdf_url and not own:
        return
    if not own and CONFIG["pdf"].get("mirror_open_licences_only", True) and not is_open_licence(lic):
        rec["pdf_note"] = "Not mirrored: no open licence found. Read it at the publisher."
        if not rec.get("references") and CONFIG["pdf"].get("read_references_from_free_pdfs", True):
            read_references_only(rec, pdf_url)
        return
    target_dir = DOCS / "articles" / rec["slug"]
    target = target_dir / (rec["slug"] + ".pdf")
    if not own and not target.exists():
        data = http_get(pdf_url, accept="application/pdf,*/*", raw=True, max_bytes=CONFIG["pdf"].get("max_bytes", 5000000))
        if not data or not data[:5].startswith(b"%PDF"):
            rec["pdf_note"] = "The publisher PDF could not be downloaded automatically."
            return
        target_dir.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        log("  saved PDF", target.relative_to(ROOT), len(data), "bytes")
    rec["pdf_mirrored"] = True
    rec["pdf_bytes"] = target.stat().st_size
    rec.pop("pdf_note", None)
    txt_path = FULLTEXT / (rec["openalex_id"] or rec["slug"]).replace("/", "_")
    txt_path = txt_path.with_suffix(".txt")
    if not txt_path.exists() and shutil.which("pdftotext"):
        try:
            subprocess.run(["pdftotext", "-enc", "UTF-8", str(target), str(txt_path)], check=True, timeout=120)
        except Exception as e:
            log("  ! pdftotext failed", e)
    if txt_path.exists():
        rec["fulltext_file"] = str(txt_path.relative_to(ROOT))
        text = txt_path.read_text(encoding="utf-8", errors="ignore")
        rec["fulltext_words"] = len(text.split())
        refs_now = rec.get("references") or []
        if not refs_now or (refs_now[0].get("source") == "pdf" and rec.get("references_parser", 1) < PARSER_VERSION):
            refs = parse_references(text)
            if refs and len(refs) >= len(refs_now):
                rec["references"] = refs
        rec["references_parser"] = PARSER_VERSION


# ---------------------------------------------------------------- reference enrichment

REFCACHE_PATH = DATA / "refcache.json"
REFCACHE = json.loads(REFCACHE_PATH.read_text(encoding="utf-8")) if REFCACHE_PATH.exists() else {}


def _tokens(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]{3,}", (s or "").lower())}


def crossref_meta(item: dict) -> dict:
    issued = (item.get("issued") or {}).get("date-parts") or [[None]]
    return {
        "doi": norm_doi(item.get("DOI")),
        "title": (item.get("title") or [None])[0],
        "authors": [" ".join(x for x in (a.get("given"), a.get("family")) if x) or a.get("name") for a in item.get("author", [])][:30],
        "authors_structured": [{"given": a.get("given"), "family": a.get("family") or a.get("name")} for a in item.get("author", [])][:30],
        "year": issued[0][0] if issued and issued[0] else None,
        "journal": (item.get("container-title") or [None])[0],
        "volume": item.get("volume"),
        "issue": item.get("issue"),
        "pages": item.get("page"),
        "type": item.get("type"),
        "publisher": item.get("publisher"),
    }


def _years(text: str) -> set[int]:
    return {int(y) for y in re.findall(r"(?<!\d)(19\d{2}|20\d{2})(?!\d)", text or "")}


def match_ok(ref_text: str, hit: dict | None) -> bool:
    """A Crossref match counts only if its title is in the reference and its year agrees."""
    if not hit or not hit.get("title"):
        return False
    tt = _tokens(hit["title"])
    if len(tt) < 3 or len(tt & _tokens(ref_text)) / len(tt) < 0.85:
        return False
    ys = _years(ref_text)
    if ys and hit.get("year") and not any(abs(int(hit["year"]) - y) <= 1 for y in ys):
        return False
    return True


def doi_printed(ref: dict) -> bool:
    d = (ref.get("doi") or "").lower()
    return bool(d) and d in ref.get("text", "").lower().replace(" ", "")


def enrich_reference(ref: dict) -> None:
    if ref.get("doi") and not ref.get("doi_source"):
        ref["doi_source"] = "printed" if (doi_printed(ref) or ref.get("source") in ("crossref", "openalex")) else "matched"
    if ref.get("doi_source") == "matched" and not match_ok(ref["text"], ref.get("metadata")):
        for k in ("doi", "metadata", "doi_source"):
            ref.pop(k, None)
        ref["resolved"] = False
        return
    if ref.get("resolved") is not None:
        return
    key = ref.get("doi") or re.sub(r"\s+", " ", ref["text"]).strip()[:400]
    if key in REFCACHE:
        hit = REFCACHE[key]
    else:
        hit = None
        if ref.get("doi"):
            res = http_get("https://api.crossref.org/works/" + urllib.parse.quote(ref["doi"], safe="/"), tries=2)
            if res and res.get("message"):
                hit = crossref_meta(res["message"])
        else:
            q = urllib.parse.urlencode({"query.bibliographic": ref["text"][:600], "rows": 1,
                                        "select": "DOI,title,author,issued,container-title,volume,issue,page,type,publisher,score"})
            res = http_get("https://api.crossref.org/works?" + q, tries=2)
            items = ((res or {}).get("message") or {}).get("items") or []
            if items:
                it = items[0]
                title = (it.get("title") or [""])[0]
                tt = _tokens(title)
                overlap = len(tt & _tokens(ref["text"])) / max(1, len(tt))
                if it.get("score", 0) >= 50 and overlap >= 0.8 and len(tt) >= 3:
                    hit = crossref_meta(it)
                    if not match_ok(ref["text"], hit):
                        hit = None
        REFCACHE[key] = hit
        time.sleep(0.2)
    if hit and not ref.get("doi") and not match_ok(ref["text"], hit):
        hit = None
    if hit:
        ref["resolved"] = True
        if not ref.get("doi"):
            ref["doi"] = hit.get("doi")
            ref["doi_source"] = "matched"
        else:
            ref.setdefault("doi_source", "printed")
        ref["metadata"] = hit
    else:
        ref["resolved"] = False


def enrich_references(rec: dict) -> None:
    refs = rec.get("references") or []
    for r in refs:
        try:
            enrich_reference(r)
        except Exception as e:
            log("  ! reference lookup failed", e)
    if refs:
        log("  references: %d, with DOI: %d" % (len(refs), sum(1 for r in refs if r.get("doi"))))


# ---------------------------------------------------------------- main

def main() -> int:
    WORKS.mkdir(parents=True, exist_ok=True)
    FULLTEXT.mkdir(parents=True, exist_ok=True)
    existing = {}
    for p in WORKS.glob("*.json"):
        r = json.loads(p.read_text(encoding="utf-8"))
        existing[r.get("openalex_id") or r.get("doi")] = r

    found = discover()
    allowed = set(CONFIG["sources"].get("only_types") or [])
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    kept = 0
    for key, item in sorted(found.items()):
        raw, doi = item["openalex"], item["doi"]
        if excluded(key, doi):
            continue
        if raw and allowed and raw.get("type") not in allowed:
            continue
        if not owner_name_ok(raw):
            log("  skipped (author name does not match the owner):", key)
            continue
        rec = from_openalex(raw) if raw else {"openalex_id": None, "doi": doi, "authors": []}
        old = existing.get(rec.get("openalex_id") or rec.get("doi")) or next((v for v in existing.values() if doi and v.get("doi") == doi), None)
        log("-", rec.get("title") or doi)
        if rec.get("doi"):
            cr = http_get("https://api.crossref.org/works/" + urllib.parse.quote(rec["doi"], safe="/"))
            if cr:
                merge_crossref(rec, cr)
        if not rec.get("title"):
            if old:
                existing_key = old.get("openalex_id") or old.get("doi")
                log("  keeping stored record", existing_key)
            continue
        resolve_referenced(rec)
        rec["slug"] = (old or {}).get("slug") or slugify(rec["title"], rec.get("year"))
        rec["added"] = (old or {}).get("added") or now
        # keep things we only learn once (references parsed from the PDF etc.)
        for k in ("references", "fulltext_file", "fulltext_words"):
            if not rec.get(k) and (old or {}).get(k):
                rec[k] = old[k]
        if old and old.get("references") and rec.get("references") and old["references"] is not rec["references"]:
            prev = {r["text"]: r for r in old["references"]}
            for r in rec["references"]:
                if r["text"] in prev and prev[r["text"]].get("resolved") is not None:
                    r.update({k: prev[r["text"]][k] for k in ("resolved", "metadata", "doi", "doi_source") if k in prev[r["text"]]})
        find_publisher_pdf(rec)
        mirror_pdf(rec)
        if not rec.get("references") and rec.get("referenced_works_resolved"):
            rec["references"] = [{"text": "%s (%s). %s. %s." % (", ".join(r.get("authors") or []), r.get("year") or "n.d.", r.get("title") or "", r.get("journal") or ""),
                                  "doi": r.get("doi"), "source": "openalex"} for r in rec["referenced_works_resolved"]]
        enrich_references(rec)
        rec["updated"] = now
        name = (rec.get("openalex_id") or rec["slug"]) + ".json"
        new_text = json.dumps(rec, ensure_ascii=False, indent=2, sort_keys=True)
        path = WORKS / name
        if path.exists():
            old_rec = json.loads(path.read_text(encoding="utf-8"))
            old_rec.pop("updated", None)
            cmp = dict(rec)
            cmp.pop("updated", None)
            if old_rec == cmp:
                kept += 1
                continue
        path.write_text(new_text + "\n", encoding="utf-8")
        kept += 1
    REFCACHE_PATH.write_text(json.dumps(REFCACHE, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    log("records written or unchanged:", kept)
    return 0


if __name__ == "__main__":
    sys.exit(main())
