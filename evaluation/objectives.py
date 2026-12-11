
import networkx as nx


# The five objectives passed to NSGA-II.
# pymoo minimizes every objective, so resilience is converted to 1 - resilience.
OBJECTIVE_NAMES = [
    "latency",
    "energy",
    "resilience",
    "recovery_time",
    "communication_overhead_kb",
]


def calculate_path_cost(graph, path):
    return sum(
        graph[u][v].get("weight", 1)
        for u, v in zip(path, path[1:])
    )


def calculate_hops(path):
    return max(0, len(path) - 1)


def calculate_disruption(original_path, recovery_path):
    original_edges = {
        tuple(sorted((u, v)))
        for u, v in zip(original_path, original_path[1:])
    }

    recovery_edges = {
        tuple(sorted((u, v)))
        for u, v in zip(recovery_path, recovery_path[1:])
    }

    return len(original_edges.symmetric_difference(recovery_edges))


def calculate_latency(graph, path):
    return sum(
        graph[u][v].get("latency", graph[u][v].get("weight", 1))
        for u, v in zip(path, path[1:])
    )


def calculate_energy(graph, path):
    return sum(
        graph[u][v].get("energy", 1.0)
        for u, v in zip(path, path[1:])
    )


def calculate_packet_loss(graph, path):
    success_probability = 1.0

    for u, v in zip(path, path[1:]):
        loss = graph[u][v].get("packet_loss", 0.0)
        success_probability *= (1.0 - loss)

    return (1.0 - success_probability) * 100.0


def calculate_connectivity(original_graph, active_graph):
    """
    Fraction of original nodes belonging to the largest
    connected component of the currently active network.
    """
    original_node_count = original_graph.number_of_nodes()

    if original_node_count == 0 or active_graph.number_of_nodes() == 0:
        return 0.0

    largest_component_size = max(
        len(component)
        for component in nx.connected_components(active_graph)
    )

    return largest_component_size / original_node_count


def calculate_resilience(active_graph, recovery_path, source="S", target="T"):
    """
    Measures whether the selected recovery route can tolerate
    another single intermediate-node failure.

    For every intermediate node on the selected route:
    1. Temporarily remove that node.
    2. Check whether source and target remain connected.
    3. Count how many such failures the network can tolerate.

    Returns a score between 0 and 1.
    """
    intermediate_nodes = recovery_path[1:-1]

    if not intermediate_nodes:
        return 1.0

    successful_recoveries = 0

    for node in intermediate_nodes:
        test_graph = active_graph.copy()
        test_graph.remove_node(node)

        if (
            source in test_graph
            and target in test_graph
            and nx.has_path(test_graph, source, target)
        ):
            successful_recoveries += 1

    return successful_recoveries / len(intermediate_nodes)


def calculate_recovery_time(failed_nodes, recovery_path):
    """
    Simulated recovery-time estimate in milliseconds.

    Assumptions:
    - Failure detection: 10 ms per failed node.
    - Route computation: 2 ms.
    - Route reconfiguration: 5 ms per recovery hop.

    These are simulation assumptions, not measured hardware timings.
    """
    detection_time = 10.0 * len(failed_nodes)
    computation_time = 2.0
    reconfiguration_time = 5.0 * calculate_hops(recovery_path)

    return detection_time + computation_time + reconfiguration_time


def calculate_communication_overhead(failed_nodes, recovery_path):
    """
    Estimates recovery control traffic.

    Assumptions:
    - 2 control messages per failed node.
    - 2 control messages per recovery hop.
    - Each message is estimated as 0.5 KB.
    """
    hops = calculate_hops(recovery_path)

    control_messages = (2 * len(failed_nodes)) + (2 * hops)
    overhead_kb = control_messages * 0.5

    return control_messages, overhead_kb


def calculate_all_objectives(
    original_graph,
    active_graph,
    original_path,
    recovery_path,
    failed_nodes=None,
    source="S",
    target="T",
):
    if failed_nodes is None:
        failed_nodes = []

    path_cost = calculate_path_cost(active_graph, recovery_path)
    hops = calculate_hops(recovery_path)

    disruption = calculate_disruption(
        original_path,
        recovery_path
    )

    latency = calculate_latency(active_graph, recovery_path)
    energy = calculate_energy(active_graph, recovery_path)

    packet_loss = calculate_packet_loss(
        active_graph,
        recovery_path
    )

    connectivity = calculate_connectivity(
        original_graph,
        active_graph
    )

    resilience = calculate_resilience(
        active_graph,
        recovery_path,
        source,
        target
    )

    recovery_time = calculate_recovery_time(
        failed_nodes,
        recovery_path
    )

    control_messages, communication_overhead_kb = (
        calculate_communication_overhead(
            failed_nodes,
            recovery_path
        )
    )

    return {
        "path_cost": path_cost,
        "hops": hops,
        "disruption": disruption,
        "latency": latency,
        "energy": energy,
        "packet_loss": packet_loss,
        "connectivity": connectivity,
        "resilience": resilience,
        "recovery_time": recovery_time,
        "control_messages": control_messages,
        "communication_overhead_kb": communication_overhead_kb,
    }


def get_objective_vector(metrics):
    """
    Returns the five values that NSGA-II must minimize.

    Resilience is maximized, so we minimize (1 - resilience).
    """
    return [
        metrics["latency"],
        metrics["energy"],
        1.0 - metrics["resilience"],
        metrics["recovery_time"],
        metrics["communication_overhead_kb"],
    ]
