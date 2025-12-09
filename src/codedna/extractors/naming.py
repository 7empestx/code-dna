"""
Naming convention analysis.

Extracts features related to how identifiers are named:
style (camelCase, snake_case), length, semantic patterns, etc.
"""

import re
from dataclasses import dataclass, field
from collections import Counter
from typing import Optional
import statistics

from codedna.parsers.base import ParsedCode, ASTNode


class NamingStyle:
    """Enumeration of common naming styles."""

    SNAKE_CASE = "snake_case"           # my_variable
    CAMEL_CASE = "camelCase"            # myVariable
    PASCAL_CASE = "PascalCase"          # MyVariable
    SCREAMING_SNAKE = "SCREAMING_SNAKE" # MY_CONSTANT
    KEBAB_CASE = "kebab-case"           # my-variable (rare in code)
    FLAT_CASE = "flatcase"              # myvariable
    UNKNOWN = "unknown"


# Regex patterns for detecting naming styles
NAMING_PATTERNS = {
    NamingStyle.SCREAMING_SNAKE: re.compile(r"^[A-Z][A-Z0-9]*(_[A-Z0-9]+)*$"),
    NamingStyle.SNAKE_CASE: re.compile(r"^[a-z][a-z0-9]*(_[a-z0-9]+)*$"),
    NamingStyle.PASCAL_CASE: re.compile(r"^[A-Z][a-z0-9]*([A-Z][a-z0-9]*)*$"),
    NamingStyle.CAMEL_CASE: re.compile(r"^[a-z][a-z0-9]*([A-Z][a-z0-9]*)+$"),
    NamingStyle.FLAT_CASE: re.compile(r"^[a-z][a-z0-9]*$"),
}


def detect_naming_style(name: str) -> str:
    """Detect the naming style of an identifier."""
    # Skip special names
    if name.startswith("_"):
        name = name.lstrip("_")
    if name.endswith("_"):
        name = name.rstrip("_")

    if not name:
        return NamingStyle.UNKNOWN

    for style, pattern in NAMING_PATTERNS.items():
        if pattern.match(name):
            return style

    return NamingStyle.UNKNOWN


def split_identifier(name: str) -> list[str]:
    """
    Split an identifier into its component words.

    Examples:
        "myVariableName" -> ["my", "variable", "name"]
        "my_variable_name" -> ["my", "variable", "name"]
        "HTTPResponse" -> ["HTTP", "Response"]
    """
    # Handle snake_case
    if "_" in name:
        return [part.lower() for part in name.split("_") if part]

    # Handle camelCase and PascalCase
    words = []
    current_word = []

    for i, char in enumerate(name):
        if char.isupper():
            # Check if this starts a new word
            if current_word and not current_word[-1].isupper():
                words.append("".join(current_word).lower())
                current_word = [char]
            # Check if this is end of acronym (e.g., HTTPResponse)
            elif (
                current_word
                and len(current_word) > 1
                and i + 1 < len(name)
                and name[i + 1].islower()
            ):
                words.append("".join(current_word[:-1]).lower())
                current_word = [current_word[-1], char]
            else:
                current_word.append(char)
        else:
            current_word.append(char)

    if current_word:
        words.append("".join(current_word).lower())

    return words


@dataclass
class NamingFeatures:
    """
    Naming convention features extracted from code.
    """

    # Style distribution
    style_counts: dict[str, int] = field(default_factory=dict)
    dominant_style: str = NamingStyle.UNKNOWN
    style_consistency: float = 0.0  # % of names following dominant style

    # Length statistics
    avg_name_length: float = 0.0
    max_name_length: int = 0
    min_name_length: int = 0
    name_length_stddev: float = 0.0

    # Word statistics
    avg_words_per_name: float = 0.0
    single_char_names: int = 0
    single_char_ratio: float = 0.0

    # Semantic patterns
    verb_prefixed_functions: int = 0  # get_, set_, is_, has_, etc.
    noun_classes: int = 0             # Class names that are nouns
    boolean_prefixed: int = 0         # is_, has_, can_, should_

    # Special naming
    private_names: int = 0            # _name
    dunder_names: int = 0             # __name__
    constant_names: int = 0           # ALL_CAPS

    # Common word frequencies
    common_prefixes: dict[str, int] = field(default_factory=dict)
    common_suffixes: dict[str, int] = field(default_factory=dict)

    # All collected names by category
    function_names: list[str] = field(default_factory=list)
    class_names: list[str] = field(default_factory=list)
    variable_names: list[str] = field(default_factory=list)
    parameter_names: list[str] = field(default_factory=list)

    def to_vector(self) -> list[float]:
        """Convert to a numeric feature vector for ML."""
        # Calculate style ratios
        total_names = sum(self.style_counts.values()) or 1

        return [
            self.style_counts.get(NamingStyle.SNAKE_CASE, 0) / total_names,
            self.style_counts.get(NamingStyle.CAMEL_CASE, 0) / total_names,
            self.style_counts.get(NamingStyle.PASCAL_CASE, 0) / total_names,
            self.style_counts.get(NamingStyle.SCREAMING_SNAKE, 0) / total_names,
            self.style_consistency,
            self.avg_name_length,
            float(self.max_name_length),
            self.name_length_stddev,
            self.avg_words_per_name,
            self.single_char_ratio,
            float(self.verb_prefixed_functions),
            float(self.boolean_prefixed),
            float(self.private_names),
            float(self.dunder_names),
            float(self.constant_names),
        ]

    @property
    def vector_labels(self) -> list[str]:
        """Labels for the feature vector components."""
        return [
            "snake_case_ratio",
            "camel_case_ratio",
            "pascal_case_ratio",
            "screaming_snake_ratio",
            "style_consistency",
            "avg_name_length",
            "max_name_length",
            "name_length_stddev",
            "avg_words_per_name",
            "single_char_ratio",
            "verb_prefixed_functions",
            "boolean_prefixed",
            "private_names",
            "dunder_names",
            "constant_names",
        ]


