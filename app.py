
import streamlit as st
import networkx as nx
import plotly.graph_objects as go

from network.topology import create_network, get_shortest_path
from optimization.nsga2 import run_nsga2


# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Network Self-Healing Simulator",
    page_icon="🌐",
    layout="wide"
)

st.title("Network Self-Healing Simulator")

st.markdown(
    """
    An interactive simulation of network failures, shortest-path
    routing and network recovery.
    """
)


# ==================================================
# 2. CREATE NETWORK
# ==================================================

G = create_network()

SOURCE = "S"
TARGET = "T"


# ==================================================
# 3. SESSION STATE
# ==================================================

if "failed_nodes" not in st.session_state:
    st.session_state.failed_nodes = []

if "healed" not in st.session_state:
    st.session_state.healed = False


# ==================================================
# 4. ROUTING FUNCTIONS
# ==================================================

def calculate_route_details(graph, path):
    """
    Calculate total routing cost and individual
    edge costs for a given path.
    """

    if not path or len(path) < 2:
        return [], 0

    rows = []
    total_cost = 0

    for i in range(len(path) - 1):
        u = path[i]
        v = path[i + 1]

        edge_cost = graph[u][v]["weight"]
        total_cost += edge_cost

        rows.append({
            "Link": f"{u} → {v}",
            "Weight": edge_cost
        })

    return rows, total_cost


# Calculate original shortest path

original_path = get_shortest_path(G, SOURCE, TARGET)

original_details, original_cost = calculate_route_details(
    G,
    original_path
)


# ==================================================
# 5. SIDEBAR CONTROLS
# ==================================================

st.sidebar.header("Network Controls")

st.sidebar.markdown(
    "Simulate network faults and recovery."
)

if st.sidebar.button("Simulate Failure", use_container_width=True):

    candidates = original_path[1:-1]

    if len(candidates) >= 2:
        st.session_state.failed_nodes = candidates[:2]
        st.session_state.healed = False

    else:
        st.sidebar.warning("Not enough intermediate nodes.")


if st.sidebar.button("Run Self-Healing", use_container_width=True):

    if st.session_state.failed_nodes:
        st.session_state.healed = True

    else:
        st.sidebar.warning("Simulate a failure first.")


if st.sidebar.button("Restore Network", use_container_width=True):

    st.session_state.failed_nodes = []
    st.session_state.healed = False


# ==================================================
# 6. SIMULATE NODE FAILURE
# ==================================================

active_graph = G.copy()

for node in st.session_state.failed_nodes:
    if node in active_graph:
        active_graph.remove_node(node)


network_connected = (
    SOURCE in active_graph
    and TARGET in active_graph
    and nx.has_path(active_graph, SOURCE, TARGET)
)


# ==================================================
# 7. BASELINE AND NSGA-II RECOVERY CALCULATIONS
# ==================================================

# Initialize all recovery variables before visualization.

baseline_recovery_path = []
recovery_path = []

baseline_details = []
baseline_cost = 0

recovery_details = []
recovery_cost = 0

selected_solution = None

nsga_result = {
    "pareto_solutions": [],
    "selected_solution": None,
    "candidate_count": 0
}

if st.session_state.healed and network_connected:

    # ----------------------------------------------
    # Dijkstra baseline recovery
    # ----------------------------------------------

    baseline_recovery_path = get_shortest_path(
        active_graph,
        SOURCE,
        TARGET
    )

    baseline_details, baseline_cost = calculate_route_details(
        active_graph,
        baseline_recovery_path
    )

    # ----------------------------------------------
    # NSGA-II multi-objective optimization
    # ----------------------------------------------

    nsga_result = run_nsga2(
        graph=active_graph,
        source=SOURCE,
        target=TARGET,
        max_candidates=100,
        population_size=80,
        generations=100,
        seed=42
    )

    selected_solution = nsga_result["selected_solution"]

    if selected_solution is not None:
        recovery_path = selected_solution["path"]

    else:
        # Use Dijkstra as a fallback if NSGA-II
        # does not return a selected solution.
        recovery_path = baseline_recovery_path

recovery_details, recovery_cost = calculate_route_details(
    active_graph,
    recovery_path
)


# ==================================================
# 8. NETWORK TOPOLOGY VISUALIZATION
# ==================================================

