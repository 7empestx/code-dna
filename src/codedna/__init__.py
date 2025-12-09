"""
Code DNA - Programming Language Analysis Platform

Extract the genetic fingerprint of code by analyzing style patterns,
structural idioms, and complexity metrics.
"""

__version__ = "0.1.0"

from codedna.analysis.fingerprint import CodeFingerprint
from codedna.extractors.structural import StructuralExtractor
from codedna.extractors.naming import NamingExtractor
from codedna.extractors.complexity import ComplexityExtractor

__all__ = [
    "CodeFingerprint",
    "StructuralExtractor",
    "NamingExtractor",
    "ComplexityExtractor",
]
