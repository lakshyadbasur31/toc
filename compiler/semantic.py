"""
Semantic Analyzer and Symbol Table for GML
Enforces static constraints:
- Single GRID, PLAYER, and DOOR
- Coordinate boundary validation
- Item reference validation
- Symbol table distinction between entities and state variables
- Unreachable/contradictory condition detection
- Duplicate identifier and duplicate rule detection
"""
from typing import Dict, List, Set, Any, Optional
from .ast_nodes import (
    ProgramNode, GridNode, PlayerNode, ItemNode, DoorNode,
    RuleNode, ConditionNode, PlayerAtNode, StateConditionNode,
    ActionNode, SetStateActionNode, WinActionNode
)

class SymbolType:
    GRID = "GRID"
    PLAYER = "PLAYER"
    ITEM = "ITEM"
    DOOR = "DOOR"
    STATE_VAR = "STATE_VAR"
    RULE = "RULE"

class Symbol:
    def __init__(self, name: str, symbol_type: str, line: int, column: int, metadata: Dict[str, Any] = None):
        self.name = name
        self.symbol_type = symbol_type
        self.line = line
        self.column = column
        self.metadata = metadata or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "type": self.symbol_type,
            "line": self.line,
            "column": self.column,
            "metadata": str(self.metadata)
        }

class SymbolTable:
    def __init__(self):
        self.symbols: Dict[str, Symbol] = {}

    def insert(self, symbol: Symbol) -> bool:
        if symbol.name in self.symbols:
            return False
        self.symbols[symbol.name] = symbol
        return True

    def lookup(self, name: str) -> Optional[Symbol]:
        return self.symbols.get(name)

    def get_by_type(self, symbol_type: str) -> List[Symbol]:
        return [s for s in self.symbols.values() if s.symbol_type == symbol_type]

    def all_symbols(self) -> List[Dict[str, Any]]:
        return [s.to_dict() for s in self.symbols.values()]


class SemanticDiagnostic:
    def __init__(self, severity: str, message: str, line: int = 0, column: int = 0):
        self.severity = severity  # "ERROR" or "WARNING"
        self.message = message
        self.line = line
        self.column = column

    def to_dict(self) -> Dict[str, Any]:
        return {
            "severity": self.severity,
            "message": self.message,
            "line": self.line,
            "column": self.column
        }

    def __repr__(self) -> str:
        return f"[{self.severity}] Line {self.line}:{self.column} - {self.message}"


