from dataclasses import asdict

from data.example import EXAMPLE_PROBLEM, MOCK_RESULTS


def mock_benchmark_rows() -> list[dict]:
    """Return synthetic rows that can be used to develop benchmark reporting."""
    rows = []
    for algorithm, result in MOCK_RESULTS.items():
        result.validate_for(EXAMPLE_PROBLEM)
        rows.append({"algorithm": algorithm, "source": "mock", **asdict(result)})
    return rows


def main() -> None:
    print("MOCK DATA | Development only. No algorithms were run.")
    for row in mock_benchmark_rows():
        print(row)


if __name__ == "__main__":
    main()
