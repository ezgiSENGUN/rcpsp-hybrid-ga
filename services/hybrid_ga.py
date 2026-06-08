"""
hybrid_ga.py
------------
Hybrid Genetic Algorithm (HGA) for Multi-Mode RCPSP.

Chromosome: dual-layer
  Layer 1 (AL): precedence-feasible permutation of job indices
  Layer 2 (ML): mode assignment per job (0-based)

Scheduler : Serial Schedule Generation Scheme (SSGS)
Local search: Hill Climbing — mode swaps on elite individuals
"""

import random
import copy
import time
from dataclasses import dataclass
from typing import List, Tuple, Dict
import numpy as np

from parser import Project, Activity


# ──────────────────────────────────────────────────
# Data structures
# ──────────────────────────────────────────────────

@dataclass
class Individual:
    al: List[int]
    ml: List[int]
    makespan: int = 9999999
    start_times: Dict[int, int] = None

    def clone(self):
        ind = Individual(al=self.al[:], ml=self.ml[:], makespan=self.makespan)
        ind.start_times = copy.copy(self.start_times) if self.start_times else None
        return ind


@dataclass
class HGAResult:
    best_makespan: int
    best_schedule: Dict[int, int]
    best_modes: Dict[int, int]
    convergence: List[int]
    resource_util: List[float]
    runtime: float


# ──────────────────────────────────────────────────
# Utilities
# ──────────────────────────────────────────────────

def build_predecessors(project: Project) -> Dict[int, List[int]]:
    pred: Dict[int, List[int]] = {a.idx: [] for a in project.activities}
    for a in project.activities:
        for s in a.successors:
            pred[s].append(a.idx)
    return pred


def topo_sort(project: Project) -> List[int]:
    pred = build_predecessors(project)
    n = project.n_jobs
    real = list(range(2, n))
    in_deg = {j: 0 for j in real}
    succ_map: Dict[int, List[int]] = {a.idx: [] for a in project.activities}
    for a in project.activities:
        for s in a.successors:
            succ_map[a.idx].append(s)
    for j in real:
        for s in succ_map.get(j, []):
            if s in in_deg:
                in_deg[s] += 1
    queue = [j for j in real if in_deg[j] == 0]
    order = []
    while queue:
        queue.sort()
        j = queue.pop(0)
        order.append(j)
        for s in succ_map.get(j, []):
            if s in in_deg:
                in_deg[s] -= 1
                if in_deg[s] == 0:
                    queue.append(s)
    return order


def is_precedence_feasible(al: List[int], project: Project) -> bool:
    scheduled = set()
    pred = build_predecessors(project)
    scheduled.add(1)
    for j in al:
        if not all(p in scheduled for p in pred[j]):
            return False
        scheduled.add(j)
    return True


# ──────────────────────────────────────────────────
# Schedule Generation Scheme (SSGS)
# ──────────────────────────────────────────────────

