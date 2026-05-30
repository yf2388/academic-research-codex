from __future__ import annotations

import unittest

import utd_or_om_s2_search as utd


class FakeClient:
    def __init__(self) -> None:
        self.calls = []

    def search(self, query, **kwargs):
        self.calls.append((query, kwargs))
        venue = kwargs["venue"]
        return {
            "data": [
                {
                    "paperId": "p1",
                    "title": "Inventory Optimization with Learning",
                    "abstract": "A test abstract.",
                    "authors": [{"name": "Ada Chen", "authorId": "a1"}],
                    "year": 2024,
                    "venue": venue,
                    "citationCount": 12,
                    "externalIds": {"DOI": "10.1234/test"},
                    "url": "https://www.semanticscholar.org/paper/p1",
                    "openAccessPdf": {"url": "https://example.edu/p1.pdf"},
                }
            ]
        }


class UtdOrOmSearchTest(unittest.TestCase):
    def test_search_deduplicates_across_venue_filters(self) -> None:
        client = FakeClient()
        papers = utd.search_utd_or_om(
            "inventory learning",
            venues=["Management Science", "Operations Research"],
            year="2024",
            limit_per_venue=5,
            client=client,
        )

        self.assertEqual(len(papers), 1)
        self.assertEqual(len(client.calls), 2)
        self.assertEqual(client.calls[0][1]["year"], "2024")
        self.assertEqual(client.calls[0][1]["limit"], 5)
        self.assertEqual(papers[0]["source_venue_filter"], "Management Science")

    def test_source_hunt_queries_include_ssrn_scholar_homepage_and_doi(self) -> None:
        queries = utd.source_hunt_queries(
            {
                "title": "Platform Operations in Practice",
                "authors": [{"name": "Lin Wang"}],
                "externalIds": {"DOI": "10.5555/platform"},
            }
        )
        kinds = {query["kind"] for query in queries}

        self.assertEqual(kinds, {"doi", "ssrn", "google_scholar", "author_homepage"})
        self.assertTrue(any("site:ssrn.com" in query["query"] for query in queries))
        self.assertTrue(any("scholar.google.com" in query["query"] for query in queries))


if __name__ == "__main__":
    unittest.main()
