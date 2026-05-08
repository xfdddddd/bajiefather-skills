#!/usr/bin/env python3
"""
PRD 文档分块工具 v2 (PRD Chunker)

将大型 Markdown PRD 文档按标题层级拆分为逻辑块，生成：
1. section-index.json  — 章节索引（编号、标题、起止行、预估 token 数）
2. chunks/ 目录       — 每个章节的独立 Markdown 文件
3. SUMMARY.md         — 全文摘要 + 章节导航索引

用法:
    python prd_chunker.py <prd文件路径> [输出目录]

示例:
    python prd_chunker.py 海外业务计划管理.md ./output
"""

import json
import os
import re
import sys

# 单个 chunk 最大 token 数（超过会自动按下一级标题拆分）
MAX_CHUNK_TOKENS = 15000


def parse_headings(content, lines):
    """解析文档中的所有标题，返回标题列表 [(level, text, line_number), ...]"""
    headings = []
    for i, line in enumerate(lines):
        match = re.match(r"^(#{1,6})\s+(.+)$", line.strip())
        if match:
            level = len(match.group(1))
            text = match.group(2).strip().strip("*")
            headings.append((level, text, i + 1))
    return headings


def estimate_tokens(text):
    """粗略估算 token 数（中文 ~1.5 字/token，英文 ~4 字/token）"""
    chinese_chars = len(re.findall(r"[一-鿿]", text))
    other_chars = len(text) - chinese_chars
    return int(chinese_chars / 1.5 + other_chars / 4)


def safe_filename(text):
    """生成安全的文件名"""
    return re.sub(r"[^\w一-鿿-]", "", text.replace(" ", "_"))


