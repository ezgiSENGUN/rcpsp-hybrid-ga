"""
parser.py
---------
PSPLIB Multi-Mode (.mm) file parser.
Handles Windows and Unix paths, UTF-8 and ASCII encodings.
"""

from dataclasses import dataclass, field
from typing import List, Dict
import re
import os


@dataclass
class Activity:
    idx: int
    n_modes: int
    successors: List[int] = field(default_factory=list)
    durations: List[int] = field(default_factory=list)
    renewable: List[List[int]] = field(default_factory=list)
    nonrenewable: List[List[int]] = field(default_factory=list)


@dataclass
class Project:
    name: str
    n_jobs: int
    horizon: int
    n_renewable: int
    n_nonrenewable: int
    renewable_cap: List[int] = field(default_factory=list)
    nonrenewable_cap: List[int] = field(default_factory=list)
    activities: List[Activity] = field(default_factory=list)
    mpm_time: int = 0


def parse_mm(filepath: str) -> Project:
    # Works on both Windows (\) and Unix (/) paths
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        raw_lines = f.readlines()

    content        = ''.join(raw_lines)
    lines_stripped = [l.rstrip() for l in raw_lines]
    name           = os.path.splitext(os.path.basename(filepath))[0]

    def section(keyword):
        for i, l in enumerate(lines_stripped):
            if keyword in l:
                return i
        return -1

    n_jobs  = int(re.search(r'jobs \(incl.*?\)\s*:\s*(\d+)',  content).group(1))
    horizon = int(re.search(r'horizon\s*:\s*(\d+)',           content).group(1))
    n_ren   = int(re.search(r'- renewable\s*:\s*(\d+)',       content).group(1))
    n_nren  = int(re.search(r'- nonrenewable\s*:\s*(\d+)',    content).group(1))

    mpm_time = 0
    mpm_idx  = section('MPM-Time')
    if mpm_idx >= 0:
        for l in lines_stripped[mpm_idx+1:mpm_idx+5]:
            parts = l.strip().split()
            if len(parts) >= 5 and parts[0].isdigit():
                mpm_time = int(parts[4])
                break

    # --- Precedence Relations ---
    prec_idx   = section('PRECEDENCE RELATIONS')
    activities: List[Activity] = []
    act_map:    Dict[int, Activity] = {}
    i = prec_idx + 2
    while i < len(lines_stripped):
        l     = lines_stripped[i].strip()
        if not l or l.startswith('*'):
            break
        parts = l.split()
        if parts and parts[0].isdigit():
            jobnr   = int(parts[0])
            n_modes = int(parts[1])
            n_succ  = int(parts[2])
            succs   = [int(x) for x in parts[3:3+n_succ]]
            act     = Activity(idx=jobnr, n_modes=n_modes, successors=succs)
            activities.append(act)
            act_map[jobnr] = act
        i += 1

    # --- Requests / Durations ---
    # Job lines have few leading spaces (<5), continuation lines have many (>=5)
    req_idx     = section('REQUESTS/DURATIONS')
    i           = req_idx + 3
    current_job = None

    while i < len(raw_lines):
        raw      = raw_lines[i]
        stripped = raw.strip()

        if not stripped or stripped.startswith('*'):
            break

        parts = stripped.split()
        if len(parts) < (2 + n_ren + n_nren):
            i += 1
            continue

        try:
            vals = [int(x) for x in parts]
        except ValueError:
            i += 1
            continue

        leading_spaces = len(raw) - len(raw.lstrip())
        is_job_line    = (leading_spaces < 5) and (vals[0] in act_map)

        if is_job_line:
            current_job = vals[0]
            dur    = vals[2]
            r_vals = vals[3:3+n_ren]
            n_vals = vals[3+n_ren:3+n_ren+n_nren]
        else:
            dur    = vals[1]
            r_vals = vals[2:2+n_ren]
            n_vals = vals[2+n_ren:2+n_ren+n_nren]

        if current_job is not None and current_job in act_map:
            act_map[current_job].durations.append(dur)
            act_map[current_job].renewable.append(r_vals)
            act_map[current_job].nonrenewable.append(n_vals)

        i += 1

    # --- Resource Availabilities ---
    res_idx  = section('RESOURCEAVAILABILITIES')
    res_caps = []
    for l in lines_stripped[res_idx+1:res_idx+5]:
        s = l.strip()
        if s and not s.startswith('R') and not s.startswith('*'):
            res_caps = [int(x) for x in s.split()]
            break

    return Project(
        name=name,
        n_jobs=n_jobs,
        horizon=horizon,
        n_renewable=n_ren,
        n_nonrenewable=n_nren,
        renewable_cap=res_caps[:n_ren],
        nonrenewable_cap=res_caps[n_ren:n_ren+n_nren],
        activities=activities,
        mpm_time=mpm_time,
    )
