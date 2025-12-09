"""
Multi-language parsing infrastructure.

Uses tree-sitter for production-grade parsing across multiple languages.
"""

from codedna.parsers.base import BaseParser, ParsedCode
from codedna.parsers.python_parser import PythonParser
from codedna.parsers.registry import get_parser, supported_languages

__all__ = [
    "BaseParser",
    "ParsedCode",
    "PythonParser",
    "get_parser",
    "supported_languages",
]
