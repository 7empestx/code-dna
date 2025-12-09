"""
Parser registry for managing multiple language parsers.
"""

from pathlib import Path
from typing import Optional

from codedna.parsers.base import BaseParser


# Global parser registry
_PARSERS: dict[str, type[BaseParser]] = {}


def register_parser(parser_class: type[BaseParser]) -> type[BaseParser]:
    """Decorator to register a parser class."""
    # Instantiate to get language name
    try:
        instance = parser_class()
        _PARSERS[instance.language] = parser_class
    except ImportError:
        # Parser dependencies not available, skip registration
        pass
    return parser_class


def get_parser(language: str) -> BaseParser:
    """
    Get a parser instance for the specified language.

    Args:
        language: Language identifier (e.g., 'python', 'javascript')

    Returns:
        Parser instance for the language

    Raises:
        ValueError: If no parser is available for the language
    """
    if language not in _PARSERS:
        raise ValueError(
            f"No parser available for language: {language}. "
            f"Supported languages: {', '.join(supported_languages())}"
        )
    return _PARSERS[language]()


def get_parser_for_file(file_path: Path | str) -> Optional[BaseParser]:
    """
    Get an appropriate parser for a file based on its extension.

    Args:
        file_path: Path to the file

    Returns:
        Parser instance if one is available, None otherwise
    """
    path = Path(file_path)
    ext = path.suffix.lower()

    for parser_class in _PARSERS.values():
        try:
            parser = parser_class()
            if ext in parser.file_extensions:
                return parser
        except ImportError:
            continue

    return None


def supported_languages() -> list[str]:
    """Return list of languages with available parsers."""
    return list(_PARSERS.keys())


# Register built-in parsers
def _register_builtin_parsers():
    """Register all built-in parsers."""
    try:
        from codedna.parsers.python_parser import PythonParser
        register_parser(PythonParser)
    except ImportError:
        pass

    try:
        from codedna.parsers.javascript_parser import JavaScriptParser
        register_parser(JavaScriptParser)
    except ImportError:
        pass

    try:
        from codedna.parsers.javascript_parser import TypeScriptParser
        register_parser(TypeScriptParser)
    except ImportError:
        pass


_register_builtin_parsers()
