#!/usr/bin/env python3
"""journalreq: what a journal asks for, and the page that said so.

Every stated limit carries the page it came from, the date that page was
checked, and the sentence itself. A field the checked pages do not answer is
recorded as not stated. The tool never fills a gap with a guess, because a
guessed word limit is worse than no answer at all.

Guidelines change. The dates here are the dates the pages were read, not a
promise that the journal still says the same thing today.
"""

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
JOURNALS = os.path.join(HERE, "journals")

FIELDS = (("main_text_words", "main text words"),
          ("abstract_words", "abstract words"),
          ("display_items", "display items"))


def load_all(directory=JOURNALS):
    out = []
    for name in sorted(os.listdir(directory)):
        if not name.endswith(".json"):
            continue
        with open(os.path.join(directory, name), encoding="utf-8") as handle:
            out.append(json.load(handle))
    return out


def find(slug, journals=None):
    for journal in (journals if journals is not None else load_all()):
        if journal["slug"] == slug:
            return journal
    raise KeyError("no journal with slug %r; run `journalreq list`" % slug)


def article_type(journal, name=None):
    """The article type to use: the named one, or the first listed."""
    types = journal.get("article_types") or []
    if not types:
        return None
    if name:
        for item in types:
            if item["name"].lower() == name.lower():
                return item
        raise KeyError("%s has no article type %r (it has: %s)"
                       % (journal["journal"], name,
                          ", ".join(item["name"] for item in types)))
    return types[0]


def limits(kind):
    """field -> limit spec, as the journal states it for that article type."""
    out = {}
    for entry in (kind or {}).get("limits") or []:
        out[entry["field"]] = entry
    return out


def check(journal, words=None, abstract_words=None, display_items=None, name=None):
    """Compare a manuscript with one article type.

    Each row is (field, label, spec, supplied, verdict). The verdict is ok,
    over, no-limit when the journal states there is no limit, or unknown when
    the checked pages say nothing about that field.
    """
    kind = article_type(journal, name)
    stated = limits(kind)
    supplied = {"main_text_words": words,
                "abstract_words": abstract_words,
                "display_items": display_items}
    rows = []
    for field, label in FIELDS:
        value = supplied.get(field)
        if value is None:
            continue
        spec = stated.get(field) or {}
        if spec.get("unlimited"):
            rows.append((field, label, spec, value, "no-limit"))
        elif spec.get("max") is None:
            rows.append((field, label, spec, value, "unknown"))
        elif value > spec["max"]:
            rows.append((field, label, spec, value, "over"))
        else:
            rows.append((field, label, spec, value, "ok"))
    return rows


def provenance_problems(journal):
    """Every stated fact must name a source that exists and quote the sentence."""
    known = {source.get("id") for source in journal.get("sources") or []}
    problems = []
    if not journal.get("sources"):
        problems.append("no sources recorded")
    if not journal.get("checked"):
        problems.append("no checked date")
    for kind in journal.get("article_types") or []:
        for entry in kind.get("limits") or []:
            where = "%s / %s" % (kind.get("name"), entry.get("field"))
            if not entry.get("quote"):
                problems.append("%s: no quote" % where)
            if entry.get("source") not in known:
                problems.append("%s: source %r is not in sources" % (where, entry.get("source")))
    for field, requirement in (journal.get("requirements") or {}).items():
        if not requirement.get("stated"):
            continue
        if not requirement.get("quote"):
            problems.append("%s: stated but no quote" % field)
        if requirement.get("source") not in known:
            problems.append("%s: source %r is not in sources" % (field, requirement.get("source")))
    return problems


def render(journal):
    lines = ["# %s" % journal["journal"],
             "",
             "Publisher: %s" % journal.get("publisher", "unknown"),
             "Checked: %s" % journal.get("checked", "unknown"),
             ""]
    for source in journal.get("sources") or []:
        lines.append("Source [%s]: %s (%s)" % (source.get("id"), source.get("url"),
                                               source.get("title", "page")))
    lines.append("")
    types = journal.get("article_types") or []
    if types:
        lines.append("## Article types")
        for kind in types:
            lines.append("### %s" % kind["name"])
            for entry in kind.get("limits") or []:
                label = dict(FIELDS).get(entry["field"], entry["field"])
                if entry.get("unlimited"):
                    lines.append("- %s: the journal states no limit" % label)
                elif entry.get("max") is not None:
                    lines.append("- %s: up to %s" % (label, entry["max"]))
                else:
                    lines.append("- %s: not stated" % label)
                if entry.get("quote"):
                    lines.append("  > %s" % entry["quote"])
            lines.append("")
    lines.append("## Requirements")
    for field in sorted(journal.get("requirements") or {}):
        requirement = journal["requirements"][field]
        label = field.replace("_", " ")
        if not requirement.get("stated"):
            lines.append("- %s: not stated on the pages checked" % label)
            continue
        lines.append("- %s: %s" % (label, requirement.get("text", "")))
        if requirement.get("quote"):
            lines.append("  > %s" % requirement["quote"])
    lines.append("")
    return "\n".join(lines)


def cmd_list(args):
    for journal in load_all():
        types = journal.get("article_types") or []
        print("%-16s %-30s %s" % (journal["slug"], journal["journal"],
                                  ", ".join(kind["name"] for kind in types) or "no article types recorded"))
    return 0


def cmd_show(args):
    print(render(find(args.slug)))
    return 0


def cmd_check(args):
    journal = find(args.journal)
    kind = article_type(journal, args.article_type)
    print("%s, %s" % (journal["journal"], kind["name"] if kind else "no article type recorded"))
    rows = check(journal, words=args.words, abstract_words=args.abstract_words,
                 display_items=args.display_items, name=args.article_type)
    if not rows:
        print("nothing to compare: pass --words, --abstract-words or --display-items")
        return 0
    over = 0
    for field, label, spec, value, verdict in rows:
        if verdict == "over":
            over += 1
            print("  over    %-16s %s > limit %s" % (label, value, spec["max"]))
        elif verdict == "ok":
            print("  ok      %-16s %s <= %s" % (label, value, spec["max"]))
        elif verdict == "no-limit":
            print("  ok      %-16s %s, the journal states no limit" % (label, value))
        else:
            print("  unknown %-16s %s, the checked pages state no limit" % (label, value))
    return 1 if over else 0


def cmd_verify(args):
    journals = load_all()
    bad = 0
    for journal in journals:
        problems = provenance_problems(journal)
        if problems:
            bad += 1
            print("%s: %s" % (journal["slug"], "; ".join(problems)))
    print("%d journals, %d with provenance problems" % (len(journals), bad))
    return 1 if bad else 0


def build_parser():
    parser = argparse.ArgumentParser(prog="journalreq", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("list", help="every journal in the database")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("show", help="one journal, with its sources and quotes")
    p.add_argument("slug")
    p.set_defaults(func=cmd_show)

    p = sub.add_parser("check", help="compare a manuscript with a journal's limits")
    p.add_argument("--journal", required=True)
    p.add_argument("--article-type")
    p.add_argument("--words", type=int)
    p.add_argument("--abstract-words", type=int)
    p.add_argument("--display-items", type=int)
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("verify", help="check that every stated fact has a source and a quote")
    p.set_defaults(func=cmd_verify)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except KeyError as error:
        print(str(error).strip("'"), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
