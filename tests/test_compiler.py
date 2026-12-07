"""
Unit and Integration Test Suite for GameLogic Compiler and Runtime
Covers:
- Tokenization (Lexer)
- Parsing (Recursive Descent)
- AST Generation
- Semantic Analysis (Errors, Warnings, Validations)
- Intermediate Representation (IR)
- Compiler Optimizations
- Code Generation
- Runtime Engine & Execution (Movement, Item collection, Rule triggering, Win condition, Reset)
"""
import unittest
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from compiler.lexer import Lexer, TokenType
from compiler.parser import Parser, ParserError
from compiler.ast_nodes import ProgramNode, GridNode, PlayerNode, RuleNode
from compiler.semantic import SemanticAnalyzer
from compiler.ir import IRGenerator, OpCode
from compiler.optimizer import Optimizer
from compiler.codegen import CodeGenerator
from runtime.engine import GameEngine


class TestLexer(unittest.TestCase):
    def test_basic_tokenization(self):
        code = "GAME TestGame { GRID 10 10; PLAYER START 0 0; }"
        lexer = Lexer(code)
        tokens = lexer.tokenize()
        
        types = [t.type for t in tokens]
        self.assertIn(TokenType.GAME, types)
        self.assertIn(TokenType.IDENTIFIER, types)
        self.assertIn(TokenType.LBRACE, types)
        self.assertIn(TokenType.GRID, types)
        self.assertIn(TokenType.INTEGER, types)
        self.assertIn(TokenType.PLAYER, types)
        self.assertIn(TokenType.START, types)
        self.assertIn(TokenType.RBRACE, types)
        self.assertEqual(tokens[-1].type, TokenType.EOF)

    def test_line_and_column_tracking(self):
        code = "\n  GRID 5 5;"
        lexer = Lexer(code)
        tokens = lexer.tokenize()
        grid_tok = tokens[0]
        self.assertEqual(grid_tok.type, TokenType.GRID)
        self.assertEqual(grid_tok.line, 2)
        self.assertEqual(grid_tok.column, 3)

    def test_illegal_characters(self):
        code = "GAME Test { GRID 10 10; @ }"
        lexer = Lexer(code)
        tokens = lexer.tokenize()
        illegal_tokens = [t for t in tokens if t.type == TokenType.ILLEGAL]
        self.assertEqual(len(illegal_tokens), 1)
        self.assertEqual(illegal_tokens[0].value, "@")


class TestParser(unittest.TestCase):
    def test_valid_program_ast(self):
        code = """GAME DungeonEscape {
            GRID 10 10;
            PLAYER START 0 0;
            ITEM KEY AT 3 2;
            DOOR AT 8 8;
            RULE CollectKey {
                WHEN PLAYER AT KEY;
                THEN SET HAS_KEY TRUE;
            }
        }"""
        lexer = Lexer(code)
        tokens = lexer.tokenize()
        parser = Parser(tokens)
        ast = parser.parse()

        self.assertIsInstance(ast, ProgramNode)
        self.assertEqual(ast.name, "DungeonEscape")
        self.assertEqual(ast.grid.width, 10)
        self.assertEqual(ast.grid.height, 10)
        self.assertEqual(ast.player.start_x, 0)
        self.assertEqual(ast.player.start_y, 0)
        self.assertEqual(len(ast.items), 1)
        self.assertEqual(ast.items[0].name, "KEY")
        self.assertEqual(len(ast.rules), 1)
        self.assertEqual(ast.rules[0].name, "CollectKey")

    def test_syntax_error_missing_semicolon(self):
        code = "GAME Test { GRID 10 10 PLAYER START 0 0; }"
        lexer = Lexer(code)
        tokens = lexer.tokenize()
        parser = Parser(tokens)
        with self.assertRaises(ParserError):
            parser.parse()

    def test_syntax_error_missing_game_brace(self):
        code = "GAME Test GRID 10 10; }"
        lexer = Lexer(code)
        tokens = lexer.tokenize()
        parser = Parser(tokens)
        with self.assertRaises(ParserError):
            parser.parse()


