"""Load the preserved legacy core for historical proxy tests; inactive in the official policy."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

CORE_PATH = Path(__file__).resolve().parents[1] / 'strategy_candidates/legacy-v9.1-before-score-standard-20261026/skills/decision/scripts/decision_core.py'
_spec = spec_from_file_location('_career_submitted_decision_core', CORE_PATH)
if _spec is None or _spec.loader is None:
    raise RuntimeError('Submitted decision core cannot be loaded')
_core = module_from_spec(_spec)
_spec.loader.exec_module(_core)

CONTRACT = _core.CONTRACT
PILLARS = _core.PILLARS
ATTRIBUTES = _core.ATTRIBUTES
PUBLIC = _core.PUBLIC
quarterly = _core.quarterly
remember_review = _core.remember_review
remember_transition = _core.remember_transition
current_results = _core.current_results
reasons_for = _core.reasons_for
context = _core.context
assess = _core.assess
accepted_review = _core.accepted_review
