# -*- coding: utf-8 -*-
# copyright: skbase developers, BSD-3-Clause License (see LICENSE file)
"""Tests of random_seed related functionality."""

import pytest

from skbase.utils.random_state import sample_dependent_seed, set_random_state

__author__ = ["fkiraly"]


@pytest.mark.parametrize("seed", [0, 42, 43])
def test_set_random_state_derived_seeds_are_usable(seed):
    """Derived root and component seeds must be valid NumPy seeds."""
    from skbase.base import BaseObject
    from skbase.utils.random_state import check_random_state

    class SeededObject(BaseObject):
        """Object with an optional seeded component."""

        def __init__(self, component=None, random_state=None):
            """Initialize the object and its component."""
            self.component = component
            self.random_state = random_state
            super().__init__()

    obj = SeededObject(component=SeededObject())
    assert set_random_state(obj, seed, root_policy="new") is obj
    seeds = [obj.random_state, obj.component.random_state]
    assert seeds[0] != seeds[1]
    for derived_seed in seeds:
        assert 0 <= derived_seed < 2**32
        check_random_state(derived_seed)


def test_set_random_state_derived_seeds_depend_on_input():
    """Integer seeds must be reproducible and distinguish different inputs."""
    tree = pytest.importorskip("sklearn.tree")

    def derive(seed):
        obj = tree.DecisionTreeRegressor()
        set_random_state(obj, seed, root_policy="new")
        return obj.random_state

    assert derive(42) == derive(42)
    assert derive(42) != derive(43)


def test_set_random_state_consumes_generator_state():
    """Repeated calls with one generator must draw different derived seeds."""
    from skbase.utils.random_state import check_random_state

    tree = pytest.importorskip("sklearn.tree")
    generator = check_random_state(42)
    first = set_random_state(tree.DecisionTreeRegressor(), generator, root_policy="new")
    second = set_random_state(
        tree.DecisionTreeRegressor(), generator, root_policy="new"
    )
    assert first.random_state != second.random_state
    first.fit([[0], [1]], [0, 1])
    second.fit([[0], [1]], [0, 1])


@pytest.mark.parametrize("seed", [1, 42, "foo"])
@pytest.mark.parametrize("n_seeds", [None, 0, 1, 12])
def test_sample_dependent_seed(seed, n_seeds):
    """Test sample_dependent_seed returns expected output type."""
    seeds = sample_dependent_seed(seed=seed, n_seeds=n_seeds)

    if n_seeds is None:
        assert isinstance(seeds, int)
    else:
        assert isinstance(seeds, list)
        assert len(seeds) == n_seeds
        assert all(isinstance(s, int) for s in seeds)


@pytest.mark.parametrize("deep", [True, False])
@pytest.mark.parametrize("external", [True, False])
@pytest.mark.parametrize("root_policy", ["copy", "new", "keep"])
def test_set_random_state(external, deep, root_policy):
    """Test _format_seq_to_str returns expected output."""
    # importing here to avoid circularity
    from skbase.base import BaseObject

    def set_seed(obj):
        if external:
            return set_random_state(
                obj, random_state=42, deep=deep, root_policy=root_policy
            )
        else:
            return obj.set_random_state(
                random_state=42, deep=deep, self_policy=root_policy
            )

    class DummyDummy(BaseObject):
        """Has no random_state attribute."""

        def __init__(self, foo):
            self.foo = foo

            super(DummyDummy, self).__init__()

    class SeedCompositionDummy(BaseObject):
        """Potentially composite object, for testing."""

        def __init__(self, foo, random_state=None):
            self.foo = foo
            self.random_state = random_state

            super(SeedCompositionDummy, self).__init__()

    simple = SeedCompositionDummy(foo=1, random_state=41)
    seedless = DummyDummy(foo=42)
    composite1 = SeedCompositionDummy(foo=simple.clone(), random_state=41)
    composite2 = SeedCompositionDummy(foo=seedless.clone(), random_state=None)

    # in the simple case, the seed is set
    set_seed(simple)
    # check that the root_policy spec is respected
    if root_policy == "keep":
        assert simple.get_params()["random_state"] == 41
    elif root_policy == "copy":
        assert simple.get_params()["random_state"] == 42
    else:  # root_policy == "new"
        # sampled from the set_random_seed seed 42, so not 42
        assert simple.get_params()["random_state"] != 42

    # this does not have a random_state attribute
    # all we test is that it does not break
    set_seed(seedless)

    # in the composite case, the seed is set
    set_seed(composite1)
    # the root param depends on the root_policy argument
    if root_policy == "keep":
        assert composite1.get_params()["random_state"] == 41
    elif root_policy == "copy":
        assert composite1.get_params()["random_state"] == 42
    else:  # root_policy == "new"
        # sampled from the set_random_seed seed 42, so not 42
        assert composite1.get_params()["random_state"] != 42
    # the nested param depends on the deep argument
    if deep:
        assert composite1.get_params()["foo__random_state"] != 41
    else:
        assert composite1.get_params()["foo__random_state"] == 41

    # here we test two things:
    # does not break for seedless composites
    # behaviour if self.random_state is None
    set_seed(composite2)
    if root_policy == "keep":
        assert composite2.get_params()["random_state"] is None
    elif root_policy == "copy":
        assert composite2.get_params()["random_state"] == 42
    else:  # root_policy == "new"
        # sampled from the set_random_seed seed 42, so not 42
        assert composite2.get_params()["random_state"] is not None
        assert composite2.get_params()["random_state"] != 42
