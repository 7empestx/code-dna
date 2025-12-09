"""
Grammar Analysis Tools for Compiler Construction

Includes:
- First/Follow set computation (essential for LL parsing)
- Left recursion elimination
- Left factoring
- Grammar validation
"""

from dataclasses import dataclass, field
from typing import Dict, List, Set, Tuple
from collections import defaultdict


# ============== Grammar Representation ==============

@dataclass
class Grammar:
    """
    Context-free grammar representation.

    Productions are stored as: non-terminal -> list of alternatives
    Each alternative is a tuple of symbols (terminals and non-terminals)

    Convention:
    - Uppercase = non-terminal (E, T, F, E', T')
    - Lowercase/symbols = terminal (num, +, *, etc.)
    - ε (epsilon) = empty string, represented as ()
    """
    productions: Dict[str, List[Tuple[str, ...]]]
    start: str
    terminals: Set[str] = field(default_factory=set)
    non_terminals: Set[str] = field(default_factory=set)

    def __post_init__(self):
        # Auto-detect terminals and non-terminals
        self.non_terminals = set(self.productions.keys())
        for alts in self.productions.values():
            for alt in alts:
                for sym in alt:
                    if sym and sym not in self.non_terminals:
                        self.terminals.add(sym)

    def __str__(self):
        lines = [f"Start symbol: {self.start}", "Productions:"]
        for nt, alts in self.productions.items():
            alt_strs = []
            for alt in alts:
                if not alt:
                    alt_strs.append("ε")
                else:
                    alt_strs.append(" ".join(alt))
            lines.append(f"  {nt} → {' | '.join(alt_strs)}")
        return "\n".join(lines)


# ============== First and Follow Sets ==============

def compute_first(grammar: Grammar) -> Dict[str, Set[str]]:
    """
    Compute FIRST sets for all grammar symbols.

    FIRST(X) = set of terminals that can begin strings derived from X

    Rules:
    1. If X is terminal: FIRST(X) = {X}
    2. If X → ε: add ε to FIRST(X)
    3. If X → Y1 Y2 ... Yn:
       - Add FIRST(Y1) - {ε} to FIRST(X)
       - If ε in FIRST(Y1), add FIRST(Y2) - {ε}, and so on
       - If ε in all FIRST(Yi), add ε to FIRST(X)
    """
    first: Dict[str, Set[str]] = defaultdict(set)

    # Rule 1: FIRST of terminal is itself
    for t in grammar.terminals:
        first[t] = {t}

    # Initialize non-terminals
    for nt in grammar.non_terminals:
        first[nt] = set()

    # Iterate until no changes
    changed = True
    while changed:
        changed = False
        for nt, alts in grammar.productions.items():
            for alt in alts:
                # Empty production: add ε
                if not alt:
                    if 'ε' not in first[nt]:
                        first[nt].add('ε')
                        changed = True
                    continue

                # Process symbols in production
                all_nullable = True
                for sym in alt:
                    # Add FIRST(sym) - {ε}
                    before = len(first[nt])
                    first[nt] |= (first[sym] - {'ε'})
                    if len(first[nt]) > before:
                        changed = True

                    # Stop if sym is not nullable
                    if 'ε' not in first[sym]:
                        all_nullable = False
                        break

                # If all symbols nullable, add ε
                if all_nullable and 'ε' not in first[nt]:
                    first[nt].add('ε')
                    changed = True

    return dict(first)


