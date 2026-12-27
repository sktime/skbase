.. _code_standards:

================
Coding standards
================

.. _code_style:

Coding style
============

``skbase`` follows standard Python code style conventions, including the
`PEP8 <https://www.python.org/dev/peps/pep-0008/>`_ coding guidelines.

Code formatting and linting
---------------------------

The hooks in ``.pre-commit-config.yaml`` check code quality and formatting:

* `Ruff <https://docs.astral.sh/ruff/>`_ runs ``ruff check`` for linting and
  ``ruff format`` for formatting Python files, stubs, and notebooks. Its
  configuration is in ``pyproject.toml``.
* `pydocstyle <http://www.pydocstyle.org/en/stable/>`_ checks Python docstrings
  using the NumPy convention configured in ``pyproject.toml``. See the
  :ref:`documentation conventions <developer_guide_documentation>`.
* General checks for trailing whitespace, final newlines, and merge conflict
  markers also apply to text files such as ``.rst`` documentation.

`pre-commit.ci <https://pre-commit.ci/>`_ runs the applicable hooks on pull
requests. See :ref:`ci` for details.

Setting up local code quality checks
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

When starting your development in your own local clone of
the repository, you should enable ``pre-commit`` locally so the code formatting
and linting tools are run prior to committing your code locally.

Using pre-commit locally
^^^^^^^^^^^^^^^^^^^^^^^^

To set up pre-commit, follow ``skbase``'s
:ref:`development installation <dev_install>` instructions. Then navigate to
the directory of your local clone of your forked repository and run
:code:`pre-commit install`.

Once installed, pre-commit runs the configured hooks that apply to the files
in each commit.

You can find all of ``skbase``'s pre-commit configurations in
`.pre-commit-config.yaml
<https://github.com/sktime/skbase/blob/main/.pre-commit-config.yaml>`_.

.. note::

   Prefer fixing a lint violation reported by Ruff. If you need to suppress
   one, use a targeted comment such as ``# noqa: F401`` and explain the reason
   above the line.

Integrating with your local developer IDE
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Local developer IDEs often provide integration with with common code quality
checks, but require you to set them up in the IDE specific ways.

Visual Studio Code allows you to run code quality checks including
``black``, ``flake8``, ``isort``, ``pydocstyle`` and/or ``numpydoc`` on save.
However, they need to be activated individually in the VS Code preferences (
or set in your local ``settings.json`` file). If you want to easily Install all
the linters in your environment use the hint in the
:ref:`development installation <dev_install>` instructions and run
:code:`pip install --editable .[dev,test,linters]`.

In Visual Studio Code, we also recommend to add ``"editor.ruler": [79, 88]``
to your local ``settings.json`` to display the max line length.

``skbase`` specific code formatting conventions
-----------------------------------------------

-  Check out our :ref:`glossary`.
-  Avoid multiple statements on one line. Prefer a line return after a
   control flow statement (``if``/``for``).
-  Use absolute imports for references inside ``skbase``.
-  Don’t use ``import *`` in the source code. It is considered
   harmful by the official Python recommendations. It makes the code
   harder to read as the origin of symbols is no longer explicitly
   referenced, but most important, it prevents using a static analysis
   tool like pyflakes to automatically find bugs.
