"""
Intermediate Representation (IR) for GML
A linear, instruction-based representation that decouples source language syntax from execution.
"""
from enum import Enum, auto
from typing import List, Dict, Any, Optional
from .ast_nodes import (
    ProgramNode, RuleNode, PlayerAtNode, StateConditionNode,
    SetStateActionNode, WinActionNode
)

class OpCode(Enum):
    # Declarations / Metadata
    INIT_GRID = "INIT_GRID"
    INIT_PLAYER = "INIT_PLAYER"
    INIT_ITEM = "INIT_ITEM"
    INIT_DOOR = "INIT_DOOR"
    INIT_STATE = "INIT_STATE"

    # Rule Definition
    LABEL_RULE = "LABEL_RULE"
    
    # Condition Checks
    CHECK_PLAYER_AT_ITEM = "CHECK_PLAYER_AT_ITEM"
    CHECK_PLAYER_AT_DOOR = "CHECK_PLAYER_AT_DOOR"
    CHECK_STATE_TRUE = "CHECK_STATE_TRUE"
    CHECK_STATE_FALSE = "CHECK_STATE_FALSE"
    
    # Flow Control
    BRANCH_IF_FAIL = "BRANCH_IF_FAIL"
    
    # Actions
    SET_STATE = "SET_STATE"
    WIN_GAME = "WIN_GAME"
    END_RULE = "END_RULE"

class IRInstruction:
    def __init__(self, opcode: OpCode, *args, line: int = 0):
        self.opcode = opcode
        self.args = list(args)
        self.line = line

    def __repr__(self) -> str:
        args_str = " " + " ".join(str(a) for a in self.args) if self.args else ""
        return f"{self.opcode.name}{args_str}"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "opcode": self.opcode.name,
            "args": [str(a) for a in self.args],
            "line": self.line
        }

class IRGenerator:
    def __init__(self):
        self.instructions: List[IRInstruction] = []

    def generate(self, program: ProgramNode, symbol_table=None) -> List[IRInstruction]:
        self.instructions = []

        # 1. Environment initialization instructions
        if program.grid:
            self.instructions.append(IRInstruction(OpCode.INIT_GRID, program.grid.width, program.grid.height, line=program.grid.line))

        if program.player:
            self.instructions.append(IRInstruction(OpCode.INIT_PLAYER, program.player.start_x, program.player.start_y, line=program.player.line))

        if program.door:
            self.instructions.append(IRInstruction(OpCode.INIT_DOOR, program.door.x, program.door.y, line=program.door.line))

        for item in program.items:
            self.instructions.append(IRInstruction(OpCode.INIT_ITEM, item.name, item.x, item.y, line=item.line))

        # Register discovered state variables with default FALSE
        known_states = set()
        for rule in program.rules:
            for act in rule.actions:
                if isinstance(act, SetStateActionNode):
                    if act.variable not in known_states:
                        known_states.add(act.variable)
                        self.instructions.append(IRInstruction(OpCode.INIT_STATE, act.variable, False, line=act.line))

        # 2. Rule instructions
        for rule in program.rules:
            self.instructions.append(IRInstruction(OpCode.LABEL_RULE, rule.name, line=rule.line))
            next_rule_label = f"EXIT_{rule.name}"

            # Emit conditions
            for cond in rule.conditions:
                if isinstance(cond, PlayerAtNode):
                    if cond.is_door:
                        self.instructions.append(IRInstruction(OpCode.CHECK_PLAYER_AT_DOOR, line=cond.line))
                    else:
                        self.instructions.append(IRInstruction(OpCode.CHECK_PLAYER_AT_ITEM, cond.target, line=cond.line))
                elif isinstance(cond, StateConditionNode):
                    if cond.negated:
                        self.instructions.append(IRInstruction(OpCode.CHECK_STATE_FALSE, cond.variable, line=cond.line))
                    else:
                        self.instructions.append(IRInstruction(OpCode.CHECK_STATE_TRUE, cond.variable, line=cond.line))
                
                # If condition evaluation fails, jump out of this rule
                self.instructions.append(IRInstruction(OpCode.BRANCH_IF_FAIL, next_rule_label, line=cond.line))

            # Emit actions if all conditions satisfied
            for act in rule.actions:
                if isinstance(act, SetStateActionNode):
                    self.instructions.append(IRInstruction(OpCode.SET_STATE, act.variable, act.value, line=act.line))
                elif isinstance(act, WinActionNode):
                    self.instructions.append(IRInstruction(OpCode.WIN_GAME, line=act.line))

            self.instructions.append(IRInstruction(OpCode.END_RULE, rule.name, line=rule.line))

        return self.instructions

    @staticmethod
    def ir_to_string(instructions: List[IRInstruction]) -> str:
        lines = []
        for inst in instructions:
            if inst.opcode == OpCode.LABEL_RULE:
                lines.append(f"\n[{inst.args[0]}]:")
            elif inst.opcode in (OpCode.INIT_GRID, OpCode.INIT_PLAYER, OpCode.INIT_DOOR, OpCode.INIT_ITEM, OpCode.INIT_STATE):
                lines.append(f"  {inst}")
            elif inst.opcode == OpCode.END_RULE:
                lines.append(f"  END_RULE {inst.args[0]}")
            else:
                lines.append(f"    {inst}")
        return "\n".join(lines).strip()
