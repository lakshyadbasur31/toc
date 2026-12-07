# GML (GameLogic Language) Formal Grammar Specification

## 1. Overview
GML is a declarative domain-specific language designed for dungeon-grid game definition and rule compilation.
It compiles into a deterministic intermediate representation (IR) that is optimized and converted into executable bytecode instructions executed by the GameLogic Runtime Engine.

## 2. EBNF Grammar

```ebnf
GameProgram     ::= "GAME" Identifier "{" DeclarationList "}"

DeclarationList ::= ( Declaration )*

Declaration     ::= GridDecl
                  | PlayerDecl
                  | ItemDecl
                  | DoorDecl
                  | RuleDecl

GridDecl        ::= "GRID" Integer Integer ";"

PlayerDecl      ::= "PLAYER" "START" Integer Integer ";"

ItemDecl        ::= "ITEM" Identifier "AT" Integer Integer ";"

DoorDecl        ::= "DOOR" "AT" Integer Integer ";"

RuleDecl        ::= "RULE" Identifier "{" WhenClause ThenClause "}"

WhenClause      ::= "WHEN" ConditionList ";"

ConditionList   ::= Condition ( "AND" Condition )*

Condition       ::= PlayerAtItem
                  | PlayerAtDoor
                  | StateCondition

PlayerAtItem    ::= "PLAYER" "AT" Identifier

PlayerAtDoor    ::= "PLAYER" "AT" "DOOR"

StateCondition  ::= Identifier
                  | "NOT" Identifier

ThenClause      ::= "THEN" ActionList ";"

ActionList      ::= Action ( Action )*

Action          ::= SetAction
                  | WinAction

SetAction       ::= "SET" Identifier BooleanLiteral

WinAction       ::= "WIN" "GAME"

BooleanLiteral  ::= "TRUE" | "FALSE"

Identifier      ::= [a-zA-Z_][a-zA-Z0-9_]*
Integer         ::= [0-9]+
```

## 3. Lexical Tokens
- **Keywords**: `GAME`, `GRID`, `PLAYER`, `START`, `ITEM`, `AT`, `DOOR`, `RULE`, `WHEN`, `AND`, `THEN`, `SET`, `WIN`, `NOT`, `TRUE`, `FALSE`
- **Symbols**: `{`, `}`, `;`
- **Literals**: Integers (0, 1, 2...), Identifiers (`KEY`, `HAS_KEY`, `DungeonEscape`), Booleans (`TRUE`, `FALSE`)
- **Comments & Whitespace**: Single-line comments (`// ...` or `# ...`) and whitespace (spaces, tabs, newlines) are skipped with accurate line and column accounting.

## 4. Semantic Rules
1. Grid dimensions must be strictly positive integers (`width > 0`, `height > 0`).
2. Player start coordinates, Item coordinates, and Door coordinates must lie strictly within grid bounds: `0 <= x < width` and `0 <= y < height`.
3. Exactly one `GRID` declaration, exactly one `PLAYER START` declaration, and exactly one `DOOR AT` declaration must be present.
4. Item names and rule names must be unique.
5. In `PLAYER AT <id>`, `<id>` must match a declared Item or Door.
6. In `SET <var> <bool>`, `<var>` is registered in the symbol table as a boolean state variable.
7. Conditions referencing state variables must reference valid registered state variables.
8. Contradictory conditions (e.g. `HAS_KEY AND NOT HAS_KEY`) are detected and flagged.
9. Dead/unreachable rules and duplicate rules are identified for compiler diagnostics and optimization.