def compute_follow(grammar: Grammar, first: Dict[str, Set[str]]) -> Dict[str, Set[str]]:
    """
    Compute FOLLOW sets for all non-terminals.

    FOLLOW(A) = set of terminals that can appear after A in some derivation

    Rules:
    1. Add $ to FOLLOW(start symbol)
    2. If A → αBβ: add FIRST(β) - {ε} to FOLLOW(B)
    3. If A → αB or A → αBβ where ε in FIRST(β): add FOLLOW(A) to FOLLOW(B)
    """
    follow: Dict[str, Set[str]] = defaultdict(set)

    # Rule 1: $ in FOLLOW(start)
    follow[grammar.start].add('$')

    # Helper: compute FIRST of a string of symbols
    def first_of_string(symbols: Tuple[str, ...]) -> Set[str]:
        result = set()
        for sym in symbols:
            result |= (first.get(sym, {sym}) - {'ε'})
            if 'ε' not in first.get(sym, {sym}):
                return result
        result.add('ε')
        return result

    # Iterate until no changes
    changed = True
    while changed:
        changed = False
        for nt, alts in grammar.productions.items():
            for alt in alts:
                for i, sym in enumerate(alt):
                    if sym in grammar.non_terminals:
                        rest = alt[i + 1:]

                        # Rule 2: add FIRST(rest) - {ε}
                        first_rest = first_of_string(rest)
                        before = len(follow[sym])
                        follow[sym] |= (first_rest - {'ε'})

                        # Rule 3: if rest is empty or nullable
                        if not rest or 'ε' in first_rest:
                            follow[sym] |= follow[nt]

                        if len(follow[sym]) > before:
                            changed = True

    return dict(follow)


# ============== Left Recursion Elimination ==============

def eliminate_left_recursion(grammar: Grammar) -> Grammar:
    """
    Eliminate immediate left recursion from a grammar.

    For a production: A → Aα | β
    Transform to:     A → βA'
                      A' → αA' | ε

    This is essential for LL parsing, which cannot handle left recursion.
    """
    new_productions = {}

    for nt, alts in grammar.productions.items():
        # Separate left-recursive and non-left-recursive alternatives
        left_recursive = []
        non_recursive = []

        for alt in alts:
            if alt and alt[0] == nt:
                # Left recursive: A → Aα (store α)
                left_recursive.append(alt[1:])
            else:
                non_recursive.append(alt)

        if not left_recursive:
            # No left recursion, keep as is
            new_productions[nt] = alts
        else:
            # Create new non-terminal A'
            new_nt = nt + "'"

            # A → βA' for each non-recursive β
            new_productions[nt] = []
            for beta in non_recursive:
                if beta:
                    new_productions[nt].append(beta + (new_nt,))
                else:
                    new_productions[nt].append((new_nt,))

            # A' → αA' | ε for each α
            new_productions[new_nt] = []
            for alpha in left_recursive:
                new_productions[new_nt].append(alpha + (new_nt,))
            new_productions[new_nt].append(())  # ε production

    return Grammar(new_productions, grammar.start)


# ============== Left Factoring ==============

def left_factor(grammar: Grammar) -> Grammar:
    """
    Left factor a grammar to make it suitable for predictive parsing.

    For productions: A → αβ1 | αβ2
    Transform to:    A → αA'
                     A' → β1 | β2

    This helps when multiple alternatives start with the same symbol.
    """
    new_productions = {}

    for nt, alts in grammar.productions.items():
        # Find common prefixes
        prefix_groups: Dict[str, List[Tuple[str, ...]]] = defaultdict(list)

        for alt in alts:
            if alt:
                prefix_groups[alt[0]].append(alt)
            else:
                prefix_groups[''].append(alt)

        factored_alts = []
        new_nt_count = 0

        for prefix, group in prefix_groups.items():
            if len(group) == 1:
                # No common prefix, keep as is
                factored_alts.append(group[0])
            elif prefix == '':
                # Empty alternatives
                for alt in group:
                    factored_alts.append(alt)
            else:
                # Common prefix found, factor it out
                new_nt_count += 1
                new_nt = f"{nt}_{new_nt_count}"

                # A → α A'
                factored_alts.append((prefix, new_nt))

                # A' → β1 | β2 | ...
                new_productions[new_nt] = []
                for alt in group:
                    rest = alt[1:]
                    new_productions[new_nt].append(rest if rest else ())

        new_productions[nt] = factored_alts

    return Grammar(new_productions, grammar.start)


# ============== LL(1) Table Construction ==============

