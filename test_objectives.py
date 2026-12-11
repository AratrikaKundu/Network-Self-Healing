
import time

from network.topology import create_network, get_shortest_path
from evaluation.objectives import calculate_all_objectives


# Create the original network
original_graph = create_network()

original_path = get_shortest_path(original_graph)

print("Original path:", original_path)


# Simulate failure of two intermediate nodes
failed_nodes = original_path[1:3]

active_graph = original_graph.copy()
active_graph.remove_nodes_from(failed_nodes)

print("Failed nodes:", failed_nodes)


# Find the recovery route and measure its computation time
start_time = time.perf_counter()

recovery_path = get_shortest_path(active_graph)

end_time = time.perf_counter()

computation_time_ms = (end_time - start_time) * 1000

print("Recovery path:", recovery_path)


# Calculate all 10 metrics
results = calculate_all_objectives(
    original_graph=original_graph,
    active_graph=active_graph,
    path=recovery_path,
    original_path=original_path,
    failed_nodes=failed_nodes,
    computation_time_ms=computation_time_ms
)


# Display results
print("\nNETWORK SELF-HEALING EVALUATION")

for metric, value in results.items():

    print(f"{metric}: {value}")
