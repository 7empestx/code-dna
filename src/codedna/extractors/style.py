"""
Code style pattern extraction.

Analyzes stylistic preferences: line lengths, whitespace usage,
import organization, expression patterns, etc.
"""

from dataclasses import dataclass, field
from collections import Counter
from typing import Optional
import re
import statistics

from codedna.parsers.base import ParsedCode, ASTNode


@dataclass
class StyleFeatures:
    """
    Style features extracted from code.
    """

    # Line length statistics
    avg_line_length: float = 0.0
    max_line_length: int = 0
    lines_over_80: int = 0
    lines_over_100: int = 0
    lines_over_120: int = 0
    line_length_stddev: float = 0.0

    # Whitespace patterns
    uses_tabs: bool = False
    indent_size: int = 4  # Detected indent size
    trailing_whitespace_count: int = 0
    blank_line_ratio: float = 0.0
    avg_blank_lines_between_functions: float = 0.0

    # Import style
    import_style: str = "mixed"  # "grouped", "alphabetical", "mixed"
    relative_imports: int = 0
    absolute_imports: int = 0
    star_imports: int = 0
    import_from_future: bool = False

    # Expression preferences
    uses_walrus_operator: bool = False
    uses_fstrings: bool = False
    uses_format_method: bool = False
    uses_percent_format: bool = False
    prefers_single_quotes: bool = True
    uses_type_hints: bool = False
    type_hint_coverage: float = 0.0

    # Structural style
    uses_trailing_comma: bool = False
    uses_comprehensions: bool = False
    comprehension_vs_loop_ratio: float = 0.0
    uses_ternary: bool = False
    uses_lambda: bool = False

    # Documentation style
    has_module_docstring: bool = False
    docstring_style: str = "none"  # "google", "numpy", "sphinx", "none"
    function_docstring_ratio: float = 0.0

    # Error handling style
    bare_except_count: int = 0
    specific_except_count: int = 0
    uses_finally: bool = False
    uses_else_with_try: bool = False

    def to_vector(self) -> list[float]:
        """Convert to a numeric feature vector for ML."""
        return [
            self.avg_line_length,
            float(self.max_line_length),
            float(self.lines_over_80),
            float(self.lines_over_100),
            self.line_length_stddev,
            1.0 if self.uses_tabs else 0.0,
            float(self.indent_size),
            self.blank_line_ratio,
            float(self.relative_imports),
            float(self.absolute_imports),
            float(self.star_imports),
            1.0 if self.uses_fstrings else 0.0,
            1.0 if self.uses_type_hints else 0.0,
            self.type_hint_coverage,
            1.0 if self.uses_comprehensions else 0.0,
            self.comprehension_vs_loop_ratio,
            1.0 if self.uses_ternary else 0.0,
            1.0 if self.uses_lambda else 0.0,
            1.0 if self.has_module_docstring else 0.0,
            self.function_docstring_ratio,
            float(self.bare_except_count),
            float(self.specific_except_count),
        ]

    @property
    def vector_labels(self) -> list[str]:
        """Labels for the feature vector components."""
        return [
            "avg_line_length",
            "max_line_length",
            "lines_over_80",
            "lines_over_100",
            "line_length_stddev",
            "uses_tabs",
            "indent_size",
            "blank_line_ratio",
            "relative_imports",
            "absolute_imports",
            "star_imports",
            "uses_fstrings",
            "uses_type_hints",
            "type_hint_coverage",
            "uses_comprehensions",
            "comprehension_vs_loop_ratio",
            "uses_ternary",
            "uses_lambda",
            "has_module_docstring",
            "function_docstring_ratio",
            "bare_except_count",
            "specific_except_count",
        ]


