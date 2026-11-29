"""Tests for pallets/jinja issue #2069.

meta.find_undeclared_variables() reports a variable as undeclared even
when every branch of an if/else assigns it before it is used.

The first two tests reproduce the bug. The rest check related scenarios.
They are copies of tests added to test_api.py (TestMeta),
test_core_tags.py (TestIfCondition), and test_idtracking.py.
"""

import pytest

from jinja2 import DictLoader
from jinja2 import Environment
from jinja2 import meta
from jinja2 import nodes
from jinja2.idtracking import symbols_for_node


def test_find_undeclared_variables_set_in_all_if_branches(env):
    # x is assigned in both the if and the else branch, so it always
    # has a value by the time {{ x }} reads it. Only c is undeclared.
    ast = env.parse(
        "{% if c %}{% set x = 1 %}{% else %}{% set x = 2 %}{% endif %}{{ x }}"
    )
    x = meta.find_undeclared_variables(ast)
    assert x == {"c"}


def test_find_undeclared_variables_set_in_all_nested_if_branches(env):
    # Each branch of the outer if holds an inner if/else, and every
    # inner branch assigns x. So x always has a value by {{ x }}.
    ast = env.parse(
        "{% if a %}"
        "{% if b %}{% set x = 1 %}{% else %}{% set x = 2 %}{% endif %}"
        "{% else %}"
        "{% if c %}{% set x = 3 %}{% else %}{% set x = 4 %}{% endif %}"
        "{% endif %}"
        "{{ x }}"
    )
    x = meta.find_undeclared_variables(ast)
    assert x == {"a", "b", "c"}


# Copied from TestMeta in test_api.py


@pytest.mark.parametrize(
    "source,expect",
    (
        # if/elif/else
        (
            "{% if a %}{% set x = 1 %}{% elif b %}{% set x = 2 %}"
            "{% else %}{% set x = 3 %}{% endif %}{{ x }}",
            {"a", "b"},
        ),
        (
            "{% if a %}{% set x = 1 %}{% elif b %}{% set x = 2 %}"
            "{% elif c %}{% set x = 3 %}{% else %}{% set x = 4 %}{% endif %}"
            "{{ x }}",
            {"a", "b", "c"},
        ),
        (
            "{% if a %}{% set x = 1 %}{% elif b %}"
            "{% if c %}{% set x = 2 %}{% else %}{% set x = 3 %}{% endif %}"
            "{% else %}{% set x = 4 %}{% endif %}{{ x }}",
            {"a", "b", "c"},
        ),
        # other ways of assigning
        (
            "{% if c %}{% set x %}1{% endset %}{% else %}{% set x = 2 %}"
            "{% endif %}{{ x }}",
            {"c"},
        ),
        (
            "{% if c %}{% macro x() %}1{% endmacro %}{% else %}{% set x = 2 %}"
            "{% endif %}{{ x }}",
            {"c"},
        ),
        (
            "{% if c %}{% set x, y = 1, 2 %}{% else %}{% set x, y = 3, 4 %}"
            "{% endif %}{{ x }}{{ y }}",
            {"c"},
        ),
        # inside loops and macros
        (
            "{% for i in s %}{% if c %}{% set x = 1 %}{% else %}{% set x = 2 %}"
            "{% endif %}{{ x }}{% endfor %}",
            {"s", "c"},
        ),
        (
            "{% macro m() %}{% if c %}{% set x = 1 %}{% else %}{% set x = 2 %}"
            "{% endif %}{{ x }}{% endmacro %}{{ m() }}",
            {"c"},
        ),
        (
            "{% set x = 0 %}{% for i in s %}{% if c %}{% set x = 1 %}"
            "{% else %}{% set x = 2 %}{% endif %}{{ x }}{% endfor %}{{ x }}",
            {"s", "c"},
        ),
        # several ifs, and assigning again afterwards
        (
            "{% if c %}{% set x = 1 %}{% else %}{% set x = 2 %}{% endif %}"
            "{% if d %}{% set y = 1 %}{% else %}{% set y = 2 %}{% endif %}"
            "{{ x }}{{ y }}",
            {"c", "d"},
        ),
        (
            "{% if c %}{% set x = 1 %}{% else %}{% set x = 2 %}{% endif %}"
            "{% set x = 3 %}{{ x }}",
            {"c"},
        ),
        # nested scopes that only run after the if, or don't use x
        (
            "{% if c %}{% set x = 1 %}{% else %}{% set x = 2 %}{% endif %}"
            "{% for i in s %}{{ x }}{% endfor %}",
            {"s", "c"},
        ),
        (
            "{% if c %}{% set x = 1 %}{% else %}{% set x = 2 %}{% endif %}"
            "{% with %}{{ x }}{% endwith %}",
            {"c"},
        ),
        (
            "{% for i in s %}{{ i }}{% endfor %}"
            "{% if c %}{% set x = 1 %}{% else %}{% set x = 2 %}{% endif %}{{ x }}",
            {"s", "c"},
        ),
    ),
)
def test_find_undeclared_variables_assigned_in_every_branch(env, source, expect):
    ast = env.parse(source)
    assert meta.find_undeclared_variables(ast) == expect


