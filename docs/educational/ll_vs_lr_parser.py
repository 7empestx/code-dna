"""
LL vs LR Parser Comparison

This demonstrates the fundamental differences between:
- LL Parser: Top-down, Left-to-right, Leftmost derivation
- LR Parser: Bottom-up, Left-to-right, Rightmost derivation (in reverse)

Grammar for simple arithmetic expressions:
  E -> E + T | T
  T -> T * F | F
  F -> ( E ) | num

Note: LL parsers can't handle left recursion directly, so we transform it.
"""

from dataclasses import dataclass
from typing import List, Optional
from enum import Enum, auto


# ============== Shared: Tokens ==============

class TokenType(Enum):
    NUM = auto()
    PLUS = auto()
    STAR = auto()
    LPAREN = auto()
    RPAREN = auto()
    EOF = auto()


@dataclass
class Token:
    type: TokenType
    value: Optional[str] = None

    def __repr__(self):
        if self.value:
            return f"{self.type.name}({self.value})"
        return self.type.name


def tokenize(text: str) -> List[Token]:
    """Simple lexer for arithmetic expressions."""
    tokens = []
    i = 0
    while i < len(text):
        if text[i].isspace():
            i += 1
        elif text[i].isdigit():
            j = i
            while j < len(text) and text[j].isdigit():
                j += 1
            tokens.append(Token(TokenType.NUM, text[i:j]))
            i = j
        elif text[i] == '+':
            tokens.append(Token(TokenType.PLUS))
            i += 1
        elif text[i] == '*':
            tokens.append(Token(TokenType.STAR))
            i += 1
        elif text[i] == '(':
            tokens.append(Token(TokenType.LPAREN))
            i += 1
        elif text[i] == ')':
            tokens.append(Token(TokenType.RPAREN))
            i += 1
        else:
            raise ValueError(f"Unknown character: {text[i]}")
    tokens.append(Token(TokenType.EOF))
    return tokens


# ============== LL(1) Parser ==============
"""
LL parsers use TOP-DOWN parsing with PREDICTIVE lookahead.
They build the parse tree from ROOT to LEAVES.

Key characteristic: Decisions made at START of production.

The grammar must be transformed to remove left recursion:

Original (left-recursive, can't use with LL):
  E -> E + T | T
  T -> T * F | F

Transformed (right-recursive, LL-compatible):
  E  -> T E'
  E' -> + T E' | ε
  T  -> F T'
  T' -> * F T' | ε
  F  -> ( E ) | num
"""


class LLParser:
    """
    Recursive descent LL(1) parser.

    Lookahead: Peeks at next token to decide which production to use.
    Direction: Top-down (starts from start symbol, expands to terminals).
    """

    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0
        self.trace = []

    def current(self) -> Token:
        return self.tokens[self.pos]

    def consume(self, expected: TokenType) -> Token:
        token = self.current()
        if token.type != expected:
            raise SyntaxError(f"Expected {expected}, got {token.type}")
        self.pos += 1
        return token

    def parse(self) -> int:
        self.trace.append("LL: Starting top-down parse from E")
        result = self.parse_E()
        self.consume(TokenType.EOF)
        return result

    def parse_E(self) -> int:
        """E -> T E'"""
        self.trace.append("  E -> T E'  (expanding E)")
        value = self.parse_T()
        return self.parse_E_prime(value)

    def parse_E_prime(self, left: int) -> int:
        """E' -> + T E' | ε"""
        # PREDICTIVE: Look at current token to decide
        if self.current().type == TokenType.PLUS:
            self.trace.append("  E' -> + T E'  (saw '+', choosing addition)")
            self.consume(TokenType.PLUS)
            right = self.parse_T()
            return self.parse_E_prime(left + right)
        else:
            self.trace.append("  E' -> ε  (no '+', choosing epsilon)")
            return left

    def parse_T(self) -> int:
        """T -> F T'"""
        self.trace.append("  T -> F T'  (expanding T)")
        value = self.parse_F()
        return self.parse_T_prime(value)

    def parse_T_prime(self, left: int) -> int:
        """T' -> * F T' | ε"""
        if self.current().type == TokenType.STAR:
            self.trace.append("  T' -> * F T'  (saw '*', choosing multiplication)")
            self.consume(TokenType.STAR)
            right = self.parse_F()
            return self.parse_T_prime(left * right)
        else:
            self.trace.append("  T' -> ε  (no '*', choosing epsilon)")
            return left

    def parse_F(self) -> int:
        """F -> ( E ) | num"""
        if self.current().type == TokenType.LPAREN:
            self.trace.append("  F -> ( E )  (saw '(', parsing subexpression)")
            self.consume(TokenType.LPAREN)
            value = self.parse_E()
            self.consume(TokenType.RPAREN)
            return value
        elif self.current().type == TokenType.NUM:
            token = self.consume(TokenType.NUM)
            self.trace.append(f"  F -> num  (matched number: {token.value})")
            return int(token.value)
        else:
            raise SyntaxError(f"Unexpected token: {self.current()}")


