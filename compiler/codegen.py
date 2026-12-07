"""
Code Generator for GML
Transforms optimized IR into executable game bytecode and structured game definitions
consumed directly by the GameLogic Runtime Engine.
"""
from typing import List, Dict, Any, Tuple
from .ir import IRInstruction, OpCode

class CompiledRule:
    """
    Executable compiled rule structure containing conditions and actions.
    """
    def __init__(self, name: str):
        self.name = name
        self.conditions: List[Dict[str, Any]] = []
        self.actions: List[Dict[str, Any]] = []

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "conditions": self.conditions,
            "actions": self.actions
        }


class CompiledGame:
    """
    Complete executable artifact produced by the compiler.
    """
    def __init__(self):
        self.game_name: str = "Game"
        self.grid_width: int = 10
        self.grid_height: int = 10
        self.player_start: Tuple[int, int] = (0, 0)
        self.door_position: Tuple[int, int] = (0, 0)
        self.items: Dict[str, Tuple[int, int]] = {} # item_name -> (x, y)
        self.initial_state: Dict[str, bool] = {} # var_name -> False
        self.rules: List[CompiledRule] = []

    def to_dict(self) -> Dict[str, Any]:
        return {
            "game_name": self.game_name,
            "grid": {"width": self.grid_width, "height": self.grid_height},
            "player_start": self.player_start,
            "door_position": self.door_position,
            "items": {name: list(pos) for name, pos in self.items.items()},
            "initial_state": self.initial_state,
            "rules": [r.to_dict() for r in self.rules]
        }


class CodeGenerator:
    def __init__(self):
        self.compiled_game = CompiledGame()

    def generate(self, instructions: List[IRInstruction], game_name: str = "DungeonGame") -> CompiledGame:
        self.compiled_game = CompiledGame()
        self.compiled_game.game_name = game_name

        current_rule: CompiledRule = None

        for inst in instructions:
            op = inst.opcode

            # 1. World initialization opcodes
            if op == OpCode.INIT_GRID:
                self.compiled_game.grid_width = int(inst.args[0])
                self.compiled_game.grid_height = int(inst.args[1])
            
            elif op == OpCode.INIT_PLAYER:
                self.compiled_game.player_start = (int(inst.args[0]), int(inst.args[1]))

            elif op == OpCode.INIT_DOOR:
                self.compiled_game.door_position = (int(inst.args[0]), int(inst.args[1]))

            elif op == OpCode.INIT_ITEM:
                item_name = str(inst.args[0])
                ix = int(inst.args[1])
                iy = int(inst.args[2])
                self.compiled_game.items[item_name] = (ix, iy)

            elif op == OpCode.INIT_STATE:
                var_name = str(inst.args[0])
                val = bool(inst.args[1])
                self.compiled_game.initial_state[var_name] = val

            # 2. Rule structure
            elif op == OpCode.LABEL_RULE:
                current_rule = CompiledRule(name=str(inst.args[0]))

            elif op == OpCode.CHECK_PLAYER_AT_ITEM:
                if current_rule:
                    current_rule.conditions.append({
                        "type": "PLAYER_AT_ITEM",
                        "target": str(inst.args[0])
                    })

            elif op == OpCode.CHECK_PLAYER_AT_DOOR:
                if current_rule:
                    current_rule.conditions.append({
                        "type": "PLAYER_AT_DOOR"
                    })

            elif op == OpCode.CHECK_STATE_TRUE:
                if current_rule:
                    current_rule.conditions.append({
                        "type": "STATE_EQUALS",
                        "variable": str(inst.args[0]),
                        "expected": True
                    })

            elif op == OpCode.CHECK_STATE_FALSE:
                if current_rule:
                    current_rule.conditions.append({
                        "type": "STATE_EQUALS",
                        "variable": str(inst.args[0]),
                        "expected": False
                    })

            elif op == OpCode.SET_STATE:
                if current_rule:
                    current_rule.actions.append({
                        "type": "SET_STATE",
                        "variable": str(inst.args[0]),
                        "value": bool(inst.args[1])
                    })

            elif op == OpCode.WIN_GAME:
                if current_rule:
                    current_rule.actions.append({
                        "type": "WIN_GAME"
                    })

            elif op == OpCode.END_RULE:
                if current_rule:
                    self.compiled_game.rules.append(current_rule)
                    current_rule = None

        return self.compiled_game
