# GameLogic Studio – Game Rule Compiler & IDE

A complete, domain-specific compiler and interactive dungeon game runtime written in Python and Streamlit for **Compiler Design**.

GameLogic Studio implements a custom programming language called **GML (GameLogic Language)** that compiles declarative game rules into executable instructions consumed by a deterministic game engine.

---

## 🌟 Key Features

- **Genuine Compiler Pipeline**:
  - `LEXER`: Custom character-by-character scanner with line and column tracking, keyword/symbol recognition, and error handling.
  - `PARSER`: Handcrafted Recursive-Descent Parser validating the formal EBNF grammar and constructing an explicit Abstract Syntax Tree (AST).
  - `SEMANTIC ANALYZER & SYMBOL TABLE`: Type and entity distinction, positive dimension verification, coordinate boundary checking, item/state existence validation, and contradiction detection.
  - `INTERMEDIATE REPRESENTATION (IR)`: Emits linear 3-address style instruction format (`INIT_*`, `LABEL_RULE`, `CHECK_PLAYER_AT_*`, `CHECK_STATE_*`, `BRANCH_IF_FAIL`, `SET_STATE`, `WIN_GAME`).
  - `OPTIMIZER`: Performs four distinct, authentic IR optimizations:
    1. **Redundant Condition Elimination** (deduplicates repeated condition checks)
    2. **Dead Rule Elimination** (removes provably unreachable or contradictory rules)
    3. **Duplicate Rule Elimination** (detects and removes rules with identical logic)
    4. **Redundant Action Elimination** (eliminates duplicate state operations)
  - `CODE GENERATOR`: Emits structured executable target instructions consumed directly by the game runtime.
  - `GAME RUNTIME ENGINE`: Deterministic, event-driven dungeon grid engine with boundary clipping, interactive player controls, dynamic state updating, inventory tracking, and win conditions.
- **Developer-Tool IDE in Streamlit**:
  - Dark modern aesthetic.
  - Multi-tab compiler stage inspector (Token stream table, AST hierarchy and JSON, Symbol table, IR view, side-by-side Optimizer metrics, and Bytecode).
  - Playable visual dungeon grid with interactive controls and live event logs.
  - Preloaded sample programs demonstrating both successful compilation and rich compiler diagnostics.

---

## 📐 Formal Grammar (EBNF)

See [docs/grammar.md](file:///docs/grammar.md) for the complete language specification:

```ebnf
GameProgram     ::= "GAME" Identifier "{" DeclarationList "}"
DeclarationList ::= ( Declaration )*
Declaration     ::= GridDecl | PlayerDecl | ItemDecl | DoorDecl | RuleDecl
GridDecl        ::= "GRID" Integer Integer ";"
PlayerDecl      ::= "PLAYER" "START" Integer Integer ";"
ItemDecl        ::= "ITEM" Identifier "AT" Integer Integer ";"
DoorDecl        ::= "DOOR" "AT" Integer Integer ";"
RuleDecl        ::= "RULE" Identifier "{" WhenClause ThenClause "}"
WhenClause      ::= "WHEN" ConditionList ";"
ConditionList   ::= Condition ( "AND" Condition )*
Condition       ::= "PLAYER" "AT" Identifier | "PLAYER" "AT" "DOOR" | Identifier | "NOT" Identifier
ThenClause      ::= "THEN" ActionList ";"
ActionList      ::= Action ( Action )*
Action          ::= "SET" Identifier BooleanLiteral | "WIN" "GAME"
BooleanLiteral  ::= "TRUE" | "FALSE"
```

---

## 🗂 Project Structure

```text
GameLogic_Compiler/
│
├── app.py                      # Streamlit compiler IDE & playable game UI
├── requirements.txt            # Project dependencies (streamlit, pandas)
├── README.md                   # Comprehensive project documentation
├── sample.gml                  # Default GML sample program
├── sample_programs.py          # Curated test suite programs
│
├── compiler/                   # Core Compiler Pipeline Modules
│   ├── __init__.py
│   ├── lexer.py                # Lexical analyzer & token definitions
│   ├── ast_nodes.py            # AST Node hierarchy
│   ├── parser.py               # Recursive-descent parser
│   ├── semantic.py             # Semantic analyzer & symbol table
│   ├── ir.py                   # Intermediate representation generator
│   ├── optimizer.py            # Multi-pass IR optimizer
│   └── codegen.py              # Target bytecode generator
│
├── runtime/                    # Game Execution Engine
│   ├── __init__.py
│   └── engine.py               # Deterministic grid dungeon runtime
│
├── tests/                      # Automated Unit & Integration Tests
│   └── test_compiler.py        # 18 test cases covering all stages
│
└── docs/
    └── grammar.md              # Formal grammar documentation
```

---

## 🚀 Running the Project

### 1. Run the Interactive Streamlit IDE
```bash
streamlit run app.py
```

### 2. Run the Unit Test Suite
```bash
python -m unittest discover -s tests -p "test_*.py"
```

---

## 🧪 Test Suite Results
All 18 automated unit and integration tests execute and pass in under 0.02 seconds:
- Lexical analysis & token stream tracking
- Line and column positioning
- Illegal character diagnostics
- Recursive-descent AST construction
- Syntax error handling
- Boundary & coordinate semantic checks
- Undefined variable and item diagnostics
- Contradictory condition warnings
- IR opcode generation
- Multi-pass IR optimizations
- Code generation & runtime execution
- Player movement, wall clipping, item collection, win condition, and game reset
