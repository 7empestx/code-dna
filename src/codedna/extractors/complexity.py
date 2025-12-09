"""
Complexity metrics extraction.

Implements various complexity measures:
- Cyclomatic complexity
- Cognitive complexity
- Halstead metrics
- Maintainability index
"""

from dataclasses import dataclass, field
from typing import Optional
import math
import statistics

from codedna.parsers.base import ParsedCode, ASTNode


@dataclass
class FunctionComplexity:
    """Complexity metrics for a single function."""

    name: str
    start_line: int
    end_line: int
    line_count: int
    cyclomatic: int = 1
    cognitive: int = 0
    parameter_count: int = 0
    return_count: int = 0
    halstead_vocabulary: int = 0
    halstead_length: int = 0
    halstead_difficulty: float = 0.0
    halstead_effort: float = 0.0


@dataclass
class ComplexityFeatures:
    """
    Complexity features extracted from code.
    """

    # Cyclomatic complexity
    total_cyclomatic: int = 0
    avg_cyclomatic: float = 0.0
    max_cyclomatic: int = 0
    high_complexity_functions: int = 0  # cyclomatic > 10

    # Cognitive complexity
    total_cognitive: int = 0
    avg_cognitive: float = 0.0
    max_cognitive: int = 0

    # Halstead metrics
    total_operators: int = 0
    total_operands: int = 0
    unique_operators: int = 0
    unique_operands: int = 0
    halstead_vocabulary: int = 0
    halstead_length: int = 0
    halstead_volume: float = 0.0
    halstead_difficulty: float = 0.0
    halstead_effort: float = 0.0
    halstead_time: float = 0.0  # Estimated programming time (seconds)
    halstead_bugs: float = 0.0  # Estimated bugs

    # Maintainability Index (0-100, higher is better)
    maintainability_index: float = 0.0

    # Per-function breakdown
    function_complexities: list[FunctionComplexity] = field(default_factory=list)

    def to_vector(self) -> list[float]:
        """Convert to a numeric feature vector for ML."""
        return [
            float(self.total_cyclomatic),
            self.avg_cyclomatic,
            float(self.max_cyclomatic),
            float(self.high_complexity_functions),
            float(self.total_cognitive),
            self.avg_cognitive,
            float(self.max_cognitive),
            float(self.unique_operators),
            float(self.unique_operands),
            self.halstead_volume,
            self.halstead_difficulty,
            self.halstead_effort,
            self.halstead_bugs,
            self.maintainability_index,
        ]

    @property
    def vector_labels(self) -> list[str]:
        """Labels for the feature vector components."""
        return [
            "total_cyclomatic",
            "avg_cyclomatic",
            "max_cyclomatic",
            "high_complexity_functions",
            "total_cognitive",
            "avg_cognitive",
            "max_cognitive",
            "unique_operators",
            "unique_operands",
            "halstead_volume",
            "halstead_difficulty",
            "halstead_effort",
            "halstead_bugs",
            "maintainability_index",
        ]

    @property
    def complexity_grade(self) -> str:
        """Return a letter grade based on maintainability index."""
        if self.maintainability_index >= 80:
            return "A"
        elif self.maintainability_index >= 60:
            return "B"
        elif self.maintainability_index >= 40:
            return "C"
        elif self.maintainability_index >= 20:
            return "D"
        else:
            return "F"


