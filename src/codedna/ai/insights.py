"""
AI-powered code analysis insights using Claude.

Provides natural language explanations and recommendations
based on extracted code features.
"""

import os
from dataclasses import dataclass, field
from typing import Optional

from codedna.analysis.fingerprint import CodeFingerprint


@dataclass
class CodeInsights:
    """AI-generated insights about code."""

    summary: str = ""
    style_analysis: str = ""
    complexity_analysis: str = ""
    recommendations: list[str] = field(default_factory=list)
    patterns_detected: list[str] = field(default_factory=list)
    potential_issues: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "summary": self.summary,
            "style_analysis": self.style_analysis,
            "complexity_analysis": self.complexity_analysis,
            "recommendations": self.recommendations,
            "patterns_detected": self.patterns_detected,
            "potential_issues": self.potential_issues,
        }


ANALYSIS_PROMPT = """Analyze this code fingerprint and provide insights.

Code Metrics:
{metrics}

Source Code Sample (first 100 lines):
```{language}
{code_sample}
```

Provide a JSON response with:
1. "summary": A 2-3 sentence overview of the code's characteristics
2. "style_analysis": Analysis of coding style (naming, formatting, idioms)
3. "complexity_analysis": Analysis of code complexity and maintainability
4. "recommendations": List of 3-5 specific improvement suggestions
5. "patterns_detected": List of design patterns or coding patterns observed
6. "potential_issues": List of potential problems or code smells

Focus on actionable, specific observations based on the metrics."""


