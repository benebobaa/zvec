# AGENTS.md - Zvec Development Guide

High-performance vector database with PyBind11 & C++ backend. Python 3.10-3.14, C++17, CMake build system.

## Build Commands

```bash
# Install for development
pip install -e ".[dev]"

# Standard build
pip install -v .

# Debug build
CMAKE_BUILD_TYPE=Debug CMAKE_GENERATOR="Unix Makefiles" pip install -v .

# With AVX-512 (Linux x86_64)
ENABLE_SKYLAKE_AVX512=ON pip install -v .

# Verify
python -c "import zvec; print('Success!')"
```

## Lint & Format

```bash
# Python (Ruff) - lint, auto-fix, format
ruff check python/ && ruff check python/ --fix && ruff format python/

# C++ (clang-format)
clang-format -i --style=file src/**/*.cc src/**/*.h

# Pre-commit hooks
pip install pre-commit && pre-commit install
```

## Test Commands

```bash
# All tests
pytest python/tests/ -v

# Single file/class/function
pytest python/tests/test_doc.py -v
pytest python/tests/test_doc.py::TestPyDoc -v
pytest python/tests/test_doc.py::TestPyDoc::test_with_single_vector -v

# With coverage
pytest python/tests/ --cov=zvec --cov-report=term-missing

# By pattern
pytest python/tests/ -k "schema" -v
```

## Code Style - Python

**Imports**: Always `from __future__ import annotations` at top. Order: stdlib → third-party → local (`zvec`). Use `TYPE_CHECKING` for type-only imports.

**Formatting**: Line length 88. Indent 4 spaces. Double quotes. LF line endings.

**Docstrings**: Google style with `Args:`, `Returns:`, `Examples:` sections.

**Type Annotations**: Use `typing.Optional` (not `| None`). Use `typing.Any` when unknown. Explicit hints for all signatures.

**Naming**: Classes `PascalCase`, methods `snake_case`, constants `SCREAMING_SNAKE_CASE`, private `_prefix`.

**Error Handling**: Descriptive `ValueError` messages. Use `isinstance()` before casting. Specific exception types.

**Class Structure**: `__slots__` for immutable data. `@classmethod` for factories (`_from_tuple`, `_from_core`). `@property` for computed attrs.

## Code Style - C++

**Formatting**: Google style (`.clang-format`). Max 2 empty lines. Pointer alignment: Right. Include blocks: Merge.

**Headers**: Order: Linux kernel → system → project. Use `#pragma once` or guards. Prefer forward declarations.

**Naming**: Classes `PascalCase`, functions `snake_case`, constants `kPascalCase`, members `snake_case_` (trailing underscore).

**Error Handling**: Exceptions for error propagation. Mark throwing functions `noexcept(false)`. Log before throwing.

## Project Structure

```
python/zvec/          # Python package
  ├── __init__.py     # Public API exports
  ├── model/          # Doc, Collection, Schema
  ├── model/schema/  # Schema definitions
  ├── model/param/   # Query/index params
  ├── extension/      # Embedding functions
  ├── executor/       # Query executors
  ├── typing/         # Types & enums
  └── tool/           # Utilities
python/tests/         # Test suite (detail/ = integration tests)
src/                  # C++ backend
  ├── ailego/         # SIMD, math algorithms
  ├── binding/        # PyBind11 bindings
  ├── core/           # Core logic
  ├── db/             # Database impl
  └── include/        # Public headers
```

## Key Patterns

**Adding Public API**:
1. Add to appropriate `python/zvec/` module
2. Export in `__init__.py` (import + `__all__`)
3. Add tests
4. Run ruff format && ruff check

**C++ Bindings**: C++ objects via `_zvec` module. Python wrappers use `_from_core()` factory. Access C++ object via `_get_object()`.

**Factory Pattern**:
```python
@classmethod
def _from_core(cls, core_obj):
    inst = cls.__new__(cls)
    inst._cpp_obj = core_obj
    return inst
```

## Ruff Config (pyproject.toml)
- Target: py310, line-length: 88
- Ignore: PLR0913, PLR2004, B008
- Tests/bench: all rules disabled

## Pre-commit Hooks
- Ruff: lint + format with auto-fix
- clang-format: C++ formatting
- gitleaks: secret detection
- conventional-pre-commit: commit message validation
- branch-name-check: format `feat/...`, `fix/...`, etc.

## Build Customization

| Option | How to Set | Description |
|--------|------------|-------------|
| Build Type | `CMAKE_BUILD_TYPE=Debug` | Debug, Release, or Coverage |
| Generator | `CMAKE_GENERATOR="Unix Makefiles"` | Default: Ninja |
| AVX-512 | `ENABLE_SKYLAKE_AVX512=ON` | Enable AVX-512 (x86_64 only) |

## Branch Naming Convention
Branches must follow: `<type>/<name>` where type is one of: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`
