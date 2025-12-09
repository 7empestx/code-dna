"""
Code analysis and fingerprinting.

Combines extracted features into unified fingerprints and provides
comparison/similarity functionality.
"""

from codedna.analysis.fingerprint import CodeFingerprint, analyze_file, analyze_code
from codedna.analysis.similarity import (
    compare_fingerprints,
    find_similar,
    cluster_fingerprints,
)

__all__ = [
    "CodeFingerprint",
    "analyze_file",
    "analyze_code",
    "compare_fingerprints",
    "find_similar",
    "cluster_fingerprints",
]
