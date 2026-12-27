"""Tests for deep_equals utility."""

from copy import deepcopy

import pytest

from skbase.utils.deep_equals import deep_equals
from skbase.utils.dependencies import _check_soft_dependencies

# examples used for comparison below
EXAMPLES = [
    42,
    [],
    (()),
    [[[[()]]]],
    3.5,
    4.2,
]

if _check_soft_dependencies("numpy", severity="none"):
    import numpy as np

    EXAMPLES += [
        np.array([2, 3, 4]),
        np.array([2, 4, 5]),
        np.array([2, 4, 5, 4]),
        np.nan,
        # these cases test that plugins are passed to recursions
        # in this case, the numpy equality plugin
        {"a": np.array([2, 3, 4]), "b": np.array([4, 3, 2])},
        [np.array([2, 3, 4]), np.array([4, 3, 2])],
        # test case to cover branch re dtype and equal_nan
        np.array([0.1, 1], dtype="object"),
        np.array([0.2, 1], dtype="object"),
        np.array([0.2, 1, 4], dtype="object"),
    ]

    # test cases with nested numpy arrays
    a = np.array(["a", "b"], dtype="object")
    a[0] = np.array([1, 2, 3])
    b = np.array(["a", "b", 42], dtype="object")
    b[1] = a
    EXAMPLES += [a, b]

if _check_soft_dependencies("pandas", severity="none"):
    import pandas as pd

    EXAMPLES += [
        pd.DataFrame({"a": [4, 2]}),
        pd.DataFrame({"a": [4, 3]}),
        pd.DataFrame({"a": [4, 3, 5]}),
        pd.DataFrame({"a": ["4", "3"]}),
        (np.array([1, 2, 4]), [pd.DataFrame({"a": [4, 2]})]),
        {"foo": [42], "bar": pd.Series([1, 2])},
        {"bar": [42], "foo": pd.Series([1, 2])},
        pd.Index([1, 2, 3]),
        pd.Index([2, 3, 4]),
        pd.Index([2, 3, 4, 6]),
        pd.Index([None]),
    ]

    # nested DataFrame example
    cols = [f"var_{i}" for i in range(2)]
    X = pd.DataFrame(columns=cols, index=[0, 1, 2])
    X["var_0"] = pd.Series(
        [pd.Series([1, 2, 3]), pd.Series([1, 2, 3]), pd.Series([1, 2, 3])]
    )

    X["var_1"] = pd.Series(
        [pd.Series([4, 5, 6]), pd.Series([4, 55, 6]), pd.Series([42, 5, 6])]
    )

    EXAMPLES += [X]

if _check_soft_dependencies("scikit-learn", severity="none"):
    from sklearn.ensemble import RandomForestRegressor

    EXAMPLES += [RandomForestRegressor()]
    EXAMPLES += [RandomForestRegressor(n_estimators=42)]


@pytest.mark.parametrize("fixture", EXAMPLES)
def test_deep_equals_positive(fixture):
    """Tests that deep_equals correctly identifies equal objects as equal."""
    x = copy_except_if_sklearn(fixture)
    y = copy_except_if_sklearn(fixture)

    msg = (
        f"deep_equals incorrectly returned False for two identical copies of "
        f"the following object: {x}"
    )
    assert deep_equals(x, y), msg


n = len(EXAMPLES)
DIFFERENT_PAIRS = [
    (EXAMPLES[i], EXAMPLES[j]) for i in range(n) for j in range(n) if i != j
]


@pytest.mark.parametrize("fixture1,fixture2", DIFFERENT_PAIRS)
def test_deep_equals_negative(fixture1, fixture2):
    """Tests that deep_equals correctly identifies unequal objects as unequal."""
    x = copy_except_if_sklearn(fixture1)
    y = copy_except_if_sklearn(fixture2)

    msg = (
        f"deep_equals incorrectly returned True when comparing "
        f"the following, different objects: x={x}, y={y}"
    )
    assert not deep_equals(x, y), msg


def copy_except_if_sklearn(obj):
    """Copy obj if it is not a scikit-learn estimator.

    We use this function as deep_copy should return True for
    identical sklearn estimators, but False for different copies.

    This is the current status quo, possibly we want to change this in the future.
    """
    if not _check_soft_dependencies("scikit-learn", severity="none"):
        return deepcopy(obj)
    else:
        from sklearn.base import BaseEstimator

        if isinstance(obj, BaseEstimator):
            return obj
        else:
            return deepcopy(obj)


