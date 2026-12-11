
import csv
import random
import time
import sys
from pathlib import Path

import networkx as nx

from network.topology import create_network
from optimization.candidate_routes import generate_candidate_routes

from optimization.nsga2 import run_nsga2
from optimization.mopso import run_mopso
from optimization.moead import run_moead

# Add the project root directory to Python's import path.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# ==================================================
# 1. EXPERIMENT CONFIGURATION
# ==================================================

SOURCE = "S"
TARGET = "T"

POPULATION_SIZE = 80
GENERATIONS = 100
SEED = 42

# Run one scenario for each failure count initially.
FAILURE_COUNTS = [1, 2, 3, 4]

# Store results in the evaluation folder.
OUTPUT_FILE = Path(__file__).with_name("experimental_results.csv")


# ==================================================
# 2. GENERATE CONNECTED FAILURE SCENARIOS
# ==================================================

def generate_failure_scenarios(graph):

    internal_nodes = [
        node for node in graph.nodes()
        if node not in [SOURCE, TARGET]
    ]

    rng = random.Random(SEED)
    scenarios = []

    for failure_count in FAILURE_COUNTS:

        possible_combinations = []

        # Generate combinations and shuffle their order.
        from itertools import combinations

        possible_combinations = list(
            combinations(internal_nodes, failure_count)
        )

        rng.shuffle(possible_combinations)

        selected_scenario = None

        for failed_nodes in possible_combinations:

            test_graph = graph.copy()
            test_graph.remove_nodes_from(failed_nodes)

            if (
                SOURCE in test_graph
                and TARGET in test_graph
                and nx.has_path(test_graph, SOURCE, TARGET)
            ):
                selected_scenario = list(failed_nodes)
                break

        if selected_scenario is not None:
            scenarios.append(selected_scenario)

    return scenarios


# ==================================================
# 3. VALIDATE RECOVERY SOLUTIONS
# ==================================================

def validate_solutions(result, graph, candidates, failed_nodes):

    solutions = result["pareto_solutions"]

    valid_count = 0

    for solution in solutions:

        path = solution["path"]

        correct_endpoints = (
            len(path) >= 2
            and path[0] == SOURCE
            and path[-1] == TARGET
        )

        valid_edges = all(
            graph.has_edge(path[i], path[i + 1])
            for i in range(len(path) - 1)
        )

        avoids_failed_nodes = not any(
            node in failed_nodes for node in path
        )

        belongs_to_pool = path in candidates

        if (
            correct_endpoints
            and valid_edges
            and avoids_failed_nodes
            and belongs_to_pool
        ):
            valid_count += 1

    return valid_count


# ==================================================
# 4. RUN ONE ALGORITHM
# ==================================================

def execute_algorithm(
    name,
    algorithm_function,
    graph,
    candidates,
    failed_nodes
):

    start = time.perf_counter()

    if name == "NSGA-II":

        result = algorithm_function(
            graph=graph,
            candidate_routes=candidates,
            population_size=POPULATION_SIZE,
            generations=GENERATIONS,
            seed=SEED
        )

    elif name == "MOPSO":

        result = algorithm_function(
            graph=graph,
            candidate_routes=candidates,
            pop_size=POPULATION_SIZE,
            generations=GENERATIONS,
            seed=SEED
        )

    else:

        result = algorithm_function(
            graph=graph,
            candidate_routes=candidates,
            n_partitions=4,
            generations=GENERATIONS,
            seed=SEED
        )

    execution_time = time.perf_counter() - start

    valid_count = validate_solutions(
        result,
        graph,
        candidates,
        failed_nodes
    )

    selected = result.get("selected_solution")

    selected_route_valid = False

    if selected:

        path = selected["path"]

        selected_route_valid = (
            path[0] == SOURCE
            and path[-1] == TARGET
            and all(
                graph.has_edge(path[i], path[i + 1])
                for i in range(len(path) - 1)
            )
            and not any(node in failed_nodes for node in path)
            and path in candidates
        )

    return {
        "Algorithm": name,
        "Execution Time (s)": round(execution_time, 4),
        "Pareto Solutions": len(result["pareto_solutions"]),
        "Valid Pareto Solutions": valid_count,
        "Selected Route Valid": selected_route_valid,
        "Selected Route": (
            " -> ".join(selected["path"])
            if selected else "None"
        )
    }


