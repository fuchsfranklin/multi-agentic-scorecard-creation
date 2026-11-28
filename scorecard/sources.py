"""Fetchers for PubMed, PubMed Central and ClinicalTrials.gov. Nothing here calls an LLM."""
from __future__ import annotations

import re
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass

import requests

from . import config

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
CTGOV = "https://clinicaltrials.gov/api/v2/studies/"


@dataclass
class Doc:
    id: str
    source: str  # pubmed, pmc or ctgov
    title: str
    date: str
    text: str


def get(url: str, params: dict | None = None, tries: int = 4) -> requests.Response:
    params = dict(params or {})
    if url.startswith(EUTILS):
        if config.NCBI_API_KEY:
            params["api_key"] = config.NCBI_API_KEY
        if config.NCBI_EMAIL:
            params.update(email=config.NCBI_EMAIL, tool="scorecard-replication")
    for attempt in range(tries):
        r = requests.get(url, params=params, timeout=60)
        if r.status_code == 200:
            if url.startswith(EUTILS):  # 3 req/s without a key, 10 with one
                time.sleep(0.12 if config.NCBI_API_KEY else 0.4)
            return r
        if r.status_code in (429, 500, 502, 503) and attempt < tries - 1:
            time.sleep(2 ** attempt)
            continue
        r.raise_for_status()
    raise RuntimeError(f"giving up on {url}")


def _text(el: ET.Element | None) -> str:
    if el is None:
        return ""
    t = re.sub(r"\s+", " ", "".join(el.itertext())).strip()
    return re.sub(r"(?<=\d)\u00b7(?=\d)", ".", t)  # The Lancet writes 0·75 for 0.75


def search_pubmed_by_nct(nct: str, max_date: str) -> list[str]:
    r = get(EUTILS + "esearch.fcgi", {
        "db": "pubmed", "term": f"{nct}[si] OR {nct}", "retmode": "json", "retmax": 50,
        "datetype": "pdat", "mindate": "1990/01/01", "maxdate": max_date})
    return r.json()["esearchresult"]["idlist"]


def fetch_pubmed(pmids: list[str]) -> list[Doc]:
    if not pmids:
        return []
    r = get(EUTILS + "efetch.fcgi", {"db": "pubmed", "id": ",".join(pmids), "retmode": "xml"})
    docs = []
    for art in ET.fromstring(r.content).iter("PubmedArticle"):
        pmid = art.findtext(".//MedlineCitation/PMID", "")
        title = _text(art.find(".//ArticleTitle"))
        parts = []
        for ab in art.findall(".//Abstract/AbstractText"):
            label = ab.get("Label")
            parts.append(f"{label}: {_text(ab)}" if label else _text(ab))
        if not parts:
            continue
        year = art.findtext(".//PubDate/Year") or (art.findtext(".//PubDate/MedlineDate") or "")[:4]
        journal = art.findtext(".//Journal/ISOAbbreviation", "")
        docs.append(Doc(f"PMID:{pmid}", "pubmed", title, year,
                        f"{title} ({journal}, {year})\n" + "\n".join(parts)))
    return docs


def fetch_pmc_fulltext(pmids: list[str]) -> list[Doc]:
    """Full text with tables, when the publisher allows PMC to hand it out (many do not)."""
    if not pmids:
        return []
    r = get(EUTILS + "elink.fcgi", {"dbfrom": "pubmed", "db": "pmc", "id": ",".join(pmids),
                                    "linkname": "pubmed_pmc", "retmode": "json"})
    pmc_ids = []
    for ls in r.json().get("linksets", []):
        for db in ls.get("linksetdbs", []):
            pmc_ids += db.get("links", [])
    docs = []
    for pmc in dict.fromkeys(pmc_ids):
        root = ET.fromstring(get(EUTILS + "efetch.fcgi", {"db": "pmc", "id": pmc, "retmode": "xml"}).content)
        body = root.find(".//body")
        if body is None:
            continue
        title = _text(root.find(".//article-title"))
        paras = [p for p in (_text(p) for p in body.iter("p")) if p]
        tables = []
        for tw in root.iter("table-wrap"):
            rows = [" | ".join(_text(c) for c in tr) for tr in tw.iter("tr")]
            tables.append(_text(tw.find("caption")) + "\n" + "\n".join(rows))
        docs.append(Doc(f"PMC{pmc}", "pmc", title, root.findtext(".//pub-date/year", ""),
                        title + "\n" + "\n".join(paras) + "\n\nTABLES\n" + "\n\n".join(tables)))
    return docs



