
import networkx as nx

SOURCE = "S"
TARGET = "T"


def create_network():

    graph = nx.Graph()

    # Each link has:
    # weight       = routing cost
    # latency      = transmission delay in milliseconds
    # energy       = estimated energy consumption
    # packet_loss  = packet loss probability (0 to 1)

    edges = [
        ("S", "A", 2, 4, 3.0, 0.010),
        ("S", "B", 4, 2, 2.0, 0.005),
        ("A", "C", 2, 3, 2.0, 0.010),
        ("B", "C", 1, 5, 2.5, 0.008),
        ("C", "D", 2, 3, 3.0, 0.012),
        ("D", "E", 2, 4, 2.0, 0.005),
        ("A", "E", 8, 8, 4.0, 0.020),
        ("B", "F", 3, 2, 3.0, 0.002),
        ("F", "E", 2, 4, 2.0, 0.005),
        ("E", "T", 2, 3, 2.0, 0.005),
        ("D", "T", 5, 6, 3.5, 0.015)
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