class TestSemanticAnalyzer(unittest.TestCase):
    def parse_program(self, code: str) -> ProgramNode:
        lexer = Lexer(code)
        tokens = lexer.tokenize()
        return Parser(tokens).parse()

    def test_valid_program(self):
        code = """GAME ValidGame {
            GRID 10 10;
            PLAYER START 0 0;
            ITEM KEY AT 3 2;
            DOOR AT 8 8;
            RULE CollectKey {
                WHEN PLAYER AT KEY;
                THEN SET HAS_KEY TRUE;
            }
            RULE Win {
                WHEN PLAYER AT DOOR AND HAS_KEY;
                THEN WIN GAME;
            }
        }"""
        ast = self.parse_program(code)
        analyzer = SemanticAnalyzer()
        valid = analyzer.analyze(ast)
        self.assertTrue(valid)
        self.assertEqual(len(analyzer.errors), 0)

    def test_out_of_bounds_player_coordinates(self):
        code = """GAME OOBGame {
            GRID 5 5;
            PLAYER START 10 2;
            DOOR AT 4 4;
        }"""
        ast = self.parse_program(code)
        analyzer = SemanticAnalyzer()
        valid = analyzer.analyze(ast)
        self.assertFalse(valid)
        self.assertTrue(any("Player start coordinates" in e.message for e in analyzer.errors))

    def test_undefined_item_reference(self):
        code = """GAME UndefinedItem {
            GRID 10 10;
            PLAYER START 0 0;
            DOOR AT 5 5;
            RULE R1 {
                WHEN PLAYER AT GHOST_KEY;
                THEN SET HAS_KEY TRUE;
            }
        }"""
        ast = self.parse_program(code)
        analyzer = SemanticAnalyzer()
        valid = analyzer.analyze(ast)
        self.assertFalse(valid)
        self.assertTrue(any("Undefined item reference" in e.message for e in analyzer.errors))

    def test_undefined_state_variable(self):
        code = """GAME UndefinedState {
            GRID 10 10;
            PLAYER START 0 0;
            DOOR AT 5 5;
            RULE R1 {
                WHEN PLAYER AT DOOR AND NEVER_SET_FLAG;
                THEN WIN GAME;
            }
        }"""
        ast = self.parse_program(code)
        analyzer = SemanticAnalyzer()
        valid = analyzer.analyze(ast)
        self.assertFalse(valid)
        self.assertTrue(any("Undefined Boolean state variable" in e.message for e in analyzer.errors))

    def test_contradictory_conditions(self):
        code = """GAME ContradictionGame {
            GRID 10 10;
            PLAYER START 0 0;
            ITEM KEY AT 1 1;
            DOOR AT 5 5;
            RULE R1 {
                WHEN PLAYER AT KEY;
                THEN SET HAS_KEY TRUE;
            }
            RULE R2 {
                WHEN HAS_KEY AND NOT HAS_KEY;
                THEN WIN GAME;
            }
        }"""
        ast = self.parse_program(code)
        analyzer = SemanticAnalyzer()
        valid = analyzer.analyze(ast)
        self.assertTrue(valid)
        self.assertTrue(any("Contradictory condition" in w.message for w in analyzer.warnings))

    def test_duplicate_rule_names(self):
        code = """GAME DupRules {
            GRID 10 10;
            PLAYER START 0 0;
            DOOR AT 5 5;
            RULE SameName {
                WHEN PLAYER AT DOOR;
                THEN WIN GAME;
            }
            RULE SameName {
                WHEN PLAYER AT DOOR;
                THEN WIN GAME;
            }
        }"""
        ast = self.parse_program(code)
        analyzer = SemanticAnalyzer()
        valid = analyzer.analyze(ast)
        self.assertFalse(valid)
        self.assertTrue(any("Duplicate rule name" in e.message for e in analyzer.errors))


