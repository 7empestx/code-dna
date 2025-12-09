"""
Python parser implementation using tree-sitter.
"""

from pathlib import Path
from typing import Optional

try:
    import tree_sitter_python as tspython
    from tree_sitter import Language, Parser, Node

    TREE_SITTER_AVAILABLE = True
except ImportError:
    TREE_SITTER_AVAILABLE = False

from codedna.parsers.base import BaseParser, ParsedCode, ASTNode


class PythonParser(BaseParser):
    """
    Python source code parser using tree-sitter.

    Provides fast, accurate parsing with full AST access.
    """

    def __init__(self):
        if not TREE_SITTER_AVAILABLE:
            raise ImportError(
                "tree-sitter and tree-sitter-python are required. "
                "Install with: pip install tree-sitter tree-sitter-python"
            )

        self._language = Language(tspython.language())
        self._parser = Parser(self._language)

    @property
    def language(self) -> str:
        return "python"

    @property
    def file_extensions(self) -> list[str]:
        return [".py", ".pyi"]

    def parse(self, source: str, file_path: Optional[Path] = None) -> ParsedCode:
        """Parse Python source code into an AST."""
        source_bytes = source.encode("utf-8")
        tree = self._parser.parse(source_bytes)

        errors = []
        root = self._convert_node(tree.root_node, source_bytes, errors)

        return ParsedCode(
            root=root,
            source=source,
            language=self.language,
            file_path=file_path,
            parse_errors=errors,
        )

    def _convert_node(
        self,
        node: "Node",
        source: bytes,
        errors: list[str],
        parent: Optional[ASTNode] = None,
    ) -> ASTNode:
        """Convert a tree-sitter node to our unified ASTNode format."""
        # Extract node text
        text = source[node.start_byte : node.end_byte].decode("utf-8")

        # Check for parse errors
        if node.type == "ERROR":
            errors.append(
                f"Parse error at line {node.start_point[0] + 1}: {text[:50]}"
            )

        # Create our AST node
        ast_node = ASTNode(
            type=node.type,
            text=text,
            start_line=node.start_point[0] + 1,  # Convert to 1-indexed
            end_line=node.end_point[0] + 1,
            start_col=node.start_point[1],
            end_col=node.end_point[1],
            parent=parent,
            metadata={
                "is_named": node.is_named,
                "child_count": node.child_count,
            },
        )

        # Recursively convert children
        for child in node.children:
            child_node = self._convert_node(child, source, errors, ast_node)
            ast_node.children.append(child_node)

        return ast_node


# Mapping of Python AST node types to semantic categories
PYTHON_NODE_CATEGORIES = {
    # Definitions
    "function_definition": "definition",
    "async_function_definition": "definition",
    "class_definition": "definition",
    "decorated_definition": "definition",

    # Statements
    "if_statement": "control_flow",
    "for_statement": "control_flow",
    "while_statement": "control_flow",
    "try_statement": "control_flow",
    "with_statement": "control_flow",
    "match_statement": "control_flow",

    # Expressions
    "call": "expression",
    "binary_operator": "expression",
    "comparison_operator": "expression",
    "boolean_operator": "expression",
    "unary_operator": "expression",
    "lambda": "expression",
    "conditional_expression": "expression",
    "list_comprehension": "expression",
    "dictionary_comprehension": "expression",
    "set_comprehension": "expression",
    "generator_expression": "expression",

    # Literals
    "string": "literal",
    "integer": "literal",
    "float": "literal",
    "true": "literal",
    "false": "literal",
    "none": "literal",

    # Names
    "identifier": "identifier",
    "attribute": "identifier",

    # Imports
    "import_statement": "import",
    "import_from_statement": "import",

    # Comments
    "comment": "comment",
}


def get_node_category(node_type: str) -> str:
    """Get the semantic category for a Python AST node type."""
    return PYTHON_NODE_CATEGORIES.get(node_type, "other")