# ==================================================
# 5. MAIN EXPERIMENT
# ==================================================

def main():

    original_graph = create_network()

    scenarios = generate_failure_scenarios(original_graph)

    algorithms = [
        ("NSGA-II", run_nsga2),
        ("MOPSO", run_mopso),
        ("MOEA/D", run_moead)
    ]

    all_results = []

    print("\n========================================")
    print(" AUTOMATED NETWORK SELF-HEALING TEST")
    print("========================================")

    print("\nTotal failure scenarios:", len(scenarios))

    for scenario_number, failed_nodes in enumerate(
        scenarios, start=1
    ):

        print("\n" + "=" * 55)
        print(f"SCENARIO {scenario_number}")
        print("Failed nodes:", failed_nodes)

        active_graph = original_graph.copy()
        active_graph.remove_nodes_from(failed_nodes)

        if not nx.has_path(active_graph, SOURCE, TARGET):

            print("Network disconnected. Recovery not possible.")
            continue

        # Generate candidates AFTER removing failed nodes.
        candidates = generate_candidate_routes(
            graph=active_graph,
            source=SOURCE,
            target=TARGET
        )

        print("Candidate routes:", len(candidates))

        if not candidates:
            print("No candidate routes available.")
            continue

        scenario_results = []

        for name, algorithm_function in algorithms:

            print(f"\nRunning {name}...")

            result = execute_algorithm(
                name,
                algorithm_function,
                active_graph,
                candidates,
                failed_nodes
            )

            result["Scenario"] = scenario_number
            result["Failed Nodes"] = ", ".join(failed_nodes)

            scenario_results.append(result)
            all_results.append(result)

            print("Execution time:", result["Execution Time (s)"])
            print("Pareto solutions:", result["Pareto Solutions"])
            print(
                "Valid Pareto solutions:",
                result["Valid Pareto Solutions"]
            )
            print(
                "Selected route valid:",
                result["Selected Route Valid"]
            )
            print("Selected route:", result["Selected Route"])

        # Verify that all algorithms used the same candidate pool.
        print("\nShared candidate pool:", len(candidates))

    # ==================================================
    # 6. SAVE EXPERIMENTAL RESULTS
    # ==================================================

    if not all_results:
        print("\nNo experimental results were generated.")
        return

    fieldnames = [
        "Scenario",
        "Failed Nodes",
        "Algorithm",
        "Execution Time (s)",
        "Pareto Solutions",
        "Valid Pareto Solutions",
        "Selected Route Valid",
        "Selected Route"
    ]

    with open(
        OUTPUT_FILE,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(all_results)

    # ==================================================
    # 7. FINAL COMPARISON
    # ==================================================

    print("\n" + "=" * 65)
    print("FINAL EXPERIMENTAL COMPARISON")
    print("=" * 65)

    print(
        f"{'Scenario':<10}"
        f"{'Algorithm':<12}"
        f"{'Time (s)':<12}"
        f"{'Pareto':<10}"
        f"{'Valid':<10}"
        f"{'Recovery':<12}"
    )

    print("-" * 65)

    for result in all_results:

        print(
            f"{result['Scenario']:<10}"
            f"{result['Algorithm']:<12}"
            f"{result['Execution Time (s)']:<12.4f}"
            f"{result['Pareto Solutions']:<10}"
            f"{result['Valid Pareto Solutions']:<10}"
            f"{str(result['Selected Route Valid']):<12}"
        )

    print("\nResults saved successfully!")
    print("File:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