class SemanticAnalyzer:
    def __init__(self):
        self.symbol_table = SymbolTable()
        self.errors: List[SemanticDiagnostic] = []
        self.warnings: List[SemanticDiagnostic] = []
        self.checks_performed: List[str] = []

    def error(self, msg: str, line: int = 0, col: int = 0):
        self.errors.append(SemanticDiagnostic("ERROR", msg, line, col))

    def warning(self, msg: str, line: int = 0, col: int = 0):
        self.warnings.append(SemanticDiagnostic("WARNING", msg, line, col))

    def analyze(self, program: ProgramNode) -> bool:
        self.symbol_table = SymbolTable()
        self.errors = []
        self.warnings = []
        self.checks_performed = []

        # 1. Check Grid
        self.checks_performed.append("Validating GRID existence and positive dimensions")
        grid_width, grid_height = 0, 0
        if not program.grid:
            self.error("Missing GRID declaration. A game must declare a GRID width height;", program.line, program.column)
        else:
            if program.grid.width <= 0 or program.grid.height <= 0:
                self.error(f"Invalid grid dimensions ({program.grid.width}x{program.grid.height}). Dimensions must be positive integers.", program.grid.line, program.grid.column)
            else:
                grid_width = program.grid.width
                grid_height = program.grid.height
                self.symbol_table.insert(Symbol(
                    name="__GRID__",
                    symbol_type=SymbolType.GRID,
                    line=program.grid.line,
                    column=program.grid.column,
                    metadata={"width": grid_width, "height": grid_height}
                ))

        # 2. Check Player
        self.checks_performed.append("Validating PLAYER START position within grid bounds")
        if not program.player:
            self.error("Missing PLAYER START declaration. A game must declare player starting position.", program.line, program.column)
        else:
            px, py = program.player.start_x, program.player.start_y
            if grid_width > 0 and (px < 0 or px >= grid_width or py < 0 or py >= grid_height):
                self.error(f"Player start coordinates ({px}, {py}) are outside grid bounds (0..{grid_width-1}, 0..{grid_height-1}).", program.player.line, program.player.column)
            self.symbol_table.insert(Symbol(
                name="__PLAYER__",
                symbol_type=SymbolType.PLAYER,
                line=program.player.line,
                column=program.player.column,
                metadata={"x": px, "y": py}
            ))

        # 3. Check Door
        self.checks_performed.append("Validating DOOR position within grid bounds")
        if not program.door:
            self.error("Missing DOOR AT declaration. A game must declare a door position.", program.line, program.column)
        else:
            dx, dy = program.door.x, program.door.y
            if grid_width > 0 and (dx < 0 or dx >= grid_width or dy < 0 or dy >= grid_height):
                self.error(f"Door coordinates ({dx}, {dy}) are outside grid bounds (0..{grid_width-1}, 0..{grid_height-1}).", program.door.line, program.door.column)
            self.symbol_table.insert(Symbol(
                name="DOOR",
                symbol_type=SymbolType.DOOR,
                line=program.door.line,
                column=program.door.column,
                metadata={"x": dx, "y": dy}
            ))

        # 4. Check Items and coordinates
        self.checks_performed.append("Validating ITEM declarations, coordinates, and unique identifiers")
        for item in program.items:
            ix, iy = item.x, item.y
            if grid_width > 0 and (ix < 0 or ix >= grid_width or iy < 0 or iy >= grid_height):
                self.error(f"Item '{item.name}' coordinates ({ix}, {iy}) are outside grid bounds.", item.line, item.column)
            
            # Check duplicate item name or clashes
            sym = Symbol(item.name, SymbolType.ITEM, item.line, item.column, {"x": ix, "y": iy})
            if not self.symbol_table.insert(sym):
                self.error(f"Duplicate identifier '{item.name}'. An item or symbol with this name already exists.", item.line, item.column)

        # 5. First pass of Rules: collect all SET state variables into SymbolTable
        self.checks_performed.append("Registering state variables from SET actions")
        for rule in program.rules:
            for act in rule.actions:
                if isinstance(act, SetStateActionNode):
                    var_name = act.variable
                    # Check that state variable does not clash with item or door name
                    existing = self.symbol_table.lookup(var_name)
                    if existing and existing.symbol_type in (SymbolType.ITEM, SymbolType.DOOR):
                        self.error(f"State variable '{var_name}' clashes with existing {existing.symbol_type}.", act.line, act.column)
                    elif not existing:
                        self.symbol_table.insert(Symbol(
                            name=var_name,
                            symbol_type=SymbolType.STATE_VAR,
                            line=act.line,
                            column=act.column,
                            metadata={"default": False}
                        ))

        # 6. Validate Rules, Conditions, and Actions
        self.checks_performed.append("Validating Rule names, conditions, contradictory logic, and actions")
        rule_names: Set[str] = set()
        has_win_action = False

        for rule in program.rules:
            # Check duplicate rule name
            if rule.name in rule_names:
                self.error(f"Duplicate rule name '{rule.name}'. Rule identifiers must be unique.", rule.line, rule.column)
            rule_names.add(rule.name)

            # Analyze conditions
            player_at_targets: Set[str] = set()
            positive_states: Set[str] = set()
            negative_states: Set[str] = set()

            for cond in rule.conditions:
                if isinstance(cond, PlayerAtNode):
                    if cond.is_door:
                        player_at_targets.add("DOOR")
                    else:
                        # Target must exist as an ITEM in symbol table
                        sym = self.symbol_table.lookup(cond.target)
                        if not sym or sym.symbol_type != SymbolType.ITEM:
                            self.error(f"Undefined item reference '{cond.target}' in rule '{rule.name}'. Must refer to a declared ITEM.", cond.line, cond.column)
                        else:
                            player_at_targets.add(cond.target)
                elif isinstance(cond, StateConditionNode):
                    sym = self.symbol_table.lookup(cond.variable)
                    if not sym or sym.symbol_type != SymbolType.STATE_VAR:
                        self.error(f"Undefined Boolean state variable '{cond.variable}' in rule '{rule.name}'. State variables must be modified by a SET action.", cond.line, cond.column)
                    else:
                        if cond.negated:
                            negative_states.add(cond.variable)
                        else:
                            positive_states.add(cond.variable)

            # Contradiction check: PLAYER AT two different targets simultaneously
            if len(player_at_targets) > 1:
                self.error(f"Contradictory condition in rule '{rule.name}': Player cannot be AT multiple distinct locations ({', '.join(player_at_targets)}) simultaneously.", rule.line, rule.column)

            # Contradiction check: Variable must be both TRUE and FALSE (e.g. HAS_KEY and NOT HAS_KEY)
            contradictions = positive_states.intersection(negative_states)
            if contradictions:
                for c_var in contradictions:
                    self.warning(f"Contradictory condition in rule '{rule.name}': Variable '{c_var}' is required to be both TRUE and NOT TRUE. This rule will never trigger and will be eliminated by the optimizer.", rule.line, rule.column)

            # Check actions
            for act in rule.actions:
                if isinstance(act, WinActionNode):
                    has_win_action = True

        if not has_win_action:
            self.warning("Game program does not contain any 'WIN GAME' action. Game may be unwinnable.", program.line, program.column)

        self.checks_performed.append("Semantic analysis finished successfully with 0 fatal errors" if len(self.errors) == 0 else f"Semantic analysis found {len(self.errors)} error(s)")
        return len(self.errors) == 0