def chunk_prd(prd_path, output_dir):
    """执行 PRD 分块"""
    with open(prd_path, "r", encoding="utf-8") as f:
        content = f.read()
        lines = content.split("\n")

    total_lines = len(lines)
    headings = parse_headings(content, lines)

    # 提取所有 H1 标题及其行号
    h1_positions = [(text, line) for level, text, line in headings if level == 1]
    # 提取文档真实标题（H1 之前的非空行，通常在前 3 行）
    first_h1_line = headings[0][2] if headings else total_lines
    header_lines = [l.strip().strip("*") for l in lines[:first_h1_line] if l.strip() and not l.startswith("#")]
    doc_title = header_lines[0] if header_lines else (h1_positions[0][0] if h1_positions else os.path.basename(prd_path))

    # 构建 H2 章节，关联到所属的 H1
    h2_with_h1 = []
    current_h1 = h1_positions[0][0] if h1_positions else ""

    for h1_text, h1_line in h1_positions:
        # 找到属于这个 H1 的所有 H2
        h1_end = None
        next_idx = h1_positions.index((h1_text, h1_line)) + 1
        if next_idx < len(h1_positions):
            h1_end = h1_positions[next_idx][1] - 1
        else:
            h1_end = total_lines

        # 找到该 H1 范围内的所有 H2
        for level, text, line in headings:
            if level == 2 and h1_line <= line <= h1_end:
                h2_with_h1.append((h1_text, text, line))

    # 计算每个 H2 章节的起止行
    h2_sections = []
    for i, (h1_text, h2_title, start_line) in enumerate(h2_with_h1):
        if i + 1 < len(h2_with_h1):
            end_line = h2_with_h1[i + 1][2] - 1
        else:
            end_line = total_lines

        section_content = "\n".join(lines[start_line - 1 : end_line])
        sec_tokens = estimate_tokens(section_content)
        sec_lines = end_line - start_line + 1

        h2_sections.append(
            {
                "h1": h1_text,
                "title": h2_title,
                "start_line": start_line,
                "end_line": end_line,
                "lines": sec_lines,
                "estimated_tokens": sec_tokens,
            }
        )

    # 递归拆分超大章节（按下一级标题）
    def split_by_level(sections, headings, max_level=4):
        """对超过 token 限制的章节，按下一级标题递归拆分"""
        result = []
        for sec in sections:
            if sec["estimated_tokens"] <= MAX_CHUNK_TOKENS:
                result.append(sec)
                continue

            # 确定下一级标题层级
            current_level = sec.get("split_level", 2)
            next_level = current_level + 1
            if next_level > max_level:
                result.append(sec)
                continue

            sub_headings = [
                (text, line)
                for level, text, line in headings
                if level == next_level and sec["start_line"] <= line <= sec["end_line"]
            ]

            if not sub_headings:
                result.append(sec)
                continue

            for j, (sub_title, sub_start) in enumerate(sub_headings):
                # 第一个子章节从父章节的起始行开始（包含父标题）
                actual_start = sec["start_line"] if j == 0 else sub_start
                if j + 1 < len(sub_headings):
                    sub_end = sub_headings[j + 1][1] - 1
                else:
                    sub_end = sec["end_line"]

                sub_content = "\n".join(lines[actual_start - 1 : sub_end])
                sub_tokens = estimate_tokens(sub_content)
                sub_lines = sub_end - actual_start + 1

                # 构建完整标题
                base_title = sec.get("full_title", sec["title"])
                new_title = f"{base_title} / {sub_title}"

                result.append(
                    {
                        "h1": sec["h1"],
                        "title": new_title,
                        "full_title": new_title,
                        "split_level": next_level,
                        "start_line": actual_start,
                        "end_line": sub_end,
                        "lines": sub_lines,
                        "estimated_tokens": sub_tokens,
                    }
                )

        # 如果还有超大章节且未达到最大层级，继续递归
        has_oversized = any(
            s["estimated_tokens"] > MAX_CHUNK_TOKENS and s.get("split_level", 2) < max_level
            for s in result
        )
        if has_oversized:
            return split_by_level(result, headings, max_level)

        return result

    final_sections = split_by_level(h2_sections, headings)

    # 创建输出目录
    chunks_dir = os.path.join(output_dir, "chunks")
    os.makedirs(chunks_dir, exist_ok=True)

    # 写入章节文件
    index = {
        "document": doc_title,
        "source_file": os.path.basename(prd_path),
        "total_lines": total_lines,
        "estimated_total_tokens": estimate_tokens(content),
        "sections": [],
    }

    summary_lines = [
        f"# {doc_title} — 章节索引",
        "",
        f"- **源文件**: `{os.path.basename(prd_path)}`",
        f"- **总行数**: {total_lines}",
        f"- **预估 Token 数**: ~{estimate_tokens(content):,}",
        f"- **章节数**: {len(final_sections)}",
        "",
        "---",
        "",
        "## 章节导航",
        "",
        "后续处理时，请按以下编号引用章节。例如：「读取 [03] 节点库管理 / 功能方案 的内容」",
        "",
    ]

    for idx, sec in enumerate(final_sections):
        sec_num = idx + 1
        content_lines = lines[sec["start_line"] - 1 : sec["end_line"]]

        # 在内容前加上 H1 上下文
        header = f"<!-- 所属一级标题: {sec['h1']} -->\n\n"
        full_content = header + "\n".join(content_lines)

        # 生成文件名（从 title 中提取最后一段避免过长）
        title_parts = sec["title"].split(" / ")
        if len(title_parts) > 1:
            # 取最后两段作为文件名
            fname_parts = [safe_filename(p) for p in title_parts[-2:]]
            filename = f"{sec_num:02d}-{'-'.join(fname_parts)}.md"
        else:
            filename = f"{sec_num:02d}-{safe_filename(sec['title'])}.md"

        # 写入分块文件
        chunk_path = os.path.join(chunks_dir, filename)
        with open(chunk_path, "w", encoding="utf-8") as f:
            f.write(full_content)

        # 记录索引
        ref = f"[{sec_num:02d}]"
        index["sections"].append(
            {
                "number": sec_num,
                "ref": ref,
                "title": sec["title"],
                "h1": sec["h1"],
                "filename": filename,
                "start_line": sec["start_line"],
                "end_line": sec["end_line"],
                "lines": sec["lines"],
                "estimated_tokens": sec["estimated_tokens"],
            }
        )

        # 写入摘要
        summary_lines.append(f"### {ref} {sec['title']}")
        summary_lines.append(f"- 所属: {sec['h1']}")
        summary_lines.append(f"- 行号: {sec['start_line']}–{sec['end_line']}（{sec['lines']} 行）")
        summary_lines.append(f"- 预估 Token: ~{sec['estimated_tokens']:,}")
        summary_lines.append(f"- 文件: `chunks/{filename}`")
        summary_lines.append("")

        # 列出该章节下的 H4 子标题
        sub_headings = [
            (level, text, line)
            for level, text, line in headings
            if level == 4 and sec["start_line"] <= line <= sec["end_line"]
        ]
        if sub_headings:
            summary_lines.append("  子章节 (H4):")
            for level, text, line in sub_headings:
                summary_lines.append(f"  - `{text}` (行 {line})")
            summary_lines.append("")

    summary_lines.append("---")
    summary_lines.append("")
    summary_lines.append("## 使用方式")
    summary_lines.append("")
    summary_lines.append("1. 需要完整内容时，逐章节读取 `chunks/` 下的文件")
    summary_lines.append("2. 需要定位时，参考本索引的行号和子标题")
    summary_lines.append("3. 需要分析时，按章节编号引用，如 `[01] 概述`、`[04] 功能性需求`")
    summary_lines.append("")

    # 写入索引 JSON
    index_path = os.path.join(output_dir, "section-index.json")
    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)

    # 写入摘要
    summary_path = os.path.join(output_dir, "SUMMARY.md")
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write("\n".join(summary_lines))

    print(f"✅ PRD 分块完成")
    print(f"   源文件: {prd_path} ({total_lines} 行, ~{estimate_tokens(content):,} tokens)")
    print(f"   输出目录: {output_dir}")
    print(f"   章节数: {len(final_sections)}")
    print(f"   索引文件: {index_path}")
    print(f"   摘要文件: {summary_path}")
    print(f"   分块目录: {chunks_dir}/")
    print()

    for sec in index["sections"]:
        print(f"  {sec['ref']} {sec['title']}")
        print(f"       [{sec['h1']}] {sec['lines']} 行, ~{sec['estimated_tokens']:,} tokens → chunks/{sec['filename']}")

    return index


