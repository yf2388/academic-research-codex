# UTD OR/OM Research Overlay

Use this overlay when the user asks for OR/OM, Operations Research,
Operations Management, UTD24, UTD business-school research, UTD paper search,
UTD abstract review, UTD full-paper review, UTD scholar graph, or OR/OM scholar
mapping.

## Intent Router

| User asks for | Mode | Required output |
|---|---|---|
| UTD paper search | `deep-research` `lit-review` | Candidate corpus table with title, year, venue, authors, abstract/TLDR, DOI/S2 URL, OA PDF, source-check queries |
| UTD abstract review | `deep-research` `review` | Abstract-level contribution/method/fit screen, plus whether full paper is needed |
| UTD full-review | `academic-paper-reviewer` or `deep-research` `review` | Journal-style review grounded in the retrieved full text; mark missing full text as a blocker |
| UTD paper graph | `deep-research` `full` | Scholar/institution/topic graph with nodes, edges, evidence, and unresolved disambiguation |

## UTD OR/OM Venue Scope

Treat the official UTD Top 100 / UTD24 source as authoritative and re-check it
when current-year accuracy matters. For OR/OM work, start with this core UTD
OR/OM venue set:

- `Management Science`
- `Operations Research`
- `Manufacturing & Service Operations Management`
- `Production and Operations Management`
- `Journal of Operations Management`

Do not claim this is the full UTD24 list. It is the OR/OM-focused seed set used
for discovery. If the user asks for all UTD24 papers, expand to the official
UTD24 journal list first, then filter by OR/OM topic or author area.

## Paper Discovery Ladder

1. Use `ars/scripts/utd_or_om_s2_search.py` for structured Semantic Scholar
   discovery when the task needs UTD paper candidates, abstracts, or OA PDF
   links.
2. If Semantic Scholar misses expected items, use browser/web search with these
   query shapes rather than automated Google Scholar scraping:
   - `"<paper title>" "<first author>" "Management Science"`
   - `site:ssrn.com "<paper title>" "<first author>"`
   - `"<paper title>" "<first author>" pdf`
   - `"<paper title>" "<first author>" faculty`
3. Prefer original source retrieval in this order:
   - DOI/publisher landing page for bibliographic metadata.
   - Semantic Scholar `openAccessPdf.url` when present.
   - SSRN working-paper page when available.
   - Author personal/faculty homepage PDF.
   - Institutional repository.
4. Never fabricate a full review from abstract-only evidence. If only abstract
   metadata is available, produce an abstract review and list retrieval blockers.

## Script Usage

From the vendored ARS root:

```bash
python scripts/utd_or_om_s2_search.py \
  --query "platform operations" \
  --year 2020- \
  --limit-per-venue 20 \
  --format markdown
```

The script uses the same `S2_API_KEY`, `ARS_ENV_FILE`, and
`S2_MIN_INTERVAL_SECONDS` behavior as the Semantic Scholar client. It emits
`source_hunt_queries[]` for SSRN, Google Scholar manual lookup, DOI, and author
homepage checks.

## Full-Review Gate

Before a full review, record:

- `paper_identity`: title, authors, year, venue, DOI, S2 paperId.
- `retrieval_path`: DOI, OA PDF, SSRN, author homepage, or repository URL.
- `text_basis`: full PDF, accepted manuscript, working paper, abstract only.
- `version_risk`: accepted/published version, preprint, working paper, unknown.

If `text_basis` is not full text, do not run full-review mode. Run abstract
review and state what source is missing.

## Scholar Graph Protocol

For China mainland / Hong Kong / Singapore / United States graphing:

1. Build a paper corpus from the UTD OR/OM venue set and requested year window.
2. Extract authors from Semantic Scholar metadata. Keep `authorId` when present;
   otherwise mark the author as unresolved.
3. Resolve affiliations from current official university/faculty pages, ORCID,
   DBLP/Google Scholar profile pages, or paper PDF author affiliations. Do not
   infer geography from name alone.
4. Build graph nodes:
   - `scholar`: name, S2 authorId, current affiliation, region, homepage/profile,
     UTD_OR_OM_paper_count, recent_topics.
   - `institution`: name, region, scholar_count, paper_count.
   - `topic`: normalized OR/OM theme.
   - `paper`: title, year, venue, DOI/S2, abstract/source status.
5. Build graph edges:
   - `authored`: scholar -> paper.
   - `affiliated_with`: scholar -> institution.
   - `collaborated_with`: scholar <-> scholar, weighted by coauthored UTD papers.
   - `works_on`: scholar -> topic, weighted by paper count.
   - `published_in`: paper -> venue.
6. Output a ranked table plus an adjacency list or Mermaid graph for a compact
   first pass. For larger corpora, write JSON/CSV artifacts.

## Topic Taxonomy Seed

Use these OR/OM topic buckets for first-pass tagging, then refine from paper
abstracts:

- supply chain and inventory
- service operations and queues
- platform operations and marketplaces
- healthcare operations
- revenue management and pricing
- logistics, transportation, and routing
- stochastic models and optimization
- information, learning, and experimentation
- sustainability and ESG operations
- behavioral operations

Every topic assignment should cite evidence from title, abstract, keywords, or
full text. Mark weak assignments as `tentative`.
