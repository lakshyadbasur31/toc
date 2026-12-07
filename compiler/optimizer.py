"""
Compiler Optimization Engine
Operates directly on the Intermediate Representation (IR).

Implemented Optimizations:
1. Redundant Condition Elimination (deduplication of identical condition checks within a rule block)
2. Constant Propagation & Redundant Action Elimination (eliminates redundant SET_STATE if state is already known)
3. Dead / Contradictory Rule Elimination (eliminates rules with mutually exclusive or contradictory condition branches)
4. Duplicate Rule Elimination (eliminates duplicate rules with identical conditions and actions)
"""
from typing import List, Dict, Any, Set, Tuple
from .ir import IRInstruction, OpCode

class OptimizationReport:
    def __init__(self):
        self.optimizations_applied: List[str] = []
        self.instructions_before: int = 0
        self.instructions_after: int = 0
        self.rules_before: int = 0
        self.rules_after: int = 0
        self.details: List[str] = []

    def to_dict(self) -> Dict[str, Any]:
        return {
            "optimizations_applied": self.optimizations_applied,
            "instructions_before": self.instructions_before,
            "instructions_after": self.instructions_after,
            "eliminated_count": self.instructions_before - self.instructions_after,
            "rules_before": self.rules_before,
            "rules_after": self.rules_after,
            "details": self.details
        }

