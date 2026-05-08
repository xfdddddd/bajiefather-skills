#!/usr/bin/env python3
"""
五维设计 Workflow 编排器 (Workflow Runner)

严格按 phase-context.json 定义的章节-分块映射，为每个 Phase 加载对应的 PRD 分块内容。
管理 Workflow 状态（.workflow-state.json），支持全量/增量/单阶段三种执行模式。

用法:
    python workflow_runner.py                          # 全量模式：从 Phase 0 执行到 Phase 8
    python workflow_runner.py --from-phase N           # 增量模式：从第 N 阶段开始
    python workflow_runner.py --only-phase N           # 单阶段模式：仅执行第 N 阶段
    python workflow_runner.py --status                 # 查看当前 Workflow 状态
    python workflow_runner.py --load-context N          # 加载第 N 阶段的 PRD 上下文（写入文件）
    python workflow_runner.py --list-chunks N          # 列出第 N 阶段需要的分块清单

示例:
    python workflow_runner.py --from-phase 3
    python workflow_runner.py --load-context 2
"""

import argparse
import json
import os
import sys
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PHASE_CONTEXT_PATH = os.path.join(BASE_DIR, "phase-context.json")
SECTION_INDEX_PATH = os.path.join(BASE_DIR, "output", "section-index.json")
CHUNKS_DIR = os.path.join(BASE_DIR, "output", "chunks")
STATE_PATH = os.path.join(BASE_DIR, "output", ".workflow-state.json")

PHASE_NAMES = {
    0: "需求输入确认",
    1: "功能维度分析",
    2: "领域维度分析",
    3: "流程维度分析",
    4: "数据维度分析",
    5: "API 维度设计",
    6: "数据库设计",
    7: "规范差异分析与整改计划",
    8: "一致性交叉验证",
}

PHASE_OUTPUT_FILES = {
    0: ".workflow-state.json",
    1: "01-功能维度分析.md",
    2: "02-领域维度分析.md",
    3: "03-流程维度分析.md",
    4: "04-数据维度分析.md",
    5: "05-API 维度设计.md",
    6: "06-数据库设计.sql",
    7: "07-规范差异分析与整改计划.md",
    8: "08-一致性交叉验证报告.md",
}


# ──────────────────────────────────────────────
# 核心函数：按 phase-context.json 加载 PRD 分块
# ──────────────────────────────────────────────

def load_phase_context(phase_number):
    """
    严格按 phase-context.json 的定义，加载指定 Phase 所需的 PRD 分块内容。

    返回 dict:
        - phase_number: int
        - phase_name: str
        - chunks: list[dict] 每个分块的文件名和内容
        - combined_text: str 所有分块拼接后的完整文本（带分隔符）
        - estimated_tokens: int
        - depends_on: list[str] 依赖的前置 Phase 产出文件
    """
    phase_context = _read_json(PHASE_CONTEXT_PATH)
    section_index = _read_json(SECTION_INDEX_PATH)

    phase_config = phase_context["phases"].get(str(phase_number))
    if phase_config is None:
        raise ValueError(f"phase-context.json 中不存在 Phase {phase_number}")

    chunk_filenames = phase_config.get("chunks", [])
    depends_on_outputs = []
    if "depends_on_phase_output" in phase_config:
        dep = phase_config["depends_on_phase_output"]
        depends_on_outputs.append(PHASE_OUTPUT_FILES.get(int(dep), ""))
    if "depends_on_phase_outputs" in phase_config:
        for dep in phase_config["depends_on_phase_outputs"]:
            f = PHASE_OUTPUT_FILES.get(int(dep), "")
            if f:
                depends_on_outputs.append(f)

    chunks = []
    combined_parts = []

    for filename in chunk_filenames:
        filepath = os.path.join(CHUNKS_DIR, filename)
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"分块文件不存在: {filepath}")

        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()

        # 从 section-index.json 查找该分块的元数据
        meta = _find_chunk_meta(section_index, filename)

        chunks.append({
            "filename": filename,
            "content": content,
            "meta": meta,
        })

        combined_parts.append(
            f"\n\n{'=' * 60}\n"
            f"<!-- PRD 分块: {filename} -->\n"
            f"{'=' * 60}\n\n"
            f"{content}"
        )

    return {
        "phase_number": phase_number,
        "phase_name": PHASE_NAMES.get(phase_number, ""),
        "chunks": chunks,
        "combined_text": "".join(combined_parts),
        "estimated_tokens": phase_config.get("estimated_tokens", 0),
        "depends_on_outputs": depends_on_outputs,
        "batch_loading": phase_config.get("_batch_loading", False),
        "batch_note": phase_config.get("_batch_note", ""),
    }


