"""
Parse Tree Visualization

Demonstrates how LL and LR parsers construct parse trees differently.
LL builds top-down, LR builds bottom-up.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Union
from enum import Enum, auto


# ============== AST Node Types ==============

@dataclass
class Node:
    """Base class for AST nodes."""
    pass


@dataclass
class NumNode(Node):
    """Numeric literal."""
    value: int

    def __str__(self):
        return str(self.value)


@dataclass
class BinOpNode(Node):
    """Binary operation (+ or *)."""
    op: str
    left: Node
    right: Node

    def __str__(self):
        return f"({self.left} {self.op} {self.right})"


# ============== Tree Printer ==============

def print_tree(node: Node, prefix: str = "", is_last: bool = True) -> str:
    """Print AST in a tree format."""
    lines = []
    connector = "└── " if is_last else "├── "

    if isinstance(node, NumNode):
        lines.append(f"{prefix}{connector}{node.value}")
    elif isinstance(node, BinOpNode):
        lines.append(f"{prefix}{connector}{node.op}")
        new_prefix = prefix + ("    " if is_last else "│   ")
        lines.append(print_tree(node.left, new_prefix, False))
        lines.append(print_tree(node.right, new_prefix, True))

    return "\n".join(lines)


# ============== Tokenizer ==============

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


def tokenize(text: str) -> List[Token]:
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


# ============== LL Parser with AST ==============

class LLParserAST:
    """
    LL(1) parser that builds an AST top-down.

    Grammar (right-recursive for LL):
        E  → T E'
        E' → + T E' | ε
        T  → F T'
        T' → * F T' | ε
        F  → ( E ) | num
    """

    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0
        self.steps = []

    def current(self) -> Token:
        return self.tokens[self.pos]

    def consume(self, expected: TokenType) -> Token:
        token = self.current()
        if token.type != expected:
            raise SyntaxError(f"Expected {expected}, got {token.type}")
        self.pos += 1
        return token

    def parse(self) -> Node:
        self.steps.append("LL: Start at root, expand downward")
        result = self.parse_E()
        self.consume(TokenType.EOF)
        return result

    def parse_E(self) -> Node:
        self.steps.append("  E → T E'")
        node = self.parse_T()
        return self.parse_E_prime(node)

    def parse_E_prime(self, left: Node) -> Node:
        if self.current().type == TokenType.PLUS:
            self.steps.append("  E' → + T E' (saw '+', build addition)")
            self.consume(TokenType.PLUS)
            right = self.parse_T()
            node = BinOpNode('+', left, right)
            return self.parse_E_prime(node)
        else:
            self.steps.append("  E' → ε")
            return left

    def parse_T(self) -> Node:
        self.steps.append("  T → F T'")
        node = self.parse_F()
        return self.parse_T_prime(node)

    def parse_T_prime(self, left: Node) -> Node:
        if self.current().type == TokenType.STAR:
            self.steps.append("  T' → * F T' (saw '*', build multiplication)")
            self.consume(TokenType.STAR)
            right = self.parse_F()
            node = BinOpNode('*', left, right)
            return self.parse_T_prime(node)
        else:
            self.steps.append("  T' → ε")
            return left

    def parse_F(self) -> Node:
        if self.current().type == TokenType.LPAREN:
            self.steps.append("  F → ( E )")
            self.consume(TokenType.LPAREN)
            node = self.parse_E()
            self.consume(TokenType.RPAREN)
            return node
        elif self.current().type == TokenType.NUM:
            token = self.consume(TokenType.NUM)
            self.steps.append(f"  F → {token.value} (leaf node)")
            return NumNode(int(token.value))
        else:
            raise SyntaxError(f"Unexpected token: {self.current()}")


# ============== LR Parser with AST ==============

class LRParserAST:
    """
    LR parser that builds an AST bottom-up.

    Grammar (left-recursive, natural for LR):
        E → E + T | T
        T → T * F | F
        F → ( E ) | num
    """

    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0
        self.stack: List[tuple] = []  # (symbol, node)
        self.steps = []

    def current(self) -> Token:
        return self.tokens[self.pos]

    def shift(self):
        token = self.current()
        if token.type == TokenType.NUM:
            self.stack.append(('NUM', token.value))
        else:
            self.stack.append((token.type.name, None))
        self.steps.append(f"  SHIFT {token.type.name}")
        self.pos += 1

    def can_reduce(self) -> Optional[str]:
        stack_syms = [s[0] for s in self.stack]
        lookahead = self.current().type

        if stack_syms[-1:] == ['NUM']:
            return 'F_num'
        if len(stack_syms) >= 3 and stack_syms[-3:] == ['LPAREN', 'E', 'RPAREN']:
            return 'F_paren'
        if len(stack_syms) >= 3 and stack_syms[-3:] == ['T', 'STAR', 'F']:
            return 'T_mul'
        if stack_syms[-1:] == ['F']:
            return 'T_F'
        if len(stack_syms) >= 3 and stack_syms[-3:] == ['E', 'PLUS', 'T']:
            if lookahead != TokenType.STAR:
                return 'E_add'
        if stack_syms[-1:] == ['T']:
            if len(stack_syms) == 1 and lookahead in (TokenType.PLUS, TokenType.EOF):
                return 'E_T'
            if len(stack_syms) >= 2 and stack_syms[-2] == 'LPAREN' and lookahead in (TokenType.PLUS, TokenType.RPAREN):
                return 'E_T'
        return None

    def reduce(self, production: str):
        if production == 'F_num':
            val = self.stack.pop()[1]
            node = NumNode(int(val))
            self.stack.append(('F', node))
            self.steps.append(f"  REDUCE num → F (create leaf {val})")

        elif production == 'F_paren':
            self.stack.pop()  # )
            node = self.stack.pop()[1]  # E
            self.stack.pop()  # (
            self.stack.append(('F', node))
            self.steps.append("  REDUCE ( E ) → F")

        elif production == 'T_mul':
            f_node = self.stack.pop()[1]
            self.stack.pop()  # *
            t_node = self.stack.pop()[1]
            node = BinOpNode('*', t_node, f_node)
            self.stack.append(('T', node))
            self.steps.append(f"  REDUCE T * F → T (create * node)")

        elif production == 'T_F':
            f_node = self.stack.pop()[1]
            self.stack.append(('T', f_node))
            self.steps.append("  REDUCE F → T")

        elif production == 'E_add':
            t_node = self.stack.pop()[1]
            self.stack.pop()  # +
            e_node = self.stack.pop()[1]
            node = BinOpNode('+', e_node, t_node)
            self.stack.append(('E', node))
            self.steps.append(f"  REDUCE E + T → E (create + node)")

        elif production == 'E_T':
            t_node = self.stack.pop()[1]
            self.stack.append(('E', t_node))
            self.steps.append("  REDUCE T → E")

    def parse(self) -> Node:
        self.steps.append("LR: Start at leaves, reduce upward")

        while True:
            while (production := self.can_reduce()):
                self.reduce(production)

            if self.current().type == TokenType.EOF:
                if len(self.stack) == 1 and self.stack[0][0] == 'E':
                    self.steps.append("  ACCEPT")
                    return self.stack[0][1]
                raise SyntaxError("Unexpected end of input")

            self.shift()


# ============== Derivation Sequences ==============

def show_ll_derivation(expr: str):
    """Show leftmost derivation (what LL parsers do)."""
    print(f"\nLeftmost Derivation for: {expr}")
    print("=" * 50)
    print("""
    E
    ⇒ T E'                    (E → T E')
    ⇒ F T' E'                 (T → F T')
    ⇒ 2 T' E'                 (F → 2)
    ⇒ 2 E'                    (T' → ε)
    ⇒ 2 + T E'                (E' → + T E')
    ⇒ 2 + F T' E'             (T → F T')
    ⇒ 2 + 3 T' E'             (F → 3)
    ⇒ 2 + 3 * F T' E'         (T' → * F T')
    ⇒ 2 + 3 * 4 T' E'         (F → 4)
    ⇒ 2 + 3 * 4 E'            (T' → ε)
    ⇒ 2 + 3 * 4               (E' → ε)

    Always expand LEFTMOST non-terminal first.
    """)


def show_lr_derivation(expr: str):
    """Show rightmost derivation in reverse (what LR parsers do)."""
    print(f"\nRightmost Derivation (reversed) for: {expr}")
    print("=" * 50)
    print("""
    2 + 3 * 4
    ⇐ F + 3 * 4               (F → 2)
    ⇐ T + 3 * 4               (T → F)
    ⇐ E + 3 * 4               (E → T)
    ⇐ E + F * 4               (F → 3)
    ⇐ E + T * 4               (T → F)
    ⇐ E + T * F               (F → 4)
    ⇐ E + T                   (T → T * F)
    ⇐ E                       (E → E + T)

    LR parsers discover this derivation in REVERSE order
    (bottom-up), reducing rightmost handles first.
    """)


# ============== Demo ==============

def demonstrate(expr: str):
    print("\n" + "=" * 60)
    print(f"Expression: {expr}")
    print("=" * 60)

    tokens = tokenize(expr)

    # LL Parser
    print("\n--- LL Parser (Top-Down AST Construction) ---")
    ll_parser = LLParserAST(tokens.copy())
    ll_ast = ll_parser.parse()
    for step in ll_parser.steps:
        print(step)
    print(f"\nAST: {ll_ast}")
    print("\nTree structure:")
    print(print_tree(ll_ast))

    # LR Parser
    print("\n--- LR Parser (Bottom-Up AST Construction) ---")
    lr_parser = LRParserAST(tokens.copy())
    lr_ast = lr_parser.parse()
    for step in lr_parser.steps:
        print(step)
    print(f"\nAST: {lr_ast}")
    print("\nTree structure:")
    print(print_tree(lr_ast))


if __name__ == "__main__":
    print("""
╔═══════════════════════════════════════════════════════════════╗
║              PARSE TREE CONSTRUCTION DEMO                     ║
║                                                               ║
║  Shows how LL and LR parsers build the same AST differently   ║
╚═══════════════════════════════════════════════════════════════╝
""")

    demonstrate("2 + 3 * 4")

    show_ll_derivation("2 + 3 * 4")
    show_lr_derivation("2 + 3 * 4")

    demonstrate("(1 + 2) * 3")