# ============== LR(0) Parser ==============
"""
LR parsers use BOTTOM-UP parsing with SHIFT-REDUCE.
They build the parse tree from LEAVES to ROOT.

Key characteristic: Decisions made AFTER seeing entire right-hand side.

Can handle left-recursive grammars directly:
  E -> E + T | T
  T -> T * F | F
  F -> ( E ) | num

Uses a state machine (DFA) built from grammar items.
"""


class LRParser:
    """
    Simplified LR parser using shift-reduce.

    Operations:
    - SHIFT: Push token onto stack, advance input
    - REDUCE: Pop RHS symbols, push LHS nonterminal

    Direction: Bottom-up (starts from terminals, reduces to start symbol).
    """

    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0
        self.stack = []  # Stack of (symbol, value) pairs
        self.trace = []

    def current(self) -> Token:
        return self.tokens[self.pos]

    def shift(self):
        """Push current token onto stack."""
        token = self.current()
        self.stack.append((token.type.name, token.value))
        self.trace.append(f"  SHIFT: {token} -> stack: {self._stack_str()}")
        self.pos += 1

    def _stack_str(self) -> str:
        return str([s[0] for s in self.stack])

    def can_reduce(self) -> Optional[str]:
        """Check if top of stack matches any production's RHS."""
        stack_syms = [s[0] for s in self.stack]
        lookahead = self.current().type

        # F -> num (always reduce numbers immediately)
        if stack_syms[-1:] == ['NUM']:
            return 'F_num'

        # F -> ( E )
        if len(stack_syms) >= 3 and stack_syms[-3:] == ['LPAREN', 'E', 'RPAREN']:
            return 'F_paren'

        # T -> T * F (high precedence, reduce when possible)
        if len(stack_syms) >= 3 and stack_syms[-3:] == ['T', 'STAR', 'F']:
            return 'T_mul'

        # T -> F
        # Reduce F to T:
        #   - When next is * (F will be left operand of multiplication)
        #   - When next is +, ), or EOF (F won't be multiplied)
        if stack_syms[-1:] == ['F']:
            return 'T_F'

        # E -> E + T (low precedence, only reduce when we won't see *)
        if len(stack_syms) >= 3 and stack_syms[-3:] == ['E', 'PLUS', 'T']:
            if lookahead != TokenType.STAR:  # Don't reduce if * coming (higher precedence)
                return 'E_add'

        # E -> T (only when T won't be part of E + T)
        if stack_syms[-1:] == ['T']:
            # Reduce T to E when:
            # - At start of expression and see + or EOF
            # - After ( and see + or )
            if len(stack_syms) == 1 and lookahead in (TokenType.PLUS, TokenType.EOF):
                return 'E_T'
            if len(stack_syms) >= 2 and stack_syms[-2] == 'LPAREN' and lookahead in (TokenType.PLUS, TokenType.RPAREN):
                return 'E_T'

        return None

    def reduce(self, production: str):
        """Apply a reduction based on the production."""
        if production == 'E_add':
            # E -> E + T
            t_val = self.stack.pop()[1]
            self.stack.pop()  # PLUS
            e_val = self.stack.pop()[1]
            result = e_val + t_val
            self.stack.append(('E', result))
            self.trace.append(f"  REDUCE: E + T -> E ({e_val} + {t_val} = {result})")

        elif production == 'T_mul':
            # T -> T * F
            f_val = self.stack.pop()[1]
            self.stack.pop()  # STAR
            t_val = self.stack.pop()[1]
            result = t_val * f_val
            self.stack.append(('T', result))
            self.trace.append(f"  REDUCE: T * F -> T ({t_val} * {f_val} = {result})")

        elif production == 'F_paren':
            # F -> ( E )
            self.stack.pop()  # RPAREN
            e_val = self.stack.pop()[1]
            self.stack.pop()  # LPAREN
            self.stack.append(('F', e_val))
            self.trace.append(f"  REDUCE: ( E ) -> F (value: {e_val})")

        elif production == 'E_T':
            # E -> T
            t_val = self.stack.pop()[1]
            self.stack.append(('E', t_val))
            self.trace.append(f"  REDUCE: T -> E (value: {t_val})")

        elif production == 'T_F':
            # T -> F
            f_val = self.stack.pop()[1]
            self.stack.append(('T', f_val))
            self.trace.append(f"  REDUCE: F -> T (value: {f_val})")

        elif production == 'F_num':
            # F -> num
            num_val = int(self.stack.pop()[1])
            self.stack.append(('F', num_val))
            self.trace.append(f"  REDUCE: num -> F (value: {num_val})")

    def parse(self) -> int:
        self.trace.append("LR: Starting bottom-up parse with shift-reduce")

        while True:
            # Try to reduce first
            while (production := self.can_reduce()):
                self.reduce(production)

            # Check if done
            if self.current().type == TokenType.EOF:
                if len(self.stack) == 1 and self.stack[0][0] == 'E':
                    self.trace.append(f"  ACCEPT: Final stack contains E")
                    return self.stack[0][1]
                else:
                    raise SyntaxError(f"Parse error: unexpected end, stack: {self.stack}")

            # Shift next token
            self.shift()