class InsightsGenerator:
    """
    Generates AI-powered insights using Claude.
    """

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the insights generator.

        Args:
            api_key: Anthropic API key. If not provided, reads from
                    ANTHROPIC_API_KEY environment variable.
        """
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        self._client = None

    @property
    def client(self):
        """Lazy-load the Anthropic client."""
        if self._client is None:
            if not self.api_key:
                raise ValueError(
                    "Anthropic API key required. Set ANTHROPIC_API_KEY environment "
                    "variable or pass api_key to InsightsGenerator."
                )
            try:
                import anthropic

                self._client = anthropic.Anthropic(api_key=self.api_key)
            except ImportError:
                raise ImportError(
                    "anthropic package required for AI insights. "
                    "Install with: pip install anthropic"
                )
        return self._client

    def generate(
        self,
        fingerprint: CodeFingerprint,
        source_code: Optional[str] = None,
        model: str = "claude-sonnet-4-20250514",
    ) -> CodeInsights:
        """
        Generate AI insights for a code fingerprint.

        Args:
            fingerprint: The code fingerprint to analyze
            source_code: Optional source code for deeper analysis
            model: Claude model to use

        Returns:
            CodeInsights object with AI-generated analysis
        """
        # Build metrics summary
        metrics = self._format_metrics(fingerprint)

        # Get code sample
        code_sample = ""
        if source_code:
            lines = source_code.splitlines()[:100]
            code_sample = "\n".join(lines)

        # Build prompt
        prompt = ANALYSIS_PROMPT.format(
            metrics=metrics,
            language=fingerprint.language,
            code_sample=code_sample or "(not provided)",
        )

        # Call Claude
        try:
            response = self.client.messages.create(
                model=model,
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}],
            )

            # Parse response
            return self._parse_response(response.content[0].text)

        except Exception as e:
            # Return basic insights on error
            return CodeInsights(
                summary=f"AI analysis unavailable: {e}",
                style_analysis=self._generate_basic_style_analysis(fingerprint),
                complexity_analysis=self._generate_basic_complexity_analysis(fingerprint),
                recommendations=["Enable AI insights by setting ANTHROPIC_API_KEY"],
            )

    def _format_metrics(self, fp: CodeFingerprint) -> str:
        """Format fingerprint metrics for the prompt."""
        lines = [f"Language: {fp.language}", f"Lines of Code: {fp.line_count}"]

        if fp.structural:
            lines.extend([
                "\nStructural Metrics:",
                f"  Functions: {fp.structural.function_count}",
                f"  Classes: {fp.structural.class_count}",
                f"  Max Depth: {fp.structural.max_depth}",
                f"  Avg Function Size: {fp.structural.avg_function_lines:.1f} lines",
                f"  If Statements: {fp.structural.if_count}",
                f"  Loops: {fp.structural.loop_count}",
                f"  Comprehensions: {fp.structural.comprehension_count}",
            ])

        if fp.naming:
            lines.extend([
                "\nNaming Metrics:",
                f"  Dominant Style: {fp.naming.dominant_style}",
                f"  Style Consistency: {fp.naming.style_consistency:.1%}",
                f"  Avg Name Length: {fp.naming.avg_name_length:.1f}",
                f"  Single-char Names: {fp.naming.single_char_names}",
                f"  Private Names: {fp.naming.private_names}",
            ])

        if fp.complexity:
            lines.extend([
                "\nComplexity Metrics:",
                f"  Avg Cyclomatic: {fp.complexity.avg_cyclomatic:.1f}",
                f"  Max Cyclomatic: {fp.complexity.max_cyclomatic}",
                f"  Avg Cognitive: {fp.complexity.avg_cognitive:.1f}",
                f"  Maintainability Index: {fp.complexity.maintainability_index:.0f}/100",
                f"  Grade: {fp.complexity.complexity_grade}",
                f"  High Complexity Functions: {fp.complexity.high_complexity_functions}",
            ])

        if fp.style:
            lines.extend([
                "\nStyle Metrics:",
                f"  Avg Line Length: {fp.style.avg_line_length:.0f}",
                f"  Lines > 80 chars: {fp.style.lines_over_80}",
                f"  Uses Type Hints: {fp.style.uses_type_hints}",
                f"  Type Hint Coverage: {fp.style.type_hint_coverage:.1%}",
                f"  Uses F-strings: {fp.style.uses_fstrings}",
                f"  Docstring Coverage: {fp.style.function_docstring_ratio:.1%}",
                f"  Bare Excepts: {fp.style.bare_except_count}",
            ])

        return "\n".join(lines)

    def _parse_response(self, text: str) -> CodeInsights:
        """Parse Claude's response into CodeInsights."""
        import json

        insights = CodeInsights()

        # Try to parse as JSON
        try:
            # Find JSON in response
            start = text.find("{")
            end = text.rfind("}") + 1
            if start != -1 and end > start:
                data = json.loads(text[start:end])
                insights.summary = data.get("summary", "")
                insights.style_analysis = data.get("style_analysis", "")
                insights.complexity_analysis = data.get("complexity_analysis", "")
                insights.recommendations = data.get("recommendations", [])
                insights.patterns_detected = data.get("patterns_detected", [])
                insights.potential_issues = data.get("potential_issues", [])
        except json.JSONDecodeError:
            # Fall back to using raw text
            insights.summary = text[:500]

        return insights

    def _generate_basic_style_analysis(self, fp: CodeFingerprint) -> str:
        """Generate basic style analysis without AI."""
        parts = []

        if fp.naming:
            parts.append(
                f"Code uses {fp.naming.dominant_style} naming convention "
                f"with {fp.naming.style_consistency:.0%} consistency."
            )

        if fp.style:
            if fp.style.uses_type_hints:
                parts.append(
                    f"Type hints present ({fp.style.type_hint_coverage:.0%} coverage)."
                )
            if fp.style.uses_fstrings:
                parts.append("Uses modern f-string formatting.")
            if fp.style.bare_except_count > 0:
                parts.append(
                    f"Warning: {fp.style.bare_except_count} bare except clauses found."
                )

        return " ".join(parts) if parts else "Style analysis not available."

    def _generate_basic_complexity_analysis(self, fp: CodeFingerprint) -> str:
        """Generate basic complexity analysis without AI."""
        if not fp.complexity:
            return "Complexity analysis not available."

        grade = fp.complexity.complexity_grade
        mi = fp.complexity.maintainability_index

        if grade == "A":
            assessment = "excellent"
        elif grade == "B":
            assessment = "good"
        elif grade == "C":
            assessment = "moderate"
        else:
            assessment = "concerning"

        return (
            f"Maintainability is {assessment} (grade {grade}, index {mi:.0f}/100). "
            f"Average cyclomatic complexity is {fp.complexity.avg_cyclomatic:.1f}. "
            f"{fp.complexity.high_complexity_functions} functions exceed complexity threshold."
        )


# Convenience functions

_generator: Optional[InsightsGenerator] = None


def _get_generator() -> InsightsGenerator:
    """Get or create the singleton generator."""
    global _generator
    if _generator is None:
        _generator = InsightsGenerator()
    return _generator


def generate_insights(
    fingerprint: CodeFingerprint,
    source_code: Optional[str] = None,
    api_key: Optional[str] = None,
) -> CodeInsights:
    """
    Generate AI insights for a code fingerprint.

    Args:
        fingerprint: The code fingerprint to analyze
        source_code: Optional source code for deeper analysis
        api_key: Optional Anthropic API key

    Returns:
        CodeInsights object with analysis
    """
    if api_key:
        generator = InsightsGenerator(api_key)
    else:
        generator = _get_generator()

    return generator.generate(fingerprint, source_code)
