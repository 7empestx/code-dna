"""
Structural feature extraction from ASTs.

Analyzes the shape and structure of code: node distributions,
nesting depths, function/class sizes, etc.
"""

from dataclasses import dataclass, field
from collections import Counter
from typing import Optional
import statistics

from codedna.parsers.base import ParsedCode, ASTNode


@dataclass
class StructuralFeatures:
    """
    Structural features extracted from code.

    These features describe the "shape" of the code without
    considering semantics.
    """

    # Node statistics
    total_nodes: int = 0
    node_type_counts: dict[str, int] = field(default_factory=dict)
    node_type_distribution: dict[str, float] = field(default_factory=dict)

    # Depth statistics
    max_depth: int = 0
    avg_depth: float = 0.0
    depth_distribution: dict[int, int] = field(default_factory=dict)

    # Function statistics
    function_count: int = 0
    avg_function_lines: float = 0.0
    max_function_lines: int = 0
    min_function_lines: int = 0
    function_line_stddev: float = 0.0

    # Class statistics
    class_count: int = 0
    avg_class_lines: float = 0.0
    avg_methods_per_class: float = 0.0

    # Nesting statistics
    max_nesting_depth: int = 0
    avg_nesting_depth: float = 0.0
    deeply_nested_count: int = 0  # Nodes nested > 4 levels

    # Block statistics
    if_count: int = 0
    loop_count: int = 0
    try_count: int = 0
    comprehension_count: int = 0

    # Import statistics
    import_count: int = 0
    from_import_count: int = 0

    # Line statistics
    total_lines: int = 0
    code_lines: int = 0  # Non-empty, non-comment
    blank_lines: int = 0
    comment_lines: int = 0

    def to_vector(self) -> list[float]:
        """Convert to a numeric feature vector for ML."""
        return [
            float(self.total_nodes),
            float(self.max_depth),
            self.avg_depth,
            float(self.function_count),
            self.avg_function_lines,
            float(self.max_function_lines),
            self.function_line_stddev,
            float(self.class_count),
            self.avg_class_lines,
            self.avg_methods_per_class,
            float(self.max_nesting_depth),
            self.avg_nesting_depth,
            float(self.deeply_nested_count),
            float(self.if_count),
            float(self.loop_count),
            float(self.try_count),
            float(self.comprehension_count),
            float(self.import_count + self.from_import_count),
            float(self.total_lines),
            float(self.code_lines),
            float(self.comment_lines),
            self.comment_lines / max(self.code_lines, 1),  # Comment ratio
        ]

    @property
    def vector_labels(self) -> list[str]:
        """Labels for the feature vector components."""
        return [
            "total_nodes",
            "max_depth",
            "avg_depth",
            "function_count",
            "avg_function_lines",
            "max_function_lines",
            "function_line_stddev",
            "class_count",
            "avg_class_lines",
            "avg_methods_per_class",
            "max_nesting_depth",
            "avg_nesting_depth",
            "deeply_nested_count",
            "if_count",
            "loop_count",
            "try_count",
            "comprehension_count",
            "import_count",
            "total_lines",
            "code_lines",
            "comment_lines",
            "comment_ratio",
        ]