class TestIRAndOptimizer(unittest.TestCase):
    def test_ir_generation(self):
        code = """GAME IRGame {
            GRID 10 10;
            PLAYER START 0 0;
            ITEM KEY AT 3 2;
            DOOR AT 8 8;
            RULE CollectKey {
                WHEN PLAYER AT KEY;
                THEN SET HAS_KEY TRUE;
            }
            RULE Win {
                WHEN PLAYER AT DOOR AND HAS_KEY;
                THEN WIN GAME;
            }
        }"""
        lexer = Lexer(code)
        ast = Parser(lexer.tokenize()).parse()
        ir_gen = IRGenerator()
        instructions = ir_gen.generate(ast)

        opcodes = [i.opcode for i in instructions]
        self.assertIn(OpCode.INIT_GRID, opcodes)
        self.assertIn(OpCode.INIT_PLAYER, opcodes)
        self.assertIn(OpCode.INIT_ITEM, opcodes)
        self.assertIn(OpCode.INIT_DOOR, opcodes)
        self.assertIn(OpCode.CHECK_PLAYER_AT_ITEM, opcodes)
        self.assertIn(OpCode.SET_STATE, opcodes)
        self.assertIn(OpCode.WIN_GAME, opcodes)

    def test_optimizer_redundant_conditions(self):
        # Build manual IR with duplicate condition check
        ir_instructions = [
            IRGenerator().instructions if hasattr(IRGenerator(), "instructions") else None
        ]
        code = """GAME OptTest {
            GRID 10 10;
            PLAYER START 0 0;
            ITEM KEY AT 1 1;
            DOOR AT 5 5;
            RULE R1 {
                WHEN PLAYER AT KEY AND PLAYER AT KEY;
                THEN SET HAS_KEY TRUE;
            }
        }"""
        lexer = Lexer(code)
        ast = Parser(lexer.tokenize()).parse()
        ir = IRGenerator().generate(ast)
        
        optimizer = Optimizer()
        opt_ir, report = optimizer.optimize(ir)

        self.assertIn("Redundant Condition Elimination", report.optimizations_applied)
        self.assertLess(len(opt_ir), len(ir))

    def test_optimizer_dead_rule_elimination(self):
        code = """GAME DeadRuleTest {
            GRID 10 10;
            PLAYER START 0 0;
            ITEM KEY AT 1 1;
            DOOR AT 5 5;
            RULE R1 {
                WHEN PLAYER AT KEY;
                THEN SET HAS_KEY TRUE;
            }
            RULE DeadRule {
                WHEN HAS_KEY AND NOT HAS_KEY;
                THEN WIN GAME;
            }
        }"""
        lexer = Lexer(code)
        ast = Parser(lexer.tokenize()).parse()
        ir = IRGenerator().generate(ast)

        optimizer = Optimizer()
        opt_ir, report = optimizer.optimize(ir)

        self.assertIn("Dead Rule Elimination", report.optimizations_applied)
        self.assertEqual(report.rules_after, 1)


class TestCodeGenAndRuntime(unittest.TestCase):
    def compile_source(self, code: str):
        tokens = Lexer(code).tokenize()
        ast = Parser(tokens).parse()
        SemanticAnalyzer().analyze(ast)
        ir = IRGenerator().generate(ast)
        opt_ir, _ = Optimizer().optimize(ir)
        return CodeGenerator().generate(opt_ir, game_name=ast.name)

    def test_runtime_movement_and_bounds(self):
        code = """GAME MoveTest {
            GRID 5 5;
            PLAYER START 0 0;
            DOOR AT 4 4;
            RULE Win {
                WHEN PLAYER AT DOOR;
                THEN WIN GAME;
            }
        }"""
        compiled = self.compile_source(code)
        engine = GameEngine(compiled)

        # Move right
        self.assertTrue(engine.move_player(1, 0))
        self.assertEqual(engine.player_x, 1)
        self.assertEqual(engine.player_y, 0)

        # Attempt to move outside top/left bounds
        self.assertTrue(engine.move_player(-1, 0))
        self.assertFalse(engine.move_player(-1, 0)) # Blocked by wall
        self.assertEqual(engine.player_x, 0)

    def test_game_playthrough_and_win(self):
        code = """GAME DungeonEscape {
            GRID 4 4;
            PLAYER START 0 0;
            ITEM KEY AT 1 0;
            DOOR AT 2 0;
            RULE CollectKey {
                WHEN PLAYER AT KEY;
                THEN SET HAS_KEY TRUE;
            }
            RULE UnlockDoor {
                WHEN PLAYER AT DOOR AND HAS_KEY;
                THEN WIN GAME;
            }
        }"""
        compiled = self.compile_source(code)
        engine = GameEngine(compiled)

        self.assertFalse(engine.won)
        self.assertFalse(engine.state.get("HAS_KEY", False))

        # Move to (1, 0) where KEY is located
        engine.move_player(1, 0)
        self.assertTrue(engine.state.get("HAS_KEY", False))
        self.assertIn("KEY", engine.collected_items)
        self.assertFalse(engine.won)

        # Move to (2, 0) where DOOR is located with HAS_KEY == TRUE
        engine.move_player(1, 0)
        self.assertTrue(engine.won)
        self.assertTrue(any("VICTORY" in log for log in engine.logs))

    def test_game_reset(self):
        code = """GAME ResetTest {
            GRID 4 4;
            PLAYER START 0 0;
            ITEM KEY AT 1 0;
            DOOR AT 2 0;
            RULE CollectKey {
                WHEN PLAYER AT KEY;
                THEN SET HAS_KEY TRUE;
            }
        }"""
        compiled = self.compile_source(code)
        engine = GameEngine(compiled)
        engine.move_player(1, 0)
        self.assertTrue(engine.state.get("HAS_KEY", False))

        # Reset
        engine.reset()
        self.assertEqual(engine.player_x, 0)
        self.assertEqual(engine.player_y, 0)
        self.assertFalse(engine.state.get("HAS_KEY", False))
        self.assertEqual(len(engine.collected_items), 0)


if __name__ == "__main__":
    unittest.main()