# IMPORTANT:
# Visualization is deliberately placed here,
# immediately after the title and introduction,
# before Network Overview and all other sections.

st.divider()

st.subheader("Network Topology Visualization")

st.markdown(
    """
    The graph below displays the network connections.
    The original shortest path, failed nodes and recovery path
    are highlighted using different colours.
    """
)


# ----------------------------------------------
# Calculate node positions
# ----------------------------------------------

pos = nx.spring_layout(
    G,
    seed=42,
    k=0.9
)


# ----------------------------------------------
# Classify edges
# ----------------------------------------------

normal_edges = []
original_edges = []
recovery_edges = []

original_edge_set = {
    frozenset((original_path[i], original_path[i + 1]))
    for i in range(len(original_path) - 1)
}

recovery_edge_set = {
    frozenset((recovery_path[i], recovery_path[i + 1]))
    for i in range(len(recovery_path) - 1)
}


for u, v in G.edges():

    edge = frozenset((u, v))

    if (
        u in st.session_state.failed_nodes
        or v in st.session_state.failed_nodes
    ):
        normal_edges.append((u, v))

    elif edge in recovery_edge_set:
        recovery_edges.append((u, v))

    elif edge in original_edge_set:
        original_edges.append((u, v))

    else:
        normal_edges.append((u, v))


# ----------------------------------------------
# Edge drawing helper
# ----------------------------------------------

def create_edge_trace(edges, color, width, name):

    x_values = []
    y_values = []

    for u, v in edges:

        x_values.extend([
            pos[u][0],
            pos[v][0],
            None
        ])

        y_values.extend([
            pos[u][1],
            pos[v][1],
            None
        ])

    return go.Scatter(
        x=x_values,
        y=y_values,
        mode="lines",
        line=dict(
            color=color,
            width=width
        ),
        name=name,
        hoverinfo="none"
    )


# ----------------------------------------------
# Create edge traces
# ----------------------------------------------

normal_trace = create_edge_trace(
    normal_edges,
    "#777777",
    1.5,
    "Other links"
)

original_trace = create_edge_trace(
    original_edges,
    "dodgerblue",
    4,
    "Original shortest path"
)

recovery_trace = create_edge_trace(
    recovery_edges,
    "lime",
    4,
    "Recovery path"
)


# ----------------------------------------------
# Node drawing
# ----------------------------------------------

node_x = []
node_y = []
node_colors = []
node_hover = []

for node in G.nodes():

    node_x.append(pos[node][0])
    node_y.append(pos[node][1])

    if node in st.session_state.failed_nodes:

        node_colors.append("red")
        node_status = "Failed"

    elif node in recovery_path:

        node_colors.append("lime")
        node_status = "Recovery route"

    elif node in original_path:

        node_colors.append("dodgerblue")
        node_status = "Original route"

    else:

        node_colors.append("gray")
        node_status = "Operational"

    node_hover.append(
        f"Node: {node}<br>Status: {node_status}"
    )


node_trace = go.Scatter(
    x=node_x,
    y=node_y,
    mode="markers+text",
    text=list(G.nodes()),
    textposition="top center",
    hovertext=node_hover,
    hoverinfo="text",
    name="Network nodes",
    marker=dict(
        size=34,
        color=node_colors,
        line=dict(
            width=2,
            color="white"
        )
    )
)


# ----------------------------------------------
# Final graph
# ----------------------------------------------

fig = go.Figure(
    data=[
        normal_trace,
        original_trace,
        recovery_trace,
        node_trace
    ]
)

fig.update_layout(
    title="Network Routing and Self-Healing",
    template="plotly_dark",
    height=680,
    showlegend=True,
    legend=dict(
        orientation="h",
        yanchor="bottom",
        y=1.02,
        xanchor="center",
        x=0.5
    ),
    margin=dict(
        l=20,
        r=20,
        t=90,
        b=20
    ),
    xaxis=dict(visible=False),
    yaxis=dict(visible=False)
)

st.plotly_chart(
    fig,
    use_container_width=True
)


# ----------------------------------------------
# Graph legend
# ----------------------------------------------

st.markdown(
    """
    **Node and link legend**

    - <span style="color:dodgerblue">● Blue</span> — Original shortest path
    - <span style="color:red">● Red</span> — Failed node
    - <span style="color:lime">● Green</span> — Recovery path
    - <span style="color:gray">● Grey</span> — Other operational links
    """,
    unsafe_allow_html=True
)