# ============== Demonstration ==============

def demonstrate(expression: str):
    print("=" * 60)
    print(f"Expression: {expression}")
    print("=" * 60)

    tokens = tokenize(expression)
    print(f"Tokens: {tokens[:-1]}")  # Exclude EOF for readability
    print()

    # LL Parser
    print("-" * 40)
    print("LL(1) PARSER (Top-Down, Predictive)")
    print("-" * 40)
    ll_parser = LLParser(tokens.copy())
    ll_result = ll_parser.parse()
    for line in ll_parser.trace:
        print(line)
    print(f"Result: {ll_result}")
    print()

    # LR Parser
    print("-" * 40)
    print("LR PARSER (Bottom-Up, Shift-Reduce)")
    print("-" * 40)
    lr_parser = LRParser(tokens.copy())
    lr_result = lr_parser.parse()
    for line in lr_parser.trace:
        print(line)
    print(f"Result: {lr_result}")
    print()


def print_comparison():
    print("""
╔══════════════════════════════════════════════════════════════════════════╗
║                    LL vs LR PARSER COMPARISON                            ║
╠══════════════════════════════════════════════════════════════════════════╣
║  Aspect          │  LL Parser              │  LR Parser                  ║
╠══════════════════════════════════════════════════════════════════════════╣
║  Direction       │  Top-down               │  Bottom-up                  ║
║  Tree Building   │  Root to leaves         │  Leaves to root             ║
║  Derivation      │  Leftmost               │  Rightmost (in reverse)     ║
║  Decision Point  │  Start of production    │  End of production          ║
║  Method          │  Predictive (lookahead) │  Shift-Reduce               ║
║  Left Recursion  │  Cannot handle directly │  Handles naturally          ║
║  Grammar Power   │  Less powerful          │  More powerful              ║
║  Implementation  │  Easier (recursive)     │  Harder (state machine)     ║
║  Error Messages  │  Generally better       │  Can be cryptic             ║
║  Tools           │  ANTLR, hand-written    │  Yacc, Bison, PLY           ║
╚══════════════════════════════════════════════════════════════════════════╝
""")


if __name__ == "__main__":
    print_comparison()

    # Simple expression
    demonstrate("2 + 3")

    # With multiplication (precedence)
    demonstrate("2 + 3 * 4")

    # With parentheses
    demonstrate("(2 + 3) * 4")
