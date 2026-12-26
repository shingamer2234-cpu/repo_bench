"""Cutting Order Planning (owner: SA-2 / round 2: R2-B, surrogate R2-N): columns (marker ratios), surrogate
lengths, exact HiGHS MILP, strategies.

Public API (contract, see docs/CLAUDE_FINALS_COP_NESTING_E2E.md and docs/CLAUDE_FINALS_R2.md):
    Surrogate, Column, generate_columns, PlanMarker, CutPlan, solve_cop_milp, split_spreads,
    STRATEGY_NAMES, DEFAULT_STRATEGIES, propose_limits, build_plans, replan_with_real, suggest_ratio,
    k_scales, plan_measured_only, single_size_plan
"""
from .surrogate import Surrogate
from .column_gen import Column, generate_columns
from .milp_planner import CutPlan, PlanMarker, solve_cop_milp, split_spreads
from .strategies import (DEFAULT_STRATEGIES, STRATEGY_NAMES, build_plans, k_scales, plan_measured_only,
                         propose_limits, replan_with_real, single_size_plan, suggest_ratio)

__all__ = ["Surrogate", "Column", "generate_columns", "CutPlan", "PlanMarker", "solve_cop_milp", "split_spreads",
           "STRATEGY_NAMES", "DEFAULT_STRATEGIES", "build_plans", "propose_limits", "replan_with_real",
           "suggest_ratio", "k_scales", "plan_measured_only", "single_size_plan"]
