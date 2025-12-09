# Code DNA

Extract the genetic fingerprint of code - analyze style patterns, structural idioms, and complexity metrics.

## Overview

Code DNA is a programming language analysis platform that extracts comprehensive "fingerprints" from source code. These fingerprints capture:

- **Structural patterns** - AST depth, function/class sizes, nesting patterns
- **Naming conventions** - camelCase vs snake_case, name lengths, semantic patterns
- **Complexity metrics** - Cyclomatic, cognitive complexity, maintainability index
- **Style preferences** - Line lengths, import style, type hints, docstrings

Use cases include code authorship analysis, style consistency checking, anomaly detection, and AI-powered code insights.

## Installation

```bash
# Clone the repository
git clone https://github.com/gstarkman/code-dna.git
cd code-dna

# Install in development mode
pip install -e ".[dev]"
```

### Dependencies

Core dependencies are installed automatically:
- `tree-sitter` - Fast incremental parsing
- `numpy` - Numerical operations
- `scikit-learn` - Clustering and ML
- `click` - CLI framework
- `rich` - Beautiful terminal output
- `anthropic` - AI insights (optional)

## Quick Start

### Command Line

```bash
# Analyze a single file
codedna analyze src/main.py

# Analyze a directory
codedna analyze ./src

# Compare two files
codedna compare file1.py file2.py

# Find anomalies in a codebase
codedna anomalies ./src --threshold 2.0

# Get AI-powered insights (requires ANTHROPIC_API_KEY)
codedna insights src/main.py
```

### Python API

```python
from codedna.analysis import analyze_file, analyze_code

# Analyze a file
fingerprint = analyze_file("src/main.py")

# Print summary
print(fingerprint.summary())

# Access specific metrics
print(f"Functions: {fingerprint.structural.function_count}")
print(f"Complexity: {fingerprint.complexity.avg_cyclomatic}")
print(f"Maintainability: {fingerprint.complexity.maintainability_index}")

# Compare fingerprints
from codedna.analysis.similarity import compare_fingerprints

fp1 = analyze_file("file1.py")
fp2 = analyze_file("file2.py")
result = compare_fingerprints(fp1, fp2)
print(f"Similarity: {result.cosine_similarity:.1%}")

# Find anomalies
from codedna.analysis.similarity import find_anomalies

fingerprints = [analyze_file(f) for f in Path(".").glob("**/*.py")]
anomalies = find_anomalies(fingerprints)
for fp, score in anomalies:
    print(f"{fp.file_path}: anomaly score {score:.2f}")
```

## Features

### Structural Analysis

```python
from codedna.extractors import StructuralExtractor

extractor = StructuralExtractor()
features = extractor.extract(parsed_code)

print(f"Total nodes: {features.total_nodes}")
print(f"Max depth: {features.max_depth}")
print(f"Function count: {features.function_count}")
print(f"Avg function lines: {features.avg_function_lines}")
```

### Naming Analysis

```python
from codedna.extractors import NamingExtractor

extractor = NamingExtractor()
features = extractor.extract(parsed_code)

print(f"Dominant style: {features.dominant_style}")
print(f"Consistency: {features.style_consistency:.1%}")
print(f"Avg name length: {features.avg_name_length}")
```

### Complexity Analysis

```python
from codedna.extractors import ComplexityExtractor

extractor = ComplexityExtractor()
features = extractor.extract(parsed_code)

print(f"Cyclomatic complexity: {features.avg_cyclomatic}")
print(f"Cognitive complexity: {features.avg_cognitive}")
print(f"Maintainability index: {features.maintainability_index}")
print(f"Grade: {features.complexity_grade}")
```

### AI Insights

```python
from codedna.ai import generate_insights

insights = generate_insights(fingerprint, source_code)

print(insights.summary)
print(insights.recommendations)
print(insights.potential_issues)
```

## Sample Output

```
╔═══════════════════════════════════════════════╗
║             CODE DNA v0.1.0                   ║
║   Extract the genetic fingerprint of code    ║
╚═══════════════════════════════════════════════╝

┌─────────────────────────────────────────────────┐
│ Code DNA Analysis                               │
├─────────────────────────────────────────────────┤
│ src/main.py                                     │
│ Language: python | Lines: 342                   │
└─────────────────────────────────────────────────┘

Structure
  Functions       12
  Classes          2
  Max Depth        6
  Control Flow    24

Naming
  Style           snake_case
  Consistency     94%
  Avg Length      12.3

Complexity
  Cyclomatic      4.2
  Cognitive       6.8
  Maintainability 72/100
  Grade           B

Style
  Avg Line Length 45
  Type Hints      Yes
  Docstring       67%
```

## Architecture

```
code-dna/
├── src/codedna/
│   ├── parsers/          # Multi-language parsing (tree-sitter)
│   │   ├── base.py       # Abstract parser interface
│   │   ├── python.py     # Python parser
│   │   └── registry.py   # Parser management
│   ├── extractors/       # Feature extraction
│   │   ├── structural.py # AST structure features
│   │   ├── naming.py     # Naming convention analysis
│   │   ├── complexity.py # Complexity metrics
│   │   └── style.py      # Style pattern detection
│   ├── analysis/         # Fingerprinting & comparison
│   │   ├── fingerprint.py
│   │   └── similarity.py
│   ├── ai/               # LLM integration
│   │   └── insights.py
│   └── cli.py            # Command-line interface
└── docs/educational/     # LL/LR parser demos
```

## Educational Resources

The `docs/educational/` directory contains demonstrations of parser theory:

- `ll_vs_lr_parser.py` - Side-by-side LL vs LR parser comparison
- `parse_tree.py` - AST construction visualization
- `grammar_tools.py` - FIRST/FOLLOW sets, left recursion elimination

Run the educational demos:
```bash
python docs/educational/ll_vs_lr_parser.py
python docs/educational/parse_tree.py
python docs/educational/grammar_tools.py
```

## Contributing

Contributions welcome! Areas of interest:

- Additional language parsers (JavaScript, Go, Rust)
- New feature extractors
- Visualization improvements
- Performance optimization

## License

MIT License - see LICENSE file for details.
