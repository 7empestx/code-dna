# Code DNA - Programming Language Analysis Platform

## Vision

A tool that extracts the "genetic fingerprint" of code - analyzing style patterns, structural idioms, and complexity metrics to understand codebases at a deeper level than traditional linters.

## Use Cases

1. **Code Authorship Analysis** - Identify who likely wrote code based on style patterns
2. **Style Consistency** - Detect when code deviates from team/project norms
3. **Anomaly Detection** - Find suspicious or unusual code patterns
4. **Technical Debt Scoring** - Quantify maintainability issues
5. **Team Analytics** - Understand coding patterns across a team
6. **Code Review Assistance** - AI-powered insights on code quality

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         CODE DNA PIPELINE                          │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  Source     ┌──────────┐    AST     ┌───────────┐   Features       │
│  Files  ───>│  Parser  │──────────>│ Extractor │────────────>     │
│             │ (tree-   │            │           │            │      │
│             │  sitter) │            └───────────┘            │      │
│             └──────────┘                                     ↓      │
│                                                     ┌──────────────┐│
│  ┌─────────────┐     ┌─────────────┐               │   Feature    ││
│  │     AI      │<────│  Analyzer   │<──────────────│   Vector     ││
│  │  Insights   │     │             │               │              ││
│  └─────────────┘     └─────────────┘               └──────────────┘│
│        │                    │                                       │
│        ↓                    ↓                                       │
│  ┌─────────────┐     ┌─────────────┐                               │
│  │   Report    │     │ Fingerprint │                               │
│  │  Generator  │     │   Database  │                               │
│  └─────────────┘     └─────────────┘                               │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

## Feature Categories

### 1. Structural Patterns
- AST depth distribution
- Node type frequencies
- Control flow complexity (cyclomatic)
- Nesting patterns
- Function/class size distributions

### 2. Naming Conventions
- Variable naming style (camelCase, snake_case, etc.)
- Name length distributions
- Semantic naming patterns (verbs for functions, nouns for classes)
- Abbreviation usage

### 3. Code Style
- Line length preferences
- Whitespace patterns
- Comment density and style
- Import organization
- Expression complexity

### 4. Idiomatic Patterns
- Language-specific idiom usage
- Design pattern frequency
- Error handling style
- Iteration patterns (for vs while vs map/filter)

### 5. Complexity Metrics
- Cyclomatic complexity
- Cognitive complexity
- Halstead metrics
- Maintainability index

## Implementation Phases

### Phase 1: Foundation ✓ (Current)
- [x] Basic LL/LR parser demonstration
- [x] Grammar tools (FIRST/FOLLOW sets)
- [x] Parse tree visualization

### Phase 2: Multi-Language Parsing
- [ ] Integrate tree-sitter for production parsing
- [ ] Support Python, JavaScript, TypeScript, Go, Rust
- [ ] Unified AST abstraction layer
- [ ] File/directory scanning

### Phase 3: Feature Extraction
- [ ] Structural feature extractors
- [ ] Naming pattern analyzers
- [ ] Complexity calculators
- [ ] Style pattern detectors

### Phase 4: Fingerprinting
- [ ] Feature vector generation
- [ ] Similarity metrics (cosine, euclidean)
- [ ] Clustering algorithms
- [ ] Fingerprint database/storage

### Phase 5: AI Integration
- [ ] LLM-powered code explanations
- [ ] Anomaly description generation
- [ ] Style recommendation engine
- [ ] Natural language queries

### Phase 6: Interface & Reporting
- [ ] CLI tool
- [ ] JSON/HTML reports
- [ ] Visualization (charts, dendrograms)
- [ ] Git integration

## Tech Stack

| Component | Technology |
|-----------|------------|
| Parsing | tree-sitter (multi-language) |
| Core Language | Python 3.11+ |
| ML/Vectors | numpy, scikit-learn |
| AI Integration | Anthropic Claude API |
| CLI | click or typer |
| Visualization | matplotlib, rich |
| Storage | SQLite + JSON |

## File Structure

```
code-dna/
├── README.md
├── pyproject.toml
├── src/
│   └── codedna/
│       ├── __init__.py
│       ├── cli.py              # Command-line interface
│       ├── parsers/
│       │   ├── __init__.py
│       │   ├── base.py         # Abstract parser interface
│       │   ├── python.py       # Python-specific parsing
│       │   ├── javascript.py   # JS/TS parsing
│       │   └── unified_ast.py  # Language-agnostic AST
│       ├── extractors/
│       │   ├── __init__.py
│       │   ├── structural.py   # AST structure features
│       │   ├── naming.py       # Naming convention analysis
│       │   ├── complexity.py   # Complexity metrics
│       │   └── style.py        # Style pattern detection
│       ├── analysis/
│       │   ├── __init__.py
│       │   ├── fingerprint.py  # Code fingerprinting
│       │   ├── similarity.py   # Comparison algorithms
│       │   └── clustering.py   # Group similar code
│       ├── ai/
│       │   ├── __init__.py
│       │   ├── insights.py     # LLM-powered analysis
│       │   └── prompts.py      # Prompt templates
│       └── reports/
│           ├── __init__.py
│           ├── json_report.py
│           └── html_report.py
├── tests/
│   └── ...
└── examples/
    └── sample_code/
```

## CLI Usage (Target)

```bash
# Analyze a single file
codedna analyze src/main.py

# Analyze a directory
codedna analyze ./src --language python

# Compare two files/authors
codedna compare file1.py file2.py

# Find anomalies in a codebase
codedna anomalies ./src --threshold 0.8

# Generate fingerprint for an author
codedna fingerprint ./src --author "alice@example.com"

# AI-powered insights
codedna insights ./src --query "What patterns does this codebase use?"
```

## Sample Output

```
Code DNA Analysis: src/utils.py
═══════════════════════════════════════════════════════════════

Fingerprint Summary
───────────────────
  Style:        pythonic (92% confidence)
  Complexity:   moderate (avg cyclomatic: 4.2)
  Naming:       snake_case (98%), descriptive (85%)

Structural Profile
───────────────────
  Functions:    12 (avg 15 lines)
  Classes:      2 (avg 45 lines)
  Max Nesting:  4 levels

Notable Patterns
───────────────────
  ✓ List comprehensions preferred over loops (8 instances)
  ✓ Context managers for resource handling
  ⚠ Inconsistent error handling (3 bare excepts)

AI Insights
───────────────────
  "This code shows strong functional programming influence with
   heavy use of map/filter patterns. The author prefers explicit
   over implicit - variable names are descriptive but verbose.
   Consider: the calculate_totals function has high cognitive
   complexity (score: 12) and could be refactored into smaller units."
```

## Success Metrics

1. Parse 5+ languages accurately
2. Extract 20+ distinct features per file
3. Achieve >80% accuracy on authorship attribution (given training data)
4. Generate useful AI insights in <5 seconds per file
5. Process 10,000+ LOC repositories in <30 seconds