@pytest.mark.parametrize(
    "source,expect",
    (
        ("{% if c %}{% set x = 1 %}{% endif %}{{ x }}", {"c", "x"}),
        ("{% if c %}{% else %}{% set x = 1 %}{% endif %}{{ x }}", {"c", "x"}),
        (
            "{% if a %}{% set x = 1 %}{% elif b %}{% set x = 2 %}{% endif %}{{ x }}",
            {"a", "b", "x"},
        ),
        (
            "{% if a %}{% set x = 1 %}{% elif b %}{% else %}{% set x = 3 %}"
            "{% endif %}{{ x }}",
            {"a", "b", "x"},
        ),
        (
            "{% if a %}{% if b %}{% set x = 1 %}{% endif %}"
            "{% else %}{% set x = 2 %}{% endif %}{{ x }}",
            {"a", "b", "x"},
        ),
        (
            "{% if c %}{% set x = 1 %}{% else %}{% set y = 2 %}{% endif %}"
            "{{ x }}{{ y }}",
            {"c", "x", "y"},
        ),
    ),
)
def test_find_undeclared_variables_assigned_in_some_branches(env, source, expect):
    ast = env.parse(source)
    assert meta.find_undeclared_variables(ast) == expect


@pytest.mark.parametrize(
    "source,expect",
    (
        (
            "{{ x }}{% if c %}{% set x = 1 %}{% else %}{% set x = 2 %}{% endif %}",
            {"c", "x"},
        ),
        (
            "{% if x %}{% set x = 1 %}{% else %}{% set x = 2 %}{% endif %}{{ x }}",
            {"x"},
        ),
        (
            "{% if a %}{% set x = 1 %}{% elif x %}{% set x = 2 %}"
            "{% else %}{% set x = 3 %}{% endif %}{{ x }}",
            {"a", "x"},
        ),
        (
            "{% if c %}{{ x }}{% set x = 1 %}{% else %}{% set x = 2 %}{% endif %}",
            {"c", "x"},
        ),
        (
            "{% if c %}{% set x = 1 %}{% else %}{{ x }}{% set x = 2 %}{% endif %}",
            {"c", "x"},
        ),
        (
            "{% for i in s %}{{ x }}{% if c %}{% set x = 1 %}"
            "{% else %}{% set x = 2 %}{% endif %}{% endfor %}",
            {"s", "c", "x"},
        ),
        # a nested scope that runs before the if sees the outside value
        (
            "{% for i in s %}{{ x }}{% endfor %}"
            "{% if c %}{% set x = 1 %}{% else %}{% set x = 2 %}{% endif %}{{ x }}",
            {"s", "c", "x"},
        ),
        (
            "{% macro m() %}{{ x }}{% endmacro %}{{ m() }}"
            "{% if c %}{% set x = 1 %}{% else %}{% set x = 2 %}{% endif %}{{ x }}",
            {"c", "x"},
        ),
        (
            "{% if c %}{% for i in s %}{{ x }}{% endfor %}{% set x = 1 %}"
            "{% else %}{% set x = 2 %}{% endif %}{{ x }}",
            {"c", "s", "x"},
        ),
    ),
)
def test_find_undeclared_variables_read_before_assignment(env, source, expect):
    ast = env.parse(source)
    assert meta.find_undeclared_variables(ast) == expect


# Copied from TestIfCondition in test_core_tags.py


