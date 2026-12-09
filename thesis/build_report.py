# -*- coding: utf-8 -*-
"""Build the ~2000-character graduation project report."""
import sys
from md2docx import ProposalBuilder


def main():
    md, out = sys.argv[1], sys.argv[2]
    builder = ProposalBuilder(
        md, out,
        header_text="毕业设计选题报告",
        different_first_page=False,
    )
    builder.build()
    print("saved:", out)


if __name__ == "__main__":
    main()
