"""
Code fingerprinting - combining all features into a unified signature.

A fingerprint represents the "DNA" of code: a comprehensive vector
of features that characterizes its structure, style, and complexity.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
import json
import hashlib

import numpy as np

from codedna.parsers import get_parser, ParsedCode
from codedna.extractors.structural import StructuralExtractor, StructuralFeatures
from codedna.extractors.naming import NamingExtractor, NamingFeatures
from codedna.extractors.complexity import ComplexityExtractor, ComplexityFeatures
from codedna.extractors.style import StyleExtractor, StyleFeatures


@dataclass
class CodeFingerprint:
    """
    Complete fingerprint of a code file or snippet.

    Combines structural, naming, complexity, and style features into
    a unified representation that can be compared, clustered, and analyzed.
    """

    # Metadata
    file_path: Optional[str] = None
    language: str = "python"
    line_count: int = 0
    hash: str = ""  # SHA256 of source code

    # Feature components
    structural: Optional[StructuralFeatures] = None
    naming: Optional[NamingFeatures] = None
    complexity: Optional[ComplexityFeatures] = None
    style: Optional[StyleFeatures] = None

    # Cached vector
    _vector: Optional[np.ndarray] = field(default=None, repr=False)
    _normalized_vector: Optional[np.ndarray] = field(default=None, repr=False)

    @property
    def vector(self) -> np.ndarray:
        """
        Get the full feature vector combining all components.

        Returns a numpy array of all numeric features.
        """
        if self._vector is not None:
            return self._vector

        components = []

        if self.structural:
            components.extend(self.structural.to_vector())
        if self.naming:
            components.extend(self.naming.to_vector())
        if self.complexity:
            components.extend(self.complexity.to_vector())
        if self.style:
            components.extend(self.style.to_vector())

        self._vector = np.array(components, dtype=np.float64)
        return self._vector

    @property
    def normalized_vector(self) -> np.ndarray:
        """
        Get the L2-normalized feature vector.

        Useful for cosine similarity comparisons.
        """
        if self._normalized_vector is not None:
            return self._normalized_vector

        vec = self.vector
        norm = np.linalg.norm(vec)
        self._normalized_vector = vec / norm if norm > 0 else vec
        return self._normalized_vector

    @property
    def feature_labels(self) -> list[str]:
        """Get labels for all feature vector components."""
        labels = []

        if self.structural:
            labels.extend([f"structural.{l}" for l in self.structural.vector_labels])
        if self.naming:
            labels.extend([f"naming.{l}" for l in self.naming.vector_labels])
        if self.complexity:
            labels.extend([f"complexity.{l}" for l in self.complexity.vector_labels])
        if self.style:
            labels.extend([f"style.{l}" for l in self.style.vector_labels])

        return labels

    @property
    def feature_dict(self) -> dict[str, float]:
        """Get features as a labeled dictionary."""
        return dict(zip(self.feature_labels, self.vector.tolist()))

    def to_dict(self) -> dict:
        """Convert fingerprint to a serializable dictionary."""
        return {
            "file_path": self.file_path,
            "language": self.language,
            "line_count": self.line_count,
            "hash": self.hash,
            "features": self.feature_dict,
            "vector": self.vector.tolist(),
        }

    def to_json(self) -> str:
        """Serialize fingerprint to JSON."""
        return json.dumps(self.to_dict(), indent=2)

    @classmethod
    def from_dict(cls, data: dict) -> "CodeFingerprint":
        """Create fingerprint from a dictionary."""
        fp = cls(
            file_path=data.get("file_path"),
            language=data.get("language", "python"),
            line_count=data.get("line_count", 0),
            hash=data.get("hash", ""),
        )
        if "vector" in data:
            fp._vector = np.array(data["vector"], dtype=np.float64)
        return fp

    def summary(self) -> dict:
        """
        Get a high-level summary of the fingerprint.

        Returns key metrics in a human-readable format.
        """
        summary = {
            "file": self.file_path or "<unknown>",
            "language": self.language,
            "lines": self.line_count,
        }

        if self.structural:
            summary["structure"] = {
                "functions": self.structural.function_count,
                "classes": self.structural.class_count,
                "max_depth": self.structural.max_depth,
                "complexity_nodes": self.structural.if_count + self.structural.loop_count,
            }

        if self.naming:
            summary["naming"] = {
                "style": self.naming.dominant_style,
                "consistency": f"{self.naming.style_consistency:.1%}",
                "avg_length": f"{self.naming.avg_name_length:.1f}",
            }

        if self.complexity:
            summary["complexity"] = {
                "cyclomatic_avg": f"{self.complexity.avg_cyclomatic:.1f}",
                "cognitive_avg": f"{self.complexity.avg_cognitive:.1f}",
                "maintainability": f"{self.complexity.maintainability_index:.0f}/100",
                "grade": self.complexity.complexity_grade,
            }

        if self.style:
            summary["style"] = {
                "avg_line_length": f"{self.style.avg_line_length:.0f}",
                "uses_type_hints": self.style.uses_type_hints,
                "docstring_coverage": f"{self.style.function_docstring_ratio:.1%}",
            }

        return summary


class FingerprintGenerator:
    """
    Generates fingerprints from source code.
    """

    def __init__(self):
        self.structural_extractor = StructuralExtractor()
        self.naming_extractor = NamingExtractor()
        self.complexity_extractor = ComplexityExtractor()
        self.style_extractor = StyleExtractor()

    def generate(
        self,
        source: str,
        language: str = "python",
        file_path: Optional[str] = None,
    ) -> CodeFingerprint:
        """
        Generate a fingerprint from source code.

        Args:
            source: Source code string
            language: Programming language
            file_path: Optional file path for metadata

        Returns:
            CodeFingerprint containing all extracted features
        """
        # Parse the source code
        parser = get_parser(language)
        parsed = parser.parse(source, Path(file_path) if file_path else None)

        # Extract all feature types
        structural = self.structural_extractor.extract(parsed)
        naming = self.naming_extractor.extract(parsed)
        complexity = self.complexity_extractor.extract(parsed)
        style = self.style_extractor.extract(parsed)

        # Create fingerprint
        fingerprint = CodeFingerprint(
            file_path=file_path,
            language=language,
            line_count=parsed.line_count,
            hash=hashlib.sha256(source.encode()).hexdigest()[:16],
            structural=structural,
            naming=naming,
            complexity=complexity,
            style=style,
        )

        return fingerprint

    def generate_from_file(self, file_path: Path | str) -> CodeFingerprint:
        """
        Generate a fingerprint from a source file.

        Args:
            file_path: Path to the source file

        Returns:
            CodeFingerprint containing all extracted features
        """
        path = Path(file_path)
        source = path.read_text(encoding="utf-8")

        # Detect language from extension
        ext_to_lang = {
            ".py": "python",
            ".pyi": "python",
            ".js": "javascript",
            ".ts": "typescript",
            ".jsx": "javascript",
            ".tsx": "typescript",
        }
        language = ext_to_lang.get(path.suffix.lower(), "python")

        return self.generate(source, language, str(path))


# Convenience functions

_generator: Optional[FingerprintGenerator] = None


def _get_generator() -> FingerprintGenerator:
    """Get or create the singleton generator."""
    global _generator
    if _generator is None:
        _generator = FingerprintGenerator()
    return _generator


def analyze_code(
    source: str,
    language: str = "python",
    file_path: Optional[str] = None,
) -> CodeFingerprint:
    """
    Analyze source code and generate a fingerprint.

    Args:
        source: Source code string
        language: Programming language (default: python)
        file_path: Optional file path for metadata

    Returns:
        CodeFingerprint with all extracted features
    """
    return _get_generator().generate(source, language, file_path)


def analyze_file(file_path: Path | str) -> CodeFingerprint:
    """
    Analyze a source file and generate a fingerprint.

    Args:
        file_path: Path to the source file

    Returns:
        CodeFingerprint with all extracted features
    """
    return _get_generator().generate_from_file(file_path)
