"""
Recursive-Descent Parser for GML (GameLogic Language)
Parses token stream into AST Nodes and produces detailed syntax errors with line/column info.
"""
from typing import List, Optional
from .lexer import Token, TokenType
from .ast_nodes import (
    ProgramNode, GridNode, PlayerNode, ItemNode, DoorNode,
    RuleNode, ConditionNode, PlayerAtNode, StateConditionNode,
    ActionNode, SetStateActionNode, WinActionNode
)

class ParserError(Exception):
    def __init__(self, message: str, line: int = 0, column: int = 0):
        super().__init__(f"Syntax Error at Line {line}, Column {column}: {message}")
        self.message = message
        self.line = line
        self.column = column

class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0
        self.errors: List[str] = []

    def current_token(self) -> Token:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return self.tokens[-1]

    def peek_token(self, offset: int = 1) -> Token:
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]

    def advance(self) -> Token:
        token = self.current_token()
        self.pos += 1
        return token

    def check(self, token_type: TokenType) -> bool:
        return self.current_token().type == token_type

    def match(self, *token_types: TokenType) -> bool:
        for tt in token_types:
            if self.check(tt):
                self.advance()
                return True
        return False

    def consume(self, expected_type: TokenType, error_message: str) -> Token:
        token = self.current_token()
        if token.type != expected_type:
            err = f"Syntax Error at Line {token.line}, Column {token.column}: Expected {expected_type.name} but got '{token.value}' ({token.type.name}). {error_message}"
            self.errors.append(err)
            raise ParserError(f"Expected {expected_type.name} but got '{token.value}' ({token.type.name}). {error_message}", token.line, token.column)
        return self.advance()

    def parse(self) -> ProgramNode:
        """
        GameProgram ::= "GAME" Identifier "{" DeclarationList "}"
        """
        self.errors = []
        token_game = self.consume(TokenType.GAME, "A GML program must start with 'GAME <Name> {'")
        ident_tok = self.consume(TokenType.IDENTIFIER, "Expected game name identifier after 'GAME'")
        self.consume(TokenType.LBRACE, "Expected '{' to open GAME body")

        program = ProgramNode(name=ident_tok.value, line=token_game.line, column=token_game.column)

        # Parse declarations inside GAME { ... }
        while not self.check(TokenType.RBRACE) and not self.check(TokenType.EOF):
            cur = self.current_token()
            if cur.type == TokenType.GRID:
                grid = self.parse_grid()
                program.grid = grid
            elif cur.type == TokenType.PLAYER:
                player = self.parse_player()
                program.player = player
            elif cur.type == TokenType.ITEM:
                item = self.parse_item()
                program.items.append(item)
            elif cur.type == TokenType.DOOR:
                door = self.parse_door()
                program.door = door
            elif cur.type == TokenType.RULE:
                rule = self.parse_rule()
                program.rules.append(rule)
            else:
                err = f"Unexpected token '{cur.value}' ({cur.type.name}) at Line {cur.line}, Column {cur.column}. Expected GRID, PLAYER, ITEM, DOOR, or RULE."
                self.errors.append(err)
                raise ParserError(err, cur.line, cur.column)

        self.consume(TokenType.RBRACE, "Expected '}' to close GAME definition")
        return program

    def parse_grid(self) -> GridNode:
        """GRID width height;"""
        tok = self.consume(TokenType.GRID, "Expected 'GRID'")
        w_tok = self.consume(TokenType.INTEGER, "Expected integer width for GRID")
        h_tok = self.consume(TokenType.INTEGER, "Expected integer height for GRID")
        self.consume(TokenType.SEMICOLON, "Expected ';' after GRID declaration")
        return GridNode(width=w_tok.value, height=h_tok.value, line=tok.line, column=tok.column)

    def parse_player(self) -> PlayerNode:
        """PLAYER START x y;"""
        tok = self.consume(TokenType.PLAYER, "Expected 'PLAYER'")
        self.consume(TokenType.START, "Expected 'START' after 'PLAYER'")
        x_tok = self.consume(TokenType.INTEGER, "Expected integer X start coordinate")
        y_tok = self.consume(TokenType.INTEGER, "Expected integer Y start coordinate")
        self.consume(TokenType.SEMICOLON, "Expected ';' after PLAYER START declaration")
        return PlayerNode(start_x=x_tok.value, start_y=y_tok.value, line=tok.line, column=tok.column)

    def parse_item(self) -> ItemNode:
        """ITEM identifier AT x y;"""
        tok = self.consume(TokenType.ITEM, "Expected 'ITEM'")
        name_tok = self.consume(TokenType.IDENTIFIER, "Expected item name identifier")
        self.consume(TokenType.AT, "Expected 'AT' after item identifier")
        x_tok = self.consume(TokenType.INTEGER, "Expected integer X coordinate for item")
        y_tok = self.consume(TokenType.INTEGER, "Expected integer Y coordinate for item")
        self.consume(TokenType.SEMICOLON, "Expected ';' after ITEM declaration")
        return ItemNode(name=name_tok.value, x=x_tok.value, y=y_tok.value, line=tok.line, column=tok.column)

    def parse_door(self) -> DoorNode:
        """DOOR AT x y;"""
        tok = self.consume(TokenType.DOOR, "Expected 'DOOR'")
        self.consume(TokenType.AT, "Expected 'AT' after 'DOOR'")
        x_tok = self.consume(TokenType.INTEGER, "Expected integer X coordinate for door")
        y_tok = self.consume(TokenType.INTEGER, "Expected integer Y coordinate for door")
        self.consume(TokenType.SEMICOLON, "Expected ';' after DOOR declaration")
        return DoorNode(x=x_tok.value, y=y_tok.value, line=tok.line, column=tok.column)

    def parse_rule(self) -> RuleNode:
        """
        RULE identifier {
            WHEN conditions;
            THEN actions;
        }
        """
        tok = self.consume(TokenType.RULE, "Expected 'RULE'")
        # Allow any identifier or keyword that is not a structural delimiter to be used as rule name if desired, or IDENTIFIER
        cur = self.current_token()
        if cur.type in (TokenType.IDENTIFIER, TokenType.WIN, TokenType.GAME, TokenType.ITEM, TokenType.PLAYER):
            name_tok = self.advance()
        else:
            raise ParserError(f"Expected rule name identifier after RULE, got '{cur.value}'", cur.line, cur.column)
        self.consume(TokenType.LBRACE, "Expected '{' after rule identifier")

        conditions = self.parse_when_clause()
        actions = self.parse_then_clause()

        self.consume(TokenType.RBRACE, "Expected '}' closing RULE body")
        return RuleNode(name=str(name_tok.value), conditions=conditions, actions=actions, line=tok.line, column=tok.column)

    def parse_when_clause(self) -> List[ConditionNode]:
        """WHEN condition (AND condition)*;"""
        self.consume(TokenType.WHEN, "Expected 'WHEN' clause inside rule")
        conditions: List[ConditionNode] = []
        
        conditions.append(self.parse_condition())
        while self.match(TokenType.AND):
            conditions.append(self.parse_condition())

        self.consume(TokenType.SEMICOLON, "Expected ';' after WHEN conditions")
        return conditions

    def parse_condition(self) -> ConditionNode:
        """
        Condition ::= PLAYER AT Identifier | PLAYER AT DOOR | NOT Identifier | Identifier
        """
        cur = self.current_token()
        if cur.type == TokenType.PLAYER:
            self.advance() # consume PLAYER
            self.consume(TokenType.AT, "Expected 'AT' after 'PLAYER'")
            target_tok = self.current_token()
            if target_tok.type == TokenType.DOOR:
                self.advance()
                return PlayerAtNode(target="DOOR", is_door=True, line=cur.line, column=cur.column)
            elif target_tok.type == TokenType.IDENTIFIER:
                self.advance()
                return PlayerAtNode(target=target_tok.value, is_door=False, line=cur.line, column=cur.column)
            else:
                raise ParserError(f"Expected ITEM identifier or DOOR after 'PLAYER AT', got '{target_tok.value}'", target_tok.line, target_tok.column)

        elif cur.type == TokenType.NOT:
            self.advance() # consume NOT
            var_tok = self.consume(TokenType.IDENTIFIER, "Expected boolean state variable name after 'NOT'")
            return StateConditionNode(variable=var_tok.value, negated=True, line=cur.line, column=cur.column)

        elif cur.type == TokenType.IDENTIFIER:
            var_tok = self.advance()
            return StateConditionNode(variable=var_tok.value, negated=False, line=var_tok.line, column=var_tok.column)

        else:
            raise ParserError(f"Expected condition (PLAYER AT ..., boolean variable, or NOT variable), got '{cur.value}'", cur.line, cur.column)

    def parse_then_clause(self) -> List[ActionNode]:
        """THEN action+;"""
        self.consume(TokenType.THEN, "Expected 'THEN' clause inside rule")
        actions: List[ActionNode] = []

        while True:
            cur = self.current_token()
            if cur.type == TokenType.SET:
                self.advance() # consume SET
                var_tok = self.consume(TokenType.IDENTIFIER, "Expected state variable name after 'SET'")
                val_tok = self.current_token()
                if val_tok.type in (TokenType.TRUE, TokenType.FALSE):
                    val = (val_tok.type == TokenType.TRUE)
                    self.advance()
                    actions.append(SetStateActionNode(variable=var_tok.value, value=val, line=cur.line, column=cur.column))
                else:
                    raise ParserError(f"Expected TRUE or FALSE after variable in SET action, got '{val_tok.value}'", val_tok.line, val_tok.column)

            elif cur.type == TokenType.WIN:
                self.advance() # consume WIN
                self.consume(TokenType.GAME, "Expected 'GAME' after 'WIN'")
                actions.append(WinActionNode(line=cur.line, column=cur.column))

            elif cur.type == TokenType.SEMICOLON:
                break
            else:
                raise ParserError(f"Unexpected token '{cur.value}' in THEN actions. Expected SET or WIN.", cur.line, cur.column)

        self.consume(TokenType.SEMICOLON, "Expected ';' after THEN actions")
        if not actions:
            raise ParserError("THEN clause must contain at least one action", self.current_token().line, self.current_token().column)
        return actions
