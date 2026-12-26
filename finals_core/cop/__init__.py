"""Cutting Order Planning (owner: SA-2): columns (marker ratios), surrogate lengths, exact HiGHS MILP, strategies.

Public API (contract, see docs/CLAUDE_FINALS_COP_NESTING_E2E.md):
    Surrogate, Column, generate_columns, PlanMarker, CutPlan, solve_cop_milp, split_spreads,
    STRATEGY_NAMES, propose_limits, build_plans, replan_with_real, suggest_ratio
"""
from .surrogate import Surrogate
from .column_gen import Column, generate_columns
from .milp_planner import CutPlan, PlanMarker, solve_cop_milp, split_spreads
from .strategies import STRATEGY_NAMES, build_plans, propose_limits, replan_with_real, suggest_ratio

__all__ = ["Surrogate", "Column", "generate_columns", "CutPlan", "PlanMarker", "solve_cop_milp", "split_spreads",
           "STRATEGY_NAMES", "build_plans", "propose_limits", "replan_with_real", "suggest_ratio"]