# ==================================================
# 9. NETWORK OVERVIEW
# ==================================================

st.divider()

st.subheader("Network Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Nodes",
    G.number_of_nodes()
)

col2.metric(
    "Total Links",
    G.number_of_edges()
)

col3.metric(
    "Failed Nodes",
    len(st.session_state.failed_nodes)
)

if recovery_path:

    status = "Recovered"

elif st.session_state.failed_nodes:

    status = "Fault Detected"

else:

    status = "Normal"

col4.metric(
    "Network Status",
    status
)


# ==================================================
# 10. INITIAL SHORTEST PATH
# ==================================================

st.divider()

st.subheader("Initial Shortest Path")

st.markdown(
    """
    Before any failure occurs, the simulator calculates the
    shortest route from the source node **S** to the destination
    node **T** using Dijkstra's shortest-path algorithm.
    """
)

if original_path:

    col1, col2 = st.columns(2)

    col1.metric(
        "Initial Shortest Path Cost",
        original_cost
    )

    col2.metric(
        "Number of Hops",
        len(original_path) - 1
    )

    st.markdown("**Initial Shortest Path:**")

    st.code(" → ".join(original_path))

    st.markdown("#### How is the initial cost calculated?")

    st.write(
        "The routing cost of a path is the sum of the "
        "weights of all links used in that path."
    )

    st.latex(
        r"C(P) = \sum_{(u,v)\in P} w(u,v)"
    )

    st.write("Individual link costs:")

    st.table(original_details)

    cost_expression = " + ".join(
        str(row["Weight"]) for row in original_details
    )

    st.success(
        f"Total Cost = {cost_expression} = {original_cost}"
    )

    with st.expander("How does Dijkstra's algorithm work?"):

        st.markdown(
            """
            1. Start from the source node S with distance 0.
            2. Assign a tentative distance to neighbouring nodes.
            3. Select the unvisited node with the smallest known distance.
            4. Update the distances of its neighbours if a shorter
               route is found.
            5. Continue until the destination T is reached.

            The algorithm returns the path with the minimum sum
            of edge weights.

            **In this project:** NetworkX performs this calculation
            using `weight="weight"`.
            """
        )

else:

    st.error("No initial route exists between S and T.")


# ==================================================
# 11. NETWORK FAILURE DETECTION
# ==================================================

st.divider()

st.subheader("Network Failure Detection")

if st.session_state.failed_nodes:

    st.write(
        "**Failed Nodes:**",
        ", ".join(st.session_state.failed_nodes)
    )

    st.error(
        "The original shortest path has been disrupted "
        "because one or more of its nodes have failed."
    )

    if network_connected:

        st.warning(
            "The network is still connected. An alternative "
            "route between S and T exists."
        )

    else:

        st.error(
            "The source and destination are disconnected. "
            "No alternative route is currently available."
        )

else:

    st.success(
        "No failures detected. The network is operating normally."
    )


# ==================================================
# 12. SELF-HEALING AND RECOVERY
# ==================================================

st.divider()

st.subheader("Self-Healing and Recovery")

if (
    st.session_state.failed_nodes
    and not st.session_state.healed
):

    st.info(
        "Click 'Run Self-Healing' in the sidebar to start "
        "baseline and NSGA-II recovery."
    )