def test_set_in_every_branch(env):
    tmpl = env.from_string(
        "{% if a %}{% set x = 1 %}{% elif b %}{% set x = 2 %}"
        "{% else %}{% set x = 3 %}{% endif %}{{ x }}"
    )
    assert tmpl.render(a=True, b=False) == "1"
    assert tmpl.render(a=False, b=True) == "2"
    assert tmpl.render(a=False, b=False) == "3"
    assert tmpl.render(a=False, b=False, x="ctx") == "3"
    tmpl = env.from_string(
        "{% for i in [1, 2] %}{% if i == 1 %}{% set x = 'a' %}"
        "{% else %}{% set x = 'b' %}{% endif %}{{ x }}{% endfor %}"
    )
    assert tmpl.render(x="ctx") == "ab"


@pytest.mark.parametrize(
    "before,expect",
    (
        ("{% for i in [1] %}[{{ x }}]{% endfor %}", "[ctx]"),
        ("{% macro m() %}[{{ x }}]{% endmacro %}{{ m() }}", "[ctx]"),
        (
            "{% macro m() %}{{ caller() }}{% endmacro %}"
            "{% call m() %}[{{ x }}]{% endcall %}",
            "[ctx]",
        ),
        ("{% with %}[{{ x }}]{% endwith %}", "[ctx]"),
        ("{% filter upper %}[{{ x }}]{% endfilter %}", "[CTX]"),
        ("{% set y %}[{{ x }}]{% endset %}{{ y }}", "[ctx]"),
        ("{% include 'x.html' %}", "[ctx]"),
    ),
)
def test_set_in_every_branch_read_earlier(before, expect):
    # Code that runs before the if still sees the value passed in.
    env = Environment(loader=DictLoader({"x.html": "[{{ x }}]"}))
    tmpl = env.from_string(
        before + "{% if c %}{% set x = 1 %}{% else %}{% set x = 2 %}{% endif %}"
        "{{ x }}"
    )
    assert tmpl.render(c=True, x="ctx") == expect + "1"
    assert tmpl.render(c=False, x="ctx") == expect + "2"


# Copied from test_idtracking.py


def test_if_branching_stores_all_branches():
    tmpl = nodes.Template(
        [
            nodes.If(
                nodes.Name("expression", "load"),
                [nodes.Assign(nodes.Name("variable", "store"), nodes.Const(42))],
                [],
                [nodes.Assign(nodes.Name("variable", "store"), nodes.Const(23))],
            )
        ]
    )

    sym = symbols_for_node(tmpl)
    assert sym.stores == {"variable"}
    assert sym.loads == {
        "l_0_variable": ("undefined", None),
        "l_0_expression": ("resolve", "expression"),
    }


def test_if_branching_stores_all_elif_branches():
    elif_ = nodes.If(
        nodes.Name("other", "load"),
        [nodes.Assign(nodes.Name("variable", "store"), nodes.Const(23))],
        [],
        [],
    )
    tmpl = nodes.Template(
        [
            nodes.If(
                nodes.Name("expression", "load"),
                [nodes.Assign(nodes.Name("variable", "store"), nodes.Const(42))],
                [elif_],
                [nodes.Assign(nodes.Name("variable", "store"), nodes.Const(7))],
            )
        ]
    )

    sym = symbols_for_node(tmpl)
    assert sym.stores == {"variable"}
    assert sym.loads == {
        "l_0_variable": ("undefined", None),
        "l_0_expression": ("resolve", "expression"),
        "l_0_other": ("resolve", "other"),
    }


def test_if_branching_stores_after_nested_scope_load():
    for_loop = nodes.For(
        nodes.Name("item", "store"),
        nodes.Name("seq", "load"),
        [nodes.Output([nodes.Name("variable", "load")])],
        [],
        None,
        False,
    )
    tmpl = nodes.Template(
        [
            for_loop,
            nodes.If(
                nodes.Name("expression", "load"),
                [nodes.Assign(nodes.Name("variable", "store"), nodes.Const(42))],
                [],
                [nodes.Assign(nodes.Name("variable", "store"), nodes.Const(23))],
            ),
        ]
    )

    sym = symbols_for_node(tmpl)
    assert sym.stores == {"variable"}
    assert sym.loads == {
        "l_0_seq": ("resolve", "seq"),
        "l_0_variable": ("resolve", "variable"),
        "l_0_expression": ("resolve", "expression"),
    }
