#!/usr/bin/env python3
"""Semantic Scholar helper for UTD OR/OM research discovery.

Searches UTD-adjacent OR/OM venues, returns metadata/abstracts, and emits
source-hunt queries for SSRN, DOI, Google Scholar, and author-homepage checks.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import urllib.parse
from typing import Any, Iterable, Mapping

try:
    from semantic_scholar_client import SemanticScholarClient
    from contamination_signals import SemanticScholarUnavailable
except ImportError:
    from scripts.semantic_scholar_client import SemanticScholarClient
    from scripts.contamination_signals import SemanticScholarUnavailable


UTD_OR_OM_VENUES = (
    "Management Science",
    "Operations Research",
    "Manufacturing & Service Operations Management",
    "Production and Operations Management",
    "Journal of Operations Management",
)

S2_FIELDS = ",".join(
    [
        "title",
        "abstract",
        "authors",
        "year",
        "venue",
        "publicationDate",
        "externalIds",
        "url",
        "openAccessPdf",
        "citationCount",
        "publicationTypes",
        "fieldsOfStudy",
        "tldr",
    ]
)


def _first_author_name(paper: Mapping[str, Any]) -> str:
    authors = paper.get("authors") or []
    if not authors:
        return ""
    return str(authors[0].get("name") or "").strip()


def source_hunt_queries(paper: Mapping[str, Any]) -> list[dict[str, str]]:
    """Return follow-up retrieval hints without scraping any source."""
    title = str(paper.get("title") or "").strip()
    author = _first_author_name(paper)
    external_ids = paper.get("externalIds") or {}
    queries: list[dict[str, str]] = []

    doi = external_ids.get("DOI")
    if doi:
        queries.append({"kind": "doi", "query": f"https://doi.org/{doi}"})

    if title:
        ssrn_query = f'site:ssrn.com "{title}"'
        if author:
            ssrn_query += f' "{author}"'
        queries.append({"kind": "ssrn", "query": ssrn_query})

        scholar_terms = title if not author else f"{title} {author}"
        queries.append(
            {
                "kind": "google_scholar",
                "query": "https://scholar.google.com/scholar?q="
                + urllib.parse.quote_plus(scholar_terms),
            }
        )

        homepage_query = f'"{title}"'
        if author:
            homepage_query += f' "{author}"'
        homepage_query += " (pdf OR working paper OR SSRN OR homepage OR faculty)"
        queries.append({"kind": "author_homepage", "query": homepage_query})

    return queries


def normalize_paper(
    paper: Mapping[str, Any], *, source_venue: str, source_query: str
) -> dict[str, Any]:
    return {
        "paperId": paper.get("paperId"),
        "title": paper.get("title"),
        "abstract": paper.get("abstract"),
        "tldr": paper.get("tldr"),
        "authors": paper.get("authors") or [],
        "year": paper.get("year"),
        "venue": paper.get("venue"),
        "source_venue_filter": source_venue,
        "source_query": source_query,
        "publicationDate": paper.get("publicationDate"),
        "citationCount": paper.get("citationCount"),
        "externalIds": paper.get("externalIds") or {},
        "url": paper.get("url"),
        "openAccessPdf": paper.get("openAccessPdf"),
        "publicationTypes": paper.get("publicationTypes") or [],
        "fieldsOfStudy": paper.get("fieldsOfStudy") or [],
        "source_hunt_queries": source_hunt_queries(paper),
    }


def search_utd_or_om(
    query: str,
    *,
    venues: Iterable[str] = UTD_OR_OM_VENUES,
    year: str | None = None,
    limit_per_venue: int = 20,
    open_access_pdf: bool = False,
    client: SemanticScholarClient | None = None,
) -> list[dict[str, Any]]:
    client = client or SemanticScholarClient()
    seen: set[str] = set()
    results: list[dict[str, Any]] = []
    for venue in venues:
        payload = client.search(
            query,
            fields=S2_FIELDS,
            year=year,
            venue=venue,
            limit=limit_per_venue,
            open_access_pdf=open_access_pdf,
            publication_types="JournalArticle",
            fields_of_study="Business,Economics,Computer Science",
        )
        for paper in payload.get("data") or []:
            paper_id = str(paper.get("paperId") or "")
            if not paper_id or paper_id in seen:
                continue
            seen.add(paper_id)
            results.append(
                normalize_paper(paper, source_venue=venue, source_query=query)
            )
    return results


def _render_markdown(papers: list[Mapping[str, Any]]) -> str:
    lines = [
        "| Year | Venue | Citations | Title | OA PDF | Source checks |",
        "|---|---|---:|---|---|---|",
    ]
    for paper in papers:
        title = str(paper.get("title") or "").replace("|", "\\|")
        pdf = ((paper.get("openAccessPdf") or {}).get("url") or "")
        checks = ", ".join(q["kind"] for q in paper.get("source_hunt_queries") or [])
        lines.append(
            f"| {paper.get('year') or ''} | {paper.get('venue') or ''} | "
            f"{paper.get('citationCount') or 0} | {title} | {pdf or '-'} | {checks} |"
        )
    return "\n".join(lines)


def _render_csv(papers: list[Mapping[str, Any]]) -> str:
    import io

    out = io.StringIO()
    writer = csv.DictWriter(
        out,
        fieldnames=[
            "paperId",
            "year",
            "venue",
            "title",
            "citationCount",
            "doi",
            "url",
            "openAccessPdf",
            "source_venue_filter",
        ],
    )
    writer.writeheader()
    for paper in papers:
        writer.writerow(
            {
                "paperId": paper.get("paperId"),
                "year": paper.get("year"),
                "venue": paper.get("venue"),
                "title": paper.get("title"),
                "citationCount": paper.get("citationCount"),
                "doi": (paper.get("externalIds") or {}).get("DOI"),
                "url": paper.get("url"),
                "openAccessPdf": ((paper.get("openAccessPdf") or {}).get("url")),
                "source_venue_filter": paper.get("source_venue_filter"),
            }
        )
    return out.getvalue()


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", required=True)
    parser.add_argument("--year", help="S2 year filter, e.g. 2020- or 2024")
    parser.add_argument(
        "--venues",
        default=",".join(UTD_OR_OM_VENUES),
        help="Comma-separated venues; defaults to UTD OR/OM core venues.",
    )
    parser.add_argument("--limit-per-venue", type=int, default=20)
    parser.add_argument("--open-access-only", action="store_true")
    parser.add_argument(
        "--format", choices=("json", "jsonl", "markdown", "csv"), default="json"
    )
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    venues = [venue.strip() for venue in args.venues.split(",") if venue.strip()]
    try:
        papers = search_utd_or_om(
            args.query,
            venues=venues,
            year=args.year,
            limit_per_venue=args.limit_per_venue,
            open_access_pdf=args.open_access_only,
        )
    except SemanticScholarUnavailable as exc:
        print(f"S2 unavailable: {exc}", file=sys.stderr)
        return 75

    if args.format == "json":
        print(json.dumps(papers, ensure_ascii=False, indent=2))
    elif args.format == "jsonl":
        for paper in papers:
            print(json.dumps(paper, ensure_ascii=False))
    elif args.format == "markdown":
        print(_render_markdown(papers))
    else:
        print(_render_csv(papers), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