def get_phase_chunk_list(phase_number):
    """获取指定 Phase 需要加载的分块文件清单（不读取内容）"""
    phase_context = _read_json(PHASE_CONTEXT_PATH)
    phase_config = phase_context["phases"].get(str(phase_number))
    if phase_config is None:
        raise ValueError(f"phase-context.json 中不存在 Phase {phase_number}")
    return phase_config.get("chunks", [])


def write_prd_context_file(phase_number, output_path=None):
    """
    将指定 Phase 的 PRD 分块内容写入文件，供后续 Agent 处理使用。
    默认写入 output/prd-context-phase-{N}.md
    """
    ctx = load_phase_context(phase_number)

    if output_path is None:
        output_path = os.path.join(BASE_DIR, "output", f"prd-context-phase-{phase_number}.md")

    header = f"""# PRD 上下文 — Phase {phase_number}: {ctx['phase_name']}

> 本文件由 workflow_runner.py 自动生成，严格按 phase-context.json 定义加载。
> 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
> 预估 Token 数: ~{ctx['estimated_tokens']:,}
> 分块数量: {len(ctx['chunks'])}

"""

    if ctx["batch_loading"]:
        header += f"> **分批加载提示**: {ctx['batch_note']}\n\n"

    if ctx["depends_on_outputs"]:
        header += "## 依赖的前置 Phase 产出\n\n"
        for dep_file in ctx["depends_on_outputs"]:
            dep_path = os.path.join(BASE_DIR, "output", dep_file)
            exists = "✅" if os.path.exists(dep_path) else "❌"
            header += f"- {exists} `output/{dep_file}`\n"
        header += "\n---\n\n"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(header + ctx["combined_text"])

    print(f"✅ Phase {phase_number} PRD 上下文已写入: {output_path}")
    print(f"   分块数: {len(ctx['chunks'])}")
    print(f"   预估 Token: ~{ctx['estimated_tokens']:,}")
    return output_path


# ──────────────────────────────────────────────
# Workflow 状态管理
# ──────────────────────────────────────────────

def init_state(project_name=None, project_code=None):
    """初始化 .workflow-state.json"""
    section_index = _read_json(SECTION_INDEX_PATH)
    phase_context = _read_json(PHASE_CONTEXT_PATH)

    prd_filename = section_index.get("source_file", "")

    if not project_name:
        project_name = section_index.get("document", "未知项目")
    if not project_code:
        project_code = _slugify(project_name)

    state = {
        "project": project_name,
        "projectCode": project_code,
        "prdPath": prd_filename,
        "currentPhase": 0,
        "completedPhases": [],
        "outputDir": "output",
        "startedAt": datetime.now().isoformat(),
        "phaseContextFile": "phase-context.json",
        "chunksDir": "output/chunks",
        "phases": {},
    }

    os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
    _write_json(STATE_PATH, state)
    return state


def load_state():
    """加载 .workflow-state.json"""
    if not os.path.exists(STATE_PATH):
        return None
    return _read_json(STATE_PATH)


def update_state(phase_number, status="completed", output_file=None, validation_passed=True):
    """更新 .workflow-state.json 中的 Phase 状态"""
    state = load_state()
    if state is None:
        state = init_state()

    state["currentPhase"] = phase_number

    if status == "completed":
        if phase_number not in state["completedPhases"]:
            state["completedPhases"].append(phase_number)

    phase_key = str(phase_number)
    state["phases"][phase_key] = {
        "status": status,
        "outputFile": output_file or PHASE_OUTPUT_FILES.get(phase_number, ""),
        "validationPassed": validation_passed,
        "completedAt": datetime.now().isoformat() if status == "completed" else None,
    }

    _write_json(STATE_PATH, state)
    return state


# ──────────────────────────────────────────────
# 执行引擎
# ──────────────────────────────────────────────