def _ctgov_outcomes(rs: dict) -> list[str]:
    lines = []
    for om in rs.get("outcomeMeasuresModule", {}).get("outcomeMeasures", []):
        groups = {g["id"]: g["title"] for g in om.get("groups", [])}
        lines.append(f"\nOutcome ({om.get('type')}): {om.get('title')} [{om.get('paramType', '')}, "
                     f"{om.get('unitOfMeasure', '')}, time frame: {om.get('timeFrame', '')[:120]}]")
        for cls in om.get("classes", []):
            for cat in cls.get("categories", []):
                for m in cat.get("measurements", []):
                    lines.append(f"  {groups.get(m['groupId'], m['groupId'])}: {m.get('value')} "
                                 f"({m.get('lowerLimit', '')} to {m.get('upperLimit', '')})")
        for a in om.get("analyses", []):
            if a.get("paramValue"):
                lines.append(f"  Analysis: {a.get('paramType')} = {a.get('paramValue')} (95% CI "
                             f"{a.get('ciLowerLimit')} to {a.get('ciUpperLimit')}), p {a.get('pValue', 'n/a')}")
    return lines


def _ctgov_adverse_events(rs: dict) -> list[str]:
    ae = rs.get("adverseEventsModule", {})
    groups = {g["id"]: g for g in ae.get("eventGroups", [])}
    if not groups:
        return []
    lines = [f"\nAdverse events (time frame: {ae.get('timeFrame', '')[:150]}). Non-serious events are listed "
             f"only at {ae.get('frequencyThreshold')}% or more. Registry entries do not give CTCAE grades.",
             "Groups: " + "; ".join(f"{g['title']} (at risk {g.get('seriousNumAtRisk')})" for g in groups.values())]
    for kind, label in (("seriousEvents", "serious"), ("otherEvents", "other")):
        for ev in ae.get(kind, []):
            cells = []
            for s in ev.get("stats", []):
                n, at = s.get("numAffected"), s.get("numAtRisk")
                pct = f"{100 * n / at:.1f}%" if n is not None and at else "?"
                cells.append(f"{groups.get(s['groupId'], {}).get('title', s['groupId'])} {n}/{at} ({pct})")
            lines.append(f"  [{label}] {ev.get('term')}: " + "; ".join(cells))
    return lines


def fetch_ctgov(nct: str) -> Doc | None:
    r = requests.get(CTGOV + nct, timeout=60)
    if r.status_code != 200:
        return None
    j = r.json()
    ps, rs = j.get("protocolSection", {}), j.get("resultsSection")
    ident = ps.get("identificationModule", {})
    lines = [f"ClinicalTrials.gov {nct}: {ident.get('officialTitle') or ident.get('briefTitle', '')}"]
    for arm in ps.get("armsInterventionsModule", {}).get("armGroups", []):
        lines.append(f"Arm: {arm.get('label')} ({arm.get('type')}): {arm.get('description', '')[:300]}")
    if rs:
        lines += _ctgov_outcomes(rs) + _ctgov_adverse_events(rs)
    else:
        lines.append("No results posted.")
    posted = ps.get("statusModule", {}).get("resultsFirstPostDateStruct", {}).get("date", "")
    return Doc(nct, "ctgov", ident.get("briefTitle", ""), posted, "\n".join(lines))