class NamingExtractor:
    """
    Extracts naming convention features from parsed code.
    """

    # Common verb prefixes for functions
    VERB_PREFIXES = {"get", "set", "is", "has", "can", "should", "will", "do", "make", "create",
                     "build", "parse", "load", "save", "read", "write", "find", "search",
                     "check", "validate", "process", "handle", "compute", "calculate", "update",
                     "delete", "remove", "add", "insert", "fetch", "send", "receive", "init"}

    # Boolean prefixes
    BOOLEAN_PREFIXES = {"is", "has", "can", "should", "will", "was", "were", "did", "does",
                        "have", "are", "allow", "enable", "disable", "show", "hide"}

    def extract(self, parsed: ParsedCode) -> NamingFeatures:
        """
        Extract naming features from parsed code.

        Args:
            parsed: ParsedCode object from a parser

        Returns:
            NamingFeatures containing extracted metrics
        """
        features = NamingFeatures()

        # Collect identifiers by category
        all_names = []

        for node in parsed.root.walk():
            if node.type == "function_definition" or node.type == "async_function_definition":
                name_node = node.find_first("identifier")
                if name_node:
                    features.function_names.append(name_node.text)
                    all_names.append(name_node.text)

            elif node.type == "class_definition":
                name_node = node.find_first("identifier")
                if name_node:
                    features.class_names.append(name_node.text)
                    all_names.append(name_node.text)

            elif node.type == "assignment":
                # Variable assignment
                for child in node.children:
                    if child.type == "identifier":
                        features.variable_names.append(child.text)
                        all_names.append(child.text)
                        break

            elif node.type == "parameter" or node.type == "typed_parameter":
                name_node = node.find_first("identifier")
                if name_node:
                    features.parameter_names.append(name_node.text)
                    all_names.append(name_node.text)

        if not all_names:
            return features

        # Style analysis
        style_counter = Counter(detect_naming_style(name) for name in all_names)
        features.style_counts = dict(style_counter)

        if style_counter:
            features.dominant_style = style_counter.most_common(1)[0][0]
            dominant_count = style_counter[features.dominant_style]
            features.style_consistency = dominant_count / len(all_names)

        # Length analysis
        lengths = [len(name) for name in all_names]
        features.avg_name_length = statistics.mean(lengths)
        features.max_name_length = max(lengths)
        features.min_name_length = min(lengths)
        features.name_length_stddev = statistics.stdev(lengths) if len(lengths) > 1 else 0.0

        # Word count analysis
        word_counts = [len(split_identifier(name)) for name in all_names]
        features.avg_words_per_name = statistics.mean(word_counts) if word_counts else 0.0

        # Single character names
        features.single_char_names = sum(1 for name in all_names if len(name) == 1)
        features.single_char_ratio = features.single_char_names / len(all_names)

        # Verb-prefixed functions
        for func_name in features.function_names:
            words = split_identifier(func_name)
            if words and words[0] in self.VERB_PREFIXES:
                features.verb_prefixed_functions += 1

        # Boolean-prefixed names
        for name in all_names:
            words = split_identifier(name)
            if words and words[0] in self.BOOLEAN_PREFIXES:
                features.boolean_prefixed += 1

        # Special naming patterns
        for name in all_names:
            if name.startswith("__") and name.endswith("__"):
                features.dunder_names += 1
            elif name.startswith("_"):
                features.private_names += 1

            if detect_naming_style(name) == NamingStyle.SCREAMING_SNAKE:
                features.constant_names += 1

        # Common prefixes/suffixes
        prefix_counter = Counter()
        suffix_counter = Counter()
        for name in all_names:
            words = split_identifier(name)
            if words:
                prefix_counter[words[0]] += 1
                suffix_counter[words[-1]] += 1

        features.common_prefixes = dict(prefix_counter.most_common(10))
        features.common_suffixes = dict(suffix_counter.most_common(10))

        return features


def analyze_naming(source: str, language: str = "python") -> NamingFeatures:
    """
    Convenience function to analyze naming conventions in source code.

    Args:
        source: Source code string
        language: Programming language (default: python)

    Returns:
        NamingFeatures object
    """
    from codedna.parsers import get_parser

    parser = get_parser(language)
    parsed = parser.parse(source)
    extractor = NamingExtractor()
    return extractor.extract(parsed)
