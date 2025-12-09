"""
Multi-language parsing infrastructure.

Uses tree-sitter for production-grade parsing across multiple languages.
"""

from codedna.parsers.base import BaseParser, ParsedCode, ASTNode
from codedna.parsers.python_parser import PythonParser
from codedna.parsers.registry import get_parser, get_parser_for_file, supported_languages

# Optional imports for JS/TS (may not have dependencies installed)
try:
    from codedna.parsers.javascript_parser import JavaScriptParser, TypeScriptParser
except ImportError:
    JavaScriptParser = None
    TypeScriptParser = None

__all__ = [
    "BaseParser",
    "ParsedCode",
    "ASTNode",
    "PythonParser",
    "JavaScriptParser",
    "TypeScriptParser",
    "get_parser",
    "get_parser_for_file",
    "supported_languages",
]
