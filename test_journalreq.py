"""Tests for journalreq.

Two things matter here: the tool must not invent a limit, and every stated
fact must still carry the page and the sentence it came from.
"""

import unittest

import journalreq


class ProvenanceTest(unittest.TestCase):
    def setUp(self):
        self.journals = journalreq.load_all()

    def test_the_database_is_not_empty(self):
        self.assertGreaterEqual(len(self.journals), 8)

    def test_every_journal_has_a_checked_date(self):
        for journal in self.journals:
            self.assertTrue(journal.get("checked"), journal["slug"])

    def test_every_stated_fact_has_a_source_and_a_quote(self):
        for journal in self.journals:
            self.assertEqual(journalreq.provenance_problems(journal), [], journal["slug"])

    def test_every_source_url_is_https(self):
        for journal in self.journals:
            for source in journal["sources"]:
                self.assertTrue(source["url"].startswith("https://"), source["url"])

    def test_unstated_requirements_carry_a_note(self):
        for journal in self.journals:
            for field, requirement in (journal.get("requirements") or {}).items():
                if not requirement.get("stated"):
                    self.assertTrue(requirement.get("note"), "%s/%s" % (journal["slug"], field))


class LookupTest(unittest.TestCase):
    def test_find_by_slug(self):
        self.assertEqual(journalreq.find("plos-genetics")["journal"], "PLOS Genetics")

    def test_unknown_slug_is_an_error(self):
        with self.assertRaises(KeyError):
            journalreq.find("journal-of-imaginary-results")

    def test_unknown_article_type_is_an_error(self):
        journal = journalreq.find("nature-genetics")
        with self.assertRaises(KeyError):
            journalreq.article_type(journal, "Haiku")


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.nature = journalreq.find("nature-genetics")
        self.bmc = journalreq.find("genome-biology")
        self.plos = journalreq.find("plos-genetics")

    def test_over_limit_is_reported(self):
        rows = journalreq.check(self.nature, words=4500)
        self.assertEqual(rows[0][4], "over")
        self.assertEqual(rows[0][3], 4500)

    def test_within_limit_is_ok(self):
        rows = journalreq.check(self.nature, words=3900, abstract_words=140, display_items=8)
        self.assertEqual([row[4] for row in rows], ["ok", "ok", "ok"])

    def test_a_page_that_states_nothing_gives_unknown(self):
        rows = journalreq.check(self.bmc, words=9000)
        self.assertEqual(rows[0][4], "unknown")

    def test_a_journal_that_states_no_limit_gives_no_limit(self):
        rows = journalreq.check(self.plos, words=20000)
        self.assertEqual(rows[0][4], "no-limit")

    def test_article_type_changes_the_limit(self):
        as_letter = journalreq.check(self.nature, words=2500, name="Letter")
        as_article = journalreq.check(self.nature, words=2500, name="Article")
        self.assertEqual(as_letter[0][4], "over")
        self.assertEqual(as_article[0][4], "ok")

    def test_no_supplied_numbers_means_no_rows(self):
        self.assertEqual(journalreq.check(self.nature), [])

    def test_command_line_exit_code_follows_the_verdict(self):
        self.assertEqual(journalreq.main(["check", "--journal", "nature-genetics", "--words", "5000"]), 1)
        self.assertEqual(journalreq.main(["check", "--journal", "nature-genetics", "--words", "3000"]), 0)
        self.assertEqual(journalreq.main(["check", "--journal", "no-such-journal", "--words", "3000"]), 2)

    def test_verify_command_passes_on_the_bundled_files(self):
        self.assertEqual(journalreq.main(["verify"]), 0)


class RenderTest(unittest.TestCase):
    def test_show_prints_the_quote_beside_the_limit(self):
        text = journalreq.render(journalreq.find("nature-genetics"))
        self.assertIn("Nature Genetics", text)
        self.assertIn("4,000", text)
        self.assertIn("https://www.nature.com/ng/content", text)
        self.assertIn(">", text)

    def test_show_says_when_a_field_is_not_stated(self):
        text = journalreq.render(journalreq.find("bmc-genomics"))
        self.assertIn("not stated on the pages checked", text)


if __name__ == "__main__":
    unittest.main()
