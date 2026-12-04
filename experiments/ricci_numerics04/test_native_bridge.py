"""The native bridge must preserve the screened numerical method and refuse drift."""

import numpy as np
import pytest
from scipy import sparse

from .numerical_solver import NumericalSetupError, NumericalSolver
from .prepare_native import bridge_control
from .test_numerics import control


def test_bridge_solves_known_optimum():
    p, x, _ = control()
    result = bridge_control(p)
    assert result.info.status_val == 1
    assert "PIQP 0.8.1" in result.info.status
    np.testing.assert_allclose(result.x, x, atol=1e-7, rtol=0)


def test_changed_producer_settings_refuse():
    p, _, _ = control()
    with pytest.raises(NumericalSetupError):
        NumericalSolver().setup(
            P=sparse.csc_matrix(p.P),
            q=p.q,
            A=sparse.csc_matrix(p.A),
            l=p.lower,
            u=p.upper,
            verbose=False,
            eps_abs=1e-2,
            eps_rel=1e-5,
            max_iter=2000,
            polishing=True,
        )


def test_unprepared_solver_refuses():
    with pytest.raises(NumericalSetupError):
        NumericalSolver().solve()