if st.session_state.healed:

    if not network_connected:

        st.error(
            "Self-healing could not find a route because "
            "the source and destination are disconnected."
        )

    elif recovery_path:

        if selected_solution is not None:

            st.success(
                "NSGA-II successfully selected an optimized recovery route!"
            )

            st.markdown("### Selected NSGA-II Recovery Path")

        else:

            st.warning(
                "NSGA-II did not return a selected solution. "
                "The Dijkstra recovery route is being displayed instead."
            )

            st.markdown("### Dijkstra Fallback Recovery Path")

        st.code(" → ".join(recovery_path))

        # ------------------------------------------
        # Baseline vs optimized routing
        # ------------------------------------------

        st.markdown("### Dijkstra vs NSGA-II")

        col1, col2 = st.columns(2)

        col1.metric(
            "Dijkstra Recovery Cost",
            baseline_cost
        )

        col2.metric(
            "Selected Recovery Route Cost",
            recovery_cost
        )

        st.write(
            f"Number of candidate routes evaluated: "
            f"{nsga_result['candidate_count']}"
        )

        # ------------------------------------------
        # Objective values
        # ------------------------------------------

        if selected_solution is not None:

            metrics = selected_solution["metrics"]

            st.markdown("### Optimized Route Performance")

            objective_rows = [
                {
                    "Objective": "Latency",
                    "Value": round(metrics["Latency"], 4),
                    "Goal": "Minimize"
                },
                {
                    "Objective": "Energy Consumption",
                    "Value": round(metrics["Energy"], 4),
                    "Goal": "Minimize"
                },
                {
                    "Objective": "Network Resilience",
                    "Value": f"{metrics['Resilience'] * 100:.2f}%",
                    "Goal": "Maximize"
                },
                {
                    "Objective": "Estimated Recovery Time",
                    "Value": round(metrics["Recovery Time"], 4),
                    "Goal": "Minimize"
                },
                {
                    "Objective": "Communication Overhead",
                    "Value": metrics["Communication Overhead"],
                    "Goal": "Minimize"
                }
            ]

            st.table(objective_rows)

            # --------------------------------------
            # Pareto front
            # --------------------------------------

            st.markdown("### NSGA-II Pareto Solutions")

            pareto_solutions = nsga_result["pareto_solutions"]

            pareto_rows = []

            for index, solution in enumerate(pareto_solutions):

                route_metrics = solution["metrics"]

                pareto_rows.append({
                    "Solution": index + 1,
                    "Route": " → ".join(solution["path"]),
                    "Latency": round(route_metrics["Latency"], 3),
                    "Energy": round(route_metrics["Energy"], 3),
                    "Resilience (%)": round(
                        route_metrics["Resilience"] * 100, 2
                    ),
                    "Recovery Time": round(
                        route_metrics["Recovery Time"], 3
                    ),
                    "Communication Overhead": (
                        route_metrics["Communication Overhead"]
                    )
                })

            if pareto_rows:

                st.dataframe(
                    pareto_rows,
                    use_container_width=True,
                    hide_index=True
                )

                st.caption(
                    "The Pareto solutions represent non-dominated routes: "
                    "improving one objective may worsen another."
                )

            else:

                st.info("No Pareto solutions were returned.")

        # ------------------------------------------
        # Cost comparison
        # ------------------------------------------

        st.markdown("### Routing Cost Comparison")

        comparison_fig = go.Figure(
            data=[
                go.Bar(
                    x=[
                        "Dijkstra",
                        "Selected Recovery"
                    ],
                    y=[
                        baseline_cost,
                        recovery_cost
                    ],
                    marker_color=[
                        "dodgerblue",
                        "lime"
                    ],
                    text=[
                        str(baseline_cost),
                        str(recovery_cost)
                    ],
                    textposition="auto"
                )
            ]
        )

        comparison_fig.update_layout(
            title="Baseline vs Selected Recovery Routing Cost",
            template="plotly_dark",
            yaxis_title="Total Routing Cost",
            height=350
        )

        st.plotly_chart(
            comparison_fig,
            use_container_width=True
        )

    else:

        st.error("No recovery route could be found.")


# ==================================================
# 13. PROJECT METHODOLOGY
# ==================================================

st.divider()

with st.expander("Project Methodology: How the simulator works"):

    st.markdown(
        """
        **Stage 1 — Network Construction**

        A graph is created using NetworkX. Nodes represent
        network devices and edges represent communication links.

        **Stage 2 — Initial Routing**

        Dijkstra's algorithm identifies the minimum-cost
        route between the source and destination.

        **Stage 3 — Fault Simulation**

        Selected intermediate nodes are removed from a copy
        of the original graph to simulate node failure.

        **Stage 4 — Fault Detection**

        The simulator checks whether the source can still
        communicate with the destination.

        **Stage 5 — Baseline Recovery**

        Dijkstra's algorithm finds an alternative route after
        the failed nodes are removed.

        **Stage 6 — Multi-Objective Optimization**

        NSGA-II, implemented using pymoo, evaluates feasible
        recovery routes against five objectives: latency,
        energy consumption, resilience, recovery time and
        communication overhead.

        **Stage 7 — Performance Evaluation**

        The selected NSGA-II solution is compared with the
        Dijkstra baseline, and the Pareto-optimal solutions
        are displayed.
        """
    )
