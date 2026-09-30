"""Build every artefact, in the only order that works, then verify.

    python engine/build_all.py --content content-x --run runs/x.json --out out

Order matters. gen_report writes the markdown that build_docx pours into the
Word template, and gen_deck imports gen_report for the cluster map, the
dimension names, the per-finding actions and the before-go-live split, so the
deck cannot be built from anything the report did not also say. verify runs
last, over the files the first three wrote.

Exit code is verify's: non-zero if any consistency check failed.
"""
import sys

import config
import contract

# Before anything is imported that reads the content pack, so a pack missing
# names fails once with the whole list rather than once per name per build.
contract.check()

import build_docx
import gen_deck
import gen_report
import verify


def main():
    print("content  %s" % config.CONTENT_DIR)
    print("run      %s" % config.RUN_FILE)
    print("out      %s" % config.OUT_DIR)
    print("-- contract  %d names across %d modules"
          % (sum(len(v) for v in contract.required().values()),
             len(contract.required())))
    print("-- report markdown")
    gen_report.main()
    print("-- report docx")
    build_docx.main()
    print("-- deck html")
    gen_deck.main()
    print("-- verify")
    return verify.main()


if __name__ == "__main__":
    sys.exit(main())
