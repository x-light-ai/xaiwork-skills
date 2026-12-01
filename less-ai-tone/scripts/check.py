#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Optional mechanical checker for less-ai-tone.

Scans a local UTF-8 Markdown or plain-text file for mechanical AI-tone signals
(such as Chinese curly quotes, contrast cliches, filler openers, translationese
patterns, dense enumeration, jargon/buzzword hints, and dash/semicolon density).

Pure Python 3 standard library. Skips fenced code blocks and inline code spans.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
URL_RE = re.compile(r"https?://\S+")
HANZI_RE = re.compile(r"[\u4e00-\u9fff]")

RULES: list[tuple[str, str, re.Pattern[str], str]] = [
    (
        "chinese_quotes",
        "中文弯引号",
        re.compile(r"\u201c[^\u201d\n]{0,40}\u201d|[\u201c\u201d]"),
        "非逐字引用时去掉中文弯引号，展开说明含义",
    ),
    (
        "contrast_cliche",
        "翻案腔",
        re.compile(
            r"(?:不是|并非|不在于|与其说)[^，。！？\n]{1,24}[，,]?(?:而是|而在于|不如说)"
            r"|(?:看似|表面上?)[^，。！？\n]{1,20}[，,]?(?:实则|实际上?)"
            r"|你以为[^，。！？\n]{1,24}[，,]?其实"
        ),
        "无明确对比或纠错必要时，直接正面陈述",
    ),
    (
        "colon_prompt",
        "结论提示冒号",
        re.compile(
            r"(?:一句话(?:总结|概括|说)|先说结论|核心(?:是|在于|观点)|关键(?:是|在于)"
            r"|本质(?:是|上)|原因(?:如下|在于|有)|结论(?:是|如下)?|换句话说|也就是说)[：:]"
        ),
        "提示语无信息量时直接删去；承接上文时换逗号或句号",
    ),
    (
        "filler_opener",
        "口水起手式",
        re.compile(r"(?:说白了|说穿了|先说结论)[，,]"),
        "删去起手式，直接给判断",
    ),
    (
        "when_clause",
        "当…时前置从句",
        re.compile(r"当[^，。！？\n]{2,22}(?<!的时候)时[，,]"),
        "无需强调精确时点时，删去当/时直接作分句",
    ),
    (
        "topic_shell",
        "前置话题壳",
        re.compile(r"(?:对于[^，。！？\n]{2,16}来说|就[^，。！？\n]{2,16}而言|在[^，。！？\n]{2,14}方面)"),
        "对象本身即主语时去掉外壳",
    ),
    (
        "leading_conjunction",
        "句首路标词",
        re.compile(r"^\s*(?:然而|因此|此外|与此同时|换言之|总而言之)[，,]"),
        "相邻段连发时移到主语后、换自然衔接或删去",
    ),
    (
        "long_modifier",
        "过长前置定语",
        re.compile(r"(?:一个|一种|一套|这个|这种)[^，。、；：！？\n]{15,}的[\u4e00-\u9fff]{2,6}"),
        "拆成短句，缩短主谓或定语修饰距离",
    ),
    (
        "dense_enum",
        "句内顿号堆砌(>=3项)",
        re.compile(r"[^，。！？；：、\n]{1,16}、[^，。！？；：、\n]{1,16}、[^，。！？；：、\n]{1,16}"),
        "能概括则概括，必须保留时变化句法（清单/法规除外）",
    ),
    (
        "jargon_or_hyperbole",
        "黑话/缩减/生造/虚高词提示",
        re.compile(
            r"击穿|打穿|扛住|不崩|不爆|自解释度|容灾力|高并发抗性"
            r"|高负(?![载荷])|微服(?!务)|连池"
            r"|极其|深刻地|显著(?:提升|提高|上行|改善|增长|下降)"
        ),
        "结合语境确认，改为平实准确的正常表述",
    ),
]


def strip_non_prose(line: str) -> str:
    """Mask inline code spans and URLs while preserving line content for prose checks."""
    cleaned = INLINE_CODE_RE.sub(" ", line)
    cleaned = URL_RE.sub(" ", cleaned)
    return cleaned