class StructuralExtractor:
    """
    Extracts structural features from parsed code.
    """

    # Node types that represent control flow nesting
    NESTING_TYPES = {
        "if_statement",
        "for_statement",
        "while_statement",
        "try_statement",
        "with_statement",
        "match_statement",
        "case_clause",
        "function_definition",
        "async_function_definition",
        "class_definition",
        "lambda",
    }

    # Node types for functions
    FUNCTION_TYPES = {"function_definition", "async_function_definition"}

    # Node types for classes
    CLASS_TYPES = {"class_definition"}

    # Node types for loops
    LOOP_TYPES = {"for_statement", "while_statement"}

    # Node types for comprehensions
    COMPREHENSION_TYPES = {
        "list_comprehension",
        "dictionary_comprehension",
        "set_comprehension",
        "generator_expression",
    }

    def extract(self, parsed: ParsedCode) -> StructuralFeatures:
        """
        Extract structural features from parsed code.

        Args:
            parsed: ParsedCode object from a parser

        Returns:
            StructuralFeatures containing extracted metrics
        """
        features = StructuralFeatures()

        # Collect all nodes
        all_nodes = list(parsed.root.walk())
        features.total_nodes = len(all_nodes)

        # Node type statistics
        type_counter = Counter(node.type for node in all_nodes)
        features.node_type_counts = dict(type_counter)
        features.node_type_distribution = {
            k: v / features.total_nodes for k, v in type_counter.items()
        }

        # Depth statistics
        depths = [node.depth for node in all_nodes]
        features.max_depth = max(depths) if depths else 0
        features.avg_depth = statistics.mean(depths) if depths else 0.0
        features.depth_distribution = dict(Counter(depths))

        # Function analysis
        functions = [n for n in all_nodes if n.type in self.FUNCTION_TYPES]
        features.function_count = len(functions)
        if functions:
            func_lines = [f.line_count for f in functions]
            features.avg_function_lines = statistics.mean(func_lines)
            features.max_function_lines = max(func_lines)
            features.min_function_lines = min(func_lines)
            features.function_line_stddev = (
                statistics.stdev(func_lines) if len(func_lines) > 1 else 0.0
            )

        # Class analysis
        classes = [n for n in all_nodes if n.type in self.CLASS_TYPES]
        features.class_count = len(classes)
        if classes:
            class_lines = [c.line_count for c in classes]
            features.avg_class_lines = statistics.mean(class_lines)

            # Count methods per class
            methods_per_class = []
            for cls in classes:
                method_count = sum(
                    1 for n in cls.walk() if n.type in self.FUNCTION_TYPES and n.parent == cls
                )
                methods_per_class.append(method_count)
            features.avg_methods_per_class = (
                statistics.mean(methods_per_class) if methods_per_class else 0.0
            )

        # Nesting analysis
        nesting_depths = self._calculate_nesting_depths(parsed.root)
        if nesting_depths:
            features.max_nesting_depth = max(nesting_depths)
            features.avg_nesting_depth = statistics.mean(nesting_depths)
            features.deeply_nested_count = sum(1 for d in nesting_depths if d > 4)

        # Control flow counts
        features.if_count = type_counter.get("if_statement", 0)
        features.loop_count = sum(type_counter.get(t, 0) for t in self.LOOP_TYPES)
        features.try_count = type_counter.get("try_statement", 0)
        features.comprehension_count = sum(
            type_counter.get(t, 0) for t in self.COMPREHENSION_TYPES
        )

        # Import counts
        features.import_count = type_counter.get("import_statement", 0)
        features.from_import_count = type_counter.get("import_from_statement", 0)

        # Line statistics
        features.total_lines = parsed.line_count
        features.blank_lines = sum(1 for line in parsed.lines if not line.strip())
        features.comment_lines = type_counter.get("comment", 0)
        features.code_lines = features.total_lines - features.blank_lines

        return features

    def _calculate_nesting_depths(self, root: ASTNode) -> list[int]:
        """Calculate nesting depth for each statement in the code."""
        depths = []

        def walk(node: ASTNode, current_depth: int):
            if node.type in self.NESTING_TYPES:
                depths.append(current_depth)
                for child in node.children:
                    walk(child, current_depth + 1)
            else:
                for child in node.children:
                    walk(child, current_depth)

        walk(root, 0)
        return depths


def analyze_structure(source: str, language: str = "python") -> StructuralFeatures:
    """
    Convenience function to analyze structural features of source code.

    Args:
        source: Source code string
        language: Programming language (default: python)

    Returns:
        StructuralFeatures object
    """
    from codedna.parsers import get_parser

    parser = get_parser(language)
    parsed = parser.parse(source)
    extractor = StructuralExtractor()
    return extractor.extract(parsed)