def schedule(ind: Individual, project: Project,
             pred: Dict[int, List[int]]) -> Individual:
    act_map = {a.idx: a for a in project.activities}
    n_ren  = project.n_renewable
    n_nren = project.n_nonrenewable
    R_cap  = project.renewable_cap
    N_cap  = list(project.nonrenewable_cap)
    horizon = project.horizon

    start: Dict[int, int] = {}
    finish: Dict[int, int] = {}
    res_use = np.zeros((n_ren, horizon + 1), dtype=int)

    start[1] = 0
    finish[1] = 0

    for job_idx, mode_idx in zip(ind.al, ind.ml):
        act = act_map[job_idx]
        m = min(mode_idx, act.n_modes - 1)
        dur   = act.durations[m]
        r_req = act.renewable[m]
        n_req = act.nonrenewable[m]

        es = max((finish[p] for p in pred[job_idx] if p in finish), default=0)

        feasible_mode = all(n_req[k] <= N_cap[k] for k in range(n_nren))
        if not feasible_mode:
            found = False
            for alt_m in range(act.n_modes):
                alt_n = act.nonrenewable[alt_m]
                if all(alt_n[k] <= N_cap[k] for k in range(n_nren)):
                    m, dur, r_req, n_req = alt_m, act.durations[alt_m], act.renewable[alt_m], alt_n
                    found = True
                    break
            if not found:
                m = min(range(act.n_modes), key=lambda x: sum(act.nonrenewable[x]))
                dur, r_req, n_req = act.durations[m], act.renewable[m], act.nonrenewable[m]

        ind.ml[ind.al.index(job_idx)] = m

        if dur == 0:
            start[job_idx] = es
            finish[job_idx] = es
            continue

        t = es
        while t + dur <= horizon:
            ok = all(
                np.max(res_use[k, t:t+dur]) + r_req[k] <= R_cap[k]
                for k in range(n_ren) if r_req[k] > 0
            )
            if ok:
                break
            t += 1
        else:
            t = es

        start[job_idx]  = t
        finish[job_idx] = t + dur
        for k in range(n_nren):
            N_cap[k] -= n_req[k]
        for k in range(n_ren):
            if r_req[k] > 0:
                res_use[k, t:t+dur] += r_req[k]

    sink = project.n_jobs
    start[sink]  = max((finish[j] for j in finish), default=0)
    finish[sink] = start[sink]

    ind.makespan    = start[sink]
    ind.start_times = start
    return ind


def compute_resource_utilization(ind: Individual, project: Project) -> List[float]:
    if not ind.start_times or ind.makespan <= 0:
        return []
    act_map = {a.idx: a for a in project.activities}
    n_ren = project.n_renewable
    ms    = ind.makespan
    res_use = np.zeros((n_ren, ms), dtype=float)

    for job_idx, mode_idx in zip(ind.al, ind.ml):
        act = act_map[job_idx]
        m   = min(mode_idx, act.n_modes - 1)
        dur = act.durations[m]
        r_req = act.renewable[m]
        t = ind.start_times.get(job_idx, 0)
        if dur == 0:
            continue
        for k in range(n_ren):
            end = min(t + dur, ms)
            if end > t:
                res_use[k, t:end] += r_req[k]

    util = []
    for k in range(n_ren):
        cap = project.renewable_cap[k]
        util.append(float(np.mean(res_use[k]) / cap) if cap > 0 and ms > 0 else 0.0)
    return util


# ──────────────────────────────────────────────────
# Chromosome creation
# ──────────────────────────────────────────────────

def random_individual(project: Project, rng: random.Random,
                      pred: Dict[int, List[int]]) -> Individual:
    n    = project.n_jobs
    real = list(range(2, n))
    act_map   = {a.idx: a for a in project.activities}
    scheduled = {1}
    al, remaining = [], set(real)
    while remaining:
        eligible = [j for j in remaining if all(p in scheduled for p in pred[j])]
        j = rng.choice(eligible)
        al.append(j)
        scheduled.add(j)
        remaining.remove(j)
    ml = [rng.randint(0, act_map[j].n_modes - 1) for j in al]
    return Individual(al=al, ml=ml)


def spt_individual(project: Project, pred: Dict[int, List[int]]) -> Individual:
    act_map   = {a.idx: a for a in project.activities}
    n    = project.n_jobs
    real = list(range(2, n))
    scheduled = {1}
    al, remaining = [], set(real)
    while remaining:
        eligible = [j for j in remaining if all(p in scheduled for p in pred[j])]
        j = min(eligible, key=lambda x: min(act_map[x].durations))
        al.append(j)
        scheduled.add(j)
        remaining.remove(j)
    ml = [int(np.argmin(act_map[j].durations)) for j in al]
    return Individual(al=al, ml=ml)


