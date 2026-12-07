"""
Abstract Syntax Tree (AST) Node definitions for GML
"""
from typing import List, Dict, Any, Optional

class ASTNode:
    """Base AST Node"""
    def __init__(self, line: int = 0, column: int = 0):
        self.line = line
        self.column = column

    def to_dict(self) -> Dict[str, Any]:
        raise NotImplementedError

    def to_tree_str(self, indent: int = 0) -> str:
        raise NotImplementedError


class GridNode(ASTNode):
    def __init__(self, width: int, height: int, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.width = width
        self.height = height

    def to_dict(self) -> Dict[str, Any]:
        return {"node": "GridNode", "width": self.width, "height": self.height, "line": self.line, "col": self.column}

    def to_tree_str(self, indent: int = 0) -> str:
        return "  " * indent + f"GridNode(width={self.width}, height={self.height}) [L{self.line}:{self.column}]"


class PlayerNode(ASTNode):
    def __init__(self, start_x: int, start_y: int, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.start_x = start_x
        self.start_y = start_y

    def to_dict(self) -> Dict[str, Any]:
        return {"node": "PlayerNode", "start_x": self.start_x, "start_y": self.start_y, "line": self.line, "col": self.column}

    def to_tree_str(self, indent: int = 0) -> str:
        return "  " * indent + f"PlayerNode(start_x={self.start_x}, start_y={self.start_y}) [L{self.line}:{self.column}]"


class ItemNode(ASTNode):
    def __init__(self, name: str, x: int, y: int, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.name = name
        self.x = x
        self.y = y

    def to_dict(self) -> Dict[str, Any]:
        return {"node": "ItemNode", "name": self.name, "x": self.x, "y": self.y, "line": self.line, "col": self.column}

    def to_tree_str(self, indent: int = 0) -> str:
        return "  " * indent + f"ItemNode(name='{self.name}', x={self.x}, y={self.y}) [L{self.line}:{self.column}]"


class DoorNode(ASTNode):
    def __init__(self, x: int, y: int, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.x = x
        self.y = y

    def to_dict(self) -> Dict[str, Any]:
        return {"node": "DoorNode", "x": self.x, "y": self.y, "line": self.line, "col": self.column}

    def to_tree_str(self, indent: int = 0) -> str:
        return "  " * indent + f"DoorNode(x={self.x}, y={self.y}) [L{self.line}:{self.column}]"


class ConditionNode(ASTNode):
    pass


class PlayerAtNode(ConditionNode):
    def __init__(self, target: str, is_door: bool = False, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.target = target
        self.is_door = is_door

    def to_dict(self) -> Dict[str, Any]:
        return {"node": "PlayerAtNode", "target": self.target, "is_door": self.is_door, "line": self.line, "col": self.column}

    def to_tree_str(self, indent: int = 0) -> str:
        desc = "DOOR" if self.is_door else f"ITEM '{self.target}'"
        return "  " * indent + f"PlayerAtNode(target={desc}) [L{self.line}:{self.column}]"


class StateConditionNode(ConditionNode):
    def __init__(self, variable: str, negated: bool = False, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.variable = variable
        self.negated = negated

    def to_dict(self) -> Dict[str, Any]:
        return {"node": "StateConditionNode", "variable": self.variable, "negated": self.negated, "line": self.line, "col": self.column}

    def to_tree_str(self, indent: int = 0) -> str:
        prefix = "NOT " if self.negated else ""
        return "  " * indent + f"StateConditionNode({prefix}{self.variable}) [L{self.line}:{self.column}]"


class ActionNode(ASTNode):
    pass


class SetStateActionNode(ActionNode):
    def __init__(self, variable: str, value: bool, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.variable = variable
        self.value = value

    def to_dict(self) -> Dict[str, Any]:
        return {"node": "SetStateActionNode", "variable": self.variable, "value": self.value, "line": self.line, "col": self.column}

    def to_tree_str(self, indent: int = 0) -> str:
        return "  " * indent + f"SetStateActionNode({self.variable} = {self.value}) [L{self.line}:{self.column}]"


class WinActionNode(ActionNode):
    def __init__(self, line: int = 0, column: int = 0):
        super().__init__(line, column)

    def to_dict(self) -> Dict[str, Any]:
        return {"node": "WinActionNode", "line": self.line, "col": self.column}

    def to_tree_str(self, indent: int = 0) -> str:
        return "  " * indent + f"WinActionNode(WIN GAME) [L{self.line}:{self.column}]"


class RuleNode(ASTNode):
    def __init__(self, name: str, conditions: List[ConditionNode], actions: List[ActionNode], line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.name = name
        self.conditions = conditions
        self.actions = actions

    def to_dict(self) -> Dict[str, Any]:
        return {
            "node": "RuleNode",
            "name": self.name,
            "conditions": [c.to_dict() for c in self.conditions],
            "actions": [a.to_dict() for a in self.actions],
            "line": self.line,
            "col": self.column
        }

    def to_tree_str(self, indent: int = 0) -> str:
        lines = ["  " * indent + f"RuleNode(name='{self.name}') [L{self.line}:{self.column}]"]
        lines.append("  " * (indent + 1) + "WHEN:")
        for cond in self.conditions:
            lines.append(cond.to_tree_str(indent + 2))
        lines.append("  " * (indent + 1) + "THEN:")
        for act in self.actions:
            lines.append(act.to_tree_str(indent + 2))
        return "\n".join(lines)


class ProgramNode(ASTNode):
    def __init__(self, name: str, line: int = 0, column: int = 0):
        super().__init__(line, column)
        self.name = name
        self.grid: Optional[GridNode] = None
        self.player: Optional[PlayerNode] = None
        self.items: List[ItemNode] = []
        self.door: Optional[DoorNode] = None
        self.rules: List[RuleNode] = []

    def to_dict(self) -> Dict[str, Any]:
        return {
            "node": "ProgramNode",
            "name": self.name,
            "grid": self.grid.to_dict() if self.grid else None,
            "player": self.player.to_dict() if self.player else None,
            "items": [it.to_dict() for it in self.items],
            "door": self.door.to_dict() if self.door else None,
            "rules": [r.to_dict() for r in self.rules],
            "line": self.line,
            "col": self.column
        }

    def to_tree_str(self, indent: int = 0) -> str:
        lines = ["  " * indent + f"ProgramNode(GAME '{self.name}') [L{self.line}:{self.column}]"]
        if self.grid:
            lines.append(self.grid.to_tree_str(indent + 1))
        if self.player:
            lines.append(self.player.to_tree_str(indent + 1))
        for item in self.items:
            lines.append(item.to_tree_str(indent + 1))
        if self.door:
            lines.append(self.door.to_tree_str(indent + 1))
        lines.append("  " * (indent + 1) + f"Rules ({len(self.rules)}):")
        for rule in self.rules:
            lines.append(rule.to_tree_str(indent + 2))
        return "\n".join(lines)
