# CS59300ASE Homework 3: Jinja issue #2069

This repository is Jinja **3.1.6** (commit `15206881`) plus my work on
[pallets/jinja#2069](https://github.com/pallets/jinja/issues/2069).

**The bug:** `meta.find_undeclared_variables()` reports a variable as
undeclared even when every branch of an `if`/`else` assigns it before it is
used:

```python
>>> from jinja2 import Environment, meta
>>> env = Environment()
>>> src = "{% if c %}{% set x = 1 %}{% else %}{% set x = 2 %}{% endif %}{{ x }}"
>>> meta.find_undeclared_variables(env.parse(src))
{'c', 'x'}        # expected {'c'}
```

## The fix

The fix is in one file, `src/jinja2/idtracking.py`, which works out where each
template variable's starting value comes from. `find_undeclared_variables()`
reports every variable whose value is looked up from the data passed in
(marked `"resolve"`). After an `if`, `Symbols.branch_update()` marked every
variable assigned in *any* branch as `"resolve"`. The patch changes three
things:

1. **`Symbols.branch_update()`** marks a variable as set by the template
   (`"undefined"`, the same as an unconditional `{% set %}`) when *every*
   branch assigns it before reading it. Otherwise it stays `"resolve"`.
2. **`FrameSymbolVisitor.visit_If()`** treats each `elif` body as its own
   branch, and a missing `else` as a branch that assigns nothing. It reads all
   `elif` conditions before the branches, because a condition runs before the
   branches after it can assign anything.
3. **`nested_loads`**: a loop, macro, `call`, `filter`, `with`, or
   `{% set %}...{% endset %}` block earlier in the same scope may run before
   the `if` assigns the variable. If it uses the variable, the variable stays
   `"resolve"`.

The patch does not change how templates render. In the cases it fixes, the
looked-up value was always overwritten before anything used it.

## Running the tests

The tests use [pytest](https://docs.pytest.org/). Run these commands from the
root of this repository.

### One-time setup

Create a virtual environment (a private Python install for this project), then
install the test dependencies and this copy of Jinja into it:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements/tests.txt -e .
```

`-e .` installs Jinja in editable mode, so the tests always run against the
code in `src/jinja2/`. Changes to the source take effect without reinstalling.

On Windows, use `.venv\Scripts\python` in place of `.venv/bin/python` (and the
same for `pip`).

### Running

```bash
# The whole test suite
.venv/bin/python -m pytest

# Only the tests for meta.find_undeclared_variables
.venv/bin/python -m pytest tests/test_api.py::TestMeta -v

# Only the tests for this bug (reproduction and additional tests)
.venv/bin/python -m pytest tests/test_hw3bug.py -v
```

Useful options: `-v` lists each test by name, `-x` stops at the first failure,
and `-k <word>` runs only tests whose names contain `<word>` (for example
`-k undeclared`).

To type `pytest` instead of `.venv/bin/python -m pytest`, first run
`source .venv/bin/activate`.

## Running the tests on the original code and on the patched code

To test the original 3.1.6 code, export an untouched copy of it from git into
a separate folder. Then point Python at that copy with `PYTHONPATH` for a
single command. Python checks `PYTHONPATH` before the editable install, so
`import jinja2` loads the 3.1.6 copy while the tests still come from this
repository. Nothing in this repository changes.

These commands use bash (Linux, macOS, WSL, or Git Bash on Windows). Run them
from the root of this repository, after the one-time setup above.

```bash
# 1. Export the original 3.1.6 code, with its original tests, to a folder
ORIG=/tmp/jinja-3.1.6
mkdir -p "$ORIG"
git archive 15206881 | tar -x -C "$ORIG"

# Optional: check which copy of Jinja each command uses
PYTHONPATH="$ORIG/src" .venv/bin/python -c "import jinja2; print(jinja2.__file__)"
.venv/bin/python -c "import jinja2; print(jinja2.__file__)"

# 2. Original code, original Jinja tests: the starting point
PYTHONPATH="$ORIG/src" .venv/bin/python -m pytest "$ORIG/tests"

# 3. Original code, this repository's tests: reproduces the bug
PYTHONPATH="$ORIG/src" .venv/bin/python -m pytest

# 4. Patched code, this repository's tests
.venv/bin/python -m pytest
```

`ORIG` only lasts for the current terminal session, so set it again in a new
terminal. To run only the tests for this bug, add `tests/test_hw3bug.py` to
steps 3 and 4. When you're done, you can delete the `$ORIG` folder.

Expected results:

| Step | Jinja code | Tests | Result |
|---|---|---|---|
| 2 | original 3.1.6 | original Jinja tests | 909 passed |
| 3 | original 3.1.6 | this repository | **34 failed**, 959 passed |
| 3, `tests/test_hw3bug.py` only | original 3.1.6 | tests for this bug | **17 failed**, 25 passed |
| 4 | patched | this repository | **993 passed** |
| 4, `tests/test_hw3bug.py` only | patched | tests for this bug | **42 passed** |

The 34 failures in step 3 are the tests that detect the bug: 17 tests, each
in two places. All other tests pass on both versions, which shows that the
patch keeps existing behavior.

## The tests for this bug

Each test below is in two places: in the existing test file where it belongs,
and copied into the standalone file `tests/test_hw3bug.py`.

| Tests | Location | What they check | Fail on 3.1.6 |
|---|---|---|---|
| `test_find_undeclared_variables_set_in_all_if_branches`, `test_find_undeclared_variables_set_in_all_nested_if_branches` | `tests/test_api.py`, `TestMeta` | **Reproduction:** the `if`/`else` example above, and an outer `if`/`else` whose branches each hold an inner `if`/`else` | 2 of 2 |
| `test_find_undeclared_variables_assigned_in_every_branch` (14 templates) | `tests/test_api.py`, `TestMeta` | Variables assigned on every path are not reported: `elif`, an `if` nested in an `elif`, `{% set %}` blocks, macros, tuple unpacking, an `if` inside a loop or macro, several `if`s, nested scopes after the `if` | 13 of 14 |
| `test_find_undeclared_variables_assigned_in_some_branches` (6 templates) | `tests/test_api.py`, `TestMeta` | Variables assigned on only some paths are still reported: no `else`, only the `else` assigns, `if`/`elif` without `else`, an `elif` that doesn't assign, a nested `if` without `else`, a different name in each branch | 0 of 6 |
| `test_find_undeclared_variables_read_before_assignment` (9 templates) | `tests/test_api.py`, `TestMeta` | Variables read before they are assigned are still reported: before the `if`, in the `if` or `elif` condition, in a branch before its `set`, or in a loop or macro that runs before the `if` | 0 of 9 |
| `test_set_in_every_branch`, `test_set_in_every_branch_read_earlier` (the second runs 7 templates) | `tests/test_core_tags.py`, `TestIfCondition` | Rendering: the assigned value is used after the `if`, and code that runs before the `if` still sees the value passed in | 0 of 8 |
| `test_if_branching_stores_all_branches`, `test_if_branching_stores_all_elif_branches`, `test_if_branching_stores_after_nested_scope_load` | `tests/test_idtracking.py` | The variable table that `Symbols.branch_update()` produces | 2 of 3 |

The tests that already pass on 3.1.6 guard against the fix going too far: they
check that variables which really are needed are still reported, and that
rendering does not change. The one "every path" template that passes on 3.1.6
is a loop whose `x` is also set outside the loop, which 3.1.6 already handled.

## Known limitation

The `nested_loads` check looks at which names an earlier nested scope uses. It
does not work out when that code runs, or whether a name refers to the same
variable. So in a few cases `x` is still reported, as in 3.1.6, although
nothing needs it. For example:

```jinja
{% macro show() %}{{ x }}{% endmacro %}  {# defined before the if ... #}
{% if c %}{% set x = 1 %}{% else %}{% set x = 2 %}{% endif %}
{{ show() }}                             {# ... but only called after it #}
```

The same happens when an earlier loop or macro has its own variable named `x`:
one it sets itself, a loop variable, or a macro parameter. These cases err on
the safe side: a variable is reported that isn't needed, rather than a needed
variable being missed. Rendering is unchanged.

## Note on GitHub's red ✗ marks

The GitHub Actions workflows in `.github/workflows/` came from upstream Jinja
along with the 3.1.6 code. They no longer run on GitHub's current machines
(for example, Python 3.7–3.9 are no longer available there) and fail even on
the unmodified 3.1.6 commit, so the red ✗ next to a commit says nothing about
the code. All testing was done locally with the commands above.

---

*The original Jinja README follows.*

# Jinja

Jinja is a fast, expressive, extensible templating engine. Special
placeholders in the template allow writing code similar to Python
syntax. Then the template is passed data to render the final document.

It includes:

-   Template inheritance and inclusion.
-   Define and import macros within templates.
-   HTML templates can use autoescaping to prevent XSS from untrusted
    user input.
-   A sandboxed environment can safely render untrusted templates.
-   AsyncIO support for generating templates and calling async
    functions.
-   I18N support with Babel.
-   Templates are compiled to optimized Python code just-in-time and
    cached, or can be compiled ahead-of-time.
-   Exceptions point to the correct line in templates to make debugging
    easier.
-   Extensible filters, tests, functions, and even syntax.

Jinja's philosophy is that while application logic belongs in Python if
possible, it shouldn't make the template designer's job difficult by
restricting functionality too much.


## In A Nutshell

```jinja
{% extends "base.html" %}
{% block title %}Members{% endblock %}
{% block content %}
  <ul>
  {% for user in users %}
    <li><a href="{{ user.url }}">{{ user.username }}</a></li>
  {% endfor %}
  </ul>
{% endblock %}
```

## Donate

The Pallets organization develops and supports Jinja and other popular
packages. In order to grow the community of contributors and users, and
allow the maintainers to devote more time to the projects, [please
donate today][].

[please donate today]: https://palletsprojects.com/donate

## Contributing

See our [detailed contributing documentation][contrib] for many ways to
contribute, including reporting issues, requesting features, asking or answering
questions, and making PRs.

[contrib]: https://palletsprojects.com/contributing/
