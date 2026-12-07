"""
GameLogic Studio – Game Rule Compiler IDE & Interactive Dungeon Game
Built with Streamlit & Python.
"""
import streamlit as st
import pandas as pd
import json
import time

from compiler.lexer import Lexer, TokenType
from compiler.parser import Parser, ParserError
from compiler.semantic import SemanticAnalyzer
from compiler.ir import IRGenerator, IRInstruction, OpCode
from compiler.optimizer import Optimizer
from compiler.codegen import CodeGenerator, CompiledGame
from runtime.engine import GameEngine
from sample_programs import SAMPLE_PROGRAMS

# ---------------------------------------------------------
# Page Configuration
# ---------------------------------------------------------
st.set_page_config(
    page_title="GameLogic Studio – Compiler IDE",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------------------------------------------------
# Custom Modern Developer Tool Dark Theme CSS
# ---------------------------------------------------------
st.markdown("""
<style>
    /* Dark Theme IDE Styling */
    .stApp {
        background-color: #0e1117;
        color: #e0e6ed;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }
    
    /* Header and Badges */
    .studio-header {
        background: linear-gradient(90deg, #1f2937, #111827);
        border: 1px solid #374151;
        padding: 18px 24px;
        border-radius: 10px;
        margin-bottom: 20px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.4);
    }
    .studio-title {
        font-size: 26px;
        font-weight: 700;
        color: #38bdf8;
        letter-spacing: -0.5px;
        display: flex;
        align-items: center;
        gap: 12px;
        margin: 0;
    }
    .studio-tagline {
        color: #9ca3af;
        font-size: 14px;
        margin-top: 4px;
    }
    
    /* Compiler Stage Pipeline Indicators */
    .pipeline-container {
        display: flex;
        align-items: center;
        justify-content: space-between;
        background-color: #161b22;
        border: 1px solid #30363d;
        border-radius: 8px;
        padding: 12px 18px;
        margin-bottom: 24px;
        overflow-x: auto;
    }
    .pipeline-stage {
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 13px;
        font-weight: 600;
        padding: 6px 12px;
        border-radius: 6px;
    }
    .stage-success {
        background-color: rgba(34, 197, 94, 0.15);
        color: #4ade80;
        border: 1px solid rgba(34, 197, 94, 0.3);
    }
    .stage-error {
        background-color: rgba(239, 68, 68, 0.15);
        color: #f87171;
        border: 1px solid rgba(239, 68, 68, 0.3);
    }
    .stage-pending {
        background-color: #21262d;
        color: #8b949e;
        border: 1px solid #30363d;
    }
    .stage-arrow {
        color: #484f58;
        font-weight: bold;
    }

    /* Grid Game Board Styling */
    .game-grid {
        display: inline-grid;
        gap: 3px;
        background-color: #1e293b;
        padding: 12px;
        border-radius: 10px;
        border: 2px solid #334155;
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.5);
    }
    .game-cell {
        display: flex;
        align-items: center;
        justify-content: center;
        border-radius: 4px;
        font-size: 18px;
        user-select: none;
        transition: all 0.15s ease-in-out;
    }
    .cell-empty {
        background-color: #0f172a;
        border: 1px solid #1e293b;
    }
    .cell-player {
        background-color: #0284c7;
        border: 2px solid #38bdf8;
        box-shadow: 0 0 10px rgba(56, 189, 248, 0.5);
    }
    .cell-door {
        background-color: #7c2d12;
        border: 2px solid #ea580c;
    }
    .cell-item {
        background-color: #78350f;
        border: 2px solid #f59e0b;
    }

    /* Cards and Metric Panels */
    .stat-card {
        background-color: #161b22;
        border: 1px solid #30363d;
        border-radius: 8px;
        padding: 12px 16px;
        margin-bottom: 12px;
    }
    .stat-label {
        font-size: 12px;
        color: #8b949e;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        font-weight: 600;
    }
    .stat-value {
        font-size: 20px;
        font-weight: 700;
        color: #f0f6fc;
        margin-top: 4px;
    }
    
    /* Code Viewer Box */
    .code-box {
        font-family: 'Fira Code', 'Consolas', monospace;
        font-size: 13px;
        background-color: #0d1117;
        border: 1px solid #30363d;
        border-radius: 6px;
        padding: 14px;
        color: #c9d1d9;
        white-space: pre-wrap;
        overflow-x: auto;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# Session State Initialization
# ---------------------------------------------------------
if "gml_source" not in st.session_state:
    st.session_state.gml_source = SAMPLE_PROGRAMS["1. Dungeon Escape (Standard)"]

if "compiler_result" not in st.session_state:
    st.session_state.compiler_result = None

if "game_engine" not in st.session_state:
    st.session_state.game_engine = None

if "selected_sample_key" not in st.session_state:
    st.session_state.selected_sample_key = "1. Dungeon Escape (Standard)"

# ---------------------------------------------------------
# Compiler Orchestration Function
# ---------------------------------------------------------
def run_full_compilation(source: str):
    stages = {
        "lexer": {"status": "pending", "tokens": [], "errors": []},
        "parser": {"status": "pending", "ast": None, "errors": []},
        "semantic": {"status": "pending", "symbol_table": None, "errors": [], "warnings": [], "checks": []},
        "ir": {"status": "pending", "instructions": [], "text": ""},
        "optimizer": {"status": "pending", "instructions": [], "text": "", "report": None},
        "codegen": {"status": "pending", "compiled_game": None, "instructions_data": []},
    }

    # 1. Lexical Analysis
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    stages["lexer"]["tokens"] = tokens
    if lexer.errors:
        stages["lexer"]["status"] = "error"
        stages["lexer"]["errors"] = lexer.errors
        return False, stages, None
    else:
        stages["lexer"]["status"] = "success"

    # 2. Syntax Analysis
    parser = Parser(tokens)
    try:
        ast = parser.parse()
        stages["parser"]["ast"] = ast
        stages["parser"]["status"] = "success"
    except ParserError as pe:
        stages["parser"]["status"] = "error"
        stages["parser"]["errors"] = [str(pe)]
        return False, stages, None
    except Exception as e:
        stages["parser"]["status"] = "error"
        stages["parser"]["errors"] = [f"Unexpected Parser Error: {str(e)}"]
        return False, stages, None

    # 3. Semantic Analysis
    analyzer = SemanticAnalyzer()
    valid_semantics = analyzer.analyze(ast)
    stages["semantic"]["symbol_table"] = analyzer.symbol_table
    stages["semantic"]["errors"] = [d.message for d in analyzer.errors]
    stages["semantic"]["warnings"] = [d.message for d in analyzer.warnings]
    stages["semantic"]["checks"] = analyzer.checks_performed
    
    if not valid_semantics:
        stages["semantic"]["status"] = "error"
        return False, stages, None
    else:
        stages["semantic"]["status"] = "success"

    # 4. Intermediate Representation (IR)
    ir_gen = IRGenerator()
    ir_instructions = ir_gen.generate(ast, analyzer.symbol_table)
    stages["ir"]["instructions"] = ir_instructions
    stages["ir"]["text"] = IRGenerator.ir_to_string(ir_instructions)
    stages["ir"]["status"] = "success"

    # 5. Optimization
    optimizer = Optimizer()
    opt_instructions, opt_report = optimizer.optimize(ir_instructions)
    stages["optimizer"]["instructions"] = opt_instructions
    stages["optimizer"]["text"] = IRGenerator.ir_to_string(opt_instructions)
    stages["optimizer"]["report"] = opt_report
    stages["optimizer"]["status"] = "success"

    # 6. Code Generation
    codegen = CodeGenerator()
    compiled_game = codegen.generate(opt_instructions, game_name=ast.name)
    stages["codegen"]["compiled_game"] = compiled_game
    stages["codegen"]["instructions_data"] = compiled_game.to_dict()
    stages["codegen"]["status"] = "success"

    return True, stages, compiled_game

# ---------------------------------------------------------
# Sidebar: Controls & Sample Loader
# ---------------------------------------------------------
with st.sidebar:
    st.markdown("### 🛠 Compiler Controls")
    
    selected_sample = st.selectbox(
        "Load Program Example:",
        options=list(SAMPLE_PROGRAMS.keys()),
        index=list(SAMPLE_PROGRAMS.keys()).index(st.session_state.selected_sample_key) if st.session_state.selected_sample_key in SAMPLE_PROGRAMS else 0
    )
    
    col_load1, col_load2 = st.columns(2)
    with col_load1:
        if st.button("📂 Load Example", use_container_width=True):
            st.session_state.gml_source = SAMPLE_PROGRAMS[selected_sample]
            st.session_state.selected_sample_key = selected_sample
            st.session_state.compiler_result = None
            st.session_state.game_engine = None
            st.rerun()
            
    with col_load2:
        if st.button("↺ Reset Source", use_container_width=True):
            st.session_state.gml_source = SAMPLE_PROGRAMS["1. Dungeon Escape (Standard)"]
            st.session_state.selected_sample_key = "1. Dungeon Escape (Standard)"
            st.session_state.compiler_result = None
            st.session_state.game_engine = None
            st.rerun()

    st.markdown("---")
    st.markdown("### 📖 About GameLogic Studio")
    st.info(
        "**GameLogic Studio** is an educational, production-grade Domain-Specific Language (DSL) Compiler.\n\n"
        "It compiles high-level GML game definitions down through **Lexer**, **Recursive-Descent Parser**, "
        "**Semantic Analyzer with Symbol Table**, **Linear IR Generator**, **IR Optimizer**, and **Code Generator** "
        "into instructions executed by the deterministic **Game Runtime Engine**."
    )
    st.markdown("---")
    st.markdown("Developed as a Compiler Design Mini-Project.")

# ---------------------------------------------------------
# Main Header
# ---------------------------------------------------------
st.markdown("""
<div class="studio-header">
    <div class="studio-title">
        <span>⚡ GameLogic Studio</span>
        <span style="font-size: 14px; font-weight: 500; background: #0369a1; color: #bae6fd; padding: 2px 8px; border-radius: 4px;">GML v1.0</span>
    </div>
    <div class="studio-tagline">
        Domain-Specific Compiler, Intermediate Representation Optimizer & Interactive Game Runtime
    </div>
</div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# Source Editor Section
# ---------------------------------------------------------
editor_col, action_col = st.columns([4, 1])
with editor_col:
    source_code = st.text_area(
        "GML Source Code Editor",
        value=st.session_state.gml_source,
        height=280,
        help="Edit or write custom GML rules and game declarations here."
    )
    # Sync edited code to state
    st.session_state.gml_source = source_code

with action_col:
    st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
    compile_clicked = st.button("🚀 COMPILE", type="primary", use_container_width=True)
    if compile_clicked or st.session_state.compiler_result is None:
        success, stages, compiled_game = run_full_compilation(st.session_state.gml_source)
        st.session_state.compiler_result = {
            "success": success,
            "stages": stages,
            "compiled_game": compiled_game
        }
        if success and compiled_game:
            st.session_state.game_engine = GameEngine(compiled_game)
        else:
            st.session_state.game_engine = None

compiler_result = st.session_state.compiler_result
stages = compiler_result["stages"] if compiler_result else {}
is_compiled_ok = compiler_result["success"] if compiler_result else False

# ---------------------------------------------------------
# Pipeline Stage Indicator Bar
# ---------------------------------------------------------
def get_stage_html(name: str, stage_key: str):
    if not compiler_result:
        return f'<div class="pipeline-stage stage-pending">⏳ {name}</div>'
    stage = stages.get(stage_key, {})
    status = stage.get("status", "pending")
    if status == "success":
        return f'<div class="pipeline-stage stage-success">✓ {name}</div>'
    elif status == "error":
        return f'<div class="pipeline-stage stage-error">✗ {name}</div>'
    else:
        return f'<div class="pipeline-stage stage-pending">⏳ {name}</div>'

pipeline_html = f"""
<div class="pipeline-container">
    {get_stage_html("1. LEXER", "lexer")}
    <span class="stage-arrow">→</span>
    {get_stage_html("2. PARSER", "parser")}
    <span class="stage-arrow">→</span>
    {get_stage_html("3. SEMANTICS", "semantic")}
    <span class="stage-arrow">→</span>
    {get_stage_html("4. IR", "ir")}
    <span class="stage-arrow">→</span>
    {get_stage_html("5. OPTIMIZER", "optimizer")}
    <span class="stage-arrow">→</span>
    {get_stage_html("6. CODEGEN", "codegen")}
    <span class="stage-arrow">→</span>
    {get_stage_html("7. RUNTIME", "codegen")}
</div>
"""
st.markdown(pipeline_html, unsafe_allow_html=True)

# ---------------------------------------------------------
# Compiler Diagnostics Banner
# ---------------------------------------------------------
if not is_compiled_ok:
    all_errors = []
    for s_name, s_data in stages.items():
        for err in s_data.get("errors", []):
            all_errors.append(f"[{s_name.upper()}] {err}")
    st.error(f"❌ **Compilation Failed with {len(all_errors)} Error(s):**\n\n" + "\n\n".join(f"- `{e}`" for e in all_errors))
else:
    warnings = stages.get("semantic", {}).get("warnings", [])
    if warnings:
        st.warning("⚠️ **Compilation Succeeded with Warning(s):**\n\n" + "\n\n".join(f"- `{w}`" for w in warnings))
    else:
        st.success("✨ **Compilation Succeeded!** Executable bytecode generated for Game Runtime.")

# ---------------------------------------------------------
# Tabs: Compiler Stages & Playable Dungeon Game
# ---------------------------------------------------------
tab_game, tab_tokens, tab_ast, tab_semantic, tab_ir, tab_optimizer, tab_codegen = st.tabs([
    "🎮 Playable Dungeon Game",
    "🔍 1. Token Stream",
    "🌳 2. AST Visualizer",
    "🛡️ 3. Semantic Analysis & Symbols",
    "⚙️ 4. Intermediate Representation (IR)",
    "⚡ 5. Optimizer Details",
    "📦 6. Executable Bytecode"
])

# =========================================================
# TAB 1: Playable Dungeon Game
# =========================================================
with tab_game:
    if not is_compiled_ok or not st.session_state.game_engine:
        st.warning("Game runtime unavailable because the source program failed compilation. Fix compiler errors to play.")
    else:
        engine: GameEngine = st.session_state.game_engine
        
        col_grid, col_dashboard = st.columns([3, 2])
        
        with col_grid:
            st.markdown("#### 🏰 Dungeon Chamber")
            
            # Victory Banner
            if engine.won:
                st.balloons()
                st.markdown("""
                <div style="background: rgba(34, 197, 94, 0.2); border: 2px solid #22c55e; border-radius: 8px; padding: 12px; margin-bottom: 12px; text-align: center;">
                    <h3 style="color: #4ade80; margin: 0;">🎉 DUNGEON ESCAPED! YOU WON!</h3>
                    <p style="color: #bbf7d0; margin: 4px 0 0 0; font-size: 13px;">WIN GAME action condition fulfilled by compiled rules.</p>
                </div>
                """, unsafe_allow_html=True)

            # Interactive Grid rendering
            grid_w = engine.grid_width
            grid_h = engine.grid_height
            
            # HTML Grid Construction
            cell_size = max(28, min(48, int(420 / max(grid_w, grid_h))))
            grid_style = f"grid-template-columns: repeat({grid_w}, {cell_size}px); grid-template-rows: repeat({grid_h}, {cell_size}px);"
            
            cells_html = []
            for y in range(grid_h):
                for x in range(grid_w):
                    content = engine.get_cell_content(x, y)
                    if content["player"]:
                        cell_class = "game-cell cell-player"
                        icon = "🧙‍♂️"
                    elif content["door"]:
                        cell_class = "game-cell cell-door"
                        icon = "🚪"
                    elif content["items"]:
                        cell_class = "game-cell cell-item"
                        # Show key or chest emoji
                        icon = "🗝️" if any("KEY" in it for it in content["items"]) else "💎"
                    else:
                        cell_class = "game-cell cell-empty"
                        icon = ""
                    
                    cells_html.append(f'<div class="{cell_class}" style="width: {cell_size}px; height: {cell_size}px;">{icon}</div>')

            html_board = f"""
            <div style="display: flex; justify-content: center; margin-bottom: 16px;">
                <div class="game-grid" style="{grid_style}">
                    {''.join(cells_html)}
                </div>
            </div>
            """
            st.markdown(html_board, unsafe_allow_html=True)

            # On-Screen Directional D-Pad Controls
            st.markdown("<p style='text-align: center; color: #94a3b8; font-size: 13px; margin-bottom: 6px;'>Directional Movement Controls</p>", unsafe_allow_html=True)
            dpad_c1, dpad_c2, dpad_c3 = st.columns([1, 1, 1])
            
            with dpad_c2:
                if st.button("⬆️ Up (W)", use_container_width=True, key="btn_up", disabled=engine.won):
                    engine.move_player(0, -1)
                    st.rerun()

            col_left, col_down, col_right = st.columns([1, 1, 1])
            with col_left:
                if st.button("⬅️ Left (A)", use_container_width=True, key="btn_left", disabled=engine.won):
                    engine.move_player(-1, 0)
                    st.rerun()
            with col_down:
                if st.button("⬇️ Down (S)", use_container_width=True, key="btn_down", disabled=engine.won):
                    engine.move_player(0, 1)
                    st.rerun()
            with col_right:
                if st.button("➡️ Right (D)", use_container_width=True, key="btn_right", disabled=engine.won):
                    engine.move_player(1, 0)
                    st.rerun()

            st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
            if st.button("🔄 Reset Dungeon Game", use_container_width=True):
                engine.reset()
                st.rerun()

        with col_dashboard:
            st.markdown("#### 📊 Live Game Status")
            
            stat_c1, stat_c2 = st.columns(2)
            with stat_c1:
                st.markdown(f"""
                <div class="stat-card">
                    <div class="stat-label">Player Position</div>
                    <div class="stat-value">({engine.player_x}, {engine.player_y})</div>
                </div>
                """, unsafe_allow_html=True)
                st.markdown(f"""
                <div class="stat-card">
                    <div class="stat-label">Door Location</div>
                    <div class="stat-value">({engine.door_x}, {engine.door_y})</div>
                </div>
                """, unsafe_allow_html=True)
            with stat_c2:
                st.markdown(f"""
                <div class="stat-card">
                    <div class="stat-label">Total Moves</div>
                    <div class="stat-value">{engine.move_count}</div>
                </div>
                """, unsafe_allow_html=True)
                st.markdown(f"""
                <div class="stat-card">
                    <div class="stat-label">Escaped Status</div>
                    <div class="stat-value" style="color: {'#4ade80' if engine.won else '#facc15'};">
                        {'WON' if engine.won else 'EXPLORING'}
                    </div>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("##### 🔑 Inventory & Items")
            if engine.items:
                items_info = []
                for iname, ipos in engine.items.items():
                    collected = iname in engine.collected_items
                    items_info.append(f"- **{iname}** at `{ipos}`: {'✅ Collected' if collected else '📦 In Chamber'}")
                st.markdown("\n".join(items_info))
            else:
                st.caption("No items declared in game.")

            st.markdown("##### ⚙️ Runtime Boolean States")
            if engine.state:
                st.json(engine.state)
            else:
                st.caption("No boolean state variables registered.")

            st.markdown("##### 📜 Runtime Execution Log")
            log_text = "\n".join(reversed(engine.logs[-10:]))
            st.markdown(f'<div class="code-box" style="height: 160px; overflow-y: auto;">{log_text}</div>', unsafe_allow_html=True)

# =========================================================
# TAB 2: Token Stream Explorer
# =========================================================
with tab_tokens:
    st.markdown("### 🔍 Lexical Analysis: Token Stream")
    st.write("The custom Lexer transforms source characters into structured tokens with precise line and column metrics.")
    
    tokens = stages.get("lexer", {}).get("tokens", [])
    if tokens:
        token_rows = [t.to_dict() for t in tokens]
        df_tokens = pd.DataFrame(token_rows)
        st.dataframe(df_tokens, use_container_width=True, height=400)
    else:
        st.info("No tokens available. Compile a program to view token stream.")

# =========================================================
# TAB 3: AST Visualizer
# =========================================================
with tab_ast:
    st.markdown("### 🌳 Abstract Syntax Tree (AST)")
    ast = stages.get("parser", {}).get("ast")
    if ast:
        col_ast_tree, col_ast_json = st.columns([1, 1])
        with col_ast_tree:
            st.markdown("#### Hierarchical AST Tree")
            st.markdown(f'<div class="code-box" style="height: 480px; overflow-y: auto;">{ast.to_tree_str()}</div>', unsafe_allow_html=True)
        with col_ast_json:
            st.markdown("#### AST Node JSON Structure")
            st.json(ast.to_dict())
    else:
        st.info("AST will appear once source code successfully parses.")

# =========================================================
# TAB 4: Semantic Analysis & Symbol Table
# =========================================================
with tab_semantic:
    st.markdown("### 🛡️ Semantic Analysis & Symbol Table")
    sem_stage = stages.get("semantic", {})
    sym_table = sem_stage.get("symbol_table")
    
    c_sym1, c_sym2 = st.columns([3, 2])
    with c_sym1:
        st.markdown("#### Symbol Table")
        if sym_table and sym_table.all_symbols():
            df_sym = pd.DataFrame(sym_table.all_symbols())
            st.dataframe(df_sym, use_container_width=True)
        else:
            st.info("Symbol table is empty or semantic analysis did not run.")

    with c_sym2:
        st.markdown("#### Semantic Checks Performed")
        checks = sem_stage.get("checks", [])
        if checks:
            for chk in checks:
                st.markdown(f"- ✅ {chk}")
        else:
            st.caption("No semantic checks registered.")

    if sem_stage.get("errors"):
        st.markdown("#### ❌ Semantic Errors")
        for err in sem_stage["errors"]:
            st.error(err)
    if sem_stage.get("warnings"):
        st.markdown("#### ⚠️ Semantic Warnings")
        for w in sem_stage["warnings"]:
            st.warning(w)

# =========================================================
# TAB 5: Intermediate Representation (IR)
# =========================================================
with tab_ir:
    st.markdown("### ⚙️ Intermediate Representation (IR)")
    st.write("Linear three-address instruction stream generated directly from the AST.")
    ir_text = stages.get("ir", {}).get("text", "")
    if ir_text:
        st.markdown(f'<div class="code-box" style="height: 420px; overflow-y: auto;">{ir_text}</div>', unsafe_allow_html=True)
    else:
        st.info("Compile a valid program to generate Intermediate Representation.")

# =========================================================
# TAB 6: Optimizer Details
# =========================================================
with tab_optimizer:
    st.markdown("### ⚡ Intermediate Representation Optimizer")
    opt_stage = stages.get("optimizer", {})
    report = opt_stage.get("report")
    
    if report:
        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.metric("IR Instructions Before", report.instructions_before)
        with m2:
            st.metric("IR Instructions After", report.instructions_after)
        with m3:
            st.metric("Instructions Eliminated", report.instructions_before - report.instructions_after)
        with m4:
            st.metric("Rules Preserved", f"{report.rules_after} / {report.rules_before}")

        st.markdown("#### Optimizations Applied")
        if report.optimizations_applied:
            for opt in report.optimizations_applied:
                st.success(f"✔ **{opt}**")
        else:
            st.info("No redundant patterns detected; program is already optimal.")

        if report.details:
            st.markdown("##### Optimization Transformation Log")
            for det in report.details:
                st.markdown(f"- 🔎 `{det}`")

        st.markdown("#### Side-by-Side IR Comparison")
        col_ir_orig, col_ir_opt = st.columns(2)
        with col_ir_orig:
            st.markdown("**Original IR**")
            orig_text = stages.get("ir", {}).get("text", "")
            st.markdown(f'<div class="code-box" style="height: 340px; overflow-y: auto;">{orig_text}</div>', unsafe_allow_html=True)
        with col_ir_opt:
            st.markdown("**Optimized IR**")
            opt_text = opt_stage.get("text", "")
            st.markdown(f'<div class="code-box" style="height: 340px; overflow-y: auto;">{opt_text}</div>', unsafe_allow_html=True)
    else:
        st.info("Optimizer results will be displayed here once compilation succeeds.")

# =========================================================
# TAB 7: Executable Bytecode & Target Instructions
# =========================================================
with tab_codegen:
    st.markdown("### 📦 Generated Target Instructions (Bytecode)")
    st.write("Structured game instructions emitted by Code Generator and consumed directly by the Game Runtime Engine.")
    
    codegen_stage = stages.get("codegen", {})
    instr_data = codegen_stage.get("instructions_data")
    if instr_data:
        st.json(instr_data)
    else:
        st.info("Generated instructions will appear upon successful compilation.")