class ComplexityExtractor:
    """
    Extracts complexity metrics from parsed code.
    """

    # Node types that increase cyclomatic complexity
    CYCLOMATIC_NODES = {
        "if_statement",
        "elif_clause",
        "for_statement",
        "while_statement",
        "except_clause",
        "with_statement",
        "assert_statement",
        "conditional_expression",  # ternary
        "and",  # boolean and
        "or",   # boolean or
        "list_comprehension",
        "dictionary_comprehension",
        "set_comprehension",
        "generator_expression",
    }

    # Node types that increase cognitive complexity with nesting
    COGNITIVE_NESTING_NODES = {
        "if_statement",
        "elif_clause",
        "else_clause",
        "for_statement",
        "while_statement",
        "try_statement",
        "except_clause",
        "with_statement",
        "match_statement",
        "case_clause",
        "lambda",
    }

    # Cognitive complexity increments (base increment)
    COGNITIVE_INCREMENTS = {
        "if_statement": 1,
        "elif_clause": 1,
        "else_clause": 1,
        "for_statement": 1,
        "while_statement": 1,
        "try_statement": 1,
        "except_clause": 1,
        "finally_clause": 1,
        "with_statement": 1,
        "conditional_expression": 1,
        "and": 1,
        "or": 1,
        "break_statement": 1,
        "continue_statement": 1,
        "raise_statement": 1,
        "lambda": 1,
        "list_comprehension": 1,
        "match_statement": 1,
        "case_clause": 1,
    }

    # Operators for Halstead metrics
    OPERATORS = {
        "+", "-", "*", "/", "//", "%", "**",
        "==", "!=", "<", ">", "<=", ">=",
        "and", "or", "not", "in", "is",
        "=", "+=", "-=", "*=", "/=", "//=", "%=", "**=",
        "&", "|", "^", "~", "<<", ">>",
        "&=", "|=", "^=", "<<=", ">>=",
        ".", "(", ")", "[", "]", "{", "}",
        ",", ":", ";",
        "if", "else", "elif", "for", "while", "try", "except", "finally",
        "with", "as", "def", "class", "return", "yield", "raise", "import",
        "from", "lambda", "pass", "break", "continue", "assert", "global",
        "nonlocal", "del", "match", "case",
    }

    def extract(self, parsed: ParsedCode) -> ComplexityFeatures:
        """
        Extract complexity features from parsed code.

        Args:
            parsed: ParsedCode object from a parser

        Returns:
            ComplexityFeatures containing extracted metrics
        """
        features = ComplexityFeatures()

        # Analyze each function
        function_nodes = []
        for node in parsed.root.walk():
            if node.type in {"function_definition", "async_function_definition"}:
                function_nodes.append(node)

        for func_node in function_nodes:
            func_complexity = self._analyze_function(func_node)
            features.function_complexities.append(func_complexity)

        # Aggregate function metrics
        if features.function_complexities:
            cyclomatic_values = [f.cyclomatic for f in features.function_complexities]
            cognitive_values = [f.cognitive for f in features.function_complexities]

            features.total_cyclomatic = sum(cyclomatic_values)
            features.avg_cyclomatic = statistics.mean(cyclomatic_values)
            features.max_cyclomatic = max(cyclomatic_values)
            features.high_complexity_functions = sum(1 for c in cyclomatic_values if c > 10)

            features.total_cognitive = sum(cognitive_values)
            features.avg_cognitive = statistics.mean(cognitive_values)
            features.max_cognitive = max(cognitive_values)

        # Calculate Halstead metrics for entire file
        operators, operands = self._collect_halstead_tokens(parsed.root)

        features.total_operators = len(operators)
        features.total_operands = len(operands)
        features.unique_operators = len(set(operators))
        features.unique_operands = len(set(operands))

        n1 = features.unique_operators  # Distinct operators
        n2 = features.unique_operands   # Distinct operands
        N1 = features.total_operators   # Total operators
        N2 = features.total_operands    # Total operands

        features.halstead_vocabulary = n1 + n2
        features.halstead_length = N1 + N2

        if features.halstead_vocabulary > 0:
            features.halstead_volume = features.halstead_length * math.log2(
                features.halstead_vocabulary
            )

        if n2 > 0 and N2 > 0:
            features.halstead_difficulty = (n1 / 2) * (N2 / n2)

        features.halstead_effort = features.halstead_volume * features.halstead_difficulty
        features.halstead_time = features.halstead_effort / 18  # Stroud number
        features.halstead_bugs = features.halstead_volume / 3000  # Estimated bugs

        # Calculate Maintainability Index
        features.maintainability_index = self._calculate_maintainability_index(
            halstead_volume=features.halstead_volume,
            cyclomatic=features.avg_cyclomatic if features.function_complexities else 1,
            loc=parsed.line_count,
            comment_ratio=self._get_comment_ratio(parsed),
        )

        return features

    def _analyze_function(self, func_node: ASTNode) -> FunctionComplexity:
        """Analyze complexity of a single function."""
        name_node = func_node.find_first("identifier")
        name = name_node.text if name_node else "<anonymous>"

        complexity = FunctionComplexity(
            name=name,
            start_line=func_node.start_line,
            end_line=func_node.end_line,
            line_count=func_node.line_count,
        )

        # Count parameters
        params_node = func_node.find_first("parameters")
        if params_node:
            complexity.parameter_count = sum(
                1 for n in params_node.walk()
                if n.type in {"identifier", "typed_parameter", "default_parameter"}
            )

        # Count return statements
        complexity.return_count = sum(
            1 for n in func_node.walk() if n.type == "return_statement"
        )

        # Calculate cyclomatic complexity
        complexity.cyclomatic = self._calculate_cyclomatic(func_node)

        # Calculate cognitive complexity
        complexity.cognitive = self._calculate_cognitive(func_node)

        return complexity

    def _calculate_cyclomatic(self, node: ASTNode) -> int:
        """
        Calculate cyclomatic complexity for a node.

        Cyclomatic complexity = E - N + 2P
        Simplified: 1 + number of decision points
        """
        complexity = 1  # Base complexity

        for child in node.walk():
            if child.type in self.CYCLOMATIC_NODES:
                complexity += 1

            # Boolean operators in conditions
            if child.type == "boolean_operator":
                op = child.text.split()[1] if len(child.text.split()) > 1 else ""
                if op in {"and", "or"}:
                    complexity += 1

        return complexity

    def _calculate_cognitive(self, node: ASTNode, nesting_level: int = 0) -> int:
        """
        Calculate cognitive complexity for a node.

        Cognitive complexity accounts for:
        1. Base increments for control structures
        2. Nesting increments (increases with depth)
        3. No increment for "else" after "if" (structural)
        """
        complexity = 0

        for child in node.children:
            if child.type in self.COGNITIVE_INCREMENTS:
                # Base increment
                base = self.COGNITIVE_INCREMENTS[child.type]

                # Nesting increment for structures that increase nesting
                if child.type in self.COGNITIVE_NESTING_NODES:
                    complexity += base + nesting_level
                    complexity += self._calculate_cognitive(child, nesting_level + 1)
                else:
                    complexity += base
                    complexity += self._calculate_cognitive(child, nesting_level)
            else:
                complexity += self._calculate_cognitive(child, nesting_level)

        return complexity

    def _collect_halstead_tokens(self, node: ASTNode) -> tuple[list[str], list[str]]:
        """Collect operators and operands for Halstead metrics."""
        operators = []
        operands = []

        for child in node.walk():
            text = child.text.strip()

            if child.type == "identifier":
                operands.append(text)
            elif child.type in {"integer", "float", "string", "true", "false", "none"}:
                operands.append(text)
            elif text in self.OPERATORS or child.type in {
                "binary_operator", "unary_operator", "comparison_operator",
                "boolean_operator", "assignment", "augmented_assignment",
            }:
                # Extract the operator symbol
                if child.type == "binary_operator":
                    for op_child in child.children:
                        if op_child.type not in {"identifier", "integer", "float", "call"}:
                            operators.append(op_child.text)
                elif text in self.OPERATORS:
                    operators.append(text)

        return operators, operands

    def _get_comment_ratio(self, parsed: ParsedCode) -> float:
        """Calculate the ratio of comment lines to total lines."""
        comment_count = sum(1 for n in parsed.root.walk() if n.type == "comment")
        return comment_count / max(parsed.line_count, 1)

    def _calculate_maintainability_index(
        self,
        halstead_volume: float,
        cyclomatic: float,
        loc: int,
        comment_ratio: float,
    ) -> float:
        """
        Calculate the Maintainability Index.

        Original formula (SEI):
        MI = 171 - 5.2 * ln(V) - 0.23 * G - 16.2 * ln(LOC) + 50 * sin(sqrt(2.4 * CM))

        Where:
        - V = Halstead Volume
        - G = Cyclomatic Complexity
        - LOC = Lines of Code
        - CM = Comment ratio

        Normalized to 0-100 scale.
        """
        if loc == 0 or halstead_volume == 0:
            return 100.0

        try:
            mi = (
                171
                - 5.2 * math.log(halstead_volume)
                - 0.23 * cyclomatic
                - 16.2 * math.log(loc)
                + 50 * math.sin(math.sqrt(2.4 * comment_ratio))
            )

            # Normalize to 0-100
            mi = max(0, min(100, mi * 100 / 171))
            return round(mi, 2)
        except ValueError:
            return 50.0  # Default for edge cases


def analyze_complexity(source: str, language: str = "python") -> ComplexityFeatures:
    """
    Convenience function to analyze complexity of source code.

    Args:
        source: Source code string
        language: Programming language (default: python)

    Returns:
        ComplexityFeatures object
    """
    from codedna.parsers import get_parser

    parser = get_parser(language)
    parsed = parser.parse(source)
    extractor = ComplexityExtractor()
    return extractor.extract(parsed)
