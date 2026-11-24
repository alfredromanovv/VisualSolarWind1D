# -*- coding: utf-8 -*-
"""
VisualSolarWind1D.py — publication-quality plots for AWSoM1D.

Only NumPy and Matplotlib are required:
    pip install numpy matplotlib

Reads the program's exact output formats:
  * results.txt — final text profile, 14 columns;
  * initial_conditions.txt — optional initial profile in the same text format;
  * results_<time> — binary snapshots, AWS1DOUT v2 (48-byte header);
  * parameters.txt — dimensionless model parameters;
  * convergence.txt — optional solver convergence log.

Nothing is saved unless CONFIG['save_figures'] = True.
The script never solves the equations and never smooths/interpolates the
spatial profiles. Spatial points are the actual cell centers.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import math
import struct
import warnings

import numpy as np
import matplotlib.pyplot as plt
from matplotlib import colors as mcolors
from matplotlib import ticker
from matplotlib.lines import Line2D


# ============================================================================
# SETTINGS — CHANGE THESE VALUES
# ============================================================================
CONFIG = {
    # Directory containing results.txt, results_0, results_1, ...
    # or a direct path to one output file.
    "base_path": r"C:\Users\potok\source\repos\alfredromanovv\AWSoM1D\run3",
    # Windows example:
    # "base_path": r"C:\Users\potok\source\repos\SolarWind\x64\Release",

    # None: discover all snapshots automatically.
    # "results.txt" or "results_10": read exactly one file.
    "data_file": "results_490",

    # "auto" selects up to max_curves equally spaced saved times.
    # "all" selects all snapshots; or use [0, 5, 15, 30].
    # Requested times are matched to the NEAREST saved snapshot.
    "snapshot_times": "auto",
    "max_curves": 4,

    # Which figures to display:
    "show_initial_profiles": True,  # Overlay initial_conditions.txt on spatial profiles.
    "make_dashboard": True,
    "dashboard_fields": ["rho", "u", "T", "p", "vA", "mach_s"],

    "make_turbulence_dashboard": True,
    "turbulence_fields": ["w_plus", "w_minus", "wave_ratio", "Q_diss"],

    # Separate large single-field figures, one for EACH listed field.
    "separate_fields": [],  # e.g. ["T", "Q_diss", "mach_a"]

    # A single profile with several compatible quantities, at ONE time.
    "make_speed_comparison": True,
    "speed_fields": ["u", "vA", "cs"],
    "speed_time": "last",  # "first", "last" or numeric time

    # Optional time-distance diagrams (spatial model remains strictly 1D).
    "evolution_fields": [],  # e.g. ["T", "rho", "Q_diss"]
    "make_convergence_plot": True,

    # Display units only. Snapshot selection and x_limits always use model units.
    "dimensional": True,  # True for dimensional plots, False for dimensionless plots.
    "rho_ph_kg_m3": 3.0e-4,  # Reference photospheric density from section 6 of the model PDF.
    "mean_molecular_weight": 0.6,  # Used with the run's THETA to recover T_ph.

    # Coordinates: "r" means r/R_sun, "height" means (r-R_sun)/R_sun.
    # height + log shows both the photosphere and outer region particularly well.
    "x_coordinate": "height",
    "x_scale": "log",  # "linear" or "log"
    "x_limits": None,  # in the chosen coordinates, e.g. (1e-3, 30)
    "y_scale_overrides": {},  # e.g. {"rho": "linear", "wave_ratio": "linear"}

    # Publication styling.
    "style": "paper",  # "paper" (warm white) or "classic" (pure white)
    "show_grid": True,
    "line_width": 2.20,
    "show_figures": True,
    "annotate_mach_one": True,

    # NEVER save by default. Enable explicitly for PNG + vector PDF.
    "save_figures": False,
    "save_formats": ["pdf", "png"],
    "output_folder": "paper_figures",
    "save_dpi": 400,
}


# ============================================================================
# FILE FORMATS — EXACTLY AS IN output.cpp
# ============================================================================
COLUMNS = (
    "r_left", "r_right", "r", "width", "area", "volume",
    "rho", "u", "p", "T", "momentum", "energy", "w_plus", "w_minus",
)
HEADER = struct.Struct("<8sIIQQdd")
MAGIC = b"AWS1DOUT"
VERSION = 2

# Gravity-based normalization from section 4 of the model PDF.
R_STAR_M = 695_700_000.0
U_STAR_M_S = math.sqrt(1.3271244e20 / R_STAR_M)
T_STAR_S = R_STAR_M / U_STAR_M_S
BOLTZMANN_J_K = 1.380649e-23
ATOMIC_MASS_KG = 1.66053906660e-27


@dataclass
class Snapshot:
    time: float
    step: int
    eta: float
    columns: dict[str, np.ndarray]
    filename: str

    def __getitem__(self, name: str) -> np.ndarray:
        return self.columns[name]


@dataclass(frozen=True)
class FieldSpec:
    title: str
    ylabel: str
    scale: str = "linear"
    quantity: str = ""


FIELDS = {
    "rho": FieldSpec("Mass density", r"Density  $\rho$", "log", "density"),
    "u": FieldSpec("Radial flow velocity", r"Flow velocity  $u$", quantity="velocity"),
    "p": FieldSpec("Gas pressure", r"Pressure  $p$", "log", "pressure"),
    "T": FieldSpec("Gas temperature", r"Temperature  $T$", quantity="temperature"),
    "momentum": FieldSpec("Momentum density", r"Momentum density  $\rho u$", "log", "momentum"),
    "energy": FieldSpec("Total energy density", r"Total energy  $E$", "log", "energy_density"),
    "w_plus": FieldSpec("Outward Alfvénic energy", r"Wave energy  $w_+$", "log", "energy_density"),
    "w_minus": FieldSpec("Inward Alfvénic energy", r"Wave energy  $w_-$", "log", "energy_density"),
    "w_sum": FieldSpec("Total wave energy", r"$w_+ + w_-$", "log", "energy_density"),
    "wave_ratio": FieldSpec("Counter-propagating waves", r"$w_- / w_+$", "log"),
    "P_A": FieldSpec("Wave pressure", r"$P_A=(w_++w_-)/2$", "log", "pressure"),
    "p_total": FieldSpec("Thermal + wave pressure", r"$p+P_A$", "log", "pressure"),
    "vA": FieldSpec("Alfvén velocity", r"Alfvén speed  $V_A$", quantity="velocity"),
    "cs": FieldSpec("Sound speed", r"Sound speed  $c_s$", quantity="velocity"),
    "c_hll": FieldSpec("HLL speed bound", r"Local signal-speed bound  $c_{\rm HLL}$", quantity="velocity"),
    "mach_s": FieldSpec("Sonic Mach number", r"Sonic Mach number  $u/c_s$"),
    "mach_a": FieldSpec("Alfvénic Mach number", r"Alfvénic Mach number  $u/V_A$"),
    "entropy": FieldSpec("Entropy proxy", r"$p/\rho^\gamma$", "log", "entropy"),
    "mass_flux": FieldSpec("Mass-flow invariant", r"$r^2\rho u$", quantity="mass_flow"),
    "Q_diss": FieldSpec("Turbulent dissipation", r"Wave-energy sink  $Q_{\rm diss}$", "log", "heating"),
    "gamma_plus": FieldSpec("Outward-wave damping rate", r"$\Gamma_+$", "log", "frequency"),
    "gamma_minus": FieldSpec("Inward-wave damping rate", r"$\Gamma_-$", "log", "frequency"),
    "energy_thermal": FieldSpec("Thermal energy", r"$p/(\gamma-1)$", "log", "energy_density"),
    "energy_kinetic": FieldSpec("Kinetic energy", r"$\rho u^2/2$", "log", "energy_density"),
    "u_plus_va": FieldSpec("Outward transport velocity", r"$u+V_A$", quantity="velocity"),
    "u_minus_va": FieldSpec("Inward transport velocity", r"$u-V_A$", quantity="velocity"),
}

# Accessible colourblind-conscious palette, time-ordered (early to late).
TIME_COLORS = ["#9BA9BC", "#4685AA", "#D28A4B", "#A93650"]
FIELD_COLORS = ["#255D83", "#D08C49", "#A93650", "#377D77", "#8068A5", "#6A7581"]
INK = "#223344"
MUTED = "#667787"
SUBTLE = "#BBC5CD"
INITIAL_COLOR = "#53606B"
INITIAL_LABEL = "Initial profile"


def read_parameters(directory: Path) -> dict:
    defaults = {"GAMMA": 5.0 / 3.0, "THETA": 0.0036, "B": 1.5, "D": 35.0}
    path = directory / "parameters.txt"
    if not path.exists():
        warnings.warn("parameters.txt not found: using original include.h defaults (GAMMA, THETA, B, D).")
        return defaults
    pars = defaults.copy()
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.partition("#")[0].strip()
        if "=" not in line:
            continue
        key, val = [item.strip() for item in line.split("=", 1)]
        try:
            pars[key] = float(val)
        except ValueError:
            pars[key] = val
    return pars


def verify_columns(arr: np.ndarray, filename: str) -> dict[str, np.ndarray]:
    if arr.ndim != 2 or arr.shape[1] != len(COLUMNS) or len(arr) < 2:
        raise ValueError(f"{filename}: expected N x 14 values, N >= 2; got {arr.shape}.")
    if not np.isfinite(arr).all():
        raise ValueError(f"{filename}: contains NaN or Inf.")
    cols = dict(zip(COLUMNS, (arr[:, i] for i in range(len(COLUMNS)))))
    r = cols["r"]
    if (np.diff(r) <= 0).any() or (cols["rho"] <= 0).any() or (cols["p"] <= 0).any():
        raise ValueError(f"{filename}: nonmonotone grid or nonpositive density/pressure.")
    if (cols["w_plus"] < 0).any() or (cols["w_minus"] < 0).any():
        raise ValueError(f"{filename}: negative wave energy.")
    return cols


def read_binary(path: Path) -> Snapshot:
    with path.open("rb") as f:
        header = f.read(HEADER.size)
        if len(header) != HEADER.size:
            raise ValueError(f"{path.name}: short binary header.")
        magic, version, ncols, ncells, step, time, eta = HEADER.unpack(header)
        if magic != MAGIC or version != VERSION or ncols != 14 or ncells > 100_000_000:
            raise ValueError(f"{path.name}: unsupported AWSoM1D binary header.")
        expected = int(ncells) * 14
        arr = np.fromfile(f, dtype="<f8", count=expected)
        if arr.size != expected or f.read(1):
            raise ValueError(f"{path.name}: truncated or oversized binary body.")
    return Snapshot(time, step, eta, verify_columns(arr.reshape(ncells, 14), path.name), path.name)


def read_text(path: Path) -> Snapshot:
    header = {}
    with path.open("r", encoding="utf-8-sig") as f:
        for line in f:
            if not line.startswith("#"):
                break
            if "=" in line:
                key, val = line.lstrip("# ").split("=", 1)
                try:
                    header[key.strip()] = float(val.strip())
                except ValueError:
                    pass
    matrix = np.loadtxt(path, comments="#", ndmin=2)
    return Snapshot(
        header.get("dimensionless_time", math.nan),
        int(header.get("step", 0)),
        header.get("eta_diss", math.nan),
        verify_columns(matrix, path.name), path.name,
    )


def collect_snapshots(base: Path, file_name: str | None) -> tuple[Path, list[Snapshot]]:
    if base.is_file():
        directory, candidates = base.parent, [base]
    else:
        directory = base
        if not directory.is_dir():
            raise FileNotFoundError(f"Output directory does not exist: {directory}")
        if file_name is not None:
            candidates = [directory / file_name]
        else:
            candidates = sorted(directory.glob("results_*"))
            if (directory / "results.txt").exists():
                candidates.append(directory / "results.txt")

    if not candidates:
        raise FileNotFoundError(f"No results_* or results.txt files found in {directory}")
    found: list[Snapshot] = []
    for path in candidates:
        if not path.is_file():
            if file_name is not None:
                raise FileNotFoundError(path)
            continue
        with path.open("rb") as f:
            is_binary = f.read(8) == MAGIC
        if is_binary:
            found.append(read_binary(path))
        elif path.suffix.lower() == ".txt":
            if path.name == "results.txt" or file_name is not None or base.is_file():
                found.append(read_text(path))
        elif file_name is not None or base.is_file():
            raise ValueError(f"Unknown output format: {path}")

    if not found:
        raise FileNotFoundError(f"No readable AWSoM1D outputs in {directory}")

    # results.txt is written after the final binary snapshot. Prefer its full-precision text
    # at a duplicate time, but keep every distinct intermediate snapshot.
    by_time: dict[float, Snapshot] = {}
    unknown: list[Snapshot] = []
    for s in found:
        if np.isfinite(s.time):
            by_time[s.time] = s
        else:
            unknown.append(s)
    snapshots = sorted(by_time.values(), key=lambda s: s.time) + unknown
    if len(snapshots) == 1 and not np.isfinite(snapshots[0].time):
        print("[INFO] Input has no time metadata; single-profile mode.")
    return directory, snapshots


def check_common_grid(snapshots: list[Snapshot]) -> None:
    baseline = snapshots[0]
    for s in snapshots[1:]:
        for name in ("r", "r_left", "r_right"):
            if s[name].shape != baseline[name].shape or not np.allclose(
                s[name], baseline[name], rtol=1e-11, atol=1e-13
            ):
                raise ValueError(f"Different grids in {baseline.filename} and {s.filename}.")


def nearest_snapshot(all_data: list[Snapshot], target: str | float) -> Snapshot:
    if target == "first":
        return all_data[0]
    if target == "last":
        return all_data[-1]
    if not isinstance(target, (int, float)):
        raise ValueError(f"Incorrect time selection: {target!r}")
    if any(not np.isfinite(s.time) for s in all_data):
        raise ValueError("Cannot select a numeric time without time metadata.")
    return min(all_data, key=lambda s: abs(s.time - float(target)))


def chosen_snapshots(all_data: list[Snapshot], cfg: dict) -> list[Snapshot]:
    request = cfg["snapshot_times"]
    if request == "all":
        return all_data
    if request == "auto":
        count = min(len(all_data), max(1, int(cfg["max_curves"])))
        ids = np.rint(np.linspace(0, len(all_data) - 1, count)).astype(int)
        return [all_data[i] for i in sorted(set(ids))]
    if not isinstance(request, (tuple, list)) or not request:
        raise ValueError("snapshot_times must be 'auto', 'all', or a nonempty list of times.")
    snapshots = [nearest_snapshot(all_data, t) for t in request]
    result = []
    for s in snapshots:
        if all(s.filename != a.filename for a in result):
            result.append(s)
    result.sort(key=lambda s: s.time)
    return result


def field_values(s: Snapshot, field: str, pars: dict) -> np.ndarray:
    if field not in FIELDS:
        raise KeyError(f"Unknown field {field!r}. Available: {', '.join(FIELDS)}")
    c = s.columns
    if field in c:
        return c[field]
    rho, u, p = c["rho"], c["u"], c["p"]
    wp, wm, r = c["w_plus"], c["w_minus"], c["r"]
    g, b, d = (float(pars[k]) for k in ("GAMMA", "B", "D"))
    va = b / (r * r * np.sqrt(rho))  # exactly the solver's VA definition
    cs = np.sqrt(g * p / rho)
    waves = wp + wm
    if field == "w_sum": return waves
    if field == "wave_ratio": return np.divide(wm, wp, out=np.full_like(wp, np.nan), where=wp > 0)
    if field == "P_A": return 0.5 * waves
    if field == "p_total": return p + 0.5 * waves
    if field == "vA": return va
    if field == "cs": return cs
    if field == "c_hll": return np.maximum(va, np.sqrt((g * p + 0.75 * waves) / rho))
    if field == "mach_s": return np.abs(u) / cs
    if field == "mach_a": return np.abs(u) / va
    if field == "entropy": return p / np.power(rho, g)
    if field == "mass_flux": return r * r * rho * u
    if field == "energy_thermal": return p / (g - 1.0)
    if field == "energy_kinetic": return 0.5 * rho * u * u
    if field == "u_plus_va": return u + va
    if field == "u_minus_va": return u - va
    if field in {"gamma_plus", "gamma_minus", "Q_diss"}:
        # Directly from solver.cpp: diss = D * r * width / volume.
        # Reflection exchanges w+ <-> w- but does NOT directly heat the gas.
        diss = d * r * c["width"] / c["volume"]
        gp = diss * np.sqrt(wm / rho)
        gm = diss * np.sqrt(wp / rho)
        if field == "gamma_plus": return gp
        if field == "gamma_minus": return gm
        return gp * wp + gm * wm
    raise RuntimeError(f"Field {field} has no calculation.")


# ============================================================================
# VISUAL STYLE
# ============================================================================
def setup_style(style: str) -> None:
    background = "#FCFBF8" if style == "paper" else "#FFFFFF"
    plt.rcParams.update({
        "font.family": "serif", "font.serif": ["STIX Two Text", "STIXGeneral", "DejaVu Serif"],
        "mathtext.fontset": "stix", "font.size": 10.5,
        "figure.facecolor": background, "axes.facecolor": background,
        "savefig.facecolor": background, "axes.labelcolor": INK,
        "text.color": INK, "xtick.color": MUTED, "ytick.color": MUTED,
        "axes.edgecolor": "#909CA5", "axes.linewidth": 0.8,
        "axes.titlesize": 11, "axes.labelsize": 10,
        "xtick.labelsize": 9, "ytick.labelsize": 9,
        "xtick.direction": "in", "ytick.direction": "in",
        "xtick.major.size": 5, "ytick.major.size": 5,
        "xtick.minor.size": 2.7, "ytick.minor.size": 2.7,
        "xtick.major.width": 0.8, "ytick.major.width": 0.8,
        "axes.unicode_minus": False,
        "figure.dpi": 125,
        "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none",
        "legend.frameon": False, "legend.fontsize": 9,
        "savefig.bbox": "tight", "savefig.pad_inches": 0.18,
    })


def snapshot_colors(n: int) -> list[str]:
    if n == 1:
        return ["#235F83"]
    if n == 2:
        return ["#347AA6", "#AB3E56"]
    if n == 3:
        return ["#94ACBF", "#D28A4B", "#A93650"]
    if n == 4:
        return TIME_COLORS
    cmap = plt.get_cmap("cividis")
    return [mcolors.to_hex(cmap(x)) for x in np.linspace(.13, .92, n)]


def field_units(field: str, pars: dict, cfg: dict) -> tuple[float, str]:
    spec = FIELDS[field]
    if not cfg["dimensional"] or not spec.quantity:
        return 1.0, spec.ylabel

    density = float(cfg["rho_ph_kg_m3"])
    pressure = density * U_STAR_M_S**2
    temperature = (float(pars["THETA"]) * float(cfg["mean_molecular_weight"])
                   * ATOMIC_MASS_KG * U_STAR_M_S**2 / BOLTZMANN_J_K)
    units = {
        "density": (density, r"kg/m$^3$"),
        "velocity": (U_STAR_M_S / 1000, "km/s"),
        "pressure": (pressure, "Pa"),
        "temperature": (temperature, "K"),
        "momentum": (density * U_STAR_M_S, r"kg/(m$^2$ s)"),
        "energy_density": (pressure, r"J/m$^3$"),
        "entropy": (pressure / density**float(pars["GAMMA"]),
                    r"Pa (kg/m$^3$)$^{-\gamma}$"),
        "mass_flow": (R_STAR_M**2 * density * U_STAR_M_S, "kg/s"),
        "heating": (pressure / T_STAR_S, r"W/m$^3$"),
        "frequency": (1 / T_STAR_S, r"s$^{-1}$"),
    }
    factor, unit = units[spec.quantity]
    return factor, f"{spec.ylabel} [{unit}]"


def distance_factor(cfg: dict) -> float:
    return R_STAR_M / 1000 if cfg["dimensional"] else 1.0


def time_factor(cfg: dict) -> float:
    return T_STAR_S / 3600 if cfg["dimensional"] else 1.0


def time_axis_label(cfg: dict) -> str:
    return "Simulation time [h]" if cfg["dimensional"] else "Dimensionless simulation time"


def x_axis(s: Snapshot, cfg: dict) -> tuple[np.ndarray, str]:
    coordinate = cfg["x_coordinate"]
    if coordinate == "height":
        x = s["r"] - 1.0
        label = r"Height above the photosphere  $(r-R_\odot)/R_\odot$"
    elif coordinate == "r":
        x = s["r"]
        label = r"Radial distance  $r/R_\odot$"
    else:
        raise ValueError("x_coordinate must be 'r' or 'height'.")
    if cfg["x_scale"] == "log" and np.any(x <= 0):
        raise ValueError("Logarithmic x-axis needs positive cell-center coordinates.")
    if cfg["dimensional"]:
        label = (r"Height above the photosphere  $r-R_\odot$ [km]" if coordinate == "height"
                 else r"Radial distance  $r$ [km]")
    return x * distance_factor(cfg), label


def prettify_axes(ax, cfg: dict, *, yscale="linear", xlabel=None):
    ax.set_xscale(cfg["x_scale"])
    if yscale == "log":
        ax.set_yscale("log")
        ax.yaxis.set_major_locator(ticker.LogLocator(base=10, numticks=7))
        ax.yaxis.set_minor_locator(ticker.LogLocator(base=10, subs=(2, 5), numticks=40))
        ax.yaxis.set_minor_formatter(ticker.NullFormatter())
    else:
        ax.yaxis.set_major_locator(ticker.MaxNLocator(nbins=5, min_n_ticks=3))
        ax.yaxis.set_minor_locator(ticker.AutoMinorLocator(2))
    if cfg["x_scale"] == "linear":
        ax.xaxis.set_major_locator(ticker.MaxNLocator(nbins=7))
        ax.xaxis.set_minor_locator(ticker.AutoMinorLocator(2))
    else:
        ax.xaxis.set_major_locator(ticker.LogLocator(base=10, numticks=8))
        ax.xaxis.set_minor_locator(ticker.LogLocator(base=10, subs=(2, 5), numticks=80))
        ax.xaxis.set_minor_formatter(ticker.NullFormatter())
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#A9B3BB")
    ax.spines["bottom"].set_color("#A9B3BB")
    ax.tick_params(which="both", top=False, right=False, pad=5)
    ax.set_axisbelow(True)
    if cfg["show_grid"]:
        ax.grid(which="major", color="#98A8B7", linewidth=.63, alpha=.25)
        ax.grid(which="minor", color="#98A8B7", linewidth=.35, alpha=.075)
    if cfg["x_limits"] is not None:
        ax.set_xlim(*(limit * distance_factor(cfg) if limit is not None else None
                      for limit in cfg["x_limits"]))
    if xlabel:
        ax.set_xlabel(xlabel, labelpad=9)


def add_header(fig, headline: str, description: str, pars: dict, *, top=0.975):
    fig.text(.085, top, "SOLAR WIND  /  RADIAL FLUX TUBE", color="#B16A4D",
             fontsize=8.3, weight="bold", va="top", family="sans-serif")
    fig.text(.085, top - .035, headline, color=INK, fontsize=19.0, weight="bold", va="top")
    fig.text(.085, top - .099, description, color=MUTED, fontsize=9.0, va="top")
    fig.add_artist(Line2D([.085, .963], [top - .132, top - .132],
                          transform=fig.transFigure, lw=.85, color="#C7CFD5"))


def time_label(s: Snapshot, cfg: dict) -> str:
    if not np.isfinite(s.time):
        return "Final state"
    unit = " h" if cfg["dimensional"] else ""
    return rf"$t = {s.time * time_factor(cfg):.4g}$" + unit


def description(pars: dict, snapshots: list[Snapshot], cfg: dict) -> str:
    num = len(snapshots[0]["r"])
    solver = str(pars.get("RIEMANN_SOLVER", "HLL"))
    mode = "dimensional" if cfg["dimensional"] else "dimensionless"
    return f"{solver}  |  SSP-RK2  |  {num} cells  |  A(r) = r²  |  {mode} quantities"


def scale_for(field: str, cfg: dict) -> str:
    scale = cfg["y_scale_overrides"].get(field, FIELDS[field].scale)
    if scale not in {"linear", "log"}:
        raise ValueError(f"Invalid scale {scale!r} for {field}")
    return scale


def draw_curves(ax, snaps: list[Snapshot], field: str, pars: dict,
                cfg: dict, colors: list[str], *, initial: Snapshot | None = None, xlabel=None):
    spec = FIELDS[field]
    yscale = scale_for(field, cfg)
    x_label = x_axis(snaps[0], cfg)[1]
    factor, ylabel = field_units(field, pars, cfg)
    ax.set_ylabel(ylabel, labelpad=7)
    ax.set_title(spec.title, loc="left", pad=13, color=INK, weight="bold", fontsize=11)
    all_y = []
    profiles = list(zip(snaps, colors))
    if initial is not None:
        profiles.append((initial, INITIAL_COLOR))
    for idx, (s, color) in enumerate(profiles):
        is_initial = idx == len(snaps)
        x, _ = x_axis(s, cfg)
        y = np.asarray(field_values(s, field, pars), dtype=float)
        if yscale == "log":
            y = np.where(y > 0, y, np.nan)
        all_y.extend(y[np.isfinite(y)].tolist())
        ax.plot(x, y * factor, color=color, linestyle="--" if is_initial else "-",
                linewidth=cfg["line_width"] + (.24 if idx == len(snaps) - 1 else 0),
                alpha=1.0 if idx == len(snaps) - 1 else .91,
                solid_capstyle="round", solid_joinstyle="round",
                zorder=5 + idx, label=INITIAL_LABEL if is_initial else time_label(s, cfg))
    if all_y and np.allclose(min(all_y), max(all_y), rtol=1e-12, atol=1e-14):
        ax.margins(y=.16)
    if cfg["annotate_mach_one"] and field in {"mach_s", "mach_a"}:
        ax.axhline(1.0, color="#A85A53", linewidth=.95, linestyle=(0, (4, 3)), alpha=.77)
        ax.annotate("unity", xy=(.985, 1.0), xycoords=("axes fraction", "data"),
                    ha="right", va="bottom", fontsize=8, color="#A85A53", xytext=(0, 3),
                    textcoords="offset points")
    prettify_axes(ax, cfg, yscale=yscale, xlabel=x_label if xlabel else None)


def figure_footer(fig, text: str, y=.023):
    fig.text(.085, y, text, color="#85939E", fontsize=8.0, va="bottom")


def snapshot_legend(fig, snaps: list[Snapshot], colors: list[str], cfg: dict, y=.085, *,
                    initial: Snapshot | None = None):
    handles = [Line2D([], [], color=c, lw=2.5, solid_capstyle="round") for c in colors]
    labels = [time_label(s, cfg) for s in snaps]
    if initial is not None:
        handles.append(Line2D([], [], color=INITIAL_COLOR, lw=2.5, linestyle="--"))
        labels.append(INITIAL_LABEL)
    fig.legend(handles, labels, loc="lower center",
               bbox_to_anchor=(.51, y), ncol=min(len(labels), 6),
               columnspacing=2.4, handlelength=2.8, handletextpad=.7)


def draw_dashboard(fields: list[str], snaps: list[Snapshot], pars: dict,
                   cfg: dict, headline: str, filename: str, *, initial: Snapshot | None = None):
    if not fields:
        return None
    ncol = 2 if len(fields) > 1 else 1
    nrow = math.ceil(len(fields) / ncol)
    width = 12.1 if ncol == 2 else 7.8
    height = 2.95 * nrow + 2.65
    fig = plt.figure(figsize=(width, height))
    grid = fig.add_gridspec(nrow, ncol, left=.085, right=.962,
                           top=.791, bottom=.193, wspace=.29, hspace=.60)
    colors = snapshot_colors(len(snaps))
    for j, field in enumerate(fields):
        ax = fig.add_subplot(grid[j // ncol, j % ncol])
        draw_curves(ax, snaps, field, pars, cfg, colors, initial=initial,
                    xlabel=j // ncol == nrow - 1)
        ax.text(1, 1.055, f"{j+1:02d}", ha="right", va="bottom",
                transform=ax.transAxes, fontsize=9, color="#A0ABB3")
    add_header(fig, headline, description(pars, snaps, cfg), pars)
    snapshot_legend(fig, snaps, colors, cfg, initial=initial, y=.073)
    figure_footer(fig, "Numerical cell-centre values  •  No spatial smoothing or interpolation")
    return fig, filename


def draw_separate(field: str, snaps: list[Snapshot], pars: dict, cfg: dict, *,
                  initial: Snapshot | None = None):
    fig = plt.figure(figsize=(8.6, 5.75))
    ax = fig.add_axes((.115, .21, .835, .56))
    colors = snapshot_colors(len(snaps))
    draw_curves(ax, snaps, field, pars, cfg, colors, initial=initial, xlabel=True)
    add_header(fig, FIELDS[field].title, description(pars, snaps, cfg), pars)
    snapshot_legend(fig, snaps, colors, cfg, initial=initial, y=.087)
    figure_footer(fig, "AWSoM1D profiles  •  Cell-centre data", y=.023)
    return fig, f"profile_{field}"


def draw_speed_comparison(fields: list[str], snap: Snapshot, pars: dict, cfg: dict, *,
                          initial: Snapshot | None = None):
    fig = plt.figure(figsize=(8.7, 5.65))
    ax = fig.add_axes((.125, .19, .825, .58))
    x, xlabel = x_axis(snap, cfg)
    if initial is not None:
        x_initial, _ = x_axis(initial, cfg)
    for j, key in enumerate(fields):
        factor, _ = field_units(key, pars, cfg)
        y = field_values(snap, key, pars) * factor
        color = FIELD_COLORS[j % len(FIELD_COLORS)]
        ax.plot(x, y, color=color, lw=2.55,
                label=FIELDS[key].title, solid_capstyle="round", zorder=5 + j)
        if initial is not None:
            ax.plot(x_initial, field_values(initial, key, pars) * factor, color=color,
                    lw=2.2, linestyle="--", zorder=5 + len(fields) + j)
    ax.set_ylabel("Velocity [km/s]" if cfg["dimensional"] else "Dimensionless velocity", labelpad=8)
    ax.set_title("Characteristic velocity scales", loc="left", pad=14, weight="bold", fontsize=11)
    prettify_axes(ax, cfg, xlabel=xlabel)
    handles, labels = ax.get_legend_handles_labels()
    if initial is not None and fields:
        handles.append(Line2D([], [], color=INITIAL_COLOR, lw=2.2, linestyle="--"))
        labels.append(INITIAL_LABEL)
    ax.legend(handles, labels, loc="best", ncol=1, handlelength=2.8, labelspacing=.8)
    add_header(fig, "Flow and wave velocities",
               f"{time_label(snap, cfg).replace('$', '')}  |  " + description(pars, [snap], cfg), pars)
    figure_footer(fig, "Alfvén and acoustic speeds are local diagnostics, not exact system eigenvalues.")
    return fig, "velocity_scales"


def temporal_edges(t: np.ndarray) -> np.ndarray:
    edge = np.empty(len(t) + 1)
    edge[1:-1] = .5 * (t[1:] + t[:-1])
    edge[0] = max(0., t[0] - .5 * (t[1] - t[0]))
    edge[-1] = t[-1] + .5 * (t[-1] - t[-2])
    return edge


def draw_evolution(field: str, data: list[Snapshot], pars: dict, cfg: dict):
    if len(data) < 2:
        print(f"[SKIP] evolution {field}: at least two saved times are needed.")
        return None
    if any(not np.isfinite(s.time) for s in data):
        print(f"[SKIP] evolution {field}: missing time metadata.")
        return None
    spec = FIELDS[field]
    factor, ylabel = field_units(field, pars, cfg)
    values = np.stack([field_values(s, field, pars) for s in data]) * factor
    scale = scale_for(field, cfg)
    if scale == "log":
        masked = np.ma.masked_invalid(np.ma.masked_less_equal(values, 0))
        valid = masked.compressed()
        if valid.size == 0:
            print(f"[SKIP] evolution {field}: no positive values.")
            return None
        norm = mcolors.LogNorm(vmin=float(valid.min()), vmax=float(valid.max()) * (1 + 1e-12))
    else:
        masked = np.ma.masked_invalid(values)
        valid = masked.compressed()
        lower, upper = float(valid.min()), float(valid.max())
        if lower >= upper:
            lower -= 1e-12
            upper += 1e-12
        norm = mcolors.Normalize(vmin=lower, vmax=upper)
    xedges = np.r_[data[0]["r_left"][0], data[0]["r_right"]].copy()
    if cfg["x_coordinate"] == "height":
        xedges -= 1.0
    if cfg["x_scale"] == "log" and xedges[0] <= 0:
        positive = xedges[xedges > 0]
        if len(positive) == 0:
            raise ValueError("No positive x edges for log axes")
        xedges[0] = positive[0] * .4
    times = np.array([s.time for s in data])
    fig = plt.figure(figsize=(9.8, 5.8))
    ax = fig.add_axes((.11, .19, .715, .58))
    mesh = ax.pcolormesh(xedges * distance_factor(cfg), temporal_edges(times) * time_factor(cfg),
                         masked, cmap="cividis",
                         norm=norm, shading="flat", rasterized=True)
    ax.set_ylabel(time_axis_label(cfg), labelpad=8)
    ax.set_title("One-dimensional solution evolving in time", loc="left", pad=14,
                 fontsize=11, weight="bold")
    xlabel = x_axis(data[0], cfg)[1]
    prettify_axes(ax, cfg, xlabel=xlabel)
    ax.yaxis.set_major_locator(ticker.MaxNLocator(6))
    ax.yaxis.set_minor_locator(ticker.AutoMinorLocator(2))
    ax.set_yscale("linear")
    ax.grid(False)
    cb_ax = fig.add_axes((.855, .19, .019, .58))
    cb = fig.colorbar(mesh, cax=cb_ax)
    cb.set_label(ylabel, labelpad=12)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=9)
    add_header(fig, f"Evolution of {spec.title.lower()}", description(pars, data, cfg), pars)
    figure_footer(fig, "Space–time visualization of 1D snapshots  •  No additional spatial dimensions")
    return fig, f"evolution_{field}"


def draw_convergence(directory: Path, pars: dict, cfg: dict):
    path = directory / "convergence.txt"
    if not path.exists():
        print("[SKIP] convergence plot: convergence.txt not found.")
        return None
    values = np.loadtxt(path, comments="#", ndmin=2)
    if values.shape[1] != 5 or len(values) < 2:
        print("[SKIP] convergence plot: not enough valid records.")
        return None
    times, residual, eta = values[:, 1], values[:, 3], values[:, 4]
    times = times * time_factor(cfg)
    residual_label = "Residual"
    if cfg["dimensional"]:
        residual = residual / T_STAR_S
        residual_label = r"Residual [s$^{-1}$]"
    fig = plt.figure(figsize=(9.0, 6.7))
    gs = fig.add_gridspec(2, 1, left=.125, right=.95, top=.80,
                          bottom=.15, hspace=.48)
    for i, (y, title, ylabel, col) in enumerate([
        (residual, "Stationarity residual", residual_label, FIELD_COLORS[0]),
        (eta, "Dissipation stiffness", r"$\eta_{\rm diss}$", FIELD_COLORS[2]),
    ]):
        ax = fig.add_subplot(gs[i, 0])
        yp = np.where(y > 0, y, np.nan)
        ax.plot(times, yp, color=col, linewidth=2.2)
        ax.set_yscale("log")
        ax.set_title(title, loc="left", pad=10, weight="bold", fontsize=11)
        ax.set_ylabel(ylabel)
        ax.set_xlabel(time_axis_label(cfg) if i else "")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(True, which="major", alpha=.19, linewidth=.7)
        ax.tick_params(direction="in")
    add_header(fig, "Numerical convergence", "SSP-RK2 evolution  |  values reported by the C++ solver", pars)
    figure_footer(fig, "Residual is the maximum normalized RHS; stiffness is CFL-step × damping rate.")
    return fig, "solver_convergence"


def export_if_requested(fig, stem: str, directory: Path, cfg: dict):
    if not cfg["save_figures"]:
        return
    output_dir = Path(cfg["output_folder"])
    if not output_dir.is_absolute():
        output_dir = directory / output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    for fmt in cfg["save_formats"]:
        if fmt not in {"png", "pdf", "svg"}:
            raise ValueError(f"Unsupported format {fmt!r}; select png/pdf/svg")
        path = output_dir / f"{stem}.{fmt}"
        fig.savefig(path, dpi=int(cfg["save_dpi"]), bbox_inches="tight")
        print("[SAVED]", path)


def main() -> None:
    cfg = CONFIG
    setup_style(cfg["style"])
    directory, data = collect_snapshots(Path(cfg["base_path"]), cfg["data_file"])
    check_common_grid(data)
    pars = read_parameters(directory)
    if cfg["dimensional"]:
        for name, value in (("rho_ph_kg_m3", cfg["rho_ph_kg_m3"]),
                            ("mean_molecular_weight", cfg["mean_molecular_weight"]),
                            ("THETA", pars["THETA"])):
            if not math.isfinite(float(value)) or float(value) <= 0:
                raise ValueError(f"{name} must be finite and positive for dimensional plots.")
    selected = chosen_snapshots(data, cfg)
    initial = None
    if cfg["show_initial_profiles"]:
        initial_path = directory / "initial_conditions.txt"
        try:
            initial = read_text(initial_path)
        except FileNotFoundError:
            print(f"[SKIP] Initial profile: {initial_path} not found.")
    print(f"[INFO] Loaded {len(data)} distinct snapshot(s) from {directory}")
    print("[INFO] Plotting:", ", ".join(time_label(s, cfg).replace("$", "") for s in selected))
    print("[INFO] Profiles:", len(data[0]["r"]), "physical cells")
    print("[INFO] Saving is", "ON" if cfg["save_figures"] else "OFF (display only)")
    figures = []

    if cfg["make_dashboard"]:
        figures.append(draw_dashboard(cfg["dashboard_fields"], selected, pars, cfg,
                                      "Solar wind · macroscopic structure", "solar_wind_overview",
                                      initial=initial))
    if cfg["make_turbulence_dashboard"]:
        figures.append(draw_dashboard(cfg["turbulence_fields"], selected, pars, cfg,
                                      "Alfvénic turbulence · energy and dissipation", "turbulence_overview",
                                      initial=initial))
    for key in cfg["separate_fields"]:
        figures.append(draw_separate(key, selected, pars, cfg, initial=initial))
    if cfg["make_speed_comparison"]:
        figures.append(draw_speed_comparison(cfg["speed_fields"],
                        nearest_snapshot(data, cfg["speed_time"]), pars, cfg, initial=initial))
    for key in cfg["evolution_fields"]:
        figures.append(draw_evolution(key, data, pars, cfg))
    if cfg["make_convergence_plot"]:
        figures.append(draw_convergence(directory, pars, cfg))

    made = 0
    for item in figures:
        if item is None:
            continue
        fig, name = item
        export_if_requested(fig, name, directory, cfg)
        made += 1
    print(f"[INFO] Ready: {made} figure(s).")
    if cfg["show_figures"]:
        plt.show()
    else:
        plt.close("all")


if __name__ == "__main__":
    main()
