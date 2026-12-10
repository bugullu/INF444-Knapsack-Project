import streamlit as st

from data.example import EXAMPLE_PROBLEM, MOCK_RESULTS


def main() -> None:
    st.title("0-1 Knapsack")
    st.info("Mock data for development only. No algorithms were run.")
    st.write(f"Example capacity: {EXAMPLE_PROBLEM.capacity}")
    st.table([
        {"Item": index, "Weight": weight, "Value": value}
        for index, (weight, value) in enumerate(
            zip(EXAMPLE_PROBLEM.weights, EXAMPLE_PROBLEM.values), start=1
        )
    ])
    algorithm = st.selectbox("Mock algorithm result", tuple(MOCK_RESULTS))
    result = MOCK_RESULTS[algorithm]
    result.validate_for(EXAMPLE_PROBLEM)
    st.write(f"Selected items: {result.solution}")
    st.write(f"Total weight: {result.total_weight} · Total value: {result.total_value}")


if __name__ == "__main__":
    main()