def mslk_individual(project: Project, pred: Dict[int, List[int]]) -> Individual:
    act_map = {a.idx: a for a in project.activities}
    n    = project.n_jobs
    real = list(range(2, n))

    est: Dict[int, int] = {1: 0}
    for j in topo_sort(project):
        pf = [est[p] + (min(act_map[p].durations) if act_map[p].durations else 0)
              for p in pred[j] if p in est]
        est[j] = max(pf) if pf else 0

    max_est = max(est.values(), default=0) + max(
        (min(act_map[j].durations) for j in real if act_map[j].durations), default=0)
    lft: Dict[int, int] = {n: max_est}
    succ_map: Dict[int, List[int]] = {a.idx: [] for a in project.activities}
    for a in project.activities:
        for s in a.successors:
            succ_map[a.idx].append(s)
    for j in reversed(list(range(2, n))):
        succs = [s for s in succ_map.get(j, []) if s != n]
        lft[j] = min(lft.get(s, max_est) for s in succs) if succs else lft[n]

    def slack(j):
        dur = min(act_map[j].durations) if act_map[j].durations else 0
        return lft.get(j, max_est) - est.get(j, 0) - dur

    scheduled = {1}
    al, remaining = [], set(real)
    while remaining:
        eligible = [j for j in remaining if all(p in scheduled for p in pred[j])]
        j = min(eligible, key=slack)
        al.append(j)
        scheduled.add(j)
        remaining.remove(j)
    ml = [int(np.argmin(act_map[j].durations)) for j in al]
    return Individual(al=al, ml=ml)


# ──────────────────────────────────────────────────
# Genetic Operators
# ──────────────────────────────────────────────────

def tournament_select(pop: List[Individual], k: int,
                      rng: random.Random) -> Individual:
    contestants = rng.sample(pop, min(k, len(pop)))
    return min(contestants, key=lambda x: x.makespan).clone()


def ppx_crossover(p1: Individual, p2: Individual,
                  rng: random.Random) -> Tuple[Individual, Individual]:
    n    = len(p1.al)
    ref1 = {j: i for i, j in enumerate(p1.al)}
    ref2 = {j: i for i, j in enumerate(p2.al)}

    def build_child(ref_a, ref_b, p_a, ml_a):
        remaining  = list(p_a.al)
        child_al, child_ml = [], []
        bits = [rng.randint(0, 1) for _ in range(n)]
        for bit in bits:
            if not remaining:
                break
            j = min(remaining, key=lambda x: ref_a[x] if bit == 0 else ref_b[x])
            child_al.append(j)
            child_ml.append(ml_a[p_a.al.index(j)])
            remaining.remove(j)
        return Individual(al=child_al, ml=child_ml)

    c1 = build_child(ref1, ref2, p1, p1.ml)
    c2 = build_child(ref2, ref1, p2, p2.ml)
    return c1, c2


def mutate(ind: Individual, project: Project,
           rng: random.Random, pred: Dict[int, List[int]],
           mut_rate: float = 0.05) -> Individual:
    act_map = {a.idx: a for a in project.activities}
    ind = ind.clone()
    if rng.random() < mut_rate and len(ind.al) >= 2:
        idx = rng.randint(0, len(ind.al) - 2)
        j1, j2 = ind.al[idx], ind.al[idx + 1]
        ind.al[idx], ind.al[idx+1] = j2, j1
        ind.ml[idx], ind.ml[idx+1] = ind.ml[idx+1], ind.ml[idx]
        if not is_precedence_feasible(ind.al, project):
            ind.al[idx], ind.al[idx+1] = j1, j2
            ind.ml[idx], ind.ml[idx+1] = ind.ml[idx+1], ind.ml[idx]
    if rng.random() < mut_rate:
        idx = rng.randint(0, len(ind.ml) - 1)
        j   = ind.al[idx]
        ind.ml[idx] = rng.randint(0, act_map[j].n_modes - 1)
    return ind


# ──────────────────────────────────────────────────
# Hill Climbing (Local Search)
# ──────────────────────────────────────────────────

