#!/usr/bin/env python3
"""Standalone 3D Finite-Volume electrostatic capacitance solver for KiCad 10 PCBs.

Solves div(eps * grad(V)) = 0 on a 3D rectilinear grid and computes effective
node capacitance C_eff = 2*W / V^2 [pF] with optional 3D cylindrical air-coil
shells (linear potential v0 -> v1 along coil axis).

Backends:
  - Fast path (when scipy + pyamg are installed): CSR assembly + PyAMG CG.
  - Built-in pure-NumPy fallback (default on stdlib+numpy+shapely machines):
    vectorized 3D geometric multigrid preconditioned conjugate gradient (MG-PCG)
    with symmetric red-black Gauss-Seidel smoothing on float64 arrays.

Zero imports from temp/; uses only Python 3.12 stdlib, numpy, shapely, and
tools.pcb_parasitics.

CLI usage:
    python -B tools/laplace_3d.py <board.kicad_pcb> --net <net_name>
        [--plate-mm 10.0] [--grid-mm 1.0] [--eps-r 4.2]
        [--coils-json <spec.json>] [--out-json <out.json>]
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

import numpy as np
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

try:
    from shapely import contains_xy as _shapely_contains_xy
except ImportError:
    _shapely_contains_xy = None

try:
    from shapely import vectorized as _shapely_vectorized
except ImportError:
    _shapely_vectorized = None

# Ensure repo root is on sys.path when invoked as `python tools/laplace_3d.py`
_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools import pcb_parasitics as pp

EPS0_F_M = 8.8541878188e-12


# ---------------------------------------------------------------------------
# Shapely 2.x vectorized containment compatibility helper
# ---------------------------------------------------------------------------

def geom_contains_grid(geom: Any, X: np.ndarray, Y: np.ndarray) -> np.ndarray:
    """Return boolean mask of grid points (X, Y) inside Shapely geometry."""
    if geom is None or geom.is_empty:
        return np.zeros(X.shape, dtype=bool)
    if _shapely_contains_xy is not None:
        return np.asarray(_shapely_contains_xy(geom, X, Y), dtype=bool)
    if _shapely_vectorized is not None:
        return np.asarray(_shapely_vectorized.contains(geom, X, Y), dtype=bool)
    out = np.zeros(X.shape, dtype=bool)
    for idx in np.ndindex(X.shape):
        out[idx] = geom.contains(Point(float(X[idx]), float(Y[idx])))
    return out


# ---------------------------------------------------------------------------
# Multigrid level representation & operators (pure NumPy, float64)
# ---------------------------------------------------------------------------

@dataclass
class _MGLevel:
    nx: int
    ny: int
    nz: int
    gx: np.ndarray        # (nx-1, ny, nz)
    gy: np.ndarray        # (nx, ny-1, nz)
    gz: np.ndarray        # (nx, ny, nz-1)
    diag: np.ndarray      # (nx, ny, nz)
    inv_diag: np.ndarray  # (nx, ny, nz), 0 where fixed
    free: np.ndarray      # (nx, ny, nz) bool
    red_free: np.ndarray  # (nx, ny, nz) bool
    blk_free: np.ndarray  # (nx, ny, nz) bool


def _build_level(
    gx: np.ndarray,
    gy: np.ndarray,
    gz: np.ndarray,
    free: np.ndarray,
) -> _MGLevel:
    nx, ny, nz = free.shape
    diag = np.zeros((nx, ny, nz), dtype=np.float64)
    diag[:-1, :, :] += gx
    diag[1:, :, :] += gx
    diag[:, :-1, :] += gy
    diag[:, 1:, :] += gy
    diag[:, :, :-1] += gz
    diag[:, :, 1:] += gz

    inv_diag = np.zeros_like(diag)
    valid = free & (diag > 0.0)
    inv_diag[valid] = 1.0 / diag[valid]

    ix = np.arange(nx)[:, None, None]
    iy = np.arange(ny)[None, :, None]
    iz = np.arange(nz)[None, None, :]
    parity = ((ix + iy + iz) & 1) == 0
    red_free = valid & parity
    blk_free = valid & (~parity)

    return _MGLevel(
        nx=nx,
        ny=ny,
        nz=nz,
        gx=gx,
        gy=gy,
        gz=gz,
        diag=diag,
        inv_diag=inv_diag,
        free=valid,
        red_free=red_free,
        blk_free=blk_free,
    )


def _apply_A(lvl: _MGLevel, u: np.ndarray) -> np.ndarray:
    """Compute A * u on free nodes (0 on fixed nodes)."""
    out = lvl.diag * u
    out[:-1, :, :] -= lvl.gx * u[1:, :, :]
    out[1:, :, :] -= lvl.gx * u[:-1, :, :]
    out[:, :-1, :] -= lvl.gy * u[:, 1:, :]
    out[:, 1:, :] -= lvl.gy * u[:, :-1, :]
    out[:, :, :-1] -= lvl.gz * u[:, :, 1:]
    out[:, :, 1:] -= lvl.gz * u[:, :, :-1]
    out *= lvl.free
    return out


def _rb_sweep(lvl: _MGLevel, u: np.ndarray, rhs: np.ndarray, reverse: bool = False) -> None:
    """One in-place symmetric Red-Black Gauss-Seidel sweep (omega=1)."""
    order = (lvl.blk_free, lvl.red_free) if reverse else (lvl.red_free, lvl.blk_free)
    for mask in order:
        acc = rhs.copy()
        acc[:-1, :, :] += lvl.gx * u[1:, :, :]
        acc[1:, :, :] += lvl.gx * u[:-1, :, :]
        acc[:, :-1, :] += lvl.gy * u[:, 1:, :]
        acc[:, 1:, :] += lvl.gy * u[:, :-1, :]
        acc[:, :, :-1] += lvl.gz * u[:, :, 1:]
        acc[:, :, 1:] += lvl.gz * u[:, :, :-1]
        u[mask] = acc[mask] * lvl.inv_diag[mask]


def _restrict_trilinear_T(r_f: np.ndarray, free_c: np.ndarray) -> np.ndarray:
    """Exact adjoint P^T of trilinear prolongation on vertex-centered 2n+1 grids.

    For 1D prolongation P mapping coarse [0..nc-1] to fine [0..2*(nc-1)]:
      fine[2i] = coarse[i]
      fine[2i+1] = 0.5 * (coarse[i] + coarse[i+1])
    Its exact algebraic transpose P^T is:
      coarse[i] = fine[2i] + 0.5*fine[2i-1] + 0.5*fine[2i+1]  (omitting out-of-range terms).
    Applying sequentially along x, y, z yields exact 3D P^T.
    """
    # Along x
    t1 = r_f[0::2, :, :].copy()
    t1[:-1, :, :] += 0.5 * r_f[1::2, :, :]
    t1[1:, :, :] += 0.5 * r_f[1::2, :, :]
    # Along y
    t2 = t1[:, 0::2, :].copy()
    t2[:, :-1, :] += 0.5 * t1[:, 1::2, :]
    t2[:, 1:, :] += 0.5 * t1[:, 1::2, :]
    # Along z
    rc = t2[:, :, 0::2].copy()
    rc[:, :, :-1] += 0.5 * t2[:, :, 1::2]
    rc[:, :, 1:] += 0.5 * t2[:, :, 1::2]
    rc *= free_c
    return rc


def _prolong_trilinear(e_c: np.ndarray, free_f: np.ndarray) -> np.ndarray:
    """Exact trilinear prolongation P from (ncx, ncy, ncz) to (2*ncx-1, 2*ncy-1, 2*ncz-1)."""
    ncx, ncy, ncz = e_c.shape
    nx, ny, nz = 2 * ncx - 1, 2 * ncy - 1, 2 * ncz - 1

    # Along x
    t1 = np.empty((nx, ncy, ncz), dtype=np.float64)
    t1[0::2, :, :] = e_c
    t1[1::2, :, :] = 0.5 * (e_c[:-1, :, :] + e_c[1:, :, :])
    # Along y
    t2 = np.empty((nx, ny, ncz), dtype=np.float64)
    t2[:, 0::2, :] = t1
    t2[:, 1::2, :] = 0.5 * (t1[:, :-1, :] + t1[:, 1:, :])
    # Along z
    ef = np.empty((nx, ny, nz), dtype=np.float64)
    ef[:, :, 0::2] = t2
    ef[:, :, 1::2] = 0.5 * (t2[:, :, :-1] + t2[:, :, 1:])
    ef *= free_f
    return ef


def _coarsen_level(lvl: _MGLevel) -> _MGLevel:
    """Build coarse level (nc = (n+1)//2) from fine level with odd dimensions."""
    # Coarse face conductance: harmonic average along face normal (series) and
    # sum over transverse directions (parallel) -> matches FV flux conservation.
    def _harm2(a: np.ndarray, b: np.ndarray) -> np.ndarray:
        s = a + b
        out = np.zeros_like(s)
        m = s > 0.0
        out[m] = (a[m] * b[m]) / s[m]
        return out

    # Coarsen gx: series along x (pairs 2i, 2i+1), sum along y & z using P^T weights
    gx_x = _harm2(lvl.gx[0::2, :, :], lvl.gx[1::2, :, :])
    gx_y = gx_x[:, 0::2, :].copy()
    gx_y[:, :-1, :] += 0.5 * gx_x[:, 1::2, :]
    gx_y[:, 1:, :] += 0.5 * gx_x[:, 1::2, :]
    gx_c = gx_y[:, :, 0::2].copy()
    gx_c[:, :, :-1] += 0.5 * gx_y[:, :, 1::2]
    gx_c[:, :, 1:] += 0.5 * gx_y[:, :, 1::2]

    # Coarsen gy: series along y, sum along x & z
    gy_y = _harm2(lvl.gy[:, 0::2, :], lvl.gy[:, 1::2, :])
    gy_x = gy_y[0::2, :, :].copy()
    gy_x[:-1, :, :] += 0.5 * gy_y[1::2, :, :]
    gy_x[1:, :, :] += 0.5 * gy_y[1::2, :, :]
    gy_c = gy_x[:, :, 0::2].copy()
    gy_c[:, :, :-1] += 0.5 * gy_x[:, :, 1::2]
    gy_c[:, :, 1:] += 0.5 * gy_x[:, :, 1::2]

    # Coarsen gz: series along z, sum along x & y
    gz_z = _harm2(lvl.gz[:, :, 0::2], lvl.gz[:, :, 1::2])
    gz_x = gz_z[0::2, :, :].copy()
    gz_x[:-1, :, :] += 0.5 * gz_z[1::2, :, :]
    gz_x[1:, :, :] += 0.5 * gz_z[1::2, :, :]
    gz_c = gz_x[:, 0::2, :].copy()
    gz_c[:, :-1, :] += 0.5 * gz_x[:, 1::2, :]
    gz_c[:, 1:, :] += 0.5 * gz_x[:, 1::2, :]

    free_c = lvl.free[0::2, 0::2, 0::2].copy()
    return _build_level(gx_c, gy_c, gz_c, free_c)


def _vcycle(levels: list[_MGLevel], idx: int, rhs: np.ndarray, nu: int = 2) -> np.ndarray:
    """Symmetric V-cycle preconditioner M^{-1} * rhs (strictly SPD)."""
    lvl = levels[idx]
    u = np.zeros((lvl.nx, lvl.ny, lvl.nz), dtype=np.float64)

    if idx == len(levels) - 1:
        # Coarsest level: symmetric RB-GS iterations (small grid, very cheap)
        for _ in range(25):
            _rb_sweep(lvl, u, rhs, reverse=False)
        for _ in range(25):
            _rb_sweep(lvl, u, rhs, reverse=True)
        return u

    for _ in range(nu):
        _rb_sweep(lvl, u, rhs, reverse=False)

    res = rhs - _apply_A(lvl, u)
    res_c = _restrict_trilinear_T(res, levels[idx + 1].free)
    e_c = _vcycle(levels, idx + 1, res_c, nu=nu)
    u += _prolong_trilinear(e_c, lvl.free)

    for _ in range(nu):
        _rb_sweep(lvl, u, rhs, reverse=True)
    return u


def _solve_mg_pcg(
    gx: np.ndarray,
    gy: np.ndarray,
    gz: np.ndarray,
    fixed: np.ndarray,
    V_bc: np.ndarray,
    tol: float = 1e-6,
    maxiter: int = 120,
    nu: int = 2,
) -> tuple[np.ndarray, dict[str, Any]]:
    """Solve FV Laplace system on 3D grid via pure-NumPy MG-PCG."""
    t0 = time.perf_counter()
    free = ~fixed
    fine = _build_level(gx, gy, gz, free)

    # Build multigrid hierarchy while all dimensions are odd and >= 9
    levels = [fine]
    while (
        (levels[-1].nx - 1) % 2 == 0
        and (levels[-1].ny - 1) % 2 == 0
        and (levels[-1].nz - 1) % 2 == 0
        and min(levels[-1].nx, levels[-1].ny, levels[-1].nz) >= 9
        and len(levels) < 6
    ):
        levels.append(_coarsen_level(levels[-1]))

    # RHS from Dirichlet boundary conditions: b = -A * (V_bc * fixed) on free nodes
    v_fix = np.where(fixed, V_bc, 0.0)
    rhs = np.zeros_like(V_bc, dtype=np.float64)
    rhs[:-1, :, :] += gx * v_fix[1:, :, :]
    rhs[1:, :, :] += gx * v_fix[:-1, :, :]
    rhs[:, :-1, :] += gy * v_fix[:, 1:, :]
    rhs[:, 1:, :] += gy * v_fix[:, :-1, :]
    rhs[:, :, :-1] += gz * v_fix[:, :, 1:]
    rhs[:, :, 1:] += gz * v_fix[:, :, :-1]
    rhs *= fine.free

    rhs_norm = float(np.linalg.norm(rhs))
    if rhs_norm == 0.0:
        return v_fix, {
            "backend": "numpy_mg_pcg",
            "iterations": 0,
            "mg_levels": len(levels),
            "rel_residual": 0.0,
            "abs_residual": 0.0,
            "unknowns": int(fine.free.sum()),
            "runtime_s": round(time.perf_counter() - t0, 4),
        }

    x = np.zeros_like(V_bc, dtype=np.float64)
    r = rhs.copy()
    z = _vcycle(levels, 0, r, nu=nu)
    p = z.copy()
    rz = float(np.sum(r * z))

    rel_res = 1.0
    iters = 0
    for it in range(1, maxiter + 1):
        iters = it
        Ap = _apply_A(fine, p)
        pAp = float(np.sum(p * Ap))
        if pAp <= 0.0:
            break
        alpha = rz / pAp
        x += alpha * p
        r -= alpha * Ap
        r_norm = float(np.linalg.norm(r))
        rel_res = r_norm / rhs_norm
        if rel_res <= tol:
            break
        z = _vcycle(levels, 0, r, nu=nu)
        rz_new = float(np.sum(r * z))
        beta = rz_new / max(rz, 1e-300)
        p = z + beta * p
        rz = rz_new

    phi = np.where(fixed, V_bc, x)
    abs_res = float(np.linalg.norm(r))
    return phi, {
        "backend": "numpy_mg_pcg",
        "iterations": iters,
        "mg_levels": len(levels),
        "rel_residual": rel_res,
        "abs_residual": abs_res,
        "unknowns": int(fine.free.sum()),
        "runtime_s": round(time.perf_counter() - t0, 4),
    }


def _solve_scipy_pyamg(
    gx: np.ndarray,
    gy: np.ndarray,
    gz: np.ndarray,
    fixed: np.ndarray,
    V_bc: np.ndarray,
    tol: float = 1e-7,
    maxiter: int = 200,
) -> tuple[np.ndarray, dict[str, Any]] | None:
    """Optional fast path when scipy.sparse and pyamg are both available."""
    try:
        import pyamg
        import scipy.sparse as sp
    except ImportError:
        return None

    t0 = time.perf_counter()
    nx, ny, nz = fixed.shape
    N = nx * ny * nz
    idx = np.arange(N, dtype=np.int64).reshape(nx, ny, nz)
    fl = (~fixed).ravel()
    nf = int(fl.sum())
    if nf == 0:
        return V_bc.copy(), {
            "backend": "scipy_pyamg",
            "iterations": 0,
            "rel_residual": 0.0,
            "abs_residual": 0.0,
            "unknowns": 0,
            "runtime_s": round(time.perf_counter() - t0, 4),
        }

    fid = -np.ones(N, dtype=np.int64)
    fid[fl] = np.arange(nf, dtype=np.int64)
    Vr = V_bc.ravel()
    rows: list[np.ndarray] = []
    cols: list[np.ndarray] = []
    vals: list[np.ndarray] = []
    rhs = np.zeros(nf, dtype=np.float64)
    diag = np.zeros(nf, dtype=np.float64)

    for axn, g_arr in ((0, gx), (1, gy), (2, gz)):
        sl_a = [slice(None)] * 3
        sl_b = [slice(None)] * 3
        sl_a[axn] = slice(0, -1)
        sl_b[axn] = slice(1, None)
        ia = idx[tuple(sl_a)].ravel()
        ib = idx[tuple(sl_b)].ravel()
        e = g_arr.ravel()
        for i_arr, j_arr in ((ia, ib), (ib, ia)):
            mi = fl[i_arr]
            ii, jj, ee = i_arr[mi], j_arr[mi], e[mi]
            np.add.at(diag, fid[ii], ee)
            mj = fl[jj]
            rows.append(fid[ii[mj]])
            cols.append(fid[jj[mj]])
            vals.append(-ee[mj])
            np.add.at(rhs, fid[ii[~mj]], ee[~mj] * Vr[jj[~mj]])

    A = sp.csr_matrix(
        (
            np.concatenate(vals + [diag]),
            (
                np.concatenate(rows + [np.arange(nf, dtype=np.int64)]),
                np.concatenate(cols + [np.arange(nf, dtype=np.int64)]),
            ),
        ),
        shape=(nf, nf),
    )
    ml = pyamg.smoothed_aggregation_solver(A)
    residuals: list[float] = []
    phi_f = ml.solve(rhs, tol=tol, accel="cg", maxiter=maxiter, residuals=residuals)
    phi = Vr.copy()
    phi[fl] = phi_f
    phi = phi.reshape(nx, ny, nz)
    rhs_norm = float(np.linalg.norm(rhs))
    abs_res = float(np.linalg.norm(rhs - A.dot(phi_f)))
    rel_res = abs_res / rhs_norm if rhs_norm > 0 else 0.0
    return phi, {
        "backend": "scipy_pyamg",
        "iterations": max(0, len(residuals) - 1),
        "rel_residual": rel_res,
        "abs_residual": abs_res,
        "unknowns": nf,
        "runtime_s": round(time.perf_counter() - t0, 4),
    }


# ---------------------------------------------------------------------------
# Rectilinear FV grid & face conductance assembly
# ---------------------------------------------------------------------------

def _dual_widths(coords: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return (face_spacings [n-1], dual_cell_widths [n]) for 1D coordinates."""
    df = np.diff(coords)
    dc = np.empty_like(coords)
    dc[0] = 0.5 * df[0]
    dc[-1] = 0.5 * df[-1]
    dc[1:-1] = 0.5 * (df[:-1] + df[1:])
    return df, dc


def build_fv_conductances(
    x: np.ndarray,
    y: np.ndarray,
    z: np.ndarray,
    eps_cell: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Assemble exact 3D cell-vertex FV face conductances [mm] from cell permittivity.

    eps_cell has shape (nx-1, ny-1, nz-1): permittivity of voxel [x_i, x_{i+1}] x ...
    For each grid edge connecting two adjacent vertices, integrate permittivity over
    the 4 surrounding quarter-voxels (2 on boundary edges) to obtain exact interface
    continuity for both normal and tangential electric fields.
    """
    nx, ny, nz = len(x), len(y), len(z)
    dx, _ = _dual_widths(x)
    dy, _ = _dual_widths(y)
    dz, _ = _dual_widths(z)

    # Quarter-voxel weighted sums on dual faces:
    # For x-edge (i -> i+1) at (j, k): area integral sum of eps * dy_half * dz_half
    e_yz = eps_cell * (0.5 * dy)[None, :, None] * (0.5 * dz)[None, None, :]
    area_x = np.zeros((nx - 1, ny, nz), dtype=np.float64)
    area_x[:, :-1, :-1] += e_yz
    area_x[:, 1:, :-1] += e_yz
    area_x[:, :-1, 1:] += e_yz
    area_x[:, 1:, 1:] += e_yz
    gx = area_x / dx[:, None, None]

    # For y-edge (j -> j+1) at (i, k)
    e_xz = eps_cell * (0.5 * dx)[:, None, None] * (0.5 * dz)[None, None, :]
    area_y = np.zeros((nx, ny - 1, nz), dtype=np.float64)
    area_y[:-1, :, :-1] += e_xz
    area_y[1:, :, :-1] += e_xz
    area_y[:-1, :, 1:] += e_xz
    area_y[1:, :, 1:] += e_xz
    gy = area_y / dy[None, :, None]

    # For z-edge (k -> k+1) at (i, j)
    e_xy = eps_cell * (0.5 * dx)[:, None, None] * (0.5 * dy)[None, :, None]
    area_z = np.zeros((nx, ny, nz - 1), dtype=np.float64)
    area_z[:-1, :-1, :] += e_xy
    area_z[1:, :-1, :] += e_xy
    area_z[:-1, 1:, :] += e_xy
    area_z[1:, 1:, :] += e_xy
    gz = area_z / dz[None, None, :]

    return gx, gy, gz


def compute_energy_cap_pf(
    phi: np.ndarray,
    gx: np.ndarray,
    gy: np.ndarray,
    gz: np.ndarray,
    v_ref: float = 1.0,
) -> tuple[float, float]:
    """Compute electrostatic energy W [J] and C_eff = 2W/V^2 [pF]."""
    d_x = np.diff(phi, axis=0)
    d_y = np.diff(phi, axis=1)
    d_z = np.diff(phi, axis=2)
    sum_mm_v2 = (
        float(np.sum(gx * d_x * d_x))
        + float(np.sum(gy * d_y * d_y))
        + float(np.sum(gz * d_z * d_z))
    )
    W_J = 0.5 * EPS0_F_M * sum_mm_v2 * 1e-3  # mm -> m
    C_pF = (2.0 * W_J / (v_ref * v_ref)) * 1e12
    return W_J, C_pF


def solve_electrostatic_grid(
    x: np.ndarray,
    y: np.ndarray,
    z: np.ndarray,
    eps_cell: np.ndarray,
    fixed: np.ndarray,
    V_bc: np.ndarray,
    tol: float = 1e-6,
    maxiter: int = 120,
    prefer_scipy: bool = True,
) -> tuple[np.ndarray, float, dict[str, Any]]:
    """Solve div(eps grad V) = 0 on rectilinear grid (x, y, z) and return (phi, C_pF, stats)."""
    gx, gy, gz = build_fv_conductances(x, y, z, eps_cell)
    res_sp = _solve_scipy_pyamg(gx, gy, gz, fixed, V_bc, tol=min(tol, 1e-7)) if prefer_scipy else None
    if res_sp is not None:
        phi, stats = res_sp
    else:
        phi, stats = _solve_mg_pcg(gx, gy, gz, fixed, V_bc, tol=tol, maxiter=maxiter)
    W_J, C_pF = compute_energy_cap_pf(phi, gx, gy, gz, v_ref=1.0)
    stats["energy_pJ"] = W_J * 1e12
    stats["C_eff_pF"] = C_pF
    stats["grid_shape"] = [len(x), len(y), len(z)]
    return phi, C_pF, stats


# ---------------------------------------------------------------------------
# Grid construction helpers (exact FR-4 interfaces + MG-friendly sizes)
# ---------------------------------------------------------------------------

def _pad_count_mg(n_intervals: int, mult: int = 8) -> int:
    """Round number of intervals up to a multiple of `mult` (min 8)."""
    n_intervals = max(n_intervals, mult)
    rem = n_intervals % mult
    return n_intervals if rem == 0 else n_intervals + (mult - rem)


def _build_1d_axis(lo: float, hi: float, h: float, mg_mult: int = 8) -> np.ndarray:
    n_int = int(math.ceil((hi - lo) / h))
    n_int = _pad_count_mg(n_int, mg_mult)
    center = 0.5 * (lo + hi)
    span = n_int * h
    start = center - 0.5 * span
    return start + np.arange(n_int + 1, dtype=np.float64) * h


def _build_z_axis(
    plate_mm: float,
    h_sub_mm: float,
    z_top_mm: float,
    h: float,
    mg_mult: int = 8,
) -> tuple[np.ndarray, int, int]:
    """Build z-axis with exact nodes at z = -plate_mm, z = 0.0 (B.Cu), z = h_sub_mm (F.Cu)."""
    n_below = max(2, int(round(plate_mm / h)))
    z_below = np.linspace(-plate_mm, 0.0, n_below + 1)

    n_sub = max(1, int(round(h_sub_mm / h)))
    z_sub = np.linspace(0.0, h_sub_mm, n_sub + 1)[1:]

    n_above_min = max(4, int(math.ceil((z_top_mm - h_sub_mm) / h)))
    total_int = _pad_count_mg(n_below + n_sub + n_above_min, mg_mult)
    n_above = total_int - n_below - n_sub
    z_above = h_sub_mm + np.arange(1, n_above + 1, dtype=np.float64) * h

    z = np.concatenate([z_below, z_sub, z_above])
    kz0 = n_below
    kz1 = n_below + n_sub
    return z, kz0, kz1


# ---------------------------------------------------------------------------
# PCB net & coil solver
# ---------------------------------------------------------------------------

def _short_net(name: str) -> str:
    return name.split("/")[-1] if name else ""


def _net_matches(cand: str, target: str) -> bool:
    if not cand or not target:
        return False
    return cand == target or _short_net(cand) == _short_net(target)


def _resolve_coil_endpoints(board: pp.BoardData, spec: dict[str, Any]) -> tuple[tuple[float, float], tuple[float, float]]:
    """Resolve coil (p0, p1) coordinates from explicit coords, pad labels, or ref+net."""
    if "p0" in spec and "p1" in spec:
        p0 = (float(spec["p0"][0]), float(spec["p0"][1]))
        p1 = (float(spec["p1"][0]), float(spec["p1"][1]))
        return p0, p1

    def find_pad(ref: str | None, pad_label: str | None, net_name: str | None) -> tuple[float, float]:
        if pad_label:
            for p in board.pads:
                if p.label == pad_label:
                    return p.center
            raise ValueError(f"Coil pad label not found on PCB: {pad_label!r}")
        if ref and net_name:
            for p in board.pads:
                if p.ref == ref and _net_matches(p.net, net_name):
                    return p.center
            raise ValueError(f"Coil pad not found for ref={ref!r}, net={net_name!r}")
        raise ValueError(f"Invalid coil endpoint spec: {spec!r}")

    ref = spec.get("ref")
    p0 = find_pad(ref, spec.get("p0_pad"), spec.get("p0_net"))
    p1 = find_pad(ref, spec.get("p1_pad"), spec.get("p1_net"))
    return p0, p1


def solve_pcb_net_capacitance(
    pcb_path: str | Path,
    net_name: str,
    plate_mm: float = 10.0,
    grid_mm: float = 1.0,
    eps_r: float = 4.2,
    h_sub_mm: float = 1.5,
    coils: Sequence[dict[str, Any]] | None = None,
    margin_xy_mm: float = 25.0,
    z_top_margin_mm: float = 25.0,
    antipad_clearance_mm: float = 0.5,
    tol: float = 1e-6,
    maxiter: int = 120,
    include_f_cu_gnd: bool = True,
    prefer_scipy: bool = True,
    board_data: pp.BoardData | None = None,
) -> dict[str, Any]:
    """Solve 3D FV electrostatics for `net_name` on a KiCad 10 PCB.

    Returns a dictionary containing `C_eff_pF`, solver diagnostics, grid bounds,
    and resolved coil metadata.
    """
    path = Path(pcb_path)
    board = board_data if board_data is not None else pp.load_kicad_pcb(path)

    target_pads = [p for p in board.pads if _net_matches(p.net, net_name)]
    target_traces = [t for t in board.traces if _net_matches(t.net, net_name)]
    target_vias = [v for v in board.vias if _net_matches(v.net, net_name)]

    if not target_pads and not target_traces and not target_vias:
        raise ValueError(f"Target net {net_name!r} not found in {path}")

    resolved_coils: list[dict[str, Any]] = []
    for cspec in (coils or []):
        p0, p1 = _resolve_coil_endpoints(board, cspec)
        resolved_coils.append(
            {
                "p0": p0,
                "p1": p1,
                "radius_mm": float(cspec.get("radius_mm", cspec.get("coil_r", 10.7))),
                "wire_mm": float(cspec.get("wire_mm", cspec.get("wire", 1.4))),
                "axis_z_mm": float(cspec.get("axis_z_mm", cspec.get("axis_z", 13.0))),
                "v0": float(cspec.get("v0", 0.0)),
                "v1": float(cspec.get("v1", 1.0)),
                "end_margin_mm": float(cspec.get("end_margin_mm", cspec.get("wire_mm", 1.4))),
                "ref": cspec.get("ref", ""),
            }
        )

    # Compute tight XY bounding box around target net copper and coils
    xs: list[float] = []
    ys: list[float] = []
    for p in target_pads:
        b0, b1, b2, b3 = p.geom.bounds
        xs.extend([b0, b2])
        ys.extend([b1, b3])
    for t in target_traces:
        b0, b1, b2, b3 = t.line.buffer(t.width / 2.0).bounds
        xs.extend([b0, b2])
        ys.extend([b1, b3])
    for v in target_vias:
        b0, b1, b2, b3 = v.geom.bounds
        xs.extend([b0, b2])
        ys.extend([b1, b3])

    max_coil_top = h_sub_mm
    for rc in resolved_coils:
        r_c = rc["radius_mm"] + rc["wire_mm"] * 0.5
        for px, py in (rc["p0"], rc["p1"]):
            xs.extend([px - r_c, px + r_c])
            ys.extend([py - r_c, py + r_c])
        max_coil_top = max(max_coil_top, rc["axis_z_mm"] + r_c)

    x_lo = min(xs) - margin_xy_mm
    x_hi = max(xs) + margin_xy_mm
    y_lo = min(ys) - margin_xy_mm
    y_hi = max(ys) + margin_xy_mm
    z_top = max(35.0, max_coil_top + z_top_margin_mm)

    x = _build_1d_axis(x_lo, x_hi, grid_mm, mg_mult=8)
    y = _build_1d_axis(y_lo, y_hi, grid_mm, mg_mult=8)
    z, kz0, kz1 = _build_z_axis(plate_mm, h_sub_mm, z_top, grid_mm, mg_mult=8)
    nx, ny, nz = len(x), len(y), len(z)

    # Permittivity array on voxels (nx-1, ny-1, nz-1): FR-4 within PCB outline for z in [0, h_sub]
    eps_cell = np.ones((nx - 1, ny - 1, nz - 1), dtype=np.float64)
    ox0, oy0, ox1, oy1 = board.outline_bbox
    if ox1 > ox0 and oy1 > oy0:
        xc = 0.5 * (x[:-1] + x[1:])
        yc = 0.5 * (y[:-1] + y[1:])
        in_board = ((xc >= ox0) & (xc <= ox1))[:, None] & ((yc >= oy0) & (yc <= oy1))[None, :]
        eps_cell[in_board, kz0:kz1] = eps_r
    else:
        eps_cell[:, :, kz0:kz1] = eps_r

    X, Y = np.meshgrid(x, y, indexing="ij")
    fixed = np.zeros((nx, ny, nz), dtype=bool)
    V_bc = np.zeros((nx, ny, nz), dtype=np.float64)

    # 1. Bench reference metal plate at z = -plate_mm (Dirichlet V = 0; other outer faces Neumann)
    fixed[:, :, 0] = True
    V_bc[:, :, 0] = 0.0

    # 2. Filled GND zones from .kicad_pcb (B.Cu and optionally F.Cu)
    gnd_b_polys = list(board.gnd_pours.get("B.Cu", []))
    gnd_b = unary_union(gnd_b_polys) if gnd_b_polys else Polygon()
    if not gnd_b.is_empty:
        m_gb = geom_contains_grid(gnd_b, X, Y)
        fixed[:, :, kz0] |= m_gb

    if include_f_cu_gnd:
        gnd_f_polys = list(board.gnd_pours.get("F.Cu", []))
        gnd_f = unary_union(gnd_f_polys) if gnd_f_polys else Polygon()
        if not gnd_f.is_empty:
            m_gf = geom_contains_grid(gnd_f, X, Y)
            fixed[:, :, kz1] |= m_gf

    # 3. Target net pads (top/bottom + THT barrels) & traces + antipad clearance
    pad_f_mask = np.zeros((nx, ny), dtype=bool)
    pad_b_mask = np.zeros((nx, ny), dtype=bool)
    pad_tht_mask = np.zeros((nx, ny), dtype=bool)
    clr_f_mask = np.zeros((nx, ny), dtype=bool)
    clr_b_mask = np.zeros((nx, ny), dtype=bool)

    for p in target_pads:
        # Slight buffer <= h*0.25 ensures small pads still hit at least their center grid node
        p_geom = p.geom.buffer(min(0.25 * grid_mm, 0.25))
        pm = geom_contains_grid(p_geom, X, Y)
        if not np.any(pm):
            ix0 = int(np.argmin(np.abs(x - p.center[0])))
            iy0 = int(np.argmin(np.abs(y - p.center[1])))
            pm[ix0, iy0] = True
        clr = geom_contains_grid(p.geom.buffer(antipad_clearance_mm), X, Y)
        has_f = "F.Cu" in p.layers
        has_b = "B.Cu" in p.layers
        if has_f:
            pad_f_mask |= pm
            clr_f_mask |= clr
        if has_b:
            pad_b_mask |= pm
            clr_b_mask |= clr
        if has_f and has_b:
            pad_tht_mask |= pm

    for v in target_vias:
        r_v = max(v.size * 0.5, grid_mm * 0.5)
        dist = np.hypot(X - v.center[0], Y - v.center[1])
        vm = dist <= r_v
        vclr = dist <= (v.size * 0.5 + antipad_clearance_mm)
        if "F.Cu" in v.layers:
            pad_f_mask |= vm
            clr_f_mask |= vclr
        if "B.Cu" in v.layers:
            pad_b_mask |= vm
            clr_b_mask |= vclr
        if "F.Cu" in v.layers and "B.Cu" in v.layers:
            pad_tht_mask |= vm

    tr_f_mask = np.zeros((nx, ny), dtype=bool)
    tr_b_mask = np.zeros((nx, ny), dtype=bool)
    for t in target_traces:
        coords = list(t.line.coords)
        r_tr = max(t.width * 0.5, grid_mm * 0.5)
        r_clr = t.width * 0.5 + antipad_clearance_mm
        for a, b_pt in zip(coords[:-1], coords[1:]):
            dx_s, dy_s = b_pt[0] - a[0], b_pt[1] - a[1]
            l2 = dx_s * dx_s + dy_s * dy_s
            if l2 < 1e-12:
                continue
            proj = np.clip(((X - a[0]) * dx_s + (Y - a[1]) * dy_s) / l2, 0.0, 1.0)
            dist = np.hypot(X - (a[0] + proj * dx_s), Y - (a[1] + proj * dy_s))
            mm = dist <= r_tr
            cm = dist <= r_clr
            if t.layer == "F.Cu":
                tr_f_mask |= mm
                clr_f_mask |= cm
            else:
                tr_b_mask |= mm
                clr_b_mask |= cm

    net_f = pad_f_mask | tr_f_mask
    net_b = pad_b_mask | tr_b_mask

    # Apply antipad clearance against GND zones so grid snapping never shorts V=1 to V=0
    fixed[:, :, kz0] &= ~(clr_b_mask & ~net_b)
    fixed[:, :, kz1] &= ~(clr_f_mask & ~net_f)

    fixed[:, :, kz0] |= net_b
    V_bc[:, :, kz0][net_b] = 1.0
    fixed[:, :, kz1] |= net_f
    V_bc[:, :, kz1][net_f] = 1.0
    for k in range(kz0, kz1 + 1):
        fixed[:, :, k] |= pad_tht_mask
        V_bc[:, :, k][pad_tht_mask] = 1.0

    # 4. Optional 3D cylindrical coil shells + vertical lead posts (linear potential v0 -> v1)
    Z3 = z[None, None, :]
    for rc in resolved_coils:
        p0 = np.array(rc["p0"], dtype=np.float64)
        p1 = np.array(rc["p1"], dtype=np.float64)
        vec = p1 - p0
        Lc = float(np.linalg.norm(vec))
        if Lc < 1e-6:
            continue
        ax = vec / Lc
        s0 = rc["end_margin_mm"]
        s1 = Lc - rc["end_margin_mm"]
        tt = (X - p0[0]) * ax[0] + (Y - p0[1]) * ax[1]
        perp = np.abs(-(X - p0[0]) * ax[1] + (Y - p0[1]) * ax[0])
        r = np.sqrt(perp[:, :, None] ** 2 + (Z3 - rc["axis_z_mm"]) ** 2)
        half_th = max(rc["wire_mm"] * 0.5, grid_mm * 0.75)
        shell = (np.abs(r - rc["radius_mm"]) <= half_th) & ((tt >= s0) & (tt <= s1))[:, :, None]
        frac = np.clip(tt / Lc, 0.0, 1.0)
        pot = rc["v0"] + (rc["v1"] - rc["v0"]) * frac
        pot3 = np.broadcast_to(pot[:, :, None], shell.shape)
        fixed |= shell
        V_bc[shell] = pot3[shell]

        # Vertical lead posts from pad top (z = h_sub) to coil bottom
        post_r = max(0.8, rc["wire_mm"] * 0.5, grid_mm * 0.55)
        z_post_top = rc["axis_z_mm"] - rc["radius_mm"] + 0.5
        for end_pt, vv in ((p0, rc["v0"]), (p1, rc["v1"])):
            post = (
                (np.hypot(X - end_pt[0], Y - end_pt[1]) <= post_r)[:, :, None]
                & (Z3 >= h_sub_mm - 1e-6)
                & (Z3 <= z_post_top)
            )
            fixed |= post
            V_bc[post] = vv

    _, C_pF, stats = solve_electrostatic_grid(
        x, y, z, eps_cell, fixed, V_bc, tol=tol, maxiter=maxiter, prefer_scipy=prefer_scipy
    )

    return {
        "pcb": str(path),
        "net": net_name,
        "C_eff_pF": round(C_pF, 4),
        "parameters": {
            "plate_mm": plate_mm,
            "grid_mm": grid_mm,
            "eps_r": eps_r,
            "h_sub_mm": h_sub_mm,
            "margin_xy_mm": margin_xy_mm,
            "include_f_cu_gnd": include_f_cu_gnd,
        },
        "domain_mm": {
            "x": [round(float(x[0]), 3), round(float(x[-1]), 3)],
            "y": [round(float(y[0]), 3), round(float(y[-1]), 3)],
            "z": [round(float(z[0]), 3), round(float(z[-1]), 3)],
        },
        "coils": resolved_coils,
        "solver": stats,
    }


# ---------------------------------------------------------------------------
# Built-in analytical self-tests
# ---------------------------------------------------------------------------

def run_analytical_benchmarks(prefer_scipy: bool = True) -> dict[str, Any]:
    """Run analytical capacitance benchmarks (parallel-plate + disk-over-plane)."""
    results: dict[str, Any] = {}

    # 1. Parallel-plate capacitor with Neumann sidewalls (exact 1D field)
    Lx, Ly, d, eps_r = 20.0, 20.0, 1.5, 4.2
    x = np.linspace(0.0, Lx, 17)
    y = np.linspace(0.0, Ly, 17)
    z = np.linspace(0.0, d, 9)
    eps_cell = np.full((len(x) - 1, len(y) - 1, len(z) - 1), eps_r, dtype=np.float64)
    fixed = np.zeros((len(x), len(y), len(z)), dtype=bool)
    V_bc = np.zeros_like(fixed, dtype=np.float64)
    fixed[:, :, 0] = True
    fixed[:, :, -1] = True
    V_bc[:, :, -1] = 1.0
    _, c_num, st1 = solve_electrostatic_grid(x, y, z, eps_cell, fixed, V_bc, prefer_scipy=prefer_scipy)
    c_ana = EPS0_F_M * eps_r * (Lx * 1e-3 * Ly * 1e-3) / (d * 1e-3) * 1e12
    err1 = abs(c_num - c_ana) / c_ana * 100.0
    results["parallel_plate"] = {
        "C_analytical_pF": round(c_ana, 5),
        "C_numerical_pF": round(c_num, 5),
        "rel_error_pct": round(err1, 4),
        "pass": err1 < 5.0,
        "solver": st1,
    }

    # 2. Thin conducting circular disk (R=10 mm) in air above infinite ground plane (d=5 mm, d/R=0.5)
    # Exact analytical solution via Love's integral equation: C / (8*eps0*R) = 1.82078
    R = 10.0
    d_plane = 5.0
    h = 0.5
    x2 = _build_1d_axis(-32.0, 32.0, h, mg_mult=8)
    y2 = _build_1d_axis(-32.0, 32.0, h, mg_mult=8)
    z2 = _build_1d_axis(0.0, 40.0, h, mg_mult=8)
    # Shift z2 so z2[0] == 0.0 exactly
    z2 = z2 - z2[0]
    kz_disk = int(round(d_plane / h))
    eps2 = np.ones((len(x2) - 1, len(y2) - 1, len(z2) - 1), dtype=np.float64)
    fixed2 = np.zeros((len(x2), len(y2), len(z2)), dtype=bool)
    V2 = np.zeros_like(fixed2, dtype=np.float64)
    fixed2[:, :, 0] = True
    X2, Y2 = np.meshgrid(x2, y2, indexing="ij")
    disk_mask = (X2 * X2 + Y2 * Y2) <= (R * R)
    fixed2[:, :, kz_disk] |= disk_mask
    V2[:, :, kz_disk][disk_mask] = 1.0
    _, c_disk_num, st2 = solve_electrostatic_grid(x2, y2, z2, eps2, fixed2, V2, prefer_scipy=prefer_scipy)
    # Reference: exact Love integral equation value for thin circular disk at height d=0.5*R is 1.82078 * 8 * eps0 * R
    c_disk_exact = 1.82078 * 8.0 * EPS0_F_M * (R * 1e-3) * 1e12
    err2 = abs(c_disk_num - c_disk_exact) / c_disk_exact * 100.0
    results["disk_over_plane"] = {
        "R_mm": R,
        "d_mm": d_plane,
        "C_analytical_pF": round(c_disk_exact, 5),
        "C_numerical_pF": round(c_disk_num, 5),
        "rel_error_pct": round(err2, 4),
        "pass": err2 < 5.0,
        "solver": st2,
    }

    # 3. Concentric spheres / parallel-plate with guard ring or coaxial-square check:
    # Coaxial cylindrical capacitor (r_in = 5 mm, r_out = 20 mm, length L = 20 mm, Neumann ends)
    r_in, r_out, Lz = 5.0, 20.0, 20.0
    h3 = 0.5
    x3 = _build_1d_axis(-22.0, 22.0, h3, mg_mult=8)
    y3 = _build_1d_axis(-22.0, 22.0, h3, mg_mult=8)
    z3 = np.linspace(0.0, Lz, 9)
    eps3 = np.ones((len(x3) - 1, len(y3) - 1, len(z3) - 1), dtype=np.float64)
    fixed3 = np.zeros((len(x3), len(y3), len(z3)), dtype=bool)
    V3 = np.zeros_like(fixed3, dtype=np.float64)
    X3, Y3 = np.meshgrid(x3, y3, indexing="ij")
    rr = np.hypot(X3, Y3)
    m_in = rr <= r_in
    m_out = rr >= r_out
    fixed3[m_in, :] = True
    V3[m_in, :] = 1.0
    fixed3[m_out, :] = True
    V3[m_out, :] = 0.0
    _, c_coax_num, st3 = solve_electrostatic_grid(x3, y3, z3, eps3, fixed3, V3, prefer_scipy=prefer_scipy)
    c_coax_ana = 2.0 * math.pi * EPS0_F_M * (Lz * 1e-3) / math.log(r_out / r_in) * 1e12
    err3 = abs(c_coax_num - c_coax_ana) / c_coax_ana * 100.0
    results["coaxial_cylinder"] = {
        "r_in_mm": r_in,
        "r_out_mm": r_out,
        "L_mm": Lz,
        "C_analytical_pF": round(c_coax_ana, 5),
        "C_numerical_pF": round(c_coax_num, 5),
        "rel_error_pct": round(err3, 4),
        "pass": err3 < 5.0,
        "solver": st3,
    }

    return results


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Standalone 3D Finite-Volume electrostatic capacitance solver for KiCad 10 PCBs."
    )
    parser.add_argument("pcb", nargs="?", help="Path to KiCad .kicad_pcb file")
    parser.add_argument("--net", help="Target net name (e.g. /POS_2U5 or POS_2U5)")
    parser.add_argument("--plate-mm", type=float, default=10.0, help="Bench metal reference plate distance below B.Cu [mm] (default: 10.0)")
    parser.add_argument("--grid-mm", type=float, default=1.0, help="Grid step h [mm] (default: 1.0)")
    parser.add_argument("--eps-r", type=float, default=4.2, help="FR-4 relative permittivity (default: 4.2)")
    parser.add_argument("--h-sub-mm", type=float, default=1.5, help="FR-4 dielectric thickness [mm] (default: 1.5)")
    parser.add_argument("--margin-xy-mm", type=float, default=25.0, help="XY air margin around target net/coils [mm] (default: 25.0)")
    parser.add_argument("--coils-json", help="Optional JSON file specifying 3D cylindrical coils (list of dicts or {coils: [...]})")
    parser.add_argument("--out-json", help="Optional path to write JSON result")
    parser.add_argument("--tol", type=float, default=1e-6, help="Relative residual tolerance (default: 1e-6)")
    parser.add_argument("--no-f-gnd", action="store_true", help="Ignore F.Cu GND zones (B.Cu GND + bench plate only)")
    parser.add_argument("--self-test", action="store_true", help="Run analytical verification benchmarks and exit")
    args = parser.parse_args(argv)

    if args.self_test:
        res = run_analytical_benchmarks()
        for name, item in res.items():
            st = item["solver"]
            print(
                f"[BENCH] {name}: C_ana={item['C_analytical_pF']:.4f} pF, "
                f"C_num={item['C_numerical_pF']:.4f} pF, err={item['rel_error_pct']:.2f}% "
                f"({'PASS' if item['pass'] else 'FAIL'}) "
                f"[{st['backend']}, {st['unknowns']} unknowns, {st['iterations']} iters, "
                f"res={st['rel_residual']:.2e}, {st['runtime_s']:.2f}s]"
            )
        if args.out_json:
            outp = Path(args.out_json)
            outp.parent.mkdir(parents=True, exist_ok=True)
            outp.write_text(json.dumps(res, indent=2), encoding="utf-8")
        return 0 if all(v["pass"] for v in res.values()) else 1

    if not args.pcb or not args.net:
        parser.error("Provide <board.kicad_pcb> and --net <net_name> (or --self-test)")

    coils: list[dict[str, Any]] = []
    if args.coils_json:
        raw = json.loads(Path(args.coils_json).read_text(encoding="utf-8"))
        if isinstance(raw, list):
            coils = raw
        elif isinstance(raw, dict) and "coils" in raw:
            coils = raw["coils"]
        else:
            raise ValueError("coils-json must be a JSON list or an object with a 'coils' key")

    result = solve_pcb_net_capacitance(
        pcb_path=args.pcb,
        net_name=args.net,
        plate_mm=args.plate_mm,
        grid_mm=args.grid_mm,
        eps_r=args.eps_r,
        h_sub_mm=args.h_sub_mm,
        coils=coils,
        margin_xy_mm=args.margin_xy_mm,
        tol=args.tol,
        include_f_cu_gnd=not args.no_f_gnd,
    )
    st = result["solver"]
    print(
        f"{Path(args.pcb).name} net={args.net} plate={args.plate_mm}mm h={args.grid_mm}mm: "
        f"C_eff = {result['C_eff_pF']:.3f} pF "
        f"[{st['backend']}, {st['unknowns']:,} unknowns, {st['iterations']} iters, "
        f"rel_res={st['rel_residual']:.2e}, {st['runtime_s']:.2f}s]"
    )
    if args.out_json:
        outp = Path(args.out_json)
        outp.parent.mkdir(parents=True, exist_ok=True)
        outp.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