@pytest.mark.skipif(
    not _check_soft_dependencies("numpy", severity="none"),
    reason="numpy not available",
)
@pytest.mark.parametrize("shape", [(3,), (1, 3), (3, 1)])
@pytest.mark.parametrize("difference_index", [0, 1, 2])
@pytest.mark.parametrize("nested", [False, True])
def test_deep_equals_numpy_object_array_all_elements(shape, difference_index, nested):
    """Compare every object-array element, including nested arrays."""
    import numpy as np

    x = np.empty(3, dtype=object)
    for i in range(3):
        x[i] = np.array([i, i + 1]) if nested else i
    x = x.reshape(shape)
    y = deepcopy(x)

    assert deep_equals(x, y) is True
    assert deep_equals(x, y, return_msg=True) == (True, "")

    if nested:
        y.flat[difference_index][1] += 1
    else:
        y.flat[difference_index] += 1

    assert deep_equals(x, y) is False
    is_equal, msg = deep_equals(x, y, return_msg=True)
    assert is_equal is False
    assert msg.startswith(f"[{difference_index}]")


@pytest.mark.skipif(
    not _check_soft_dependencies("numpy", severity="none"),
    reason="numpy not available",
)
@pytest.mark.parametrize("shape", [(), (0,), (0, 2), (1,), (2, 2)])
def test_deep_equals_numpy_object_array_equal(shape):
    """Preserve equality for scalar, empty and NaN-containing object arrays."""
    import numpy as np

    x = np.full(shape, np.nan, dtype=object)
    y = deepcopy(x)

    assert deep_equals(x, y) is True
    assert deep_equals(x, y, return_msg=True) == (True, "")


# type name, arguments for a missing value, arguments for a value that is not missing
NAN_SCALARS = [
    ("float64", ("nan",), (1,)),
    ("float16", ("nan",), (1,)),
    ("float32", ("nan",), (1,)),
    ("longdouble", ("nan",), (1,)),
    ("complex64", (complex("nan"),), (1,)),
    ("complex128", (complex(1, float("nan")),), (1,)),
    ("clongdouble", (complex(float("nan"), 1),), (1,)),
    ("datetime64", ("NaT",), ("2020-01-01",)),
    ("datetime64", ("NaT", "ns"), ("2020-01-01", "ns")),
    ("timedelta64", ("NaT", "D"), (1, "D")),
    ("timedelta64", ("NaT", "s"), (1, "s")),
]


def _in_object_array(x):
    """Return 1D object array with a single element x."""
    import numpy as np

    res = np.empty(1, dtype=object)
    res[0] = x
    return res


@pytest.mark.skipif(
    not _check_soft_dependencies("numpy", severity="none"),
    reason="numpy not available",
)
@pytest.mark.parametrize(
    "wrap,loc",
    [
        (lambda x: x, ""),
        (lambda x: [x], "[0]"),
        (lambda x: {"a": x}, "[a]"),
        (_in_object_array, "[0]"),
    ],
    ids=["scalar", "list", "dict", "object_array"],
)
@pytest.mark.parametrize("name,nan_args,other_args", NAN_SCALARS)
def test_deep_equals_nan_scalars(name, nan_args, other_args, wrap, loc):
    """NaN and NaT scalars equal each other, but no other value of the same type."""
    import numpy as np

    scalar_type = getattr(np, name)
    nan1, nan2 = scalar_type(*nan_args), scalar_type(*nan_args)
    other = scalar_type(*other_args)
    # identical objects are always equal, so the test needs different objects
    assert nan1 is not nan2

    assert deep_equals(wrap(nan1), wrap(nan2)) is True
    assert deep_equals(wrap(nan1), wrap(nan2), return_msg=True) == (True, "")

    for x, y in [(nan1, other), (other, nan1)]:
        assert deep_equals(wrap(x), wrap(y)) is False
        _, msg = deep_equals(wrap(x), wrap(y), return_msg=True)
        assert msg == f"{loc} !=, {x} != {y}"


@pytest.mark.skipif(
    not _check_soft_dependencies("numpy", severity="none"),
    reason="numpy not available",
)
def test_deep_equals_nan_scalars_different_type():
    """NaN and NaT scalars of different types are not equal."""
    import numpy as np

    values = [getattr(np, name)(*args) for name, args, _ in NAN_SCALARS]
    values += [float("nan"), complex("nan"), None]
    if _check_soft_dependencies("pandas", severity="none"):
        import pandas as pd

        values += [pd.NaT, pd.NA]

    for x in values:
        for y in values:
            # only the type is compared, so the unit of NaT does not matter
            assert deep_equals(x, y) is (type(x) is type(y))


