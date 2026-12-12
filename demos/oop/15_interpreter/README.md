# Interpreter

Defines a representation for a grammar and an interpreter that uses the representation
to interpret sentences in the language.
The demo evaluates arithmetic expressions like `(3 + 5) * 2 - 1` by parsing them
into an AST and interpreting each node.

## Setup & Run

```bash
python demo.py              # learning demo
python real_world_demo.py   # real-world scenario: product filter DSL
```

No dependencies — pure Python stdlib.

## What to Expect

```
  Input : (10 - 3) * 2
  AST   : ((10 - 3) * 2)
  Value : 14

  Input : 2 * (3 + 4) * (5 - 1)
  AST   : ((2 * (3 + 4)) * (5 - 1))
  Value : 56
```

---

## Pattern Background

### The problem

You need to evaluate expressions from a mini-language at runtime: configuration
DSLs, rule engines, query languages. Writing a giant string-parsing function doesn't
scale — every new operator means touching existing code and risks regressions.

### Grammar → classes

```
Grammar rule            Class
─────────────           ─────────────
expr → term (+/-) term  BinaryOp("+"/"-", left, right)
term → factor (*/) factor BinaryOp("*"/"/" ...)
factor → NUMBER         Number(value)
factor → ( expr )       → recursive parse
```

Each grammar rule maps to a class with an `interpret()` method.

### Structure

```
Expr (abstract)
  .interpret() → float
  .__str__()   → string (pretty print)
     │
  Number         BinaryOp
  .value: float    .op: str
                   .left: Expr
                   .right: Expr

Parser → builds the tree from a token stream
```

### Recursive descent

The parser mirrors the grammar structure exactly:
- `_expr()` calls `_term()` and handles `+` / `-`
- `_term()` calls `_factor()` and handles `*` / `/`
- `_factor()` handles literals and parenthesised expressions

Operator precedence falls out naturally from the call structure — `_term` binds
`*` / `/` before `_expr` sees `+` / `-`.

### When to use

- Configuration DSLs and rule engines
- Template engines (variable substitution, conditionals)
- Search query languages
- Mathematical expression evaluators

### Interpreter vs Parser/Eval

Python's `eval()` is a built-in interpreter — fine for trusted input. Interpreter
pattern is for when you need a **custom, safe, restricted** language:

- Control exactly what operations are allowed
- Add custom functions and variables
- Run in a sandboxed environment

### Production notes

- For production use, consider `lark` or `pyparsing` — they handle ambiguous
  grammars, error recovery, and whitespace automatically.
- `ast.literal_eval()` is Python's safe expression evaluator for literals.
- The Interpreter pattern is most justified when the language is small and changes
  rarely. For complex or evolving grammars, a proper parser generator is faster to
  maintain.
