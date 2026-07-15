#!/usr/bin/env python3
"""Anti-AI style/style-guide static guard for Artipen outputs.

The rule set is intentionally conservative and non-blocking:
- emoji_ratio: detect unusually dense emoji usage
- gradient_ratio: detect repeated decorative gradient markers
- all_caps_blocks: detect overuse of all-caps tokens
"""
from __future__ import annotations
import re
from pathlib import Path
from typing import Dict, Any

ROOT = Path(__file__).resolve().parents[1]

RULES = [
    {
        "name": "文本 emoji 过密（可能偏机器默认语体）",
        "pattern": re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]"),
        "limit": 24,
    },
    {
        "name": "过多单色/大面积渐变表达（样式模板化倾向）",
        "pattern": re.compile(r"linear-gradient\(|radial-gradient\(|conic-gradient\(", re.IGNORECASE),
        "limit": 26,
    },
    {
        "name": "过量全大写词（口号化倾向）",
        "pattern": re.compile(r"\b[A-Z]{5,}\b"),
        "limit": 20,
    },
]

TARGET_EXTENSIONS = {".md", ".txt", ".py", ".json", ".yml", ".yaml", ".js", ".ts", ".tsx", ".css", ".html", ".mdx"}


def _iter_text_files(root: Path):
    for p in root.rglob('*'):
        if not p.is_file():
            continue
        if '.git' in p.parts or p.name == 'anti_ai_style_guard.py':
            continue
        if p.suffix.lower() not in TARGET_EXTENSIONS:
            continue
        yield p


def collect_style_guard_report(root: Path | None = None) -> Dict[str, Any]:
    root = root or ROOT
    checks = []

    for rule in RULES:
        total = 0
        samples = []
        for p in _iter_text_files(root):
            try:
                text = p.read_text(encoding='utf-8', errors='ignore')
            except Exception:
                continue
            hits = rule['pattern'].findall(text)
            if hits:
                total += len(hits)
                if len(samples) < 2:
                    samples.append(str(p.relative_to(root)))
        ok = total <= rule['limit']
        checks.append(
            {
                "name": rule["name"],
                "ok": ok,
                "count": total,
                "limit": rule['limit'],
                "sample_files": samples,
                "fix": "降低品牌语言/视觉统一性偏置，结合 kill-ai-slop 与 jakub 风格清洗建议进行一次重排",
            }
        )

    # Ensure we still surface anti-AI execution docs as an explicit check
    anti_doc = root / 'references' / 'content-guidelines.md'
    checks.append(
        {
            "name": "反AI风格执行文档",
            "ok": anti_doc.exists(),
            "fix": "补齐/更新反AI风格文档，定义可复用修复动作（例如：配色分层、行间距、卡片去模板化）",
            "sample_files": [str(anti_doc.relative_to(root))] if anti_doc.exists() else [],
        }
    )

    return {
        "checks": checks,
        "passed": all(c['ok'] for c in checks),
    }
