
import networkx as nx

from network.topology import create_network
from optimization.nsga2 import run_nsga2


SOURCE = "S"
TARGET = "T"


# Create the original network.
original_graph = create_network()

# Find the original shortest path.
original_path = nx.shortest_path(
    original_graph,
    source=SOURCE,
    target=TARGET,
    weight="weight",
)

print("\nOriginal shortest path:", original_path)


# Simulate failure of the first two intermediate nodes.
failed_nodes = original_path[1:3]

print("Failed nodes:", failed_nodes)


# Create the active network after failure.
active_graph = original_graph.copy()
active_graph.remove_nodes_from(failed_nodes)


# Run NSGA-II.
print("\nRunning NSGA-II...")

solutions = run_nsga2(
    original_graph=original_graph,
    active_graph=active_graph,
    original_path=original_path,
    failed_nodes=failed_nodes,
    source=SOURCE,
    target=TARGET,
    population_size=40,
    generations=100,
)


# Display Pareto-optimal solutions.
print("\n========== NSGA-II RESULTS ==========")

print("Number of Pareto solutions:", len(solutions))

for index, solution in enumerate(solutions, start=1):

    print(f"\nSolution {index}")
    print("Recovery path:", solution["path"])

    print("Latency:", solution["latency"])
    print("Energy:", solution["energy"])
    print("Resilience:", solution["resilience"])
    print("Recovery time:", solution["recovery_time"], "ms")
    print(
        "Communication overhead:",
        solution["communication_overhead_kb"],
        "KB"
    )

    print("Path cost:", solution["path_cost"])
    print("Hops:", solution["hops"])
    print("Packet loss:", solution["packet_loss"])
    print("Connectivity:", solution["connectivity"])
