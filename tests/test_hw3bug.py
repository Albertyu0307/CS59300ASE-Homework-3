"""Reproduction test for pallets/jinja issue #2069.

meta.find_undeclared_variables() reports a variable as undeclared even
when every branch of an if/else assigns it before it is used.
"""

from jinja2 import meta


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