class StyleExtractor:
    """
    Extracts code style features from parsed code.
    """

    def extract(self, parsed: ParsedCode) -> StyleFeatures:
        """
        Extract style features from parsed code.

        Args:
            parsed: ParsedCode object from a parser

        Returns:
            StyleFeatures containing extracted metrics
        """
        features = StyleFeatures()

        # Line analysis
        self._analyze_lines(parsed, features)

        # Whitespace analysis
        self._analyze_whitespace(parsed, features)

        # Import analysis
        self._analyze_imports(parsed, features)

        # Expression style
        self._analyze_expressions(parsed, features)

        # Documentation style
        self._analyze_documentation(parsed, features)

        # Error handling
        self._analyze_error_handling(parsed, features)

        return features

    def _analyze_lines(self, parsed: ParsedCode, features: StyleFeatures) -> None:
        """Analyze line-related style features."""
        lines = parsed.lines

        if not lines:
            return

        lengths = [len(line) for line in lines]
        features.avg_line_length = statistics.mean(lengths)
        features.max_line_length = max(lengths)
        features.line_length_stddev = statistics.stdev(lengths) if len(lengths) > 1 else 0.0

        features.lines_over_80 = sum(1 for l in lengths if l > 80)
        features.lines_over_100 = sum(1 for l in lengths if l > 100)
        features.lines_over_120 = sum(1 for l in lengths if l > 120)

    def _analyze_whitespace(self, parsed: ParsedCode, features: StyleFeatures) -> None:
        """Analyze whitespace patterns."""
        lines = parsed.lines

        if not lines:
            return

        # Tab vs spaces
        features.uses_tabs = any("\t" in line for line in lines)

        # Detect indent size
        indents = []
        for line in lines:
            stripped = line.lstrip()
            if stripped and not line.startswith("#"):
                indent = len(line) - len(stripped)
                if indent > 0:
                    indents.append(indent)

        if indents:
            # Find GCD of indents as likely indent size
            from math import gcd
            from functools import reduce

            indent_gcd = reduce(gcd, indents)
            if 2 <= indent_gcd <= 8:
                features.indent_size = indent_gcd

        # Trailing whitespace
        features.trailing_whitespace_count = sum(
            1 for line in lines if line != line.rstrip()
        )

        # Blank line ratio
        blank_count = sum(1 for line in lines if not line.strip())
        features.blank_line_ratio = blank_count / len(lines)

        # Blank lines between functions
        self._analyze_function_spacing(parsed, features)

    def _analyze_function_spacing(self, parsed: ParsedCode, features: StyleFeatures) -> None:
        """Analyze blank lines between functions."""
        functions = []
        for node in parsed.root.walk():
            if node.type in {"function_definition", "async_function_definition"}:
                functions.append(node)

        if len(functions) < 2:
            return

        # Sort by line number
        functions.sort(key=lambda f: f.start_line)

        gaps = []
        for i in range(1, len(functions)):
            prev_end = functions[i - 1].end_line
            curr_start = functions[i].start_line
            gap = curr_start - prev_end - 1
            if gap >= 0:
                gaps.append(gap)

        if gaps:
            features.avg_blank_lines_between_functions = statistics.mean(gaps)

    def _analyze_imports(self, parsed: ParsedCode, features: StyleFeatures) -> None:
        """Analyze import style."""
        for node in parsed.root.walk():
            if node.type == "import_statement":
                features.absolute_imports += 1

            elif node.type == "import_from_statement":
                text = node.text

                # Check for relative imports
                if text.startswith("from ."):
                    features.relative_imports += 1
                else:
                    features.absolute_imports += 1

                # Check for star imports
                if "import *" in text:
                    features.star_imports += 1

                # Check for __future__
                if "from __future__" in text:
                    features.import_from_future = True

    def _analyze_expressions(self, parsed: ParsedCode, features: StyleFeatures) -> None:
        """Analyze expression style preferences."""
        single_quotes = 0
        double_quotes = 0

        for node in parsed.root.walk():
            # String quote style
            if node.type == "string":
                text = node.text
                if text.startswith('"""') or text.startswith("'''"):
                    pass  # Docstring, skip
                elif text.startswith('"') or text.startswith('f"'):
                    double_quotes += 1
                elif text.startswith("'") or text.startswith("f'"):
                    single_quotes += 1

                # F-strings
                if text.startswith("f") or text.startswith("F"):
                    features.uses_fstrings = True

            # Walrus operator
            elif node.type == "named_expression":
                features.uses_walrus_operator = True

            # Comprehensions
            elif node.type in {
                "list_comprehension",
                "dictionary_comprehension",
                "set_comprehension",
                "generator_expression",
            }:
                features.uses_comprehensions = True

            # Ternary
            elif node.type == "conditional_expression":
                features.uses_ternary = True

            # Lambda
            elif node.type == "lambda":
                features.uses_lambda = True

            # Type hints
            elif node.type in {"type", "type_annotation"}:
                features.uses_type_hints = True

            # .format() method
            elif node.type == "call":
                attr = node.find_first("attribute")
                if attr and attr.text.endswith(".format"):
                    features.uses_format_method = True

        features.prefers_single_quotes = single_quotes >= double_quotes

        # Calculate comprehension vs loop ratio
        comprehension_count = sum(
            1 for n in parsed.root.walk()
            if n.type in {
                "list_comprehension",
                "dictionary_comprehension",
                "set_comprehension",
                "generator_expression",
            }
        )
        loop_count = sum(
            1 for n in parsed.root.walk()
            if n.type in {"for_statement", "while_statement"}
        )

        if loop_count + comprehension_count > 0:
            features.comprehension_vs_loop_ratio = comprehension_count / (
                loop_count + comprehension_count
            )

        # Type hint coverage
        self._calculate_type_hint_coverage(parsed, features)

    def _calculate_type_hint_coverage(
        self, parsed: ParsedCode, features: StyleFeatures
    ) -> None:
        """Calculate percentage of functions with type hints."""
        functions_with_hints = 0
        total_functions = 0

        for node in parsed.root.walk():
            if node.type in {"function_definition", "async_function_definition"}:
                total_functions += 1
                # Check for return type hint or parameter hints
                has_hints = any(
                    child.type in {"type", "type_annotation"}
                    for child in node.walk()
                )
                if has_hints:
                    functions_with_hints += 1

        if total_functions > 0:
            features.type_hint_coverage = functions_with_hints / total_functions

    def _analyze_documentation(self, parsed: ParsedCode, features: StyleFeatures) -> None:
        """Analyze documentation style."""
        # Check for module docstring
        for node in parsed.root.children:
            if node.type == "expression_statement":
                string_node = node.find_first("string")
                if string_node and (
                    string_node.text.startswith('"""') or string_node.text.startswith("'''")
                ):
                    features.has_module_docstring = True
                    features.docstring_style = self._detect_docstring_style(string_node.text)
                    break
            elif node.type != "comment":
                break

        # Function docstring coverage
        functions_with_docstring = 0
        total_functions = 0

        for node in parsed.root.walk():
            if node.type in {"function_definition", "async_function_definition"}:
                total_functions += 1
                # Look for docstring as first statement in function body
                body = node.find_first("block")
                if body and body.children:
                    first_stmt = body.children[0]
                    if first_stmt.type == "expression_statement":
                        string_node = first_stmt.find_first("string")
                        if string_node and (
                            string_node.text.startswith('"""')
                            or string_node.text.startswith("'''")
                        ):
                            functions_with_docstring += 1

        if total_functions > 0:
            features.function_docstring_ratio = functions_with_docstring / total_functions

    def _detect_docstring_style(self, docstring: str) -> str:
        """Detect the docstring style (Google, NumPy, Sphinx, etc.)."""
        docstring_lower = docstring.lower()

        # Google style indicators
        if any(
            section in docstring_lower
            for section in ["args:", "returns:", "raises:", "yields:", "attributes:"]
        ):
            return "google"

        # NumPy style indicators
        if any(
            section in docstring_lower
            for section in ["parameters\n", "returns\n", "----------"]
        ):
            return "numpy"

        # Sphinx style indicators
        if any(
            indicator in docstring_lower
            for indicator in [":param ", ":type ", ":returns:", ":rtype:", ":raises:"]
        ):
            return "sphinx"

        return "simple"

    def _analyze_error_handling(self, parsed: ParsedCode, features: StyleFeatures) -> None:
        """Analyze error handling patterns."""
        for node in parsed.root.walk():
            if node.type == "except_clause":
                # Check if it's a bare except
                text = node.text
                if text.strip() == "except:" or text.strip().startswith("except:"):
                    features.bare_except_count += 1
                else:
                    features.specific_except_count += 1

            elif node.type == "finally_clause":
                features.uses_finally = True

            elif node.type == "else_clause":
                # Check if it's part of try-except-else
                if node.parent and node.parent.type == "try_statement":
                    features.uses_else_with_try = True


def analyze_style(source: str, language: str = "python") -> StyleFeatures:
    """
    Convenience function to analyze style features of source code.

    Args:
        source: Source code string
        language: Programming language (default: python)

    Returns:
        StyleFeatures object
    """
    from codedna.parsers import get_parser

    parser = get_parser(language)
    parsed = parser.parse(source)
    extractor = StyleExtractor()
    return extractor.extract(parsed)
