
import numpy as np
import networkx as nx

from pymoo.core.problem import ElementwiseProblem
from pymoo.algorithms.moo.nsga2 import NSGA2
from pymoo.optimize import minimize

from pymoo.operators.sampling.rnd import IntegerRandomSampling
from pymoo.operators.crossover.sbx import SBX
from pymoo.operators.mutation.pm import PM
from pymoo.operators.repair.rounding import RoundingRepair

from evaluation.objectives import evaluate_route


class RouteOptimizationProblem(ElementwiseProblem):

    def __init__(self, graph, candidate_paths):

        self.graph = graph
        self.candidate_paths = candidate_paths

        super().__init__(
            n_var=1,
            n_obj=5,
            n_ieq_constr=0,
            xl=0,
            xu=len(candidate_paths) - 1,
            vtype=int
        )

    def _evaluate(self, x, out, *args, **kwargs):

        # Convert the decision variable into a candidate route index.
        route_index = int(round(float(x[0])))

        route_index = max(
            0,
            min(route_index, len(self.candidate_paths) - 1)
        )

        path = self.candidate_paths[route_index]

        metrics = evaluate_route(self.graph, path)

        # Pymoo minimizes every objective.
        # Resilience is represented as resilience loss.
        out["F"] = np.array([
            metrics["Latency"],
            metrics["Energy"],
            metrics["Resilience Loss"],
            metrics["Recovery Time"],
            metrics["Communication Overhead"]
        ])


def generate_candidate_paths(
    graph,
    source,
    target,
    max_candidates=100
):
    """
    Generate feasible simple paths between source and target.

    Failed nodes are already removed from the supplied graph.
    """

    if source not in graph or target not in graph:
        return []

    if not nx.has_path(graph, source, target):
        return []

    paths = []

    path_generator = nx.shortest_simple_paths(
        graph,
        source,
        target,
        weight="weight"
    )

    for path in path_generator:

        paths.append(path)

        if len(paths) >= max_candidates:
            break

    return paths


def select_compromise_solution(pareto_solutions):
    """
    Select one balanced route from the Pareto front.

    All objectives are normalized before calculating
    the distance from the ideal solution.
    """

    if not pareto_solutions:
        return None

    objective_matrix = np.array([
        solution["objectives"]
        for solution in pareto_solutions
    ], dtype=float)

    minimum = objective_matrix.min(axis=0)
    maximum = objective_matrix.max(axis=0)

    ranges = maximum - minimum
    ranges[ranges == 0] = 1.0

    normalized = (objective_matrix - minimum) / ranges

    # Equal importance is assigned to all five objectives.
    distances = np.sqrt(
        np.sum(normalized ** 2, axis=1)
    )

    best_index = int(np.argmin(distances))

    return pareto_solutions[best_index]


def run_nsga2(
    graph,
    source,
    target,
    max_candidates=100,
    population_size=80,
    generations=100,
    seed=42
):
    """
    Execute NSGA-II and return the Pareto-optimal routes.
    """

    candidate_paths = generate_candidate_paths(
        graph,
        source,
        target,
        max_candidates
    )

    if not candidate_paths:
        return {
            "pareto_solutions": [],
            "selected_solution": None,
            "candidate_count": 0
        }

    # A single feasible route needs no evolutionary search.
    if len(candidate_paths) == 1:

        path = candidate_paths[0]
        metrics = evaluate_route(graph, path)

        solution = {
            "path": path,
            "metrics": metrics,
            "objectives": [
                metrics["Latency"],
                metrics["Energy"],
                metrics["Resilience Loss"],
                metrics["Recovery Time"],
                metrics["Communication Overhead"]
            ]
        }

        return {
            "pareto_solutions": [solution],
            "selected_solution": solution,
            "candidate_count": 1
        }

    problem = RouteOptimizationProblem(
        graph,
        candidate_paths
    )

    algorithm = NSGA2(
        pop_size=population_size,
        sampling=IntegerRandomSampling(),
        crossover=SBX(
            prob=0.9,
            eta=15,
            vtype=float,
            repair=RoundingRepair()
        ),
        mutation=PM(
            prob=1.0,
            eta=20,
            vtype=float,
            repair=RoundingRepair()
        ),
        eliminate_duplicates=True
    )

    result = minimize(
        problem,
        algorithm,
        termination=("n_gen", generations),
        seed=seed,
        verbose=False
    )

    pareto_solutions = []

    if result.X is None:
        return {
            "pareto_solutions": [],
            "selected_solution": None,
            "candidate_count": len(candidate_paths)
        }

    decision_variables = np.atleast_2d(result.X)

    seen_paths = set()

    for individual in decision_variables:

        route_index = int(round(float(individual[0])))

        route_index = max(
            0,
            min(route_index, len(candidate_paths) - 1)
        )

        path = candidate_paths[route_index]

        path_key = tuple(path)

        if path_key in seen_paths:
            continue

        seen_paths.add(path_key)

        metrics = evaluate_route(graph, path)

        pareto_solutions.append({
            "path": path,
            "metrics": metrics,
            "objectives": [
                metrics["Latency"],
                metrics["Energy"],
                metrics["Resilience Loss"],
                metrics["Recovery Time"],
                metrics["Communication Overhead"]
            ]
        })

    selected_solution = select_compromise_solution(
        pareto_solutions
    )

    return {
        "pareto_solutions": pareto_solutions,
        "selected_solution": selected_solution,
        "candidate_count": len(candidate_paths)
    }
