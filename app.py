
import streamlit as st

from data.example import EXAMPLE_PROBLEM
from algorithms.hill_climbing import hill_climbing


def main() -> None:
    st.title("0-1 Knapsack")
    st.write("Solve the Knapsack problem using Hill Climbing.")

    st.write(f"Capacity: {EXAMPLE_PROBLEM.capacity}")

    for index, (weight, value) in enumerate(
        zip(EXAMPLE_PROBLEM.weights, EXAMPLE_PROBLEM.values), start=1
    ):
        st.write(f"Item {index} | Weight: {weight} | Value: {value}")
    max_evaluations = st.number_input(
        "Maximum evaluations",
        min_value=0,
        value=100,
        step=10,
    )

    seed = st.number_input(
        "Random seed",
        min_value=0,
        value=42,
        step=1,
    )

    if st.button("Run Hill Climbing"):
        result = hill_climbing(
            problem=EXAMPLE_PROBLEM,
            max_evaluations=int(max_evaluations),
            seed=int(seed),
        )

        st.success("Hill Climbing executed successfully!")

        selected_items = [
            index
            for index, selected in enumerate(result.solution, start=1)
            if selected == 1
        ]

        st.write(f"Selected items: {selected_items}")
        st.write(f"Solution vector: {result.solution}")
        st.write(f"Total weight: {result.total_weight}")
        st.write(f"Total value: {result.total_value}")
        st.write(f"Evaluations: {result.evaluations}")
        st.write(f"Infeasible evaluations: {result.infeasible_evaluations}")
        st.write(f"Execution time: {result.elapsed_seconds:.6f} seconds")

        st.subheader("Best value history")
        st.write(result.best_value_history)


if __name__ == "__main__":
    main()
