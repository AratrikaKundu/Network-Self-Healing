
import streamlit as st
import networkx as nx
import plotly.graph_objects as go
import random

# --------------------------------
# PAGE CONFIGURATION
# --------------------------------

st.set_page_config(
    page_title="Network Self-Healing Simulator",
    page_icon="🌐",
    layout="wide"
)

st.title("Network Self-Healing Simulator")
st.markdown("Interactive network failure detection and recovery")

# --------------------------------
# CREATE NETWORK
# --------------------------------

def create_network():

    G = nx.Graph()

    edges = [
        ("S", "A", 2),
        ("S", "B", 4),
        ("A", "C", 2),
        ("B", "C", 1),
        ("C", "D", 2),
        ("D", "E", 2),
        ("A", "E", 8),
        ("B", "F", 3),
        ("F", "E", 2),
        ("E", "T", 2),
        ("D", "T", 5)
    ]

    for u, v, weight in edges:
        G.add_edge(u, v, weight=weight)

    return G


# --------------------------------
# NETWORK STATE
# --------------------------------

if "graph" not in st.session_state:
    st.session_state.graph = create_network()

if "failed_nodes" not in st.session_state:
    st.session_state.failed_nodes = []

if "healed" not in st.session_state:
    st.session_state.healed = False

G = st.session_state.graph
SOURCE = "S"
TARGET = "T"

# --------------------------------
# SHORTEST PATH
# --------------------------------

def get_shortest_path(graph):
    try:
        return nx.shortest_path(
            graph,
            SOURCE,
            TARGET,
            weight="weight"
        )
    except nx.NetworkXNoPath:
        return []


original_path = get_shortest_path(G)

# --------------------------------
# SIDEBAR CONTROLS
# --------------------------------

st.sidebar.header("Network Controls")

if st.sidebar.button("Simulate Failure"):

    candidates = original_path[1:-1]

    if len(candidates) >= 2:
        st.session_state.failed_nodes = candidates[:2]
        st.session_state.healed = False

    else:
        st.sidebar.warning("Not enough intermediate nodes.")

if st.sidebar.button("Run Self-Healing"):
    st.session_state.healed = True

if st.sidebar.button("Restore Network"):
    st.session_state.failed_nodes = []
    st.session_state.healed = False

# --------------------------------
# SIMULATE FAILURE
# --------------------------------

active_graph = G.copy()

for node in st.session_state.failed_nodes:
    active_graph.remove_node(node)
# Check whether source can still reach destination

network_connected = nx.has_path(
    active_graph,
    SOURCE,
    TARGET
)


# --------------------------------
# RECOVERY PATH
# --------------------------------

recovery_path = []

if st.session_state.healed:
    recovery_path = get_shortest_path(active_graph)

# --------------------------------
# NETWORK VISUALIZATION
# --------------------------------

pos = nx.spring_layout(G, seed=42)

edge_x = []
edge_y = []
edge_weights = []

for u, v, data in G.edges(data=True):
    edge_x.extend([pos[u][0], pos[v][0], None])
    edge_y.extend([pos[u][1], pos[v][1], None])
    edge_weights.append(data["weight"])

edge_trace = go.Scatter(
    x=edge_x,
    y=edge_y,
    mode="lines",
    line=dict(width=2, color="#888"),
    hoverinfo="none"
)

node_x = []
node_y = []
node_colors = []
node_labels = []

for node in G.nodes():

    node_x.append(pos[node][0])
    node_y.append(pos[node][1])

    if node in st.session_state.failed_nodes:
        node_colors.append("red")
    elif node in recovery_path:
        node_colors.append("lime")
    elif node in original_path:
        node_colors.append("dodgerblue")
    else:
        node_colors.append("gray")

    node_labels.append(node)

node_trace = go.Scatter(
    x=node_x,
    y=node_y,
    mode="markers+text",
    text=node_labels,
    textposition="top center",
    marker=dict(
        size=35,
        color=node_colors,
        line=dict(width=2, color="white")
    ),
    hoverinfo="text"
)

fig = go.Figure(
    data=[edge_trace, node_trace]
)

fig.update_layout(
    title="Network Topology",
    showlegend=False,
    template="plotly_dark",
    height=600,
    margin=dict(l=20, r=20, t=50, b=20),
    xaxis=dict(visible=False),
    yaxis=dict(visible=False)
)

st.plotly_chart(fig, use_container_width=True)
# --------------------------------
# NETWORK INFORMATION
# --------------------------------

col1, col2, col3 = st.columns(3)

col1.metric("Total Nodes", G.number_of_nodes())

col2.metric(
    "Failed Nodes",
    len(st.session_state.failed_nodes)
)

col3.metric(
    "Network Status",
    "Recovered" if st.session_state.healed
    else "Normal" if not st.session_state.failed_nodes
    else "Fault Detected"
)

st.subheader("Routing Information")

# Original shortest path
st.write(
    "**Original Shortest Path:**",
    " → ".join(original_path)
)

# Failed nodes
if st.session_state.failed_nodes:

    st.write(
        "**Failed Nodes:**",
        ", ".join(st.session_state.failed_nodes)
    )

    # Fault detection
    if network_connected:

        st.warning(
            "Fault detected! Original path is disrupted, "
            "but an alternative route is available."
        )

    else:

        st.error(
            "Critical failure! Source and destination "
            "are disconnected."
        )

else:

    st.success("Network operating normally.")

# Recovery information
if st.session_state.failed_nodes and not st.session_state.healed:

    st.info(
        "Run Self-Healing to calculate an alternative route."
    )

if recovery_path:

    st.success("Alternative route found!")

    st.write(
        "**Recovery Path:**",
        " → ".join(recovery_path)
    )

    recovery_cost = nx.path_weight(
        active_graph,
        recovery_path,
        weight="weight"
    )

    st.metric("Recovery Path Cost", recovery_cost)