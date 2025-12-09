"""
Base parser interface for language-agnostic code analysis.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Iterator, Optional, Any
from pathlib import Path


@dataclass
class ASTNode:
    """
    Unified AST node representation across all languages.

    Provides a common interface regardless of the underlying parser.
    """
    type: str                          # Node type (e.g., "function_definition", "class")
    text: str                          # Source text of the node
    start_line: int                    # 1-indexed line number
    end_line: int
    start_col: int
    end_col: int
    children: list["ASTNode"] = field(default_factory=list)
    parent: Optional["ASTNode"] = None
    metadata: dict = field(default_factory=dict)  # Language-specific extras

    @property
    def span(self) -> tuple[int, int]:
        """Return (start_line, end_line) tuple."""
        return (self.start_line, self.end_line)

    @property
    def line_count(self) -> int:
        """Number of lines this node spans."""
        return self.end_line - self.start_line + 1

    def walk(self) -> Iterator["ASTNode"]:
        """Depth-first traversal of this node and all descendants."""
        yield self
        for child in self.children:
            yield from child.walk()

    def find_all(self, node_type: str) -> Iterator["ASTNode"]:
        """Find all descendant nodes of a specific type."""
        for node in self.walk():
            if node.type == node_type:
                yield node

    def find_first(self, node_type: str) -> Optional["ASTNode"]:
        """Find first descendant node of a specific type."""
        for node in self.find_all(node_type):
            return node
        return None

    @property
    def depth(self) -> int:
        """Depth of this node from root."""
        d = 0
        current = self.parent
        while current:
            d += 1
            current = current.parent
        return d

    def __repr__(self):
        text_preview = self.text[:30] + "..." if len(self.text) > 30 else self.text
        text_preview = text_preview.replace("\n", "\\n")
        return f"ASTNode({self.type}, L{self.start_line}-{self.end_line}, {text_preview!r})"


@dataclass
class ParsedCode:
    """
    Result of parsing a source file.

    Contains the AST along with metadata about the parse.
    """
    root: ASTNode                      # Root of the AST
    source: str                        # Original source code
    language: str                      # Language identifier
    file_path: Optional[Path] = None   # Source file path if applicable
    parse_errors: list[str] = field(default_factory=list)

    @property
    def lines(self) -> list[str]:
        """Source code split into lines."""
        return self.source.splitlines()

    @property
    def line_count(self) -> int:
        """Total number of lines."""
        return len(self.lines)

    @property
    def is_valid(self) -> bool:
        """Whether parsing succeeded without errors."""
        return len(self.parse_errors) == 0

    def nodes_of_type(self, node_type: str) -> Iterator[ASTNode]:
        """Iterate over all nodes of a specific type."""
        return self.root.find_all(node_type)

    def get_node_at_line(self, line: int) -> Optional[ASTNode]:
        """Get the innermost node containing the given line."""
        candidates = []
        for node in self.root.walk():
            if node.start_line <= line <= node.end_line:
                candidates.append(node)
        # Return the deepest (most specific) node
        return max(candidates, key=lambda n: n.depth) if candidates else None


class BaseParser(ABC):
    """
    Abstract base class for language parsers.

    Each language implementation should subclass this and implement
    the required methods.
    """

    @property
    @abstractmethod
    def language(self) -> str:
        """Return the language identifier (e.g., 'python', 'javascript')."""
        pass

    @property
    @abstractmethod
    def file_extensions(self) -> list[str]:
        """Return list of file extensions this parser handles (e.g., ['.py'])."""
        pass

    @abstractmethod
    def parse(self, source: str, file_path: Optional[Path] = None) -> ParsedCode:
        """
        Parse source code and return a ParsedCode object.

        Args:
            source: The source code to parse
            file_path: Optional path to the source file

        Returns:
            ParsedCode object containing the AST and metadata
        """
        pass

    def parse_file(self, file_path: Path | str) -> ParsedCode:
        """
        Parse a file and return a ParsedCode object.

        Args:
            file_path: Path to the file to parse

        Returns:
            ParsedCode object containing the AST and metadata
        """
        path = Path(file_path)
        source = path.read_text(encoding="utf-8")
        return self.parse(source, path)

    def can_parse(self, file_path: Path | str) -> bool:
        """Check if this parser can handle the given file."""
        path = Path(file_path)
        return path.suffix.lower() in self.file_extensions