def run_all_phases(from_phase=0):
    """全量/增量模式：按顺序执行 Phase 0 → Phase 8"""
    state = load_state()
    if state is None:
        state = init_state()
        print(f"📋 已初始化 Workflow 状态: {state['project']}")

    print(f"\n{'=' * 60}")
    print(f"五维设计 Workflow — 从 Phase {from_phase} 开始")
    print(f"项目: {state['project']}")
    print(f"{'=' * 60}\n")

    for phase_num in range(from_phase, 9):
        phase_name = PHASE_NAMES.get(phase_num, f"Phase {phase_num}")
        output_file = PHASE_OUTPUT_FILES.get(phase_num, "")

        # 检查是否已完成
        state = load_state()
        if str(phase_num) in state.get("phases", {}) and state["phases"][str(phase_num)].get("status") == "completed":
            print(f"⏭️  Phase {phase_num} ({phase_name}) 已完成，跳过")
            continue

        print(f"\n{'─' * 40}")
        print(f"▶️  Phase {phase_num}: {phase_name}")
        print(f"{'─' * 40}")

        # 加载 PRD 上下文
        ctx = load_phase_context(phase_num)

        if ctx["chunks"]:
            print(f"   📂 需要加载 {len(ctx['chunks'])} 个 PRD 分块")
            print(f"   📊 预估 Token: ~{ctx['estimated_tokens']:,}")
            if ctx["batch_loading"]:
                print(f"   ⚡ 分批加载: {ctx['batch_note']}")

            # 写入上下文文件供 Agent 使用
            ctx_file = write_prd_context_file(phase_num)
            print(f"   📄 上下文文件: {ctx_file}")

        if ctx["depends_on_outputs"]:
            print(f"   🔗 依赖前置产出: {', '.join(ctx['depends_on_outputs'])}")
            for dep_file in ctx["depends_on_outputs"]:
                dep_path = os.path.join(BASE_DIR, "output", dep_file)
                if os.path.exists(dep_path):
                    print(f"      ✅ {dep_file}")
                else:
                    print(f"      ❌ {dep_file}（未找到，可能需先生成）")

        # Phase 就绪提示
        print(f"\n   Phase {phase_num} PRD 上下文已就绪。")
        print(f"   请执行 Phase {phase_num} 的分析工作，产出: output/{output_file}")
        print(f"   完成后运行: python workflow_runner.py --mark-complete {phase_num}")

        # 暂停等待用户确认
        print(f"\n   [暂停] Phase {phase_num} 上下文加载完成，等待分析执行...")
        print(f"   输入 '继续' 进入下一阶段，或 '中止' 停止 Workflow\n")

        user_input = input("   > ").strip().lower()
        if user_input in ("中止", "abort", "stop", "quit"):
            print("⛔ Workflow 已中止")
            update_state(phase_num, status="paused")
            return
        elif user_input in ("跳过", "skip"):
            print(f"⏭️  已跳过 Phase {phase_num}")
            update_state(phase_num, status="skipped", output_file=output_file)
            continue

        # 用户手动完成分析后标记完成
        if user_input in ("继续", "continue", "ok", "yes", ""):
            # 检查输出文件是否已生成
            output_path = os.path.join(BASE_DIR, "output", output_file)
            if os.path.exists(output_path):
                print(f"   ✅ 检测到输出文件: {output_file}")
                update_state(phase_num, status="completed", output_file=output_file)
            else:
                print(f"   ⚠️  未检测到输出文件: {output_file}")
                print(f"   但仍标记为完成（请确保已手动生成）")
                update_state(phase_num, status="completed", output_file=output_file)

    print(f"\n{'=' * 60}")
    print("🎉 五维设计 Workflow 全部完成！")
    print(f"{'=' * 60}\n")


def mark_phase_complete(phase_number):
    """标记指定 Phase 为完成状态"""
    output_file = PHASE_OUTPUT_FILES.get(phase_number, "")
    output_path = os.path.join(BASE_DIR, "output", output_file)

    exists = os.path.exists(output_path)
    update_state(phase_number, status="completed", output_file=output_file, validation_passed=exists)

    if exists:
        print(f"✅ Phase {phase_number} 已标记为完成")
        print(f"   输出文件: {output_file}")
    else:
        print(f"⚠️  Phase {phase_number} 已标记为完成，但未找到输出文件: {output_file}")


def show_status():
    """显示当前 Workflow 状态"""
    state = load_state()
    if state is None:
        print("📋 尚未初始化 Workflow 状态")
        print("   运行 'python workflow_runner.py' 开始")
        return

    print(f"\n{'=' * 60}")
    print(f"项目: {state['project']}")
    print(f"编码: {state['projectCode']}")
    print(f"PRD: {state.get('prdPath', 'N/A')}")
    print(f"开始时间: {state.get('startedAt', 'N/A')}")
    print(f"当前阶段: Phase {state['currentPhase']}")
    print(f"已完成: {state.get('completedPhases', [])}")
    print(f"{'=' * 60}\n")

    for phase_num in range(9):
        phase_name = PHASE_NAMES.get(phase_num, "")
        output_file = PHASE_OUTPUT_FILES.get(phase_num, "")
        phase_key = str(phase_num)

        phase_state = state.get("phases", {}).get(phase_key, {})
        status = phase_state.get("status", "pending")

        if status == "completed":
            icon = "✅"
        elif status == "skipped":
            icon = "⏭️"
        elif status == "paused":
            icon = "⏸️"
        else:
            icon = "⬜"

        chunk_count = len(get_phase_chunk_list(phase_num))
        print(f"  {icon} Phase {phase_num}: {phase_name}")
        if chunk_count > 0:
            print(f"       {chunk_count} 个 PRD 分块")
        if status == "completed" and output_file:
            print(f"       产出: {output_file}")
        print()