def hill_climb(ind: Individual, project: Project,
               pred: Dict[int, List[int]],
               max_iter: int = 50) -> Individual:
    act_map = {a.idx: a for a in project.activities}
    best = ind.clone()
    for _ in range(max_iter):
        improved = False
        for pos, job_idx in enumerate(best.al):
            act = act_map[job_idx]
            if act.n_modes <= 1:
                continue
            current_mode = best.ml[pos]
            for m in range(act.n_modes):
                if m == current_mode:
                    continue
                candidate = best.clone()
                candidate.ml[pos] = m
                candidate = schedule(candidate, project, pred)
                if candidate.makespan < best.makespan:
                    best = candidate
                    improved = True
                    break
        if not improved:
            break
    return best


# ──────────────────────────────────────────────────
# Main HGA
# ──────────────────────────────────────────────────

def hybrid_ga(project: Project,
              pop_size: int = 100,
              max_generations: int = 500,
              hc_max_iter: int = 50,
              crossover_rate: float = 0.80,
              mutation_rate: float = 0.05,
              elite_frac: float = 0.05,
              seed: int = 42) -> HGAResult:

    rng = random.Random(seed)
    np.random.seed(seed)
    pred = build_predecessors(project)

    t0 = time.time()

    # ── Initialise population ──
    n_seeded   = max(1, int(pop_size * 0.20))
    population: List[Individual] = []
    half = n_seeded // 2
    for _ in range(half):
        population.append(schedule(spt_individual(project, pred), project, pred))
    for _ in range(n_seeded - half):
        population.append(schedule(mslk_individual(project, pred), project, pred))
    for _ in range(pop_size - n_seeded):
        population.append(schedule(random_individual(project, rng, pred), project, pred))

    population.sort(key=lambda x: x.makespan)
    convergence: List[int] = []

    print(f"     [HGA] Population ready."
          f"  Initial best makespan = {population[0].makespan}"
          f"  |  worst = {population[-1].makespan}", flush=True)

    # ── Evolution ──
    n_elite = max(1, int(pop_size * elite_frac))

    for gen in range(max_generations):
        new_pop: List[Individual] = []
        elites = [population[i].clone() for i in range(n_elite)]

        while len(new_pop) < pop_size - n_elite:
            p1 = tournament_select(population, 3, rng)
            p2 = tournament_select(population, 3, rng)
            if rng.random() < crossover_rate:
                c1, c2 = ppx_crossover(p1, p2, rng)
            else:
                c1, c2 = p1.clone(), p2.clone()
            c1 = schedule(mutate(c1, project, rng, pred, mutation_rate), project, pred)
            c2 = schedule(mutate(c2, project, rng, pred, mutation_rate), project, pred)
            new_pop.extend([c1, c2])

        new_pop = new_pop[:pop_size - n_elite]

        if hc_max_iter > 0:
            elites = [hill_climb(e, project, pred, hc_max_iter) for e in elites]

        population = elites + new_pop
        population.sort(key=lambda x: x.makespan)
        convergence.append(population[0].makespan)

        # Progress every 50 generations
        if (gen + 1) % 50 == 0:
            elapsed  = time.time() - t0
            pct_done = (gen + 1) / max_generations * 100
            print(f"     [HGA] Gen {gen+1:>4}/{max_generations}"
                  f"  |  best makespan = {population[0].makespan}"
                  f"  |  {pct_done:5.1f}% done"
                  f"  |  {elapsed:.1f}s elapsed", flush=True)

        # Early stop: no improvement for 50 generations
        if gen > 50 and convergence[-50] == convergence[-1]:
            print(f"     [HGA] Early stop at gen {gen+1}"
                  f" — no improvement for 50 consecutive generations.", flush=True)
            break

    best  = population[0]
    util  = compute_resource_utilization(best, project)
    total = time.time() - t0

    print(f"     [HGA] Finished."
          f"  Final best makespan = {best.makespan}"
          f"  |  total time = {total:.1f}s", flush=True)

    return HGAResult(
        best_makespan=best.makespan,
        best_schedule=best.start_times or {},
        best_modes={best.al[i]: best.ml[i] for i in range(len(best.al))},
        convergence=convergence,
        resource_util=util,
        runtime=total,
    )