class Optimizer:
    def __init__(self):
        self.report = OptimizationReport()

    def optimize(self, ir_instructions: List[IRInstruction]) -> Tuple[List[IRInstruction], OptimizationReport]:
        self.report = OptimizationReport()
        self.report.instructions_before = len(ir_instructions)

        # Separate header instructions (INIT_*) from rule blocks
        header_insts: List[IRInstruction] = []
        rule_blocks: List[List[IRInstruction]] = []
        current_block: List[IRInstruction] = []

        in_rule = False
        for inst in ir_instructions:
            if inst.opcode == OpCode.LABEL_RULE:
                in_rule = True
                current_block = [inst]
            elif in_rule:
                current_block.append(inst)
                if inst.opcode == OpCode.END_RULE:
                    rule_blocks.append(current_block)
                    current_block = []
                    in_rule = False
            else:
                header_insts.append(inst)

        self.report.rules_before = len(rule_blocks)

        # Optimization Pass 1: Redundant Condition Elimination within each rule
        pass1_blocks = []
        for block in rule_blocks:
            opt_block, changed = self._eliminate_redundant_conditions(block)
            if changed:
                self.report.optimizations_applied.append("Redundant Condition Elimination")
            pass1_blocks.append(opt_block)

        # Optimization Pass 2: Dead / Contradictory Condition Elimination
        pass2_blocks = []
        for block in pass1_blocks:
            is_dead, reason = self._is_rule_dead_or_contradictory(block)
            if is_dead:
                rule_name = block[0].args[0] if block and block[0].args else "Unknown"
                self.report.optimizations_applied.append("Dead Rule Elimination")
                self.report.details.append(f"Eliminated dead rule '{rule_name}': {reason}")
            else:
                pass2_blocks.append(block)

        # Optimization Pass 3: Duplicate Rule Elimination
        pass3_blocks, dup_changed = self._eliminate_duplicate_rules(pass2_blocks)
        if dup_changed:
            self.report.optimizations_applied.append("Duplicate Rule Elimination")

        # Optimization Pass 4: Constant Propagation / Redundant SET Action Elimination
        pass4_blocks = []
        for block in pass3_blocks:
            opt_block, set_changed = self._eliminate_redundant_set_actions(block)
            if set_changed:
                self.report.optimizations_applied.append("Redundant Action Elimination")
            pass4_blocks.append(opt_block)

        # Flatten into final optimized IR
        optimized_ir: List[IRInstruction] = list(header_insts)
        for block in pass4_blocks:
            optimized_ir.extend(block)

        self.report.instructions_after = len(optimized_ir)
        self.report.rules_after = len(pass4_blocks)
        # Deduplicate names in report
        self.report.optimizations_applied = list(dict.fromkeys(self.report.optimizations_applied))

        return optimized_ir, self.report

    def _eliminate_redundant_conditions(self, block: List[IRInstruction]) -> Tuple[List[IRInstruction], bool]:
        """
        Removes repeated identical condition checks and their associated BRANCH_IF_FAIL.
        """
        seen_checks: Set[str] = set()
        new_block: List[IRInstruction] = []
        changed = False

        i = 0
        while i < len(block):
            inst = block[i]
            # Check if this instruction is a condition check followed by BRANCH_IF_FAIL
            if inst.opcode in (OpCode.CHECK_PLAYER_AT_ITEM, OpCode.CHECK_PLAYER_AT_DOOR, 
                               OpCode.CHECK_STATE_TRUE, OpCode.CHECK_STATE_FALSE):
                sig = f"{inst.opcode.name}_{'-'.join(str(a) for a in inst.args)}"
                if sig in seen_checks:
                    # Redundant check! Skip this condition check and the following BRANCH_IF_FAIL
                    changed = True
                    i += 1
                    if i < len(block) and block[i].opcode == OpCode.BRANCH_IF_FAIL:
                        i += 1
                    continue
                else:
                    seen_checks.add(sig)
                    new_block.append(inst)
            else:
                new_block.append(inst)
            i += 1

        return new_block, changed

    def _is_rule_dead_or_contradictory(self, block: List[IRInstruction]) -> Tuple[bool, str]:
        """
        Detects if a rule has contradictory conditions (e.g. CHECK_STATE_TRUE X and CHECK_STATE_FALSE X)
        or multiple different CHECK_PLAYER_AT checks.
        """
        true_states = set()
        false_states = set()
        player_locations = set()

        for inst in block:
            if inst.opcode == OpCode.CHECK_STATE_TRUE:
                true_states.add(inst.args[0])
            elif inst.opcode == OpCode.CHECK_STATE_FALSE:
                false_states.add(inst.args[0])
            elif inst.opcode == OpCode.CHECK_PLAYER_AT_ITEM:
                player_locations.add(f"ITEM:{inst.args[0]}")
            elif inst.opcode == OpCode.CHECK_PLAYER_AT_DOOR:
                player_locations.add("DOOR")

        # Check contradictions
        contradictions = true_states.intersection(false_states)
        if contradictions:
            return True, f"Contradictory state requirements for {contradictions}"

        if len(player_locations) > 1:
            return True, f"Player cannot be at multiple locations simultaneously ({player_locations})"

        return False, ""

    def _eliminate_duplicate_rules(self, blocks: List[List[IRInstruction]]) -> Tuple[List[List[IRInstruction]], bool]:
        """
        Removes identical duplicate rules that perform the exact same checks and actions.
        """
        seen_rule_signatures: Set[str] = set()
        unique_blocks: List[List[IRInstruction]] = []
        changed = False

        for block in blocks:
            # Build semantic signature of body (ignoring rule label name and exit label argument)
            body_sigs = []
            for inst in block:
                if inst.opcode in (OpCode.LABEL_RULE, OpCode.END_RULE):
                    continue
                if inst.opcode == OpCode.BRANCH_IF_FAIL:
                    body_sigs.append(inst.opcode.name)
                else:
                    body_sigs.append(f"{inst.opcode.name}:{','.join(str(a) for a in inst.args)}")
            
            sig = ";".join(body_sigs)
            if sig in seen_rule_signatures:
                rule_name = block[0].args[0] if block and block[0].args else "Unknown"
                changed = True
                self.report.details.append(f"Eliminated duplicate rule '{rule_name}' with identical conditions & actions.")
            else:
                seen_rule_signatures.add(sig)
                unique_blocks.append(block)

        return unique_blocks, changed

    def _eliminate_redundant_set_actions(self, block: List[IRInstruction]) -> Tuple[List[IRInstruction], bool]:
        """
        Eliminates duplicate SET_STATE operations within the same rule (e.g. SET HAS_KEY TRUE twice).
        """
        seen_sets = {}
        new_block = []
        changed = False

        for inst in block:
            if inst.opcode == OpCode.SET_STATE:
                var, val = inst.args[0], inst.args[1]
                if var in seen_sets and seen_sets[var] == val:
                    changed = True
                    self.report.details.append(f"Eliminated redundant SET_STATE {var} = {val}")
                    continue
                seen_sets[var] = val
                new_block.append(inst)
            else:
                new_block.append(inst)

        return new_block, changed