def build_ll1_table(grammar: Grammar) -> Tuple[Dict[Tuple[str, str], Tuple[str, ...]], List[str]]:
    """
    Build LL(1) parsing table.

    Table[A, a] = production to use when:
    - Current non-terminal is A
    - Current input symbol is a

    Returns (table, conflicts) where conflicts lists any LL(1) violations.
    """
    first = compute_first(grammar)
    follow = compute_follow(grammar, first)

    table: Dict[Tuple[str, str], Tuple[str, ...]] = {}
    conflicts = []

    def first_of_string(symbols: Tuple[str, ...]) -> Set[str]:
        result = set()
        for sym in symbols:
            result |= (first.get(sym, {sym}) - {'ε'})
            if 'ε' not in first.get(sym, {sym}):
                return result
        result.add('ε')
        return result

    for nt, alts in grammar.productions.items():
        for alt in alts:
            first_alt = first_of_string(alt) if alt else {'ε'}

            # For each terminal in FIRST(alt)
            for term in first_alt - {'ε'}:
                key = (nt, term)
                if key in table:
                    conflicts.append(f"Conflict at [{nt}, {term}]: {table[key]} vs {alt}")
                table[key] = alt

            # If ε in FIRST(alt), use FOLLOW(nt)
            if 'ε' in first_alt:
                for term in follow.get(nt, set()):
                    key = (nt, term)
                    if key in table:
                        conflicts.append(f"Conflict at [{nt}, {term}]: {table[key]} vs {alt}")
                    table[key] = alt

    return table, conflicts


# ============== Demo ==============

def demo():
    print("=" * 70)
    print("GRAMMAR ANALYSIS TOOLS FOR COMPILER CONSTRUCTION")
    print("=" * 70)

    # Original left-recursive grammar
    print("\n1. ORIGINAL GRAMMAR (Left-Recursive)")
    print("-" * 40)

    original = Grammar({
        'E': [('E', '+', 'T'), ('T',)],
        'T': [('T', '*', 'F'), ('F',)],
        'F': [('(', 'E', ')'), ('num',)],
    }, 'E')
    print(original)

    print("\n⚠️  This grammar has LEFT RECURSION:")
    print("   E → E + T  (E appears first on RHS)")
    print("   T → T * F  (T appears first on RHS)")
    print("\n   LL parsers CANNOT handle this directly!")

    # Eliminate left recursion
    print("\n2. AFTER LEFT RECURSION ELIMINATION")
    print("-" * 40)

    transformed = eliminate_left_recursion(original)
    print(transformed)

    print("\n✓ Now LL-compatible!")
    print("   E → T E' instead of E → E + T")
    print("   E' handles the '+' repetition")

    # Compute FIRST and FOLLOW
    print("\n3. FIRST AND FOLLOW SETS")
    print("-" * 40)

    first = compute_first(transformed)
    follow = compute_follow(transformed, first)

    print("\nFIRST sets (what can start a derivation):")
    for sym in sorted(first.keys()):
        if sym in transformed.non_terminals:
            print(f"  FIRST({sym}) = {first[sym]}")

    print("\nFOLLOW sets (what can come after):")
    for sym in sorted(follow.keys()):
        print(f"  FOLLOW({sym}) = {follow[sym]}")

    print("\n💡 FIRST/FOLLOW are used to build the LL(1) parsing table")
    print("   - FIRST tells us which production to choose based on lookahead")
    print("   - FOLLOW tells us when to use ε-productions")

    # Build LL(1) table
    print("\n4. LL(1) PARSING TABLE")
    print("-" * 40)

    table, conflicts = build_ll1_table(transformed)

    if conflicts:
        print("⚠️  Conflicts found (grammar is not LL(1)):")
        for c in conflicts:
            print(f"  {c}")
    else:
        print("✓ No conflicts - grammar is LL(1)!")

    print("\nTable entries (non-terminal, lookahead) → production:")
    for (nt, term), prod in sorted(table.items()):
        prod_str = " ".join(prod) if prod else "ε"
        print(f"  [{nt}, {term}] → {prod_str}")

    # Left factoring example
    print("\n5. LEFT FACTORING EXAMPLE")
    print("-" * 40)

    # Grammar with common prefixes
    ambiguous = Grammar({
        'S': [('if', 'E', 'then', 'S', 'else', 'S'),
              ('if', 'E', 'then', 'S'),
              ('other',)],
        'E': [('cond',)],
    }, 'S')

    print("Before (common prefix 'if E then S'):")
    print(ambiguous)

    factored = left_factor(ambiguous)
    print("\nAfter left factoring:")
    print(factored)

    print("\n💡 Left factoring helps when multiple productions")
    print("   start with the same symbols")


if __name__ == "__main__":
    demo()
