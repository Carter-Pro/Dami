"""Benchmark test fixtures."""
import pytest


@pytest.fixture(scope="session")
def benchmark_results():
    """Collect benchmark results for reporting."""
    results = {}
    yield results
    # Print summary at end of benchmark run (visible in pytest -v)
    if results:
        print("\n=== Benchmark Results ===")
        for name, value in results.items():
            print(f"  {name}: {value}")
