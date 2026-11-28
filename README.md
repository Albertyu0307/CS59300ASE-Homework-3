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

# Only the reproduction tests for this bug
.venv/bin/python -m pytest tests/test_hw3bug.py -v
```

Useful options: `-v` lists each test by name, `-x` stops at the first failure,
and `-k <word>` runs only tests whose names contain `<word>` (for example
`-k undeclared`).

To type `pytest` instead of `.venv/bin/python -m pytest`, first run
`source .venv/bin/activate`.

## Tests expected to fail on unmodified Jinja 3.1.6

I added two reproduction tests. Each one is in two places: in the existing
`TestMeta` class in `tests/test_api.py`, and in the standalone file
`tests/test_hw3bug.py`.

| Test | Template | Expected result | Result on 3.1.6 |
|---|---|---|---|
| `test_find_undeclared_variables_set_in_all_if_branches` | `x` is set in both the `if` and the `else` branch, then printed | `{'c'}` | `{'c', 'x'}` |
| `test_find_undeclared_variables_set_in_all_nested_if_branches` | Each branch of an outer `if`/`else` holds an inner `if`/`else`, and all four inner branches set `x` | `{'a', 'b', 'c'}` | `{'a', 'b', 'c', 'x'}` |

Because each test appears twice, running the full suite on unmodified 3.1.6
gives **4 failures**. Every original Jinja test still passes:

```
FAILED tests/test_api.py::TestMeta::test_find_undeclared_variables_set_in_all_if_branches
FAILED tests/test_api.py::TestMeta::test_find_undeclared_variables_set_in_all_nested_if_branches
FAILED tests/test_hw3bug.py::test_find_undeclared_variables_set_in_all_if_branches
FAILED tests/test_hw3bug.py::test_find_undeclared_variables_set_in_all_nested_if_branches
4 failed, 909 passed
```

These failures are expected: they show the bug.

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
