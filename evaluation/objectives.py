
def evaluate_route(graph, path):
    """
    Calculate the five optimization objectives for a route.

    Objectives:
    1. Latency                 - minimize
    2. Energy consumption      - minimize
    3. Resilience loss         - minimize (equivalent to maximizing reliability)
    4. Estimated recovery time - minimize
    5. Communication overhead  - minimize
    """

    if not path or len(path) < 2:
        raise ValueError("A valid route must contain at least two nodes.")

    total_latency = 0.0
    total_energy = 0.0
    route_reliability = 1.0

    for i in range(len(path) - 1):

        u = path[i]
        v = path[i + 1]

        edge = graph[u][v]

        total_latency += float(edge["latency"])
        total_energy += float(edge["energy"])

        packet_loss = float(edge["packet_loss"])

        route_reliability *= (1.0 - packet_loss)

    hops = len(path) - 1

    # Lower resilience loss means higher route reliability.
    resilience_loss = 1.0 - route_reliability

    # Estimated recovery time:
    # latency plus a small processing/reconfiguration cost per hop.
    estimated_recovery_time = total_latency + (0.5 * hops)

    # Communication overhead proxy:
    # two control-message transmissions per hop.
    communication_overhead = 2 * hops

    return {
        "Latency": total_latency,
        "Energy": total_energy,
        "Resilience": route_reliability,
        "Resilience Loss": resilience_loss,
        "Recovery Time": estimated_recovery_time,
        "Communication Overhead": communication_overhead
    }
