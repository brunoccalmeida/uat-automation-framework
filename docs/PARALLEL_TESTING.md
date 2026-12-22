# Parallel Test Execution

The pytest layers (unit and integration) run in parallel with [pytest-xdist](https://pytest-xdist.readthedocs.io/). The Behave scenarios run one at a time. For the size of each layer, see the [README](../README.md#-at-a-glance): its counts are kept accurate by a pre-commit hook.

## Why it is safe

No test depends on another test, on the order, or on what another worker is doing.

| Layer | What isolates each test |
| --- | --- |
| Unit | Mocked WebDriver, no real browser; tests that write files use pytest's `tmp_path`, unique to each test |
| Integration | Function-scoped `browser_session` and `driver` fixtures ([`tests/integration/conftest.py`](../tests/integration/conftest.py)): every test opens its own browser and quits it on teardown |
| E2E (Behave) | A new browser per scenario (`before_scenario` in [`features/environment.py`](../features/environment.py)). The scenarios are independent, but Behave's default runner does not run them in parallel and the project does not add another |

When writing a test, keep it that way: no module or class state that a test changes, no shared data files, and every precondition (login, cart) set up by the test or its fixtures.

## How to run

```bash
# Unit tests, one worker per logical CPU (see the note below)
poetry run pytest tests/ --ignore=tests/integration -n auto

# Integration tests, with a fixed number of workers
poetry run pytest tests/integration/ -n 4

# No parallelism, for debugging
poetry run pytest tests/integration/ -n 0
```

`-n auto` counts physical cores only when `psutil` is installed; this project does not install it, so xdist counts logical CPUs, the same number as `nproc`.

On the Selenium Grid, each worker needs a browser session. Start it with `SE_NODE_MAX_SESSIONS` as shown in the [README](../README.md#same-browser-as-ci-selenium-grid-in-docker): the default is a single session, and the other workers wait for it.

## In CI

The [`Tests` workflow](../.github/workflows/tests.yml) runs the unit and integration layers in separate steps, both with `-n auto`, and starts the Grid with one session per CPU.

## How much faster is it?

This page gives no figure on purpose: the gain depends on the CPU, on the Grid's session limit and on browser start-up, and a number measured once goes stale as the suite grows. To measure it on your machine, run the same layer with `-n 0` and with `-n auto` and compare the times pytest prints.

## When a test fails only in parallel

1. Run it alone, without workers: `poetry run pytest tests/test_file.py -n 0`.
2. Look for shared state: module or class variables, files outside `tmp_path`, environment variables set without `monkeypatch`.
3. Check the scope and the teardown of its fixtures.
4. If it is intermittent, do not rerun it until it passes: follow [FLAKY_TESTS.md](FLAKY_TESTS.md).

## References

- [pytest-xdist: running tests across multiple CPUs](https://pytest-xdist.readthedocs.io/en/stable/distribution.html)
- [pytest: good integration practices](https://docs.pytest.org/en/stable/explanation/goodpractices.html)
- [The Practical Test Pyramid](https://martinfowler.com/articles/practical-test-pyramid.html)
