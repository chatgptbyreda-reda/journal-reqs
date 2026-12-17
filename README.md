# journal-reqs

What eleven genetics journals actually ask for, with the page each answer came
from and the sentence that says it.

Word limits, abstract limits, data availability statements, ORCID rules and
publication charges are easy to get wrong from memory, and a wrong one costs a
desk rejection. Every entry in this database was read off the journal's own
author guidelines on the date recorded in the file, and the sentence is quoted
next to the limit it supports.

The manuscript side of the same work, from search strings to a pooled estimate
and a scaffolded manuscript, is
[sysreview](https://github.com/chatgptbyreda-reda/sysreview).

## What it will not do

- **It will not guess.** If the page that was checked does not state a limit,
  the field says `not stated` and `check` prints `unknown`. Unknown means we do
  not know; it does not mean the journal allows it.
- **It will not stay true forever.** Publishers change their guidelines. Every
  entry carries the date its pages were read. Read the page again before you
  submit.
- **It is not a complete submission checklist.** Reporting checklists, ethics
  statements, figure resolution, cover letter requirements and most formatting
  details are not recorded here. What is recorded is what was on the page and
  mattered enough to quote.

## Quick start

```bash
git clone https://github.com/chatgptbyreda-reda/journal-reqs.git
cd journal-reqs

# what is in the database
python3 journalreq.py list

# one journal, with its sources and the quoted sentences
python3 journalreq.py show nature-genetics

# does my manuscript fit? exit code 1 if something is over the limit
python3 journalreq.py check --journal nature-genetics --words 4500 \
    --abstract-words 180 --display-items 9

# the same, for a named article type
python3 journalreq.py check --journal genetics --article-type "Brief Investigation" --words 3200

# is every stated fact still attached to a source and a quote?
python3 journalreq.py verify
```

```
$ python3 journalreq.py check --journal nature-genetics --words 4500 --abstract-words 180
Nature Genetics, Article
  over    main text words  4500 > limit 4000
  over    abstract words   180 > limit 150
```

## Choosing between the journals

`match` puts every recorded article type beside one manuscript's size, so the
list to aim at is the journals that fit rather than the ones you remember.

```
$ python3 journalreq.py match --words 4500 --abstract-words 180
fits as it stands:
  PLOS Genetics, Research article: abstract words 180 <= 300; main text words: no stated limit

over a stated limit:
  Nature Genetics, Article: main text words 4500 > 4000; abstract words 180 > 150
  Nature Genetics, Brief Communication: main text words 4500 > 1500; abstract words 180 > 70

cannot say:
  Nucleic Acids Research, Article: the checked pages state no limit for this
```

A journal that states no limit counts as a fit, and says so. "Cannot say" means
the pages checked did not answer the question, which is different from a fit.
Exit code is 1 when nothing fits.

## Checking a manuscript file

`check --manuscript` counts the file itself, then compares the counts with the
journal:

```
$ python3 journalreq.py check --journal nature-genetics --manuscript manuscript.md
Measured manuscript.md
  main text words   359
  abstract words    42
  counted sections  Abstract, Introduction, Methods, Results, Discussion
  left out          A working title, References
  ! 22 [TODO: ...] markers remain, so these counts are of an unfinished manuscript

Nature Genetics, Article
  ok      main text words  359 <= 4000
  ok      abstract words   42 <= 150
```

The counts are arithmetic on the file, so here is exactly what they mean:

- Only words under a heading are counted. The first heading in the file (the
  title) is left out, and fenced code blocks are skipped, because a pasted
  search string is not prose.
- The abstract is the first section whose heading mentions an abstract.
- Everything else counts as main text except the headings in `NOT_MAIN_TEXT`:
  references, bibliography, acknowledgements, funding, competing interests,
  supplementary, supporting information, appendix, author contributions. The
  command prints which headings it counted and which it left out, because
  journals draw this line in different places and you may need to count by hand
  against their definition.
- Display items are not counted from the file. Pass `--display-items` with your
  own count.
- If the file still holds `[TODO: ...]` markers the command says so, because a
  word count of an unfinished manuscript means nothing yet.

The scaffold from [sysreview](https://github.com/chatgptbyreda-reda/sysreview)
(`python3 -m sysreview manuscript`) is written for this: fill in the marked
sections, then run the check against the journal you picked.

## The provenance rule

Every stated fact in `journals/*.json` carries four things:

| Key | Meaning |
| --- | --- |
| `source` | the `id` of an entry in that journal's `sources` list |
| `quote` | the sentence, copied from the page, that states the fact |
| `sources[].url` | the page it was read from |
| `checked` | the date it was read |

`python3 journalreq.py verify` fails if a stated fact has no quote, or names a
source that is not listed. The tests run it too, so a fact cannot drift away
from its evidence.

`reporting_checklist` records a reporting standard only where the page
names one (for example the ARRIVE guidelines). Most of these pages name
none, so the field is absent rather than guessed.

A requirement that the checked pages do not answer is recorded as
`{"stated": false, "note": "..."}` rather than being left out, so the gap is
visible instead of looking like an oversight.

## What is in the database

| Journal | Article types with limits | Requirements recorded |
| --- | --- | --- |
| PLOS Genetics | no length limit stated; abstract 300 words | author summary, data availability, ORCID, preprint, Vancouver references |
| Genome Biology | Research: abstract 250 words; Brief report: 1,500 words, abstract 100 | figure and table text limits, data availability, dataset citation, APC |
| BMC Genomics | Research article: abstract 350 words | figure and table text limits, data availability, dataset citation, APC |
| Genetics | Investigations: no limit; Brief Investigation: 3000 words | data availability, ORCID (encouraged), preprint, APC |
| G3 | Investigations: no limit; Dialogue and Debate: 2,500 words | data availability, ORCID (encouraged), preprint, APC |
| Nucleic Acids Research | Article: abstract 200 words | data availability, ORCID (required), preprint, APC, ARRIVE (encouraged) |
| Molecular Biology and Evolution | abstract 250 words; Brief Communication: abstract 150, text 2,000, 3 display items | data availability, ORCID (required), preprint, APC, ARRIVE (encouraged) |
| Nature Genetics | Article 4,000 words / abstract 150 / 8 items; Letter 2,000 / 150; Brief Communication 1,500 / 70; Analysis 3,000 / 150 / 6 | ORCID at acceptance, data availability statement, dataset citation |
| Bioinformatics | Original Paper: 5,000 words; Application Note: 2,600 words | data availability, ORCID (required), preprint, open access charge |
| Human Genetics | Brief Report: 750-1,000 words, abstract 150-250 words | data availability (optional), ORCID (recommended) |
| Molecular Genetics & Genomic Medicine | Research article: structured abstract 200 words | reporting standards, ORCID prompt, publication charge |

"None stated on the page checked" is the honest answer for a page that never
mentions a word count, not a claim that the journal has no limit.

## Adding a journal

1. Copy the shape of an existing file in `journals/`. The slug is the filename.
2. Add each page you read to `sources`, with its URL and the date you read it.
3. For every limit or requirement, copy the sentence into `quote`. Do not
   paraphrase it.
4. If the page is silent, write `"stated": false` with a note saying so.
5. Run `python3 journalreq.py verify` and `python3 -m unittest -v`.

## Install and test

```bash
python3 -m unittest -v
```

Python 3.8 or newer, standard library only, no accounts and no API keys.

## Licence

MIT. See [LICENSE](LICENSE).