def classify_chunk_for_phases(index, content_map=None):
    """
    根据 PRD 分块的 H1 分类和文件名特征，自动推断每个 Phase 需要的分块。

    PM3 五维分析的 Phase 分块规则：
    - 基于 H1 分类（概述/背景/整体设计/功能性需求/非功能性需求）
    - 基于文件名关键词（流程/审批/功能方案/功能逻辑/列表/通用）

    返回 dict: phase_number → chunk_filenames
    """
    sections = index.get("sections", [])

    # 按 H1 分组
    overview_chunks = []
    background_chunks = []
    design_chunks = []
    functional_chunks = []
    non_functional_chunks = []

    for sec in sections:
        h1 = sec.get("h1", "")
        filename = sec.get("filename", "")

        if any(k in h1 for k in ("概述", "概要")):
            overview_chunks.append(filename)
        elif any(k in h1 for k in ("背景",)):
            background_chunks.append(filename)
        elif any(k in h1 for k in ("非功能性需求", "非功能", "性能", "安全", "异常", "其他非功能")):
            non_functional_chunks.append(filename)
        elif any(k in h1 for k in ("功能性需求", "功能需求")):
            functional_chunks.append(filename)
        elif any(k in h1 for k in ("整体设计", "设计", "架构")):
            design_chunks.append(filename)
        else:
            non_functional_chunks.append(filename)

    # 进一步分类功能性需求分块
    process_chunks = []
    scheme_chunks = []
    logic_chunks = []
    all_functional = []

    for filename in functional_chunks:
        all_functional.append(filename)
        basename = filename.replace(".md", "")

        if any(k in basename for k in ("流程", "审批")):
            process_chunks.append(filename)
        elif any(k in basename for k in ("功能方案", "定义", "使用范围", "特殊说明")):
            scheme_chunks.append(filename)
        elif any(k in basename for k in ("功能逻辑", "列表", "通用", "立项", "复审", "开工", "动态版")):
            logic_chunks.append(filename)
        else:
            logic_chunks.append(filename)

    # Phase 0: 需求确认（概述 + 背景 + 功能清单 + 角色）
    phase0 = []
    for f in overview_chunks:
        if any(k in f for k in ("编写目的", "适用范围", "项目背景", "核心需求")):
            phase0.append(f)
    for f in design_chunks:
        if any(k in f for k in ("功能清单", "角色")):
            phase0.append(f)

    # Phase 1: 功能分析（全部功能性需求 + 架构 + 角色 + 全局说明 + 功能清单）
    phase1 = all_functional[:]
    for f in design_chunks:
        if any(k in f for k in ("架构", "功能清单", "角色", "全局说明", "接口")):
            if f not in phase1:
                phase1.append(f)

    # Phase 2: 领域分析（架构 + 功能清单 + 角色 + 全部功能性需求，排除重复度高的列表类）
    phase2 = []
    for f in design_chunks:
        if any(k in f for k in ("架构", "功能清单", "角色", "全局说明")):
            phase2.append(f)
    for f in all_functional:
        if not any(k in f for k in ("-列表", "列表.md")):
            phase2.append(f)

    # Phase 3: 流程分析（流程类 + 方案类 + 角色 + 全部功能性需求中与流程相关的）
    phase3 = process_chunks[:] + scheme_chunks[:]
    for f in design_chunks:
        if any(k in f for k in ("角色", "全局说明")):
            if f not in phase3:
                phase3.append(f)
    for f in all_functional:
        if f not in phase3:
            if not any(k in f for k in ("-列表", "列表.md", "预警列表", "预警设置", "汇报列表", "汇报表单")):
                phase3.append(f)

    # Phase 4: 数据分析（全部功能性需求 + 角色 + 全局说明，排除流程类）
    phase4 = all_functional[:]
    for f in design_chunks:
        if any(k in f for k in ("角色", "全局说明")):
            if f not in phase4:
                phase4.append(f)

    # Phase 5: API 设计（全部功能性需求 + 架构 + 功能清单 + 角色 + 全局说明 + 流程）
    phase5 = all_functional[:]
    for f in design_chunks:
        if any(k in f for k in ("架构", "功能清单", "角色", "全局说明", "接口")):
            if f not in phase5:
                phase5.append(f)
    for f in process_chunks:
        if f not in phase5:
            phase5.append(f)

    return {
        "0": phase0,
        "1": phase1,
        "2": phase2,
        "3": phase3,
        "4": phase4,
        "5": phase5,
    }


