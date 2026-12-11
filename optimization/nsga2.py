
import itertools
import numpy as np
import networkx as nx

from pymoo.core.problem import Problem
from pymoo.algorithms.moo.nsga2 import NSGA2
from pymoo.optimize import minimize

from pymoo.operators.sampling.rnd import IntegerRandomSampling
from pymoo.operators.crossover.sbx import SBX
from pymoo.operators.mutation.pm import PM
from pymoo.operators.repair.rounding import RoundingRepair

from evaluation.objectives import (
    calculate_all_objectives,
    get_objective_vector,
)


def enumerate_recovery_paths(
    active_graph,
    source,
    target,
    max_paths=5000,
):
    """
    Generate feasible simple paths in the active network.
    Failed nodes must already have been removed from active_graph.
    """
    if source not in active_graph or target not in active_graph:
        return []

    if not nx.has_path(active_graph, source, target):
        return []

    paths = itertools.islice(
        nx.all_simple_paths(
            active_graph,
            source=source,
            target=target,
            cutoff=active_graph.number_of_nodes() - 1,
        ),
        max_paths,
    )

    return [list(path) for path in paths]


class NetworkRecoveryProblem(Problem):

    def __init__(
        self,
        original_graph,
        active_graph,
        original_path,
        recovery_paths,
        failed_nodes,
        source,
        target,
    ):

        self.original_graph = original_graph
        self.active_graph = active_graph
        self.original_path = original_path
        self.recovery_paths = recovery_paths
        self.failed_nodes = failed_nodes
        self.source = source
        self.target = target

        super().__init__(
            n_var=1,
            n_obj=5,
            n_constr=0,
            xl=np.array([0]),
            xu=np.array([len(recovery_paths) - 1]),
            vtype=int,
        )

    def _evaluate(self, X, out, *args, **kwargs):

        objective_values = []

        for candidate in X:

            # Convert the integer chromosome into a valid path index.
            path_index = int(round(candidate[0]))
            path_index = max(
                0,
                min(path_index, len(self.recovery_paths) - 1)
            )

            recovery_path = self.recovery_paths[path_index]

            metrics = calculate_all_objectives(
                original_graph=self.original_graph,
                active_graph=self.active_graph,
                original_path=self.original_path,
                recovery_path=recovery_path,
                failed_nodes=self.failed_nodes,
                source=self.source,
                target=self.target,
            )

            objective_values.append(
                get_objective_vector(metrics)
            )

        out["F"] = np.array(objective_values)


def run_nsga2(
    original_graph,
    active_graph,
    original_path,
    failed_nodes=None,
    source="S",
    target="T",
    population_size=40,
    generations=100,
    seed=42,
    max_paths=5000,
):
    """
    Run NSGA-II to find Pareto-optimal network recovery routes.

    Returns a list of dictionaries containing each selected
    recovery path and its calculated performance metrics.
    """

    if failed_nodes is None:
        failed_nodes = []

    recovery_paths = enumerate_recovery_paths(
        active_graph,
        source,
        target,
        max_paths,
    )

    if not recovery_paths:
        raise ValueError(
            "No feasible recovery path exists between source and target."
        )

    # If only one feasible path exists, there is nothing to optimize.
    if len(recovery_paths) == 1:

        path = recovery_paths[0]

        metrics = calculate_all_objectives(
            original_graph,
            active_graph,
            original_path,
            path,
            failed_nodes,
            source,
            target,
        )

        return [{"path": path, **metrics}]

    problem = NetworkRecoveryProblem(
        original_graph=original_graph,
        active_graph=active_graph,
        original_path=original_path,
        recovery_paths=recovery_paths,
        failed_nodes=failed_nodes,
        source=source,
        target=target,
    )

    algorithm = NSGA2(
        pop_size=population_size,

        sampling=IntegerRandomSampling(),

        crossover=SBX(
            prob=0.9,
            eta=15,
            vtype=float,
            repair=RoundingRepair(),
        ),

        mutation=PM(
            eta=20,
            vtype=float,
            repair=RoundingRepair(),
        ),

        eliminate_duplicates=True,
    )

    result = minimize(
        problem,
        algorithm,
        termination=("n_gen", generations),
        seed=seed,
        verbose=False,
    )

    if result.X is None:
        raise RuntimeError("NSGA-II did not return any solutions.")

    solution_indices = np.atleast_2d(result.X)

    pareto_solutions = []
    seen_paths = set()

    for solution in solution_indices:

        path_index = int(round(solution[0]))
        path_index = max(
            0,
            min(path_index, len(recovery_paths) - 1)
        )

        recovery_path = recovery_paths[path_index]
        path_key = tuple(recovery_path)

        if path_key in seen_paths:
            continue

        seen_paths.add(path_key)

        metrics = calculate_all_objectives(
            original_graph=original_graph,
            active_graph=active_graph,
            original_path=original_path,
            recovery_path=recovery_path,
            failed_nodes=failed_nodes,
            source=source,
            target=target,
        )

        pareto_solutions.append({
            "path": recovery_path,
            **metrics,
        })

    return pareto_solutions