# ──────────────────────────────────────────────
# 辅助函数
# ──────────────────────────────────────────────

def _read_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _write_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _find_chunk_meta(section_index, filename):
    """从 section-index.json 查找分块的元数据"""
    for sec in section_index.get("sections", []):
        if sec.get("filename") == filename:
            return {
                "number": sec["number"],
                "ref": sec["ref"],
                "title": sec["title"],
                "h1": sec.get("h1", ""),
                "start_line": sec["start_line"],
                "end_line": sec["end_line"],
                "lines": sec["lines"],
                "estimated_tokens": sec["estimated_tokens"],
            }
    return None


def _slugify(text):
    """将中文标题转换为 slug"""
    import re
    return re.sub(r'[^\w一-鿿-]', '', text.replace(' ', '-')).lower()[:40]


# ──────────────────────────────────────────────
# CLI 入口
# ──────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="五维设计 Workflow 编排器")
    parser.add_argument("--from-phase", type=int, default=None,
                        help="从第 N 阶段开始执行（增量模式）")
    parser.add_argument("--only-phase", type=int, default=None,
                        help="仅执行第 N 阶段")
    parser.add_argument("--status", action="store_true",
                        help="查看当前 Workflow 状态")
    parser.add_argument("--load-context", type=int, default=None,
                        help="加载第 N 阶段的 PRD 上下文（写入文件）")
    parser.add_argument("--list-chunks", type=int, default=None,
                        help="列出第 N 阶段需要的分块清单")
    parser.add_argument("--mark-complete", type=int, default=None,
                        help="标记第 N 阶段为完成")
    parser.add_argument("--init", action="store_true",
                        help="初始化 Workflow 状态")

    args = parser.parse_args()

    # 确保必要文件存在
    if not os.path.exists(PHASE_CONTEXT_PATH):
        print(f"❌ 未找到 phase-context.json: {PHASE_CONTEXT_PATH}")
        print("   请先运行 prd_chunker.py 生成分块")
        sys.exit(1)

    if not os.path.exists(SECTION_INDEX_PATH):
        print(f"❌ 未找到 section-index.json: {SECTION_INDEX_PATH}")
        print("   请先运行 prd_chunker.py 生成索引")
        sys.exit(1)

    if args.status:
        show_status()
    elif args.list_chunks is not None:
        chunks = get_phase_chunk_list(args.list_chunks)
        phase_name = PHASE_NAMES.get(args.list_chunks, "")
        ctx = load_phase_context(args.list_chunks)
        print(f"\nPhase {args.list_chunks}: {phase_name}")
        print(f"分块数: {len(chunks)}")
        print(f"预估 Token: ~{ctx['estimated_tokens']:,}")
        print()
        for i, filename in enumerate(chunks, 1):
            meta = _find_chunk_meta(_read_json(SECTION_INDEX_PATH), filename)
            if meta:
                print(f"  [{i:2d}] {filename}")
                print(f"       {meta['ref']} {meta['title']} ({meta['lines']} 行, ~{meta['estimated_tokens']:,} tokens)")
            else:
                print(f"  [{i:2d}] {filename}")
        print()
    elif args.load_context is not None:
        write_prd_context_file(args.load_context)
    elif args.mark_complete is not None:
        mark_phase_complete(args.mark_complete)
    elif args.init:
        state = init_state()
        print(f"✅ 已初始化 Workflow 状态")
        print(f"   项目: {state['project']}")
        print(f"   编码: {state['projectCode']}")
    elif args.only_phase is not None:
        # 单阶段模式
        ctx = load_phase_context(args.only_phase)
        phase_name = PHASE_NAMES.get(args.only_phase, "")
        print(f"\n{'=' * 60}")
        print(f"Phase {args.only_phase}: {phase_name}")
        print(f"{'=' * 60}\n")

        if ctx["chunks"]:
            print(f"📂 加载 {len(ctx['chunks'])} 个 PRD 分块 (~{ctx['estimated_tokens']:,} tokens)")
            ctx_file = write_prd_context_file(args.only_phase)

        if ctx["depends_on_outputs"]:
            print(f"🔗 依赖前置产出: {', '.join(ctx['depends_on_outputs'])}")
            for dep_file in ctx["depends_on_outputs"]:
                dep_path = os.path.join(BASE_DIR, "output", dep_file)
                if os.path.exists(dep_path):
                    print(f"   ✅ {dep_file}")
                else:
                    print(f"   ❌ {dep_file}（未找到）")

        update_state(args.only_phase, status="running")
        print(f"\nPhase {args.only_phase} 上下文已就绪，请执行分析工作")

    elif args.from_phase is not None:
        run_all_phases(from_phase=args.from_phase)
    else:
        # 默认：全量模式
        run_all_phases(from_phase=0)


if __name__ == "__main__":
    main()
