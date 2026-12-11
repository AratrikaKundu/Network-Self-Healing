
import networkx as nx
import numpy as np

from network.topology import create_network
from optimization.nsga2 import (
    run_nsga2,
    enumerate_recovery_paths,
)
from evaluation.objectives import (
    calculate_all_objectives,
    get_objective_vector,
)


SOURCE = "S"
TARGET = "T"

POPULATION_SIZE = 40
GENERATIONS = 100


def dominates(a, b):
    """
    A dominates B if:
    - A is no worse than B in every objective.
    - A is strictly better than B in at least one objective.
    """
    return (
        np.all(a <= b)
        and np.any(a < b)
    )


def get_pareto_front(solutions):
    """
    Extract the non-dominated solutions from a collection.
    Each solution is a dictionary containing a path and metrics.
    """
    pareto_front = []

    for i, solution_a in enumerate(solutions):

        objectives_a = get_objective_vector(solution_a)

        dominated = False

        for j, solution_b in enumerate(solutions):

            if i == j:
                continue

            objectives_b = get_objective_vector(solution_b)

            if dominates(objectives_b, objectives_a):
                dominated = True
                break

        if not dominated:
            pareto_front.append(solution_a)

    return pareto_front


def main():

    # ---------------------------------------
    # 1. Create the original network
    # ---------------------------------------

    original_graph = create_network()

    original_path = nx.shortest_path(
        original_graph,
        source=SOURCE,
        target=TARGET,
        weight="weight",
    )

    print("\nOriginal shortest path:", original_path)

    # ---------------------------------------
    # 2. Simulate node failures
    # ---------------------------------------

    failed_nodes = original_path[1:3]

    print("Failed nodes:", failed_nodes)

    active_graph = original_graph.copy()
    active_graph.remove_nodes_from(failed_nodes)

    # ---------------------------------------
    # 3. Enumerate every feasible recovery path
    # ---------------------------------------

    all_paths = enumerate_recovery_paths(
        active_graph,
        SOURCE,
        TARGET,
        max_paths=5000,
    )

    print("\nTotal feasible recovery paths:", len(all_paths))

    exhaustive_solutions = []

    for path in all_paths:

        metrics = calculate_all_objectives(
            original_graph=original_graph,
            active_graph=active_graph,
            original_path=original_path,
            recovery_path=path,
            failed_nodes=failed_nodes,
            source=SOURCE,
            target=TARGET,
        )

        exhaustive_solutions.append({
            "path": path,
            **metrics,
        })

    # ---------------------------------------
    # 4. Calculate the true Pareto front
    # ---------------------------------------

    exhaustive_front = get_pareto_front(
        exhaustive_solutions
    )

    print("\n========== EXHAUSTIVE PARETO FRONT ==========")
    print("Number of Pareto solutions:", len(exhaustive_front))

    for i, solution in enumerate(exhaustive_front, start=1):

        print(f"\nSolution {i}")
        print("Path:", solution["path"])
        print("Latency:", solution["latency"])
        print("Energy:", solution["energy"])
        print("Resilience:", solution["resilience"])
        print("Recovery time:", solution["recovery_time"])
        print(
            "Communication overhead:",
            solution["communication_overhead_kb"],
        )

    # ---------------------------------------
    # 5. Run NSGA-II
    # ---------------------------------------

    print("\nRunning NSGA-II...")

    nsga_solutions = run_nsga2(
        original_graph=original_graph,
        active_graph=active_graph,
        original_path=original_path,
        failed_nodes=failed_nodes,
        source=SOURCE,
        target=TARGET,
        population_size=POPULATION_SIZE,
        generations=GENERATIONS,
    )

    nsga_front = get_pareto_front(nsga_solutions)

    print("\n========== NSGA-II PARETO FRONT ==========")
    print("Number of Pareto solutions:", len(nsga_front))

    for i, solution in enumerate(nsga_front, start=1):

        print(f"\nSolution {i}")
        print("Path:", solution["path"])
        print("Latency:", solution["latency"])
        print("Energy:", solution["energy"])
        print("Resilience:", solution["resilience"])
        print("Recovery time:", solution["recovery_time"])
        print(
            "Communication overhead:",
            solution["communication_overhead_kb"],
        )

    # ---------------------------------------
    # 6. Compare the two Pareto fronts
    # ---------------------------------------

    exhaustive_vectors = [
        get_objective_vector(solution)
        for solution in exhaustive_front
    ]

    nsga_vectors = [
        get_objective_vector(solution)
        for solution in nsga_front
    ]

    matched = 0

    for nsga_vector in nsga_vectors:

        found_match = any(
            np.allclose(
                nsga_vector,
                exhaustive_vector,
                atol=1e-8,
            )
            for exhaustive_vector in exhaustive_vectors
        )

        if found_match:
            matched += 1

    print("\n========== VALIDATION SUMMARY ==========")

    print("Feasible paths:", len(all_paths))
    print("Exhaustive Pareto solutions:", len(exhaustive_front))
    print("NSGA-II Pareto solutions:", len(nsga_front))
    print("NSGA-II solutions matching exhaustive front:", matched)

    if len(exhaustive_front) > 0:
        coverage = (matched / len(exhaustive_front)) * 100
    else:
        coverage = 0

    print(f"Pareto front coverage: {coverage:.2f}%")

    if matched == len(exhaustive_front):
        print("\nNSGA-II found every exhaustive Pareto objective vector.")
    else:
        print("\nNSGA-II missed some exhaustive Pareto objective vectors.")

    print(
        "\nNote: Matching is based on objective values, "
        "not necessarily identical paths."
    )


if __name__ == "__main__":
    main()
