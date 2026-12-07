"""Test-session harness for the canonical repo.

The live projection_writer imports ``src.services.pre_research_scope_gate``,
a module that is present in the live deployment but has not yet been
snapshotted into this canonical tree (pre-existing gap; the writer tests were
already uncollectable for that reason). Registering an isolated stub here makes
the writer/gate tests runnable without importing any production module or
changing production code. The stub reproduces only the deterministic API the
writer and the gate consume (scope constants + ``classify_pre_research_scope``).
"""
from __future__ import annotations

import sys
import types
from typing import Any, Dict

_scope_stub = types.ModuleType("src.services.pre_research_scope_gate")


def _classify_scope(title: Any, okpd_code: Any = None) -> Dict[str, Any]:
    t = str(title or "").upper()
    if any(w in t for w in ("PROEKT", "DESIGN")):
        st = "DESIGN_PROJECT"
    elif any(w in t for w in ("STROIT", "REKONSTR", "REMONT", "OBJECT")):
        st = "WORKS_WITH_EMBEDDED_PRODUCTS"
    elif any(w in t for w in ("POSTAVK", "KUP", "PRIOBRET", "TOVAR", "OBORUD")):
        st = "DIRECT_GOODS"
    else:
        st = "UNKNOWN"
    return {
        "procurement_scope_type": st,
        "scope_method": "test_scope_stub",
        "scope_confidence": 0.9,
        "scope_version": "test",
    }


_scope_stub.SCOPE_DIRECT_GOODS = "DIRECT_GOODS"
_scope_stub.SCOPE_WORKS_EMBEDDED = "WORKS_WITH_EMBEDDED_PRODUCTS"
_scope_stub.SCOPE_DESIGN = "DESIGN_PROJECT"
_scope_stub.SCOPE_UNKNOWN = "UNKNOWN"
_scope_stub.classify_pre_research_scope = _classify_scope
sys.modules.setdefault("src.services.pre_research_scope_gate", _scope_stub)
