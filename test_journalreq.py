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


class MeasureTest(unittest.TestCase):
    """Counting a manuscript is arithmetic; it must not count what is not prose."""

    MANUSCRIPT = """# A working title

## Abstract

Background words here. Methods words here.

## Introduction

Intro words. [TODO: the gap this fills]

## Methods

### Search

```bash
python3 -m sysreview search --pico pico.json
```

Two more words.

## References

1. A reference that is not main text.
"""

    def setUp(self):
        import tempfile
        handle = tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8")
        handle.write(self.MANUSCRIPT)
        handle.close()
        self.path = handle.name
        self.measured = journalreq.measure_manuscript(self.path)

    def tearDown(self):
        import os
        os.unlink(self.path)

    def test_abstract_is_counted(self):
        self.assertEqual(self.measured["abstract_words"], 6)

    def test_code_blocks_and_references_are_not_main_text(self):
        self.assertEqual(self.measured["main_text_words"], 10)

    def test_the_title_is_left_out_and_named(self):
        self.assertIn("A working title", self.measured["excluded"])

    def test_references_are_named_as_left_out(self):
        self.assertIn("References", self.measured["excluded"])

    def test_open_decisions_are_counted(self):
        self.assertEqual(self.measured["open_todos"], 1)

    def test_a_file_with_no_abstract_heading_says_so(self):
        import os
        import tempfile
        handle = tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8")
        handle.write("## Introduction\n\nOnly main text.\n")
        handle.close()
        try:
            self.assertIsNone(journalreq.measure_manuscript(handle.name)["abstract_words"])
        finally:
            os.unlink(handle.name)

    def test_check_reads_a_manuscript(self):
        self.assertEqual(journalreq.main(["check", "--journal", "nature-genetics",
                                          "--manuscript", self.path]), 0)


class MatchTest(unittest.TestCase):
    def run_match(self, *argv):
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = journalreq.main(list(argv))
        return code, out.getvalue()

    def test_a_long_manuscript_is_named_against_the_limit_it_breaks(self):
        code, text = self.run_match("match", "--words", "4500", "--abstract-words", "180")
        self.assertEqual(code, 0)
        self.assertIn("Nature Genetics, Article: main text words 4500 > 4000", text)
        self.assertIn("PLOS Genetics, Research article", text)

    def test_a_stated_no_limit_counts_as_a_fit(self):
        code, text = self.run_match("match", "--words", "9000")
        self.assertEqual(code, 0)
        self.assertIn("no stated limit", text)

    def test_nothing_described_fails(self):
        code, text = self.run_match("match")
        self.assertEqual(code, 1)
        self.assertIn("nothing described", text)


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

    def test_show_says_when_an_article_type_has_no_limits_recorded(self):
        journal = {"journal": "Test Journal", "publisher": "none", "checked": "2026-12-07",
                   "sources": [], "requirements": {},
                   "article_types": [{"name": "Research article", "limits": []}]}
        self.assertIn("no limits recorded for this article type", journalreq.render(journal))


if __name__ == "__main__":
    unittest.main()
