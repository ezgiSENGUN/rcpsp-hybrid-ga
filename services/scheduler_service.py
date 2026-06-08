"""
scheduler_service.py
Wraps the HGA and Standard GA for use by the Streamlit app.
"""
import time
import random
import numpy as np
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from parser import parse_mm
from hybrid_ga import (
    hybrid_ga, build_predecessors, schedule,
    random_individual, tournament_select, ppx_crossover,
    mutate, compute_resource_utilization, HGAResult
)


def run_standard_ga(project, pop_size=40, max_gen=80, seed=42) -> HGAResult:
    rng = random.Random(seed)
    np.random.seed(seed)
    pred = build_predecessors(project)
    t0 = time.time()
    population = [
        schedule(random_individual(project, rng, pred), project, pred)
        for _ in range(pop_size)
    ]
    population.sort(key=lambda x: x.makespan)
    n_elite = max(1, int(pop_size * 0.05))
    convergence = []
    for gen in range(max_gen):
        new_pop = []
        elites = [population[i].clone() for i in range(n_elite)]
        while len(new_pop) < pop_size - n_elite:
            p1 = tournament_select(population, 3, rng)
            p2 = tournament_select(population, 3, rng)
            if rng.random() < 0.80:
                c1, c2 = ppx_crossover(p1, p2, rng)
            else:
                c1, c2 = p1.clone(), p2.clone()
            c1 = schedule(mutate(c1, project, rng, pred, 0.05), project, pred)
            c2 = schedule(mutate(c2, project, rng, pred, 0.05), project, pred)
            new_pop.extend([c1, c2])
        population = elites + new_pop[:pop_size - n_elite]
        population.sort(key=lambda x: x.makespan)
        convergence.append(population[0].makespan)
    best = population[0]
    util = compute_resource_utilization(best, project)
    return HGAResult(
        best_makespan=best.makespan,
        best_schedule=best.start_times or {},
        best_modes={best.al[i]: best.ml[i] for i in range(len(best.al))},
        convergence=convergence,
        resource_util=util,
        runtime=time.time() - t0,
    )


def run_optimization(filepath, pop_size=100, max_gen=500, hc_iter=50,
                     crossover_rate=0.80, mutation_rate=0.05,
                     elite_frac=0.05, seed=42):
    project = parse_mm(filepath)

    ga_result = run_standard_ga(project, pop_size=40, max_gen=80, seed=seed)

    hga_result = hybrid_ga(
        project,
        pop_size=pop_size,
        max_generations=max_gen,
        hc_max_iter=hc_iter,
        crossover_rate=crossover_rate,
        mutation_rate=mutation_rate,
        elite_frac=elite_frac,
        seed=seed,
    )

    ga_ms  = ga_result.best_makespan
    hga_ms = hga_result.best_makespan
    lb     = project.mpm_time
    improvement = round((ga_ms - hga_ms) / ga_ms * 100, 2) if ga_ms > 0 else 0
    lb_gap = round((hga_ms - lb) / lb * 100, 2) if lb > 0 else 0
    r1 = round((hga_result.resource_util[0] if hga_result.resource_util else 0) * 100, 1)
    r2 = round((hga_result.resource_util[1] if len(hga_result.resource_util) > 1 else 0) * 100, 1)

    # Build schedule data for Gantt
    act_map = {a.idx: a for a in project.activities}
    gantt_data = []
    for job_idx, mode_idx in zip(
        list(hga_result.best_schedule.keys()),
        [hga_result.best_modes.get(j, 0) for j in hga_result.best_schedule.keys()]
    ):
        if job_idx in (1, project.n_jobs):
            continue
        t_start = hga_result.best_schedule[job_idx]
        act = act_map.get(job_idx)
        if act is None:
            continue
        m = min(mode_idx, act.n_modes - 1)
        dur = act.durations[m]
        r_req = act.renewable[m]
        gantt_data.append({
            'job': job_idx,
            'mode': m + 1,
            'start': t_start,
            'finish': t_start + dur,
            'duration': dur,
            'r1': r_req[0] if r_req else 0,
            'r2': r_req[1] if len(r_req) > 1 else 0,
        })

    return {
        'project': {
            'name': project.name,
            'n_jobs': project.n_jobs,
            'n_real': project.n_jobs - 2,
            'horizon': project.horizon,
            'n_renewable': project.n_renewable,
            'n_nonrenewable': project.n_nonrenewable,
            'renewable_cap': project.renewable_cap,
            'nonrenewable_cap': project.nonrenewable_cap,
            'mpm_time': project.mpm_time,
        },
        'metrics': {
            'ga_makespan': ga_ms,
            'hga_makespan': hga_ms,
            'lower_bound': lb,
            'lb_gap_pct': lb_gap,
            'improvement_pct': improvement,
            'r1_util': r1,
            'r2_util': r2,
            'runtime': round(hga_result.runtime, 2),
        },
        'ga_convergence':  ga_result.convergence,
        'hga_convergence': hga_result.convergence,
        'gantt_data': gantt_data,
        'best_schedule': {str(k): v for k, v in hga_result.best_schedule.items()},
        'best_modes':    {str(k): v for k, v in hga_result.best_modes.items()},
    }
