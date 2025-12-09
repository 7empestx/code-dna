"""
JavaScript/TypeScript parser implementation using tree-sitter.
"""

from pathlib import Path
from typing import Optional

try:
    import tree_sitter_javascript as tsjavascript
    from tree_sitter import Language, Parser, Node

    TREE_SITTER_JS_AVAILABLE = True
except ImportError:
    TREE_SITTER_JS_AVAILABLE = False

try:
    import tree_sitter_typescript as tstypescript
    TREE_SITTER_TS_AVAILABLE = True
except ImportError:
    TREE_SITTER_TS_AVAILABLE = False

from codedna.parsers.base import BaseParser, ParsedCode, ASTNode


class JavaScriptParser(BaseParser):
    """
    JavaScript source code parser using tree-sitter.
    """

    def __init__(self):
        if not TREE_SITTER_JS_AVAILABLE:
            raise ImportError(
                "tree-sitter-javascript is required. "
                "Install with: pip install tree-sitter-javascript"
            )

        self._language = Language(tsjavascript.language())
        self._parser = Parser(self._language)

    @property
    def language(self) -> str:
        return "javascript"

    @property
    def file_extensions(self) -> list[str]:
        return [".js", ".jsx", ".mjs", ".cjs"]

    def parse(self, source: str, file_path: Optional[Path] = None) -> ParsedCode:
        """Parse JavaScript source code into an AST."""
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
        text = source[node.start_byte : node.end_byte].decode("utf-8")

        if node.type == "ERROR":
            errors.append(
                f"Parse error at line {node.start_point[0] + 1}: {text[:50]}"
            )

        ast_node = ASTNode(
            type=node.type,
            text=text,
            start_line=node.start_point[0] + 1,
            end_line=node.end_point[0] + 1,
            start_col=node.start_point[1],
            end_col=node.end_point[1],
            parent=parent,
            metadata={
                "is_named": node.is_named,
                "child_count": node.child_count,
            },
        )

        for child in node.children:
            child_node = self._convert_node(child, source, errors, ast_node)
            ast_node.children.append(child_node)

        return ast_node


class TypeScriptParser(BaseParser):
    """
    TypeScript source code parser using tree-sitter.
    """

    def __init__(self):
        if not TREE_SITTER_TS_AVAILABLE:
            raise ImportError(
                "tree-sitter-typescript is required. "
                "Install with: pip install tree-sitter-typescript"
            )

        # TypeScript has separate grammars for .ts and .tsx
        self._language = Language(tstypescript.language_typescript())
        self._parser = Parser(self._language)

        self._tsx_language = Language(tstypescript.language_tsx())
        self._tsx_parser = Parser(self._tsx_language)

    @property
    def language(self) -> str:
        return "typescript"

    @property
    def file_extensions(self) -> list[str]:
        return [".ts", ".tsx", ".mts", ".cts"]

    def parse(self, source: str, file_path: Optional[Path] = None) -> ParsedCode:
        """Parse TypeScript source code into an AST."""
        source_bytes = source.encode("utf-8")

        # Use TSX parser for .tsx files
        if file_path and file_path.suffix.lower() == ".tsx":
            tree = self._tsx_parser.parse(source_bytes)
        else:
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
        text = source[node.start_byte : node.end_byte].decode("utf-8")

        if node.type == "ERROR":
            errors.append(
                f"Parse error at line {node.start_point[0] + 1}: {text[:50]}"
            )

        ast_node = ASTNode(
            type=node.type,
            text=text,
            start_line=node.start_point[0] + 1,
            end_line=node.end_point[0] + 1,
            start_col=node.start_point[1],
            end_col=node.end_point[1],
            parent=parent,
            metadata={
                "is_named": node.is_named,
                "child_count": node.child_count,
            },
        )

        for child in node.children:
            child_node = self._convert_node(child, source, errors, ast_node)
            ast_node.children.append(child_node)

        return ast_node


# JavaScript/TypeScript AST node type mappings
JS_NODE_CATEGORIES = {
    # Definitions
    "function_declaration": "definition",
    "function_expression": "definition",
    "arrow_function": "definition",
    "class_declaration": "definition",
    "class_expression": "definition",
    "method_definition": "definition",
    "generator_function_declaration": "definition",
    "async_function_declaration": "definition",

    # Statements
    "if_statement": "control_flow",
    "for_statement": "control_flow",
    "for_in_statement": "control_flow",
    "for_of_statement": "control_flow",
    "while_statement": "control_flow",
    "do_statement": "control_flow",
    "try_statement": "control_flow",
    "switch_statement": "control_flow",
    "with_statement": "control_flow",

    # Expressions
    "call_expression": "expression",
    "binary_expression": "expression",
    "unary_expression": "expression",
    "ternary_expression": "expression",
    "assignment_expression": "expression",
    "member_expression": "expression",
    "new_expression": "expression",
    "await_expression": "expression",
    "yield_expression": "expression",

    # Literals
    "string": "literal",
    "template_string": "literal",
    "number": "literal",
    "true": "literal",
    "false": "literal",
    "null": "literal",
    "undefined": "literal",
    "regex": "literal",

    # Names
    "identifier": "identifier",
    "property_identifier": "identifier",

    # Imports
    "import_statement": "import",
    "import_declaration": "import",
    "export_statement": "import",

    # Comments
    "comment": "comment",
    "block_comment": "comment",
    "line_comment": "comment",

    # TypeScript specific
    "type_annotation": "type",
    "interface_declaration": "definition",
    "type_alias_declaration": "definition",
    "enum_declaration": "definition",
}


def get_js_node_category(node_type: str) -> str:
    """Get the semantic category for a JavaScript/TypeScript AST node type."""
    return JS_NODE_CATEGORIES.get(node_type, "other")