def _calc_tokens(section_index, filenames):
    """从 section-index.json 计算指定文件列表的预估 token 总数"""
    total = 0
    for sec in section_index.get("sections", []):
        if sec.get("filename") in filenames:
            total += sec.get("estimated_tokens", 0)
    return total


def generate_phase_context(output_dir):
    """
    基于 section-index.json 自动生成 phase-context.json 模板。
    """
    index_path = os.path.join(output_dir, "section-index.json")
    if not os.path.exists(index_path):
        print(f"⚠️  未找到 {index_path}，无法生成 phase-context.json")
        return

    with open(index_path, "r", encoding="utf-8") as f:
        index = json.load(f)

    phase_chunks = classify_chunk_for_phases(index)

    phase_config = {
        "$schema": "phase-context",
        "_comment": "由 prd_chunker.py 自动生成，基于 PRD 分块分类推断",
        "_index_source": "output/section-index.json",
        "_chunk_dir": "output/chunks/",
        "_prd_file": index.get("source_file", ""),
        "_total_chunks": len(index.get("sections", [])),
        "_auto_generated": True,
        "_note": "本文件由 prd_chunker.py 自动生成。请检查各 Phase 分块是否符合实际需求，必要时手动调整。",

        "phases": {
            "0": {
                "name": "需求输入确认",
                "description": "读取 PRD 基础章节，验证文档可读性和结构完整性",
                "chunks": phase_chunks["0"],
                "estimated_tokens": _calc_tokens(index, phase_chunks["0"]),
                "purpose": "验证 PRD 可读，推导模块名称和编码"
            },
            "1": {
                "name": "功能维度分析",
                "description": "从 PRD 提取功能模块、用户故事、验收标准",
                "chunks": phase_chunks["1"],
                "estimated_tokens": _calc_tokens(index, phase_chunks["1"]),
                "purpose": "完整功能矩阵提取，覆盖 PRD 全部功能需求章节"
            },
            "2": {
                "name": "领域维度分析",
                "description": "从功能和架构推导限界上下文、聚合根、领域事件、防腐层",
                "chunks": phase_chunks["2"],
                "estimated_tokens": _calc_tokens(index, phase_chunks["2"]),
                "purpose": "领域建模需要业务规则和实体关系，不需要列表/字段细节"
            },
            "3": {
                "name": "流程维度分析",
                "description": "提取业务流程、审批流程、状态机、API 时序",
                "chunks": phase_chunks["3"],
                "estimated_tokens": _calc_tokens(index, phase_chunks["3"]),
                "purpose": "流程分析关注业务流程和审批链，不需要列表查询条件和字段详情"
            },
            "4": {
                "name": "数据维度分析",
                "description": "从聚合根和 PRD 字段推导表结构、字段映射、索引、字典",
                "chunks": phase_chunks["4"],
                "estimated_tokens": _calc_tokens(index, phase_chunks["4"]),
                "purpose": "数据维度需要所有功能逻辑中的字段/列表/原型/查询条件"
            },
            "5": {
                "name": "API 维度设计",
                "description": "从聚合根、流程、页面操作推导完整 API 接口设计",
                "chunks": phase_chunks["5"],
                "estimated_tokens": _calc_tokens(index, phase_chunks["5"]),
                "purpose": "API 设计需要全部功能章节，确保每个按钮/列表/表单都有对应接口",
                "_batch_loading": len(phase_chunks["5"]) > 10,
                "_batch_note": "建议分批加载：第一批全局信息，第二批功能逻辑"
            },
            "6": {
                "name": "数据库设计",
                "description": "基于 Phase 4 数据维度产出生成 DDL SQL",
                "chunks": [],
                "estimated_tokens": 0,
                "purpose": "主要依赖 Phase 4 产出，不直接读取 PRD 分块",
                "depends_on_phase_output": "4"
            },
            "7": {
                "name": "规范差异分析与整改计划",
                "description": "对比 Phase 1-5 产出与 PM3 规范，按 P0/P1/P2 分级生成整改计划",
                "chunks": [],
                "estimated_tokens": 0,
                "purpose": "依赖 Phase 1-5 产出，不直接读取 PRD 分块",
                "depends_on_phase_outputs": ["1", "2", "3", "4", "5"]
            },
            "8": {
                "name": "一致性交叉验证",
                "description": "对 Phase 1-6 全部产出做跨维度一致性检查",
                "chunks": [],
                "estimated_tokens": 0,
                "purpose": "依赖 Phase 1-6 产出做交叉验证，不直接读取 PRD 分块",
                "depends_on_phase_outputs": ["1", "2", "3", "4", "5", "6"]
            }
        }
    }

    output_path = os.path.join(os.path.dirname(output_dir), "phase-context.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(phase_config, f, ensure_ascii=False, indent=2)

    print(f"\n✅ phase-context.json 已自动生成: {output_path}")
    for phase_num in range(6):
        chunks = phase_chunks[str(phase_num)]
        print(f"   Phase {phase_num}: {len(chunks)} 个分块")
    print(f"   Phase 6-8: 0 个分块（依赖前置产出）")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python prd_chunker.py <prd文件路径> [输出目录]")
        print("示例: python prd_chunker.py 海外业务计划管理.md ./output")
        sys.exit(1)

    prd_path = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(prd_path), "output")

    if not os.path.exists(prd_path):
        print(f"❌ 文件不存在: {prd_path}")
        sys.exit(1)

    chunk_prd(prd_path, output_dir)
    generate_phase_context(output_dir)