def snippet_around(line: str, start: int, end: int, radius: int = 18) -> str:
    left = max(0, start - radius)
    right = min(len(line), end + radius)
    prefix = "..." if left > 0 else ""
    suffix = "..." if right < len(line) else ""
    return f"{prefix}{line[left:right].strip()}{suffix}"


def analyze_text(text: str) -> dict:
    in_fence = False
    fence_char = ""
    fence_len = 0

    hanzi_count = 0
    dash_count = 0
    semicolon_count = 0

    hits_by_rule: dict[str, list[dict]] = {rule_id: [] for rule_id, _, _, _ in RULES}

    raw_lines = text.splitlines()
    start_idx = 0
    if raw_lines and raw_lines[0].strip() == "---":
        for i in range(1, len(raw_lines)):
            if raw_lines[i].strip() == "---":
                start_idx = i + 1
                break

    for lineno, raw_line in enumerate(raw_lines[start_idx:], start=start_idx + 1):
        fence_match = FENCE_RE.match(raw_line)
        if fence_match:
            marker = fence_match.group(1)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_len:
                in_fence = False
                fence_char = ""
                fence_len = 0
            continue

        if in_fence:
            continue

        line = strip_non_prose(raw_line)
        hanzi_count += len(HANZI_RE.findall(line))
        dash_count += line.count("——")
        semicolon_count += line.count("；")

        is_table = line.lstrip().startswith("|")
        for rule_id, _, pattern, _ in RULES:
            if rule_id == "dense_enum" and is_table:
                continue
            for m in pattern.finditer(line):
                hits_by_rule[rule_id].append(
                    {
                        "line": lineno,
                        "match": m.group(0),
                        "snippet": snippet_around(line, m.start(), m.end()),
                    }
                )

    per_k = (lambda n: round(n * 1000 / hanzi_count, 2) if hanzi_count else 0.0)
    summary_rules = []
    for rule_id, label, _, advice in RULES:
        hits = hits_by_rule[rule_id]
        summary_rules.append(
            {
                "id": rule_id,
                "label": label,
                "count": len(hits),
                "advice": advice,
                "hits": hits,
            }
        )

    return {
        "stats": {
            "hanzi": hanzi_count,
            "chinese_curly_quotes": len(hits_by_rule["chinese_quotes"]),
            "dashes": dash_count,
            "dashes_per_1k": per_k(dash_count),
            "semicolons": semicolon_count,
            "semicolons_per_1k": per_k(semicolon_count),
        },
        "rules": summary_rules,
    }


def format_report(path: Path, result: dict, max_hits: int) -> str:
    stats = result["stats"]
    lines = [
        f"文件: {path}",
        (
            f"统计: 汉字 {stats['hanzi']} | "
            f"中文弯引号 {stats['chinese_curly_quotes']} 处 | "
            f"破折号 {stats['dashes']} 处 ({stats['dashes_per_1k']}/千字) | "
            f"分号 {stats['semicolons']} 处 ({stats['semicolons_per_1k']}/千字)"
        ),
        "",
    ]

    found_any = False
    for rule in result["rules"]:
        if rule["count"] == 0:
            continue
        found_any = True
        lines.append(f"[{rule['label']}] 命中 {rule['count']} 处 — {rule['advice']}")
        for item in rule["hits"][:max_hits]:
            lines.append(f"  L{item['line']}: {item['snippet']}")
        remaining = rule["count"] - max_hits
        if remaining > 0:
            lines.append(f"  ... 其余 {remaining} 处已省略（可用 --max-hits 调大）")

    if not found_any:
        lines.append("未命中机械规则项。")

    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="检查本地中文文本中的机械去 AI 味候选与标点密度。"
    )
    parser.add_argument("file", type=Path, help="待检查的 .md 或 .txt 文件路径")
    parser.add_argument(
        "--max-hits",
        type=int,
        default=10,
        help="每类规则最多显示的例句条数（默认 10）",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="以 JSON 格式输出完整结果",
    )
    args = parser.parse_args(argv)

    if not args.file.is_file():
        print(f"错误: 文件不存在 -> {args.file}", file=sys.stderr)
        return 1

    text = args.file.read_text(encoding="utf-8")
    result = analyze_text(text)

    if args.as_json:
        print(json.dumps({"file": str(args.file), **result}, ensure_ascii=False, indent=2))
    else:
        print(format_report(args.file, result, args.max_hits))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
