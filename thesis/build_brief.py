# -*- coding: utf-8 -*-
"""构建简洁版《功能与实施规划（确定版）》。"""
import sys
from md2docx import ProposalBuilder


def main():
    md, out = sys.argv[1], sys.argv[2]
    builder = ProposalBuilder(
        md, out,
        header_text="MajorAgent 扩展 · 功能与规划（确定版）",
        different_first_page=False,
    )
    builder.build()
    print("saved:", out)


if __name__ == "__main__":
    main()