@pytest.mark.skipif(
    not _check_soft_dependencies("numpy", severity="none"),
    reason="numpy not available",
)
@pytest.mark.parametrize("name", ["complex64", "complex128"])
def test_deep_equals_complex_nan_like_array(name):
    """Complex scalars with NaN in either part compare like arrays of them."""
    import numpy as np

    nan = float("nan")
    parts = [(nan, nan), (nan, 1), (nan, 2), (1, nan), (2, nan), (1, 2), (2, 1)]
    values = [getattr(np, name)(complex(*p)) for p in parts]

    for x in values:
        for y in values:
            assert deep_equals(x, y) is deep_equals(np.array([x]), np.array([y]))


# Add JAX examples
if _check_soft_dependencies("jax", severity="none"):
    import jax.numpy as jnp

    EXAMPLES += [
        jnp.array([1, 2, 3]),
        jnp.array([1, 2, 4]),
        jnp.array([[1, 2], [3, 4]]),
        jnp.array([[1, 2], [3, 5]]),
        # some nested structures
        {"data": jnp.array([1, 2, 3]), "value": 42},
        {"data": jnp.array([1, 2, 4]), "value": 42},
        [jnp.array([1, 2]), jnp.array([3, 4])],
    ]


@pytest.mark.skipif(
    not _check_soft_dependencies("jax", severity="none"),
    reason="jax not available",
)
class TestJAXArrayEquality:
    """Tests for JAX array equality via deep_equals."""

    def test_jax_array_equal_1d(self):
        """Test equal 1D JAX arrays."""
        import jax.numpy as jnp

        x = jnp.array([1, 2, 3])
        y = jnp.array([1, 2, 3])
        assert deep_equals(x, y)

    def test_jax_array_equal_2d(self):
        """Test equal 2D JAX arrays."""
        import jax.numpy as jnp

        x = jnp.array([[1, 2], [3, 4]])
        y = jnp.array([[1, 2], [3, 4]])
        assert deep_equals(x, y)

    def test_jax_array_equal_3d(self):
        """Test equal 3D JAX arrays."""
        import jax.numpy as jnp

        x = jnp.array([[[1, 2], [3, 4]], [[5, 6], [7, 8]]])
        y = jnp.array([[[1, 2], [3, 4]], [[5, 6], [7, 8]]])
        assert deep_equals(x, y)

    def test_jax_array_unequal_values(self):
        """Test unequal JAX arrays (different values)."""
        import jax.numpy as jnp

        x = jnp.array([1, 2, 3])
        y = jnp.array([1, 2, 4])
        assert not deep_equals(x, y)

    def test_jax_array_unequal_shape(self):
        """Test unequal JAX arrays (different shapes)."""
        import jax.numpy as jnp

        x = jnp.array([1, 2, 3])
        y = jnp.array([[1, 2, 3]])
        assert not deep_equals(x, y)

    def test_jax_array_unequal_ndim(self):
        """Test unequal JAX arrays (different ndim)."""
        import jax.numpy as jnp

        x = jnp.array([1, 2, 3])
        y = jnp.array([[1], [2], [3]])
        assert not deep_equals(x, y)

    def test_jax_array_unequal_dtype_int_float(self):
        """Test unequal JAX arrays (different dtypes: int vs float)."""
        import jax.numpy as jnp

        x = jnp.array([1, 2, 3], dtype=jnp.int32)
        y = jnp.array([1, 2, 3], dtype=jnp.float32)
        assert not deep_equals(x, y)

    def test_jax_array_equal_float(self):
        """Test equal float JAX arrays."""
        import jax.numpy as jnp

        x = jnp.array([1.0, 2.5, 3.7])
        y = jnp.array([1.0, 2.5, 3.7])
        assert deep_equals(x, y)

    def test_jax_array_equal_complex(self):
        """Test equal complex JAX arrays."""
        import jax.numpy as jnp

        x = jnp.array([1.0 + 2.0j, 3.0 + 4.0j])
        y = jnp.array([1.0 + 2.0j, 3.0 + 4.0j])
        assert deep_equals(x, y)

    def test_jax_array_in_dict(self):
        """Test JAX arrays nested in dict."""
        import jax.numpy as jnp

        x = {"data": jnp.array([1, 2, 3]), "other": 42}
        y = {"data": jnp.array([1, 2, 3]), "other": 42}
        assert deep_equals(x, y)

    def test_jax_array_in_dict_unequal(self):
        """Test unequal JAX arrays nested in dict."""
        import jax.numpy as jnp

        x = {"data": jnp.array([1, 2, 3]), "other": 42}
        y = {"data": jnp.array([1, 2, 4]), "other": 42}
        assert not deep_equals(x, y)

    def test_jax_array_in_list(self):
        """Test JAX arrays nested in list."""
        import jax.numpy as jnp

        x = [jnp.array([1, 2]), jnp.array([3, 4])]
        y = [jnp.array([1, 2]), jnp.array([3, 4])]
        assert deep_equals(x, y)

    def test_jax_array_in_list_unequal(self):
        """Test unequal JAX arrays nested in list."""
        import jax.numpy as jnp

        x = [jnp.array([1, 2]), jnp.array([3, 4])]
        y = [jnp.array([1, 2]), jnp.array([3, 5])]
        assert not deep_equals(x, y)

    def test_jax_array_in_tuple(self):
        """Test JAX arrays nested in tuple."""
        import jax.numpy as jnp

        x = (jnp.array([1, 2]), jnp.array([3, 4]))
        y = (jnp.array([1, 2]), jnp.array([3, 4]))
        assert deep_equals(x, y)

    def test_jax_array_return_msg_equal(self):
        """Test return_msg=True for equal arrays."""
        import jax.numpy as jnp

        x = jnp.array([1, 2, 3])
        y = jnp.array([1, 2, 3])
        is_equal, msg = deep_equals(x, y, return_msg=True)
        assert is_equal
        assert msg == ""

    def test_jax_array_return_msg_unequal_shape(self):
        """Test return_msg=True for unequal shapes."""
        import jax.numpy as jnp

        x = jnp.array([1, 2, 3])
        y = jnp.array([1, 2])
        is_equal, msg = deep_equals(x, y, return_msg=True)
        assert not is_equal
        assert ".shape" in msg

    def test_jax_array_return_msg_unequal_ndim(self):
        """Test return_msg=True for unequal ndim."""
        import jax.numpy as jnp

        x = jnp.array([1, 2, 3])
        y = jnp.array([[1, 2, 3]])
        is_equal, msg = deep_equals(x, y, return_msg=True)
        assert not is_equal
        assert ".ndim" in msg

    def test_jax_array_return_msg_unequal_dtype(self):
        """Test return_msg=True for unequal dtypes."""
        import jax.numpy as jnp

        x = jnp.array([1, 2, 3], dtype=jnp.int32)
        y = jnp.array([1, 2, 3], dtype=jnp.float32)
        is_equal, msg = deep_equals(x, y, return_msg=True)
        assert not is_equal
        assert ".dtype" in msg

    def test_jax_array_return_msg_unequal_values(self):
        """Test return_msg=True for unequal values."""
        import jax.numpy as jnp

        x = jnp.array([1, 2, 3])
        y = jnp.array([1, 2, 4])
        is_equal, msg = deep_equals(x, y, return_msg=True)
        assert not is_equal
        assert ".values" in msg

    def test_reproducer_from_issue_324(self):
        """Test the reproducer from issue #324.

        This was the original failing case that motivated adding JAX support.
        """
        import jax.numpy as jnp

        # Simulate the issue scenario
        dict1 = {"a": jnp.array([1, 2, 3]).reshape((-1, 1))}
        dict2 = {"a": jnp.array([1, 2, 3]).reshape((-1, 1))}

        # This should not raise ValueError anymore
        assert deep_equals(dict1, dict2)

    def test_jax_array_empty(self):
        """Test empty JAX arrays."""
        import jax.numpy as jnp

        x = jnp.array([])
        y = jnp.array([])
        assert deep_equals(x, y)

    def test_jax_array_zero_dim(self):
        """Test 0-dimensional JAX arrays (scalars)."""
        import jax.numpy as jnp

        x = jnp.array(42)
        y = jnp.array(42)
        assert deep_equals(x, y)

    def test_jax_array_zero_dim_unequal(self):
        """Test unequal 0-dimensional JAX arrays."""
        import jax.numpy as jnp

        x = jnp.array(42)
        y = jnp.array(43)
        assert not deep_equals(x, y)
