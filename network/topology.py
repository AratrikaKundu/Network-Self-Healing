
import networkx as nx

SOURCE = "S"
TARGET = "T"


def create_network():

    graph = nx.Graph()

    # Each link has:
    # weight       = routing cost
    # latency      = transmission delay (ms)
    # energy       = estimated energy consumption
    # packet_loss  = packet loss probability (0 to 1)

    edges = [
        # Source connections
        ("S", "A", 2, 4, 3.0, 0.010),
        ("S", "B", 3, 3, 2.5, 0.005),
        ("S", "C", 4, 2, 3.0, 0.008),

        # First layer
        ("A", "D", 2, 3, 2.0, 0.010),
        ("A", "E", 4, 5, 3.0, 0.015),
        ("B", "D", 3, 4, 2.5, 0.008),
        ("B", "E", 2, 2, 2.0, 0.005),
        ("B", "F", 4, 3, 3.0, 0.012),
        ("C", "E", 3, 4, 2.5, 0.010),
        ("C", "F", 2, 3, 2.0, 0.006),

        # Middle layer
        ("D", "G", 3, 3, 2.5, 0.008),
        ("D", "H", 4, 5, 3.0, 0.012),
        ("E", "G", 2, 2, 2.0, 0.005),
        ("E", "H", 3, 4, 2.5, 0.010),
        ("E", "I", 4, 3, 3.0, 0.015),
        ("F", "H", 2, 3, 2.0, 0.006),
        ("F", "I", 3, 4, 2.5, 0.009),

        # Final layer
        ("G", "J", 2, 3, 2.0, 0.005),
        ("G", "K", 4, 4, 3.0, 0.012),
        ("H", "J", 3, 2, 2.5, 0.006),
        ("H", "K", 2, 3, 2.0, 0.005),
        ("H", "L", 4, 5, 3.0, 0.015),
        ("I", "K", 3, 3, 2.5, 0.008),
        ("I", "L", 2, 2, 2.0, 0.005),

        # Destination connections
        ("J", "T", 4, 4, 3.0, 0.010),
        ("K", "T", 3, 3, 2.5, 0.006),
        ("L", "T", 2, 4, 2.0, 0.008),

        # Additional intermediate node M
        ("J", "M", 2, 3, 2.0, 0.005),
        ("K", "M", 3, 2, 2.5, 0.006),
        ("L", "M", 2, 3, 2.0, 0.005),
        ("M", "T", 2, 2, 2.0, 0.004),

        # Extra connections for alternate routing
        ("D", "E", 5, 6, 3.5, 0.020),
        ("E", "F", 4, 5, 3.0, 0.015),
        ("G", "H", 4, 5, 3.0, 0.012),
        ("H", "I", 3, 4, 2.5, 0.010),
        ("J", "K", 5, 5, 3.5, 0.015),
        ("K", "L", 4, 4, 3.0, 0.012)
    ]

    for source, destination, weight, latency, energy, packet_loss in edges:

        graph.add_edge(
            source,
            destination,
            weight=weight,
            latency=latency,
            energy=energy,
            packet_loss=packet_loss
        )

    return graph


def get_shortest_path(graph, source=SOURCE, target=TARGET):

    try:
        return nx.shortest_path(
            graph,
            source=source,
            target=target,
            weight="weight"
        )

    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return []
