"""
Lexical Analyzer for GML (GameLogic Language)
Converts raw source code into a clean stream of tokens with exact line and column numbers.
"""
from enum import Enum, auto
from typing import List, Optional

class TokenType(Enum):
    # Keywords
    GAME = "GAME"
    GRID = "GRID"
    PLAYER = "PLAYER"
    START = "START"
    ITEM = "ITEM"
    AT = "AT"
    DOOR = "DOOR"
    RULE = "RULE"
    WHEN = "WHEN"
    AND = "AND"
    THEN = "THEN"
    SET = "SET"
    WIN = "WIN"
    NOT = "NOT"
    TRUE = "TRUE"
    FALSE = "FALSE"
    
    # Identifiers & Literals
    IDENTIFIER = "IDENTIFIER"
    INTEGER = "INTEGER"
    
    # Delimiters
    LBRACE = "{"
    RBRACE = "}"
    SEMICOLON = ";"
    
    # Special
    EOF = "EOF"
    ILLEGAL = "ILLEGAL"

KEYWORDS = {
    "GAME": TokenType.GAME,
    "GRID": TokenType.GRID,
    "PLAYER": TokenType.PLAYER,
    "START": TokenType.START,
    "ITEM": TokenType.ITEM,
    "AT": TokenType.AT,
    "DOOR": TokenType.DOOR,
    "RULE": TokenType.RULE,
    "WHEN": TokenType.WHEN,
    "AND": TokenType.AND,
    "THEN": TokenType.THEN,
    "SET": TokenType.SET,
    "WIN": TokenType.WIN,
    "NOT": TokenType.NOT,
    "TRUE": TokenType.TRUE,
    "FALSE": TokenType.FALSE,
}

class Token:
    def __init__(self, type_: TokenType, value: any, line: int, column: int):
        self.type = type_
        self.value = value
        self.line = line
        self.column = column

    def __repr__(self) -> str:
        return f"Token({self.type.name}, {repr(self.value)}, Line {self.line}:{self.column})"

    def to_dict(self):
        return {
            "type": self.type.name,
            "value": str(self.value),
            "line": self.line,
            "column": self.column
        }

class LexerError(Exception):
    def __init__(self, message: str, line: int, column: int):
        super().__init__(f"Lexer Error at Line {line}, Column {column}: {message}")
        self.message = message
        self.line = line
        self.column = column

class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.pos = 0
        self.length = len(source)
        self.line = 1
        self.column = 1
        self.tokens: List[Token] = []
        self.errors: List[str] = []

    def current_char(self) -> Optional[str]:
        if self.pos >= self.length:
            return None
        return self.source[self.pos]

    def peek(self, offset: int = 1) -> Optional[str]:
        target = self.pos + offset
        if target >= self.length:
            return None
        return self.source[target]

    def advance(self) -> Optional[str]:
        ch = self.current_char()
        self.pos += 1
        if ch == '\n':
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return ch

    def skip_whitespace_and_comments(self):
        while self.current_char() is not None:
            ch = self.current_char()
            if ch in (' ', '\t', '\r', '\n'):
                self.advance()
            # Support // comments and # comments
            elif ch == '/' and self.peek() == '/':
                self.advance() # /
                self.advance() # /
                while self.current_char() is not None and self.current_char() != '\n':
                    self.advance()
            elif ch == '#':
                self.advance()
                while self.current_char() is not None and self.current_char() != '\n':
                    self.advance()
            else:
                break

    def read_number(self) -> Token:
        start_col = self.column
        start_line = self.line
        num_str = ""
        while self.current_char() is not None and self.current_char().isdigit():
            num_str += self.advance()
        return Token(TokenType.INTEGER, int(num_str), start_line, start_col)

    def read_identifier(self) -> Token:
        start_col = self.column
        start_line = self.line
        ident_str = ""
        while self.current_char() is not None and (self.current_char().isalnum() or self.current_char() == '_'):
            ident_str += self.advance()
        
        token_type = KEYWORDS.get(ident_str.upper())
        if token_type:
            # For booleans, store boolean value
            if token_type == TokenType.TRUE:
                return Token(token_type, True, start_line, start_col)
            elif token_type == TokenType.FALSE:
                return Token(token_type, False, start_line, start_col)
            return Token(token_type, ident_str.upper(), start_line, start_col)
        
        return Token(TokenType.IDENTIFIER, ident_str, start_line, start_col)

    def tokenize(self) -> List[Token]:
        self.tokens = []
        self.errors = []
        
        while self.current_char() is not None:
            self.skip_whitespace_and_comments()
            ch = self.current_char()
            if ch is None:
                break

            start_line = self.line
            start_col = self.column

            if ch.isdigit():
                self.tokens.append(self.read_number())
            elif ch.isalpha() or ch == '_':
                self.tokens.append(self.read_identifier())
            elif ch == '{':
                self.advance()
                self.tokens.append(Token(TokenType.LBRACE, '{', start_line, start_col))
            elif ch == '}':
                self.advance()
                self.tokens.append(Token(TokenType.RBRACE, '}', start_line, start_col))
            elif ch == ';':
                self.advance()
                self.tokens.append(Token(TokenType.SEMICOLON, ';', start_line, start_col))
            else:
                # Illegal character
                bad_char = self.advance()
                err = f"Illegal character '{bad_char}' at Line {start_line}, Column {start_col}"
                self.errors.append(err)
                self.tokens.append(Token(TokenType.ILLEGAL, bad_char, start_line, start_col))

        self.tokens.append(Token(TokenType.EOF, "", self.line, self.column))
        return self.tokens
