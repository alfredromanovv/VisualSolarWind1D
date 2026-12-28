# -*- coding: utf-8 -*-
"""
VisualSolarWind_multi.py - 1D profiles and 2D flux-tube maps for AWSoM1D.

For pictures and comparison:
    pip install numpy matplotlib
For video, install FFmpeg or run: pip install imageio-ffmpeg

Reads the program's exact output formats:
  * results.txt - final text profile, 14 columns;
  * initial_conditions.txt - optional initial profile in the same text format;
  * results_<time> - binary snapshots, AWS1DOUT v2 (48-byte header);
  * parameters.txt - dimensionless model parameters;
  * convergence.txt - optional solver convergence log.

Plots and summary tables have independent export switches in CONFIG.
Tables use the same numerical data and normalization as the plots.
The default physical normalization is the upper chromosphere (40 G,
50,000 K, ion density 2e16 m^-3). Run coefficients are read from
parameters.txt; the reference values in CONFIG are checks, not overrides.
The script never solves the equations. 1D profiles use actual cell centres;
2D maps use constant cell values across the tube. Only the tube outline may
be reconstructed from the geometry parameters or interpolated from saved areas.
"""
from __future__ import annotations
from pathlib import Path

# MAIN SWITCH: choose exactly one mode.
MODE = "COMPARE"  # PICTURES, VIDEO, COMPARE (два решения), COMPARE_MULTI

# COMPARE_MULTI. Вставьте сколько угодно путей, каждый с новой строки.
# Папка означает results.txt внутри неё. Можно указать конкретный файл.
# Относительные пути здесь отсчитываются от папки скрипта.
# Для своей подписи вместо пути напишите пару (путь, "подпись").
# Рядом с каждым профилем нужен parameters.txt соответствующего расчёта.
# Два примера ниже относятся к рабочей папке с этой программой.
MULTI_PATHS = [
    #(r"D:\Yandex.Disk\Results\AWSoM1D-cloud\SSH\23.12\Analyze\B_1_4\D_10\omega_0_1", "D = 10, omega = 0.1"),
    # (r"D:\Yandex.Disk\Results\AWSoM1D-cloud\SSH\23.12\Analyze\B_1_4\D_20\omega_0_1", "D = 20, omega = 0.1"),
    # (r"D:\Yandex.Disk\Results\AWSoM1D-cloud\SSH\23.12\Analyze\B_1_4\D_40\omega_0_1", "D = 40, omega = 0.1"),
    # (r"D:\Yandex.Disk\Results\AWSoM1D-cloud\SSH\23.12\Analyze\B_1_4\D_100\omega_0_1", "D = 100, omega = 0.1"),
    # (r"D:\Yandex.Disk\Results\AWSoM1D-cloud\SSH\23.12\Analyze\B_1_4\D_200\omega_0_1", "D = 200, omega = 0.1"),
    #(r"D:\Yandex.Disk\Results\AWSoM1D-cloud\SSH\23.12\Analyze\B_1_4\D_1000\omega_0_01", "D = 1000, omega = 0.01"),

    #(r"D:\Yandex.Disk\Results\AWSoM1D-cloud\SSH\25.12\Analyze_B_1_4\run1", "D = 10, omega = 0.1"),
    # (r"D:\Yandex.Disk\Results\AWSoM1D-cloud\SSH\25.12\Analyze_B_1_4\run2", "D = 20, omega = 0.1"),
    # (r"D:\Yandex.Disk\Results\AWSoM1D-cloud\SSH\25.12\Analyze_B_1_4\run3", "D = 50, omega = 0.1"),
    # (r"D:\Yandex.Disk\Results\AWSoM1D-cloud\SSH\25.12\Analyze_B_1_4\run4", "D = 60, omega = 0.1"),
    # (r"D:\Yandex.Disk\Results\AWSoM1D-cloud\SSH\25.12\Analyze_B_1_4\run5", "D = 70, omega = 0.1"),
    # (r"D:\Yandex.Disk\Results\AWSoM1D-cloud\SSH\25.12\Analyze_B_1_4\run7", "D = 75, omega = 0.1"),
    #(r"D:\Yandex.Disk\Results\AWSoM1D-cloud\SSH\25.12\Analyze_B_1_4\run6", "D = 80, omega = 0.1"),

    (r"D:\Yandex.Disk\Results\AWSoM1D-cloud\SSH\25.12\Analyze_B_1_4\run8", "D = 71, omega = 0.1"),
    (r"D:\Yandex.Disk\Results\AWSoM1D-cloud\SSH\25.12\Analyze_B_1_4\run9", "D = 73, omega = 0.1"),
    (r"D:\Yandex.Disk\Results\AWSoM1D-cloud\SSH\25.12\Analyze_B_1_4\run13", "D = 73.125, omega = 0.1"),
    (r"D:\Yandex.Disk\Results\AWSoM1D-cloud\SSH\25.12\Analyze_B_1_4\run12", "D = 73.25, omega = 0.1"),
    (r"D:\Yandex.Disk\Results\AWSoM1D-cloud\SSH\25.12\Analyze_B_1_4\run11", "D = 73.5, omega = 0.1"),
    (r"D:\Yandex.Disk\Results\AWSoM1D-cloud\SSH\25.12\Analyze_B_1_4\run10", "D = 74, omega = 0.1"),


    # r"D:\Results\run3\results.txt",
    # (r"D:\Results\run4\results_10", "Run 4, t = 10"),
]

# Одна величина = один рисунок со всеми решениями. Порядок произвольный.
# u — скорость потока, vA — альфвеновская скорость, cs — скорость звука.
# Также доступны c_hll, u_plus_va, u_minus_va, rho, T, p, mach_s, mach_a,
# w_plus, w_minus, Q_diss, mass_flux и остальные ключи словаря FIELDS.
MULTI_FIELDS = ["u", "vA", "cs", "T", "rho"]
# Либо передайте свои пути и величины при запуске из терминала, например:
# python VisualSolarWind_multi.py run1 run2 run3/results_10 --fields u vA cs T

# Ось X для профилей, сравнения и видео. Границы в единицах R☉.
# "height" — высота над поверхностью (r - 1), "r" — радиус от центра.
# Например, для радиуса от 1 до 5 задайте "r", 1 и 5.
# None оставляет соответствующую границу автоматической.
# При логарифмической шкале заданные границы должны быть больше нуля.
X_COORDINATE = "height"
X_MIN = None
X_MAX = None
X_LIMITS = None if X_MIN is None and X_MAX is None else (X_MIN, X_MAX)

# Для карт трубки ось задаётся отдельно (по умолчанию радиус).
TUBE_X_MIN = None
TUBE_X_MAX = None
TUBE_X_LIMITS = None if TUBE_X_MIN is None and TUBE_X_MAX is None else (TUBE_X_MIN, TUBE_X_MAX)

# PICTURES and VIDEO use this directory.
BASE_PATH = r"D:\Yandex.Disk\Results\AWSoM1D-cloud\SSH\28.12\run29"

# COMPARE uses independent paths. Paths may also point to individual files.
FIRST_PATH = r"D:\Yandex.Disk\Results\AWSoM1D-cloud\SSH\28.12\run32"
SECOND_PATH = r"D:\Yandex.Disk\Results\AWSoM1D-cloud\SSH\28.12\run36"
LABELS = ["Solution one D", "Solution D changes"]
DATA_FILES = ["results.txt", "results.txt"]
# Independent physical normalization for each run.
RUN_OVERRIDES = [{}, {}]

# Relative output paths start in the first run directory.
# signed: second - first
# absolute: abs(second - first)
# relative_percent: 100 * (second - first) / abs(first), skipping zero denominators
# For different grids, sample the second profile at the first grid's centers
# within the overlap. This is linear interpolation, not conservative remapping.
COMPARE_CONFIG = {
    'output_folder': 'figures/comparison',
    'save_figures': True,
    'make_difference_plots': True,
    'difference_mode': 'signed',  # signed, absolute, relative_percent

    'save_formats': ['pdf'],
    'save_dpi': 400,
    'show_figures': True,
    'show_initial_profiles': False,
    'make_dashboard': True,
    'dashboard_fields': ['rho', 'u', 'T', 'p', 'vA', 'mach_s'],
    'make_turbulence_dashboard': False,
    'turbulence_fields': ['w_plus', 'w_minus', 'wave_ratio', 'Q_diss'],
    'separate_fields': [],
    'make_speed_comparison': True,
    'speed_fields': ['u', 'vA', 'cs'],
    'x_coordinate': X_COORDINATE,
    'x_scale': 'log',
    'x_limits': X_LIMITS,
    'y_scale_overrides': {},
    'annotate_mach_one': True,
    'dissipation_model': 'area_sqrt',
    'require_run_parameters': True,
    'dimensional': False,
    'rho_ph_kg_m3': 1.67262192595e-27 * 2e+16,
    'mean_molecular_weight': 0.6,
    'base_area_m2': None,
    'style': 'paper',
    'show_grid': True,
    'grid_minor': False,
    'grid_color_major': '#8aa6b8',
    'grid_color_minor': '#d7e3ea',
    'grid_alpha_major': 0.85,
    'grid_alpha_minor': 0.65,
    'line_width': 1.65,
    'font_size': 10.5,
    'panel_size': (4.65, 3.15),
    'show_plot_titles': True,
    'show_figure_header': True,
    'show_panel_letters': True,
    'show_atmosphere_regions': True,
    'atmosphere_show_labels': True,
    'atmosphere_show_boundaries': True,
    'atmosphere_alpha': 0.32,
    'atmosphere_label_font_size': 9.5,
    'atmosphere_boundary_color': '#303030',
    'atmosphere_boundary_linewidth': 1.25,
    'atmosphere_strip_fraction': 0.045,
    'atmosphere_legend_columns': 4,
    'atmosphere_height_offset_km': 0.0,
    'atmosphere_regions_km': [('Photosphere', 0.0, 500.0, '#E9B949'), ('Chromosphere', 500.0, 2000.0, '#E17C46'), ('Transition region', 2000.0, 2500.0, '#20A18D'), ('Lower corona', 2500.0, 69570.0, '#6B9DD1'), ('Middle corona', 69570.0, 695700.0, '#507CB5'), ('Outer corona', 695700.0, None, '#365A91')],
}

# Параметры COMPARE_MULTI. Оси и оформление наследуются из COMPARE_CONFIG.
# Списки графиков и разности из парного COMPARE здесь не используются.
MULTI_CONFIG = {
    **COMPARE_CONFIG,
    "output_folder": "figures/comparison_multi",  # относительно первой папки
    "save_figures": True,
    "save_formats": ["pdf"],  # например, ["pdf", "png"]
    "show_figures": True,
    "dimensional": False,     # True — скорости в км/с, расстояния в км
    "style": "color",
    "figure_size": (8.4, 4.4),  # размер без легенды, в дюймах
    "atmosphere_alpha": 0.13,
}

from dataclasses import dataclass
import math
import struct
import warnings

import numpy as np
import matplotlib.pyplot as plt
from matplotlib import colors as mcolors
from matplotlib import ticker
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle, Patch
from matplotlib import patheffects
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath


# ============================================================================
# SETTINGS - CHANGE THESE VALUES
# ============================================================================
# PICTURES settings. VIDEO inherits defaults and applies VIDEO_PLOT overrides.
PICTURE_CONFIG = {
    # ========================================================================
    # 1. MAIN SWITCH AND INPUT FILES
    # ========================================================================
    "mode": "1d",  # "1d", "2d", or "both"
    "base_path": BASE_PATH,
    # EXPORT - shared destination for all plots and tables. Relative paths
    # are resolved against the input directory; use an absolute path if needed.
    "output_folder": "figures",  # None or "" = directly beside results
    "save_figures": True,              # save ordinary plots / tube maps
    "save_tables": False,               # save .tex and table images independently
    "save_formats": ["pdf",],
    "table_image_formats": ["png"],    # optionally add "pdf" or "svg"
    "save_dpi": 400,
    "show_figures": True,               # display plots and table windows
    "data_file": "results.txt",  # None = discover all outputs; or "results.txt"
    "snapshot_times": "auto",  # "auto", "all", or [0, 5, 15, 30]
    "max_curves": 4,

    # SUMMARY TABLES (independent of 1D / 2D mode)
    "make_summary_tables": False,
    "table_time": "last",  # "first", "last", "selected", "all", 40, [0, 20, 40]
    "table_units": "both",  # "dimensionless", "physical", or "both"
    "table_fields": ["rho", "u", "p", "T", "vA", "cs", "mach_s", "mach_a",
                     "w_plus", "w_minus", "wave_ratio", "P_A", "Q_diss",
                     "magnetic_field", "area", "expansion", "mass_flux",
                     "energy", "energy_thermal", "energy_kinetic"],
    "table_significant_digits": 5,
    "table_max_crossings": 6,  # maximum number of Mach=1 locations listed per type
    "table_font_size": 10,


    # ========================================================================
    # 2. TWO-DIMENSIONAL FLUX-TUBE MAPS (mode = "2d" or "both")
    # ========================================================================
    # Field names: rho, u, T, p, momentum, energy, w_plus, w_minus, w_sum,
    # wave_ratio, P_A, p_total, vA, cs, c_hll, mach_s, mach_a, entropy,
    # mass_flux, Q_diss, gamma_plus, gamma_minus, energy_thermal,
    # energy_kinetic, u_plus_va, u_minus_va, area, magnetic_field, expansion.
    "tube_fields": ["rho", "u", "T", "Q_diss"],
    "tube_time": "last",  # "first", "last", "selected", "all", 40, or [0, 20, 40]
    "tube_include_initial": False,  # additional map of initial_conditions.txt
    "tube_layout": "dashboard",  # "dashboard" or "separate"
    "tube_columns": 2,
    "tube_x_coordinate": "r",  # "r" or "height"
    "tube_x_scale": "linear",  # "linear", "log", or "symlog" (includes h=0)
    "tube_x_limits": TUBE_X_LIMITS,  # model units, e.g. (1, 5) for r or (0, 4) for height
    "tube_symlog_linthresh": 0.001,  # model units; used only for symlog
    "tube_geometry": "auto",  # "auto" = parameters checked vs saved area;
                              # "file" = reconstruct only from saved area;
                              # "parameters" = require agreement or raise an error
    "tube_geometry_rtol": 1e-3,
    "tube_cmap": "cividis",  # e.g. "plasma", "inferno", "turbo", "cividis"
    "tube_cmap_overrides": {},  # consistent sequential scale; override per field if desired
    "tube_color_scale_overrides": {},  # e.g. {"T": "log", "rho": "linear"}
    "tube_color_limits": {},  # DISPLAY units, e.g. {"T": (1, 50)}
    "tube_common_color_scale": True,  # same limits for same field at different times
    "tube_show_outline": True,
    "tube_show_cells": False,  # draw actual finite-volume cell boundaries
    "tube_show_centerline": False,
    "tube_show_grid": True,  # draw a visible coordinate grid over tube maps
    "tube_grid_minor": False,  # usually major grid only is cleaner on colour maps
    "tube_grid_color": "#355c7d",
    "tube_grid_alpha": 0.28,
    "tube_rasterized": True,  # rasterize colour cells in exported PDF/SVG
    "tube_panel_size": (6.0, 3.35),  # inches per panel

    # ========================================================================
    # 3. ONE-DIMENSIONAL PLOTS (mode = "1d" or "both")
    # ========================================================================
    "show_initial_profiles": True,
    "make_dashboard": True,
    "dashboard_fields": ["rho", "u", "T", "p","vA", "mach_s"],
    "make_turbulence_dashboard": False,
    "turbulence_fields": ["w_plus", "w_minus", "wave_ratio", "Q_diss"],
    "separate_fields": [],
    "make_speed_comparison": True,
    "speed_fields": ["u", "vA", "cs"],
    "speed_time": "last",  # "first", "last", or numeric time
    "x_coordinate": X_COORDINATE,  # "r" or "height"
    "x_scale": "log",  # "linear" or "log"
    "x_limits": X_LIMITS,
    "y_scale_overrides": {},
    "annotate_mach_one": True,

    # ========================================================================
    # 4. ADDITIONAL DIAGNOSTICS (independent of mode)
    # ========================================================================
    "evolution_fields": [],  # space-time diagrams, require multiple saved times
    "make_convergence_plot": False,
    # LaTeX closure: L_perp = L_perp,0 * sqrt(A), valid for any tube geometry.
    # Legacy stencil is retained only to reproduce older solver diagnostics.
    "dissipation_model": "area_sqrt",  # or "original_stencil"
    "print_physical_diagnostics": False,  # base scales and maximum vA (initial/final)
    "require_run_parameters": True,  # do not silently guess B, D, THETA, etc.

    # ========================================================================
    # 5. UNITS AND NORMALIZATION (both modes)
    # ========================================================================
    "dimensional": False,
    # Despite the historical name, this is the LOWER-BOUNDARY density scale,
    # not the photospheric density. Hydrogen approximation: rho_* = m_p n_i,0.
    "rho_ph_kg_m3": 1.67262192595e-27 * 2.0e16,
    "mean_molecular_weight": 0.6,
    # Reference inputs of the present run: used only to check/print normalization.
    # Set to None to disable the corresponding comparison for a different run.
    "expected_base_field_G": 40.0,
    "expected_base_temperature_K": 50_000.0,
    "expected_correlation_length_km": 50_000.0,
    "expected_wave_flux_W_m2": 300000.0,
    "reference_check_rtol": 1e-5,
    # None = report mass flow per base cross-section (kg/m^2/s).
    # Set actual A(r_in) in m^2 to report mass flow in kg/s.
    "base_area_m2": None,

    # ========================================================================
    # 6. PLOT STYLE (both modes)
    # ========================================================================
    "style": "paper",  # "paper" (monochrome) or "color" (muted scientific palette); "classic" alias
    "show_grid": True,   # coordinate grid for ordinary plots
    "grid_minor": False,   # major grid only by default: cleaner and less busy
    "grid_color_major": "#8aa6b8",
    "grid_color_minor": "#d7e3ea",
    "grid_alpha_major": 0.85,
    "grid_alpha_minor": 0.65,
    "line_width": 1.65,
    "font_size": 10.5,
    "panel_size": (4.65, 3.15),  # inches per 1D panel
    "single_figure_size": (6.2, 4.1),
    "show_plot_titles": True,  # descriptive panel titles
    "show_figure_header": True,  # overall title + short run metadata
    "show_figure_notes": False,  # optional methodological footer (normally in article caption)
    "show_panel_letters": True,
    "monochrome_maps": False,  # True: grayscale color maps, with colorbars retained
    "evolution_cmap": "cividis",

    # ========================================================================
    # 7. SOLAR ATMOSPHERE - reference regions on all spatial plots
    # ========================================================================
    "show_atmosphere_regions": True,  # False = original plots, no region markings
    "atmosphere_show_labels": True,  # region names in ONE shared figure legend only
    "atmosphere_show_boundaries": True,
    "atmosphere_alpha": 0.32,  # background fill on 1D plots (0..1)
    "atmosphere_label_font_size": 9.5,  # combined legend font size, in points
    "atmosphere_boundary_color": "#303030",
    "atmosphere_boundary_linewidth": 1.25,  # points
    "atmosphere_strip_fraction": 0.045,  # solid color strip as fraction of axes height
    "atmosphere_legend_columns": 4,  # maximum; reduced automatically on narrow figures
    # Physical height (km above the photospheric reference) represented by r=1.
    # 0 preserves the original axis convention. If r=1 is an approximate upper-
    # chromosphere base, set its assumed physical height here (e.g. 1800).
    # This offset affects ONLY the atmospheric overlay, not data or axis labels.
    "atmosphere_height_offset_km": 0.0,
    # Each entry: (label, start height [km], end height [km], color).
    # None as end means no prescribed outer boundary. All heights and
    # coronal subdivisions are illustrative reference values, not universal.
    "atmosphere_regions_km": [
        ("Photosphere",          0.0,    500.0, "#E9B949"),
        ("Chromosphere",       500.0,   2000.0, "#E17C46"),
        ("Transition region", 2000.0,   2500.0, "#20A18D"),
        ("Lower corona",      2500.0,  69570.0, "#6B9DD1"),
        ("Middle corona",    69570.0, 695700.0, "#507CB5"),
        ("Outer corona",    695700.0,     None, "#365A91"),
    ],
}

# VIDEO SETTINGS - ignored in pictures mode.
VIDEO_PLOT = {
    'dimensional': True,
    'x_coordinate': X_COORDINATE,
    'x_scale': 'log',
    'x_limits': X_LIMITS,  # model units, as in the original visualizer
    'show_initial_profiles': True,
    'style': 'color',
    'dashboard_fields': ['rho', 'u', 'T', 'p', 'vA', 'mach_s'],
    'y_scale_overrides': {},
}
VIDEO = {
    'filename': 'solar_wind_animation.mp4',
    'fps': 20,
    'dpi': 120,
    'frame_stride': 1,  # 1 = every snapshot; 2 = every second snapshot
    'columns': 2,
    'y_limits': {},  # display units, e.g. {'u': (0, 1500)}
    'ffmpeg_path': None,  # optional full path to ffmpeg.exe
}



# ============================================================================
# Shared helpers read the active configuration selected in main().
CONFIG = PICTURE_CONFIG

# FILE FORMATS - EXACTLY AS IN output.cpp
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
MU0 = 4e-7 * math.pi
LIGHT_SPEED_KM_S = 299_792.458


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
    "rho": FieldSpec("Mass density", r"$\rho$", "log", "density"),
    "u": FieldSpec("Radial flow velocity", r"$u$", quantity="velocity"),
    "p": FieldSpec("Gas pressure", r"$p$", "log", "pressure"),
    "T": FieldSpec("Gas temperature", r"$T$", quantity="temperature"),
    "momentum": FieldSpec("Momentum density", r"$\rho u$", "log", "momentum"),
    "energy": FieldSpec("Total energy density", r"$E$", "log", "energy_density"),
    "w_plus": FieldSpec("Outward Alfvenic energy", r"$w_+$", "log", "energy_density"),
    "w_minus": FieldSpec("Inward Alfvenic energy", r"$w_-$", "log", "energy_density"),
    "w_sum": FieldSpec("Total wave energy", r"$w_+ + w_-$", "log", "energy_density"),
    "wave_ratio": FieldSpec("Counter-propagating waves", r"$w_- / w_+$", "log"),
    "P_A": FieldSpec("Wave pressure", r"$P_A=(w_++w_-)/2$", "log", "pressure"),
    "p_total": FieldSpec("Thermal + wave pressure", r"$p+P_A$", "log", "pressure"),
    "vA": FieldSpec("Alfven velocity", r"$V_A$", quantity="velocity"),
    "cs": FieldSpec("Sound speed", r"$c_s$", quantity="velocity"),
    "c_hll": FieldSpec("HLL speed estimate", r"$c_{\rm HLL}$", quantity="velocity"),
    "mach_s": FieldSpec("Sonic Mach number", r"$M_s=|u|/c_s$"),
    "mach_a": FieldSpec("Alfvenic Mach number", r"$M_A=|u|/V_A$"),
    "entropy": FieldSpec("Entropy proxy", r"$p/\rho^\gamma$", "log", "entropy"),
    "mass_flux": FieldSpec("Mass-flow invariant", r"$A\rho u$", quantity="mass_flow"),
    "Q_diss": FieldSpec("Turbulent dissipation", r"$Q_{\rm diss}$", "log", "heating"),
    "gamma_plus": FieldSpec("Outward-wave damping rate", r"$\Gamma_+$", "log", "frequency"),
    "gamma_minus": FieldSpec("Inward-wave damping rate", r"$\Gamma_-$", "log", "frequency"),
    "energy_thermal": FieldSpec("Thermal energy", r"$p/(\gamma-1)$", "log", "energy_density"),
    "energy_kinetic": FieldSpec("Kinetic energy", r"$\rho u^2/2$", "log", "energy_density"),
    "u_plus_va": FieldSpec("Outward transport velocity", r"$u+V_A$", quantity="velocity"),
    "u_minus_va": FieldSpec("Inward transport velocity", r"$u-V_A$", quantity="velocity"),
    "area": FieldSpec("Tube cross-section", r"$A/A_0$", "log", "area"),
    "magnetic_field": FieldSpec("Background magnetic field", r"$|B_r|$", "log", "magnetic"),
    "expansion": FieldSpec("Superradial expansion factor", r"$A/(r/r_{\rm in})^2$"),
}

# Accessible colourblind-conscious palette, time-ordered (early to late).
TIME_COLORS = ["#0072B2", "#D55E00", "#009E73", "#7A5195"]
FIELD_COLORS = ["#0072B2", "#D55E00", "#009E73", "#7A5195", "#6F4E37", "#333333"]
INK = "#111111"
MUTED = "#444444"
SUBTLE = "#BBBBBB"
INITIAL_COLOR = "#777777"
INITIAL_STYLE = (0, (1.0, 2.0))
LINE_STYLES = ["-", (0, (6, 2.5)), (0, (6, 2, 1, 2)), (0, (3, 2)), (0, (8, 2, 2, 2, 2, 2))]
LINE_MARKERS = [None, "o", "s", "^", "D", "v", "P", "x", "+"]
INITIAL_LABEL = "Initial profile"


def dissipation_D(r, pars: dict):
    """Old files: constant D. New files: smooth transition from D_1 to D_2."""
    if "D_1" not in pars:
        return float(pars["D"])
    d1, d2 = pars["D_1"], pars["D_2"]
    if d1 == d2:
        return d1
    x = (np.asarray(r, dtype=float) - pars["D_R0"]) / pars["D_DELTA_R"]
    return d1 + (d2 - d1) * (0.5 + 0.5 * np.tanh(x))


def read_parameters(directory: Path) -> dict:
    # Fallback is opt-in and corresponds to the user's current reference case.
    defaults = {"GAMMA": 5.0 / 3.0, "THETA": 0.003632146086,
                "B": 1.412525685, "D": 27.828, "OMEGA_0": 0.00007620135148}
    path = directory / "parameters.txt"
    if not path.exists():
        if CONFIG["require_run_parameters"]:
            raise FileNotFoundError(f"Missing {path}; needed for reliable physical diagnostics.")
        warnings.warn("parameters.txt not found: using reference-case defaults, not verified run coefficients.")
        return dict(defaults, _defaulted_keys=set(defaults))
    pars = defaults.copy()
    missing = set(defaults)
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.partition("#")[0].strip()
        if "=" not in line:
            continue
        key, val = [item.strip() for item in line.split("=", 1)]
        missing.discard(key)
        try:
            pars[key] = float(val)
        except ValueError:
            pars[key] = val
    if "D_1" in pars or "D_2" in pars:
        for key in ("D_1", "D_2", "D_R0", "D_DELTA_R"):
            if key not in pars:
                raise ValueError(f"{path}: missing {key} for radial dissipation")
            value = float(pars[key])
            if (not math.isfinite(value) or (key in {"D_1", "D_2"} and value < 0)
                    or (key == "D_DELTA_R" and value <= 0)):
                raise ValueError(f"{path}: invalid {key} = {value}")
            pars[key] = value
        # Keep a scalar base value for the original normalization and checks.
        pars["D"] = float(dissipation_D(float(pars.get("R_MIN", 1.0)), pars))
        missing.discard("D")
    if missing:
        msg = "Missing coefficients in parameters.txt: " + ", ".join(sorted(missing))
        if CONFIG["require_run_parameters"]:
            raise ValueError(msg)
        warnings.warn(msg + "; using reference-case fallback values.")
    pars["_defaulted_keys"] = missing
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
    if (cols["area"] <= 0).any() or (cols["volume"] <= 0).any():
        raise ValueError(f"{filename}: nonpositive area/volume.")
    left, right = cols["r_left"], cols["r_right"]
    if np.any(right <= left) or np.any(r <= left) or np.any(r >= right):
        raise ValueError(f"{filename}: invalid radial cell boundaries.")
    if not np.allclose(left[1:], right[:-1], rtol=1e-10, atol=1e-12):
        raise ValueError(f"{filename}: cell boundaries are not contiguous.")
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
        int(header.get("step", -1)),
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
                snap = read_text(path)
                # Only the final text profile may use final run metadata.
                if path.name == "results.txt" and (directory / "parameters.txt").is_file():
                    final_pars = read_parameters(directory)
                    t, step = snapshot_metadata(snap, final_pars)
                    snap.time = t
                    snap.step = int(step) if step is not None else -1
                found.append(snap)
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
        for name in ("r", "r_left", "r_right", "area", "volume"):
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
    g, b = (float(pars[k]) for k in ("GAMMA", "B"))
    area = c["area"]
    va = abs(b) / (area * np.sqrt(rho))  # magnetic flux conservation: B_r = B/A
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
    if field == "mass_flux": return area * rho * u
    if field == "magnetic_field": return abs(b) / area
    if field == "expansion": return area / (r / c["r_left"][0])**2
    if field == "energy_thermal": return p / (g - 1.0)
    if field == "energy_kinetic": return 0.5 * rho * u * u
    if field == "u_plus_va": return u + va
    if field == "u_minus_va": return u - va
    if field in {"gamma_plus", "gamma_minus", "Q_diss"}:
        # LaTeX closure: Gamma_pm = D(r) sqrt(w_mp/(A rho)).
        d = dissipation_D(r, pars)
        # Legacy stencil is optional; the C++ implementation is not inferred.
        # Reflection exchanges w+ <-> w- but does not directly heat the gas.
        model = pars.get("_dissipation_model", "area_sqrt")
        if model == "original_stencil":
            diss = d * r * c["width"] / c["volume"]
        elif model == "area_sqrt":
            diss = d / np.sqrt(area)
        else:
            raise ValueError(f"Unknown dissipation_model: {model}")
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
    if style not in {"paper", "color", "classic"}:
        raise ValueError("style must be paper, color or classic")
    size = float(CONFIG["font_size"])
    plt.rcParams.update({
        "font.family": "serif", "font.serif": ["STIXGeneral", "DejaVu Serif"],
        "mathtext.fontset": "stix", "font.size": size,
        "figure.facecolor": "white", "axes.facecolor": "white",
        "savefig.facecolor": "white", "axes.labelcolor": INK,
        "text.color": INK, "xtick.color": INK, "ytick.color": INK,
        "axes.edgecolor": INK, "axes.linewidth": .85,
        "axes.titlesize": size, "axes.labelsize": size,
        "xtick.labelsize": size-1, "ytick.labelsize": size-1,
        "xtick.direction": "in", "ytick.direction": "in",
        "xtick.top": True, "ytick.right": True,
        "xtick.major.size": 4.5, "ytick.major.size": 4.5,
        "xtick.minor.size": 2.5, "ytick.minor.size": 2.5,
        "xtick.major.width": .8, "ytick.major.width": .8,
        "xtick.minor.width": .6, "ytick.minor.width": .6,
        "axes.unicode_minus": True, "axes.formatter.use_mathtext": True,
        "axes.formatter.limits": (-3, 4), "axes.formatter.useoffset": False,
        "figure.dpi": 125, "pdf.fonttype": 42, "ps.fonttype": 42,
        "svg.fonttype": "none", "legend.frameon": False,
        "legend.fontsize": size-1, "legend.handlelength": 3.2,
        "savefig.bbox": "tight", "savefig.pad_inches": .08,
    })


def snapshot_colors(n: int) -> list[str]:
    if CONFIG["style"] != "color":
        return ["black"] * n
    if n <= len(TIME_COLORS):
        return TIME_COLORS[:n]
    return [mcolors.to_hex(plt.get_cmap("cividis")(x)) for x in np.linspace(.10, .80, n)]


def curve_style(index: int, n: int, cfg: dict, *, initial=False) -> dict:
    if initial:
        return dict(color=INITIAL_COLOR, linestyle=INITIAL_STYLE, linewidth=max(1., cfg["line_width"]*.85))
    marker = LINE_MARKERS[index % len(LINE_MARKERS)] if n > len(LINE_STYLES) else None
    return dict(linestyle=LINE_STYLES[index % len(LINE_STYLES)], marker=marker,
                markevery=.13, markersize=3.0, markerfacecolor="white",
                linewidth=cfg["line_width"])


def panel_title(ax, title: str, index: int | None = None, cfg: dict | None = None):
    cfg = CONFIG if cfg is None else cfg
    label = f"({chr(97+index)})" if index is not None and index < 26 else (f"({index+1})" if index is not None else "")
    if not cfg["show_panel_letters"]:
        label = ""
    text = "  ".join(part for part in (label, title if cfg["show_plot_titles"] else "") if part)
    ax.set_title(text, loc="left", pad=7, fontweight="normal")


def map_cmap(name: str, cfg: dict) -> str:
    return "Greys" if cfg["monochrome_maps"] else name


def field_units(field: str, pars: dict, cfg: dict) -> tuple[float, str]:
    spec = FIELDS[field]
    if not cfg["dimensional"] or not spec.quantity:
        return 1.0, spec.ylabel

    density = float(cfg["rho_ph_kg_m3"])
    pressure = density * U_STAR_M_S**2
    temperature = (float(pars["THETA"]) * float(cfg["mean_molecular_weight"])
                   * ATOMIC_MASS_KG * U_STAR_M_S**2 / BOLTZMANN_J_K)
    base_area = cfg["base_area_m2"]
    units = {
        "area": (1.0, "dimensionless") if base_area is None else (float(base_area), r"m$^2$"),
        "magnetic": (math.sqrt(MU0 * density) * U_STAR_M_S * 1e4, "G"),
        "density": (density, r"kg/m$^3$"),
        "velocity": (U_STAR_M_S / 1000, "km/s"),
        "pressure": (pressure, "Pa"),
        "temperature": (temperature, "K"),
        "momentum": (density * U_STAR_M_S, r"kg/(m$^2$ s)"),
        "energy_density": (pressure, r"J/m$^3$"),
        "entropy": (pressure / density**float(pars["GAMMA"]),
                    r"Pa (kg/m$^3$)$^{-\gamma}$"),
        "mass_flow": ((density * U_STAR_M_S, r"kg/(m$^2$ s), per base area")
                      if base_area is None else (float(base_area) * density * U_STAR_M_S, "kg/s")),
        "heating": (pressure / T_STAR_S, r"W/m$^3$"),
        "frequency": (1 / T_STAR_S, r"s$^{-1}$"),
    }
    factor, unit = units[spec.quantity]
    if field == "area" and base_area is not None:
        return factor, r"$A$ [m$^2$]"
    if field == "mass_flux" and base_area is None:
        return factor, r"$\dot m/A_0$ [kg/(m$^2$ s)]"
    return factor, f"{spec.ylabel} [{unit}]"


def distance_factor(cfg: dict) -> float:
    return R_STAR_M / 1000 if cfg["dimensional"] else 1.0


def atmosphere_regions(cfg: dict) -> list[tuple[str, float, float, str]]:
    """Validate the editable reference intervals; gaps are allowed, overlaps are not."""
    offset = float(cfg["atmosphere_height_offset_km"])
    alpha = float(cfg["atmosphere_alpha"])
    font_size = float(cfg["atmosphere_label_font_size"])
    if not math.isfinite(offset) or not 0 <= alpha <= 1:
        raise ValueError("Invalid atmosphere height offset or alpha (expected 0..1).")
    if not math.isfinite(font_size) or font_size <= 0:
        raise ValueError("atmosphere_label_font_size must be positive.")
    linewidth = float(cfg["atmosphere_boundary_linewidth"])
    strip = float(cfg["atmosphere_strip_fraction"])
    if not math.isfinite(linewidth) or linewidth <= 0 or not 0 <= strip <= 1:
        raise ValueError("Invalid atmosphere boundary linewidth or strip fraction.")
    if not mcolors.is_color_like(cfg["atmosphere_boundary_color"]):
        raise ValueError("Invalid atmosphere_boundary_color.")
    if int(cfg["atmosphere_legend_columns"]) < 1:
        raise ValueError("atmosphere_legend_columns must be positive.")
    regions = []
    for name, start, end, color in cfg["atmosphere_regions_km"]:
        start = float(start)
        end = math.inf if end is None else float(end)
        if not math.isfinite(start) or not start < end or not mcolors.is_color_like(color):
            raise ValueError(f"Invalid atmosphere region: {name!r}, {start}, {end}, {color!r}")
        regions.append((str(name), start, end, color))
    regions.sort(key=lambda region: region[1])
    for left, right in zip(regions, regions[1:]):
        if left[2] > right[1]:
            raise ValueError(f"Overlapping atmosphere regions: {left[0]!r}, {right[0]!r}")
    return regions


def atmosphere_x(height_km: float, cfg: dict, coordinate: str) -> float:
    """Map a physical reference height to the existing plotted coordinate."""
    h = (height_km - float(cfg["atmosphere_height_offset_km"])) / (R_STAR_M / 1000)
    if coordinate == "r":
        h += 1.0
    elif coordinate != "height":
        raise ValueError(f"Unknown atmospheric overlay coordinate: {coordinate!r}")
    return h * distance_factor(cfg)


def draw_atmosphere_regions(ax, cfg: dict, *, coordinate: str, is_map=False):
    """Draw true-height regions without changing the existing data limits.

    On color maps only a solid top strip and boundary lines are drawn; field
    colors and normalization are left intact. No region text is drawn on axes.
    The visible regions are recorded for the single, figure-level legend.
    """
    ax._atmosphere_visible_regions = []
    if not cfg["show_atmosphere_regions"]:
        return
    xmin, xmax = sorted(ax.get_xlim())
    if not xmin < xmax:
        return
    transform = ax.get_xaxis_transform()

    def band(lo, hi, y, height, color, alpha, zorder):
        if height <= 0 or alpha <= 0:
            return
        patch = Rectangle((lo, y), hi-lo, height, transform=transform,
                          facecolor=color, edgecolor="none", alpha=alpha,
                          zorder=zorder, clip_on=True)
        ax.add_artist(patch)
        patch.set_clip_path(ax.patch)

    boundaries = set()
    strip = float(cfg["atmosphere_strip_fraction"])
    for name, start, end, color in atmosphere_regions(cfg):
        left = atmosphere_x(start, cfg, coordinate)
        right = atmosphere_x(end, cfg, coordinate)
        lo, hi = max(xmin, left), min(xmax, right)
        if not lo < hi:
            continue
        if not is_map:
            band(lo, hi, 0., 1., color, float(cfg["atmosphere_alpha"]), .1)
        band(lo, hi, 1.-strip, strip, color, 1., 8 if is_map else 2.6)
        ax._atmosphere_visible_regions.append((name, start, end, color))
        for boundary in (left, right):
            if xmin < boundary < xmax and math.isfinite(boundary):
                boundaries.add(boundary)
    if cfg["atmosphere_show_boundaries"]:
        lw = float(cfg["atmosphere_boundary_linewidth"])
        for boundary in sorted(boundaries):
            line = Line2D([boundary, boundary], [0, 1], transform=transform,
                          color=cfg["atmosphere_boundary_color"], linewidth=lw,
                          linestyle=(0, (5, 2.5)), alpha=1.,
                          zorder=9 if is_map else 2.8, clip_on=True)
            if is_map:
                # Contrast on both dark and bright field colors, without
                # tinting the quantitative map itself.
                line.set_path_effects([patheffects.Stroke(linewidth=lw+1.4, foreground="white"),
                                       patheffects.Normal()])
            ax.add_artist(line)
            line.set_clip_path(ax.patch)


def atmosphere_legend_entries(fig, cfg: dict):
    """Union of regions visible on any panel, in physical-height order."""
    if not cfg["show_atmosphere_regions"] or not cfg["atmosphere_show_labels"]:
        return [], []
    visible = {(name, start, end) for ax in fig.axes if ax.get_visible()
               for name, start, end, _ in getattr(ax, "_atmosphere_visible_regions", [])}
    handles, labels = [], []
    for name, start, end, color in atmosphere_regions(cfg):
        if (name, start, end) in visible:
            # The solid legend swatch matches the solid strip, not the tint.
            handles.append(Patch(facecolor=color, edgecolor="#444444", linewidth=.65))
            labels.append(" ".join(name.splitlines()))
    return handles, labels


def combined_legend_spec(fig, cfg: dict, handles=(), labels=()):
    """One legend for curve styles and atmosphere colors; reserve its height."""
    region_handles, region_labels = atmosphere_legend_entries(fig, cfg)
    handles, labels = list(handles)+region_handles, list(labels)+region_labels
    if not labels:
        return handles, labels, {}, 0.
    if not region_labels:
        ncol = min(len(labels), 4)
        opts = dict(ncol=ncol, columnspacing=1.6, handletextpad=.6)
        return handles, labels, opts, .27*math.ceil(len(labels)/ncol)+.17
    fontsize = float(cfg["atmosphere_label_font_size"])
    prop = FontProperties(family=plt.rcParams["font.family"], size=fontsize)
    widths = [max(0., TextPath((0, 0), label, prop=prop).get_extents().width)
              + 3.7*fontsize for label in labels]
    # Matplotlib fills legend columns in column-major order. Select the most
    # compact column count that still fits the available figure width.
    available = fig.get_figwidth()*72*.94
    ncol = min(len(labels), int(cfg["atmosphere_legend_columns"]))
    while ncol > 1:
        columns = np.array_split(widths, ncol)
        if sum(max(col) for col in columns) + (ncol-1)*fontsize <= available:
            break
        ncol -= 1
    opts = dict(ncol=ncol, fontsize=fontsize, handlelength=2.3,
                columnspacing=1.15, handletextpad=.55, labelspacing=.6)
    height = max(.27, 1.85*fontsize/72)*math.ceil(len(labels)/ncol)+.17
    return handles, labels, opts, height


def add_combined_legend(fig, spec, *, y):
    handles, labels, opts, _ = spec
    if labels:
        fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(.5, y), **opts)


def time_factor(cfg: dict) -> float:
    return T_STAR_S / 3600 if cfg["dimensional"] else 1.0


def time_axis_label(cfg: dict) -> str:
    return "Simulation time [h]" if cfg["dimensional"] else "Dimensionless simulation time"


def x_axis(s: Snapshot, cfg: dict) -> tuple[np.ndarray, str]:
    coordinate = cfg["x_coordinate"]
    if coordinate == "height":
        x = s["r"] - 1.0
        label = r"$(r-R_\odot)/R_\odot$"
    elif coordinate == "r":
        x = s["r"]
        label = r"$r/R_\odot$"
    else:
        raise ValueError("x_coordinate must be 'r' or 'height'.")
    if cfg["x_scale"] == "log" and np.any(x <= 0):
        raise ValueError("Logarithmic x-axis needs positive cell-center coordinates.")
    if cfg["dimensional"]:
        label = (r"$r-R_\odot$ [km]" if coordinate == "height"
                 else r"$r$ [km]")
    return x * distance_factor(cfg), label


def prettify_axes(ax, cfg: dict, *, yscale="linear", xlabel=None):
    ax.set_xscale(cfg["x_scale"])
    if yscale == "log":
        ax.set_yscale("log")
        ax.yaxis.set_major_locator(ticker.LogLocator(base=10, numticks=7))
        ax.yaxis.set_minor_locator(ticker.LogLocator(base=10, subs=np.arange(2, 10) * 0.1, numticks=70))
        ax.yaxis.set_minor_formatter(ticker.NullFormatter())
    else:
        ax.yaxis.set_major_locator(ticker.MaxNLocator(nbins=5, min_n_ticks=3))
        ax.yaxis.set_minor_locator(ticker.AutoMinorLocator(2))
    if cfg["x_scale"] == "linear":
        ax.xaxis.set_major_locator(ticker.MaxNLocator(nbins=7))
        ax.xaxis.set_minor_locator(ticker.AutoMinorLocator(2))
    else:
        ax.xaxis.set_major_locator(ticker.LogLocator(base=10, numticks=8))
        ax.xaxis.set_minor_locator(ticker.LogLocator(base=10, subs=np.arange(2, 10) * 0.1, numticks=80))
        ax.xaxis.set_minor_formatter(ticker.NullFormatter())
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color(INK)
        spine.set_linewidth(.85)
    ax.tick_params(which="both", top=True, right=True, pad=4)
    ax.set_axisbelow(True)
    if cfg["show_grid"]:
        ax.grid(True, which="major", color=cfg.get("grid_color_major", "#8aa6b8"),
                linewidth=.65, alpha=float(cfg.get("grid_alpha_major", 0.85)), linestyle='--')
        if cfg.get("grid_minor", False):
            ax.grid(True, which="minor", color=cfg.get("grid_color_minor", "#d7e3ea"),
                    linewidth=.40, alpha=float(cfg.get("grid_alpha_minor", 0.65)), linestyle=':')
        else:
            ax.grid(False, which="minor")
    else:
        ax.grid(False)
    if cfg["x_limits"] is not None:
        ax.set_xlim(*(limit * distance_factor(cfg) if limit is not None else None
                      for limit in cfg["x_limits"]))
    if xlabel:
        ax.set_xlabel(xlabel, labelpad=9)


def add_header(fig, headline: str, description: str, pars: dict, *, top=0.975):
    if CONFIG["show_figure_header"]:
        fig.suptitle(headline + "\n" + description, fontsize=CONFIG["font_size"]+1,
                     fontweight="normal", y=top)


def time_label(s: Snapshot, cfg: dict) -> str:
    if not np.isfinite(s.time):
        return "Final state" if s.filename == "results.txt" else s.filename
    unit = " h" if cfg["dimensional"] else ""
    return rf"$t = {s.time * time_factor(cfg):.4g}$" + unit


def description(pars: dict, snapshots: list[Snapshot], cfg: dict) -> str:
    num = len(snapshots[0]["r"])
    solver = str(pars.get("RIEMANN_SOLVER", "solver not recorded"))
    mode = "dimensional" if cfg["dimensional"] else "dimensionless"
    integrator = pars.get("TIME_INTEGRATOR", "integrator not recorded")
    s = snapshots[0]
    r_in = s["r_left"][0]
    radial = np.allclose(s["area"], (s["r"] / r_in)**2, rtol=1e-3, atol=1e-10)
    geometry = "Radial" if radial else "Variable-area tube"
    return f"{solver}; {integrator}; $N={num}$; {geometry.lower()}; {mode}"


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
    panel_title(ax, spec.title, cfg=cfg)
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
        style = curve_style(len(snaps)-1-idx, len(snaps), cfg, initial=is_initial)
        style.setdefault("color", color)
        ax.plot(x, y * factor, **style, zorder=3 if is_initial else 5+idx,
                label=INITIAL_LABEL if is_initial else time_label(s, cfg))
    if all_y and np.allclose(min(all_y), max(all_y), rtol=1e-12, atol=1e-14):
        ax.margins(y=.16)
    if cfg["annotate_mach_one"] and field in {"mach_s", "mach_a"}:
        ax.axhline(1.0, color="#888888", linewidth=.75, linestyle=(0, (2, 2)))
        ax.annotate(r"$M=1$", xy=(.985, 1.0), xycoords=("axes fraction", "data"),
                    ha="right", va="bottom", fontsize=8, color="#555555", xytext=(0, 3),
                    textcoords="offset points")
    prettify_axes(ax, cfg, yscale=yscale, xlabel=x_label if xlabel else None)
    draw_atmosphere_regions(ax, cfg, coordinate=cfg["x_coordinate"])


def figure_footer(fig, text: str, y=.023):
    if CONFIG["show_figure_notes"]:
        fig.text(.5, y, text, color=MUTED, fontsize=8, va="bottom", ha="center")


def snapshot_legend_entries(snaps: list[Snapshot], colors: list[str], cfg: dict, *, initial: Snapshot | None = None):
    handles = [Line2D([], [], color=c, **curve_style(len(snaps)-1-i, len(snaps), cfg)) for i,c in enumerate(colors)]
    labels = [time_label(s, cfg) for s in snaps]
    if initial is not None:
        handles.append(Line2D([], [], **curve_style(0, 1, cfg, initial=True)))
        labels.append(INITIAL_LABEL)
    return handles, labels


def draw_dashboard(fields: list[str], snaps: list[Snapshot], pars: dict,
                   cfg: dict, headline: str, filename: str, *, initial: Snapshot | None = None):
    if not fields:
        return None
    ncol = 2 if len(fields) > 1 else 1
    nrow = math.ceil(len(fields)/ncol)
    w, h = cfg["panel_size"]
    legend_h = .27*math.ceil((len(snaps)+(initial is not None))/4)+.17
    header_h = 1.04 if cfg["show_figure_header"] else .38
    note_h = .25 if cfg["show_figure_notes"] else 0
    height = h*nrow+legend_h+header_h+note_h
    fig, axes = plt.subplots(nrow,ncol,figsize=(w*ncol,height),squeeze=False)
    fig.subplots_adjust(left=.12 if ncol==1 else .085,right=.97,top=1-header_h/height,
                        bottom=(legend_h+note_h+.55)/height,wspace=.31,hspace=.48)
    colors = snapshot_colors(len(snaps))
    for j, field in enumerate(fields):
        ax = axes.flat[j]
        draw_curves(ax, snaps, field, pars, cfg, colors, initial=initial, xlabel=True)
        panel_title(ax, FIELDS[field].title, j if len(fields)>1 else None, cfg)
    for ax in list(axes.flat)[len(fields):]:
        ax.set_visible(False)
    legend = combined_legend_spec(fig, cfg, *snapshot_legend_entries(snaps, colors, cfg, initial=initial))
    legend_h = legend[3]
    height = h*nrow+legend_h+header_h+note_h
    fig.set_size_inches(w*ncol, height)
    fig.subplots_adjust(top=1-header_h/height, bottom=(legend_h+note_h+.55)/height)
    add_header(fig, headline, description(pars, snaps, cfg), pars)
    add_combined_legend(fig, legend, y=(note_h+.03)/height)
    figure_footer(fig, "Saved cell-centre values; no spatial smoothing.", y=.03/height)
    return fig, filename


def draw_separate(field: str, snaps: list[Snapshot], pars: dict, cfg: dict, *, initial: Snapshot | None = None):
    w,h = cfg["single_figure_size"]
    legend_h=.27*math.ceil((len(snaps)+(initial is not None))/4)+.17
    header_h=.86 if cfg["show_figure_header"] else .38
    note_h=.25 if cfg["show_figure_notes"] else 0
    height=h+legend_h+header_h+note_h
    fig,ax=plt.subplots(figsize=(w,height))
    fig.subplots_adjust(left=.17,right=.97,top=1-header_h/height,bottom=(legend_h+note_h+.55)/height)
    colors=snapshot_colors(len(snaps))
    draw_curves(ax,snaps,field,pars,cfg,colors,initial=initial,xlabel=True)
    if cfg["show_figure_header"]:
        ax.set_title("", loc="left")
    legend = combined_legend_spec(fig, cfg, *snapshot_legend_entries(snaps, colors, cfg, initial=initial))
    legend_h = legend[3]
    height = h+legend_h+header_h+note_h
    fig.set_size_inches(w, height)
    fig.subplots_adjust(top=1-header_h/height, bottom=(legend_h+note_h+.55)/height)
    add_header(fig,FIELDS[field].title,description(pars,snaps,cfg),pars)
    add_combined_legend(fig, legend, y=(note_h+.03)/height)
    figure_footer(fig,"Saved cell-centre values.",y=.03/height)
    return fig,f"profile_{field}"


def draw_speed_comparison(fields: list[str], snap: Snapshot, pars: dict, cfg: dict, *, initial: Snapshot | None = None):
    w,h=cfg["single_figure_size"]
    header_h=.92 if cfg["show_figure_header"] else .38
    note_h=.28 if cfg["show_figure_notes"] else 0
    height=h+header_h+note_h
    fig,ax=plt.subplots(figsize=(w,height))
    fig.subplots_adjust(left=.15,right=.97,top=1-header_h/height,bottom=(.58+note_h)/height)
    x,xlabel=x_axis(snap,cfg)
    symbols={"u":r"$u$", "vA":r"$V_A$", "cs":r"$c_s$", "c_hll":r"$c_{\rm HLL}$", "u_plus_va":r"$u+V_A$", "u_minus_va":r"$u-V_A$"}
    speed_colors=["#1f77b4", "#d62728", "#2ca02c", "#9467bd", "#ff7f0e", "#17becf"]
    for j,key in enumerate(fields):
        if FIELDS[key].quantity != "velocity":
            raise ValueError(f"speed_fields requires velocity fields: {key}")
        factor,_=field_units(key,pars,cfg)
        color=speed_colors[j % len(speed_colors)]
        st=curve_style(j,len(fields),cfg)
        # Distinguish each speed by both colour and dash pattern; initial profiles use the same
        # pattern in light gray, so the legend stays valid even after grayscale printing.
        if initial is not None:
            xi,_=x_axis(initial,cfg)
            ax.plot(xi,field_values(initial,key,pars)*factor,**dict(st,color="#909090",linewidth=max(.9,cfg["line_width"]*.8)),zorder=3)
        ax.plot(x,field_values(snap,key,pars)*factor,color=color,**st,
                label=symbols.get(key,FIELDS[key].title),zorder=5+j)
    ax.set_ylabel("Velocity [km/s]" if cfg["dimensional"] else r"Velocity / $U_*$")
    if not cfg["show_figure_header"]:
        panel_title(ax,"Characteristic velocities",cfg=cfg)
    prettify_axes(ax,cfg,xlabel=xlabel)
    draw_atmosphere_regions(ax, cfg, coordinate=cfg["x_coordinate"])
    handles,labels=ax.get_legend_handles_labels()
    if initial is not None and fields:
        handles.append(Line2D([],[],color="#929292",lw=1.4))
        labels.append("Initial profiles (gray)")
    if atmosphere_legend_entries(fig, cfg)[0]:
        legend = combined_legend_spec(fig, cfg, handles, labels)
        legend_h = legend[3]
        height = h+header_h+note_h+legend_h
        fig.set_size_inches(w, height)
        fig.subplots_adjust(top=1-header_h/height, bottom=(.58+note_h+legend_h)/height)
        add_combined_legend(fig, legend, y=(note_h+.03)/height)
    else:
        ax.legend(handles, labels, loc="best", labelspacing=.5)
    add_header(fig,"Characteristic velocities",time_label(snap,cfg)+"; "+description(pars,[snap],cfg),pars)
    figure_footer(fig,"Acoustic and Alfven speeds are local diagnostics, not exact system eigenvalues.",y=.04/height)
    return fig,"velocity_scales"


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
        if valid.size == 0:
            print(f"[SKIP] evolution {field}: no finite values.")
            return None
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
    panel_title(ax, spec.title, cfg=cfg) if not cfg["show_figure_header"] else None
    xlabel = x_axis(data[0], cfg)[1]
    prettify_axes(ax, cfg, xlabel=xlabel)
    ax.yaxis.set_major_locator(ticker.MaxNLocator(6))
    ax.yaxis.set_minor_locator(ticker.AutoMinorLocator(2))
    ax.set_yscale("linear")
    if cfg["show_grid"]:
        ax.set_axisbelow(False)
        ax.grid(True, which="major", color=cfg.get("grid_color_major", "#8aa6b8"),
                linewidth=.55, alpha=0.55, linestyle='--')
        if cfg.get("grid_minor", False):
            ax.grid(True, which="minor", color=cfg.get("grid_color_minor", "#d7e3ea"),
                    linewidth=.35, alpha=0.45, linestyle=':')
        else:
            ax.grid(False, which="minor")
    else:
        ax.grid(False)
    draw_atmosphere_regions(ax, cfg, coordinate=cfg["x_coordinate"], is_map=True)
    cb_ax = fig.add_axes((.855, .19, .019, .58))
    cb = fig.colorbar(mesh, cax=cb_ax)
    cb.set_label(ylabel, labelpad=12)
    cb.outline.set_linewidth(.8)
    cb.ax.tick_params(labelsize=9)
    legend = combined_legend_spec(fig, cfg)
    if legend[3]:
        # Preserve the original axes sizes, adding a dedicated lower legend area.
        w, old_height = fig.get_size_inches()
        height = old_height + legend[3]
        fig.set_size_inches(w, height)
        for panel in (ax, cb_ax):
            x0, y0, pw, ph = panel.get_position().bounds
            panel.set_position((x0, (y0*old_height+legend[3])/height, pw, ph*old_height/height))
        note_h = .28 if cfg["show_figure_notes"] else 0.
        add_combined_legend(fig, legend, y=(note_h+.03)/height)
    add_header(fig, f"Evolution of {spec.title.lower()}", description(pars, data, cfg), pars)
    figure_footer(fig, "Space-time visualization of 1D snapshots  |  No additional spatial dimensions")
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
        (residual, "Stationarity residual", residual_label, "black"),
        (eta, "Dissipation stiffness", r"$\eta_{\rm diss}$", "black"),
    ]):
        ax = fig.add_subplot(gs[i, 0])
        yp = np.where(y > 0, y, np.nan)
        ax.plot(times, yp, color=col, linewidth=cfg["line_width"])
        ax.set_yscale("log")
        panel_title(ax, title, i, cfg)
        ax.set_ylabel(ylabel)
        ax.set_xlabel(time_axis_label(cfg) if i else "")
        if cfg["show_grid"]:
            ax.grid(True, which="major", color=cfg.get("grid_color_major", "#8aa6b8"),
                    linewidth=.60, alpha=0.85, linestyle='--')
            if cfg.get("grid_minor", False):
                ax.grid(True, which="minor", color=cfg.get("grid_color_minor", "#d7e3ea"),
                        linewidth=.40, alpha=0.70, linestyle=':')
        ax.tick_params(which="both", direction="in", top=True, right=True)
        ax.minorticks_on()
    add_header(fig, "Numerical convergence", f"{pars.get('TIME_INTEGRATOR', 'Time evolution')}; C++ solver diagnostics", pars)
    figure_footer(fig, "Residual is the maximum normalized RHS; stiffness is CFL-step x damping rate.")
    return fig, "solver_convergence"


# ============================================================================
# TWO-DIMENSIONAL REPRESENTATION OF THE ONE-DIMENSIONAL FLUX TUBE
# ============================================================================
def radial_edges(s: Snapshot) -> np.ndarray:
    return np.r_[s["r_left"][0], s["r_right"]]


def area_from_parameters(r: np.ndarray, r_in: float, pars: dict) -> np.ndarray:
    """Normalized Kopp-Holzer expansion, A(r_in)=1.

    f(r) = f_max + (1-f_max)*(1-L(r))/(1-L(r_in)),
    L(r) = 1/(1+exp(-(r-r_f)/sigma)).
    Evaluate the logistic tail with logaddexp to avoid overflow.
    """
    if "SUPER_RADIAL_EXPANSION" not in pars:
        raise ValueError("SUPER_RADIAL_EXPANSION is missing from parameters.txt")
    enabled = str(pars["SUPER_RADIAL_EXPANSION"]).lower()
    if enabled in {"0", "0.0", "false", "off"}:
        return (r / r_in)**2
    if enabled not in {"1", "1.0", "true", "on"}:
        raise ValueError("Invalid SUPER_RADIAL_EXPANSION value")
    fmax, rf, sigma = (float(pars[k]) for k in
                       ("EXPANSION_F_MAX", "EXPANSION_R", "EXPANSION_SIGMA"))
    if not all(map(math.isfinite, (fmax, rf, sigma))) or fmax < 1 or sigma <= 0:
        raise ValueError("Invalid Kopp-Holzer parameters")
    ratio = np.exp(np.logaddexp(0., (r_in - rf) / sigma)
                   - np.logaddexp(0., (r - rf) / sigma))
    f = fmax - (fmax - 1.) * ratio
    return (r / r_in)**2 * f


def tube_area_edges(s: Snapshot, pars: dict, cfg: dict) -> tuple[np.ndarray, str]:
    """Use analytic edge areas only after checking against actual saved data."""
    edges, r, area = radial_edges(s), s["r"], s["area"]
    mode = cfg["tube_geometry"]
    if mode not in {"auto", "file", "parameters"}:
        raise ValueError(f"Unknown tube_geometry: {mode}")
    if mode != "file":
        try:
            ac = area_from_parameters(r, edges[0], pars)
            if not np.allclose(ac, area, rtol=float(cfg["tube_geometry_rtol"]), atol=1e-12):
                err = np.max(np.abs(ac / area - 1.))
                raise ValueError(f"parameter geometry differs from saved area (max rel. error {err:.3g})")
            ae = area_from_parameters(edges, edges[0], pars)
            if np.any(~np.isfinite(ae)) or np.any(ae <= 0):
                raise ValueError("Invalid analytic edge area")
            return ae, "Kopp-Holzer parameters verified against saved areas"
        except (ValueError, KeyError, TypeError) as exc:
            if mode == "parameters":
                raise ValueError(f"Cannot reconstruct tube geometry: {exc}") from exc
            warnings.warn(f"{s.filename}: {exc}; using saved area for tube outline.")
    # The output stores A at centres, not at faces. Interpolate only geometry.
    # A(r_in)=1 is specified by AWSoM1D's normalization. The last face is
    # extrapolated using the slope between the last two saved centres.
    lr = np.log(r)
    la = np.log(area)
    le = np.log(edges)
    out = np.interp(le, np.r_[le[0], lr], np.r_[0., la])
    slope = (la[-1] - la[-2]) / (lr[-1] - lr[-2])
    out[-1] = la[-1] + slope * (le[-1] - lr[-1])
    ae = np.exp(out)
    if np.any(~np.isfinite(ae)) or np.any(ae <= 0):
        raise ValueError(f"{s.filename}: invalid reconstructed edge area")
    return ae, "Outline reconstructed from saved A(r)"


def tube_snapshots(data: list[Snapshot], selected: list[Snapshot], cfg: dict) -> list[Snapshot]:
    request = cfg["tube_time"]
    if request == "selected":
        return selected.copy()
    if request == "all":
        return data.copy()
    if isinstance(request, (list, tuple)):
        if not request:
            raise ValueError("tube_time list cannot be empty")
        snaps = [nearest_snapshot(data, t) for t in request]
        return list({s.filename: s for s in snaps}.values())
    return [nearest_snapshot(data, request)]


def tube_x_edges(s: Snapshot, cfg: dict) -> tuple[np.ndarray, str]:
    edges = radial_edges(s).copy()
    coordinate, scale = cfg["tube_x_coordinate"], cfg["tube_x_scale"]
    if coordinate == "height":
        edges -= 1.
        label = r"$(r-R_\odot)/R_\odot$"
        if cfg["dimensional"]:
            label = r"$r-R_\odot$ [km]"
    elif coordinate == "r":
        label = r"$r/R_\odot$"
        if cfg["dimensional"]:
            label = r"$r$ [km]"
    else:
        raise ValueError("tube_x_coordinate must be 'r' or 'height'")
    if scale not in {"linear", "log", "symlog"}:
        raise ValueError("tube_x_scale must be linear, log or symlog")
    if scale == "log" and np.any(edges <= 0):
        raise ValueError("Log tube axis requires positive edges; use r or symlog for height=0.")
    return edges * distance_factor(cfg), label


def tube_values(s: Snapshot, field: str, pars: dict, cfg: dict) -> np.ma.MaskedArray:
    factor, _ = field_units(field, pars, cfg)
    values = np.ma.masked_invalid(field_values(s, field, pars) * factor)
    scale = tube_scale(field, cfg)
    if scale == "log":
        values = np.ma.masked_less_equal(values, 0.)
    return values


def tube_scale(field: str, cfg: dict) -> str:
    scale = cfg["tube_color_scale_overrides"].get(field, FIELDS[field].scale)
    if scale not in {"linear", "log"}:
        raise ValueError(f"Invalid tube color scale for {field}: {scale}")
    return scale


def tube_norm(field: str, snaps: list[Snapshot], pars: dict, cfg: dict):
    scale = tube_scale(field, cfg)
    limits = cfg["tube_color_limits"].get(field)
    if limits is None:
        # Use only visible cells when zoomed, with the same rule for all times.
        bounds = []
        for s in snaps:
            vals = tube_values(s, field, pars, cfg)
            x, _ = tube_x_edges(s, cfg)
            if cfg["tube_x_limits"] is not None:
                lo, hi = cfg["tube_x_limits"]
                f = distance_factor(cfg)
                visible = (x[1:] > (-np.inf if lo is None else lo * f)) & (x[:-1] < (np.inf if hi is None else hi * f))
                vals = vals[visible]
            v = vals.compressed()
            if v.size:
                bounds.append((float(v.min()), float(v.max())))
        if not bounds:
            return None
        low, high = min(a for a, _ in bounds), max(b for _, b in bounds)
        if low == high:
            if scale == "log":
                low, high = low / 1.01, high * 1.01
            else:
                pad = max(abs(low) * .01, 1e-12)
                low, high = low - pad, high + pad
    else:
        low, high = map(float, limits)
    if not (math.isfinite(low) and math.isfinite(high) and low < high):
        raise ValueError(f"Invalid color limits for {field}: {low}, {high}")
    if scale == "log":
        if low <= 0:
            raise ValueError(f"Log color limits must be positive for {field}")
        return mcolors.LogNorm(vmin=low, vmax=high)
    return mcolors.Normalize(vmin=low, vmax=high)


def draw_tube_panel(ax, s: Snapshot, field: str, pars: dict, cfg: dict,
                    norms: dict, ae: np.ndarray):
    x, xlabel = tube_x_edges(s, cfg)
    # Circular cross-section: a/a0 = sqrt(A/A0), with A0=1 in output.
    # Both transverse edges are drawn in units of the unknown base radius a0.
    radius = np.sqrt(ae)
    xx = np.vstack([x, x])
    yy = np.vstack([-radius, radius])
    vals = tube_values(s, field, pars, cfg)
    norm = norms[field]
    cmap = plt.get_cmap(map_cmap(cfg["tube_cmap_overrides"].get(field, cfg["tube_cmap"]), cfg)).copy()
    cmap.set_bad("#E3E3E3")
    # One quadrilateral per actual radial cell. No spatial interpolation of q.
    # The single stored value is repeated across its entire cross-section.
    if norm is None:
        ax.fill_between(x, -radius, radius, color="#E3E3E3")
        ax.text(.5, .5, "No valid values for this scale", transform=ax.transAxes,
                ha="center", va="center", fontsize=9, color=INK)
    else:
        mesh = ax.pcolormesh(xx, yy, vals[np.newaxis, :], shading="flat",
                             cmap=cmap, norm=norm, antialiased=False,
                             rasterized=cfg["tube_rasterized"])
        _, ylabel = field_units(field, pars, cfg)
        cbar = ax.figure.colorbar(mesh, ax=ax, pad=.025, fraction=.049)
        cbar.set_label(ylabel, labelpad=6)
        cbar.ax.tick_params(which="both", direction="in", labelsize=cfg["font_size"]-1)
        cbar.outline.set_linewidth(.5)
    if cfg["tube_show_outline"]:
        ax.plot(x, radius, color=INK, lw=.85)
        ax.plot(x, -radius, color=INK, lw=.85)
        ax.vlines([x[0], x[-1]], [-radius[0], -radius[-1]], [radius[0], radius[-1]], color=INK, lw=.85)
    if cfg["tube_show_cells"]:
        ax.vlines(x, -radius, radius, color=INK, lw=.35, alpha=.26)
    if cfg["tube_show_centerline"]:
        ax.axhline(0, color=INK, lw=.65, ls="--", alpha=.55)
    scale = cfg["tube_x_scale"]
    if scale == "symlog":
        ax.set_xscale(scale, linthresh=float(cfg["tube_symlog_linthresh"]) * distance_factor(cfg))
    else:
        ax.set_xscale(scale)
    xmin, xmax = x[0], x[-1]
    if cfg["tube_x_limits"] is not None:
        lo, hi = cfg["tube_x_limits"]
        f = distance_factor(cfg)
        xmin = max(xmin, float(lo) * f) if lo is not None else xmin
        xmax = min(xmax, float(hi) * f) if hi is not None else xmax
    if not xmin < xmax:
        raise ValueError("tube_x_limits do not overlap the computational domain")
    ax.set_xlim(xmin, xmax)
    # Scale the transverse axis to the visible part, not to the full 70 Rsun.
    local = radius[(x >= xmin) & (x <= xmax)]
    ymax = float(max(np.max(local) if local.size else 0.,
                     *np.interp([xmin, xmax], x, radius)))
    ax.set_ylim(-1.06 * ymax, 1.06 * ymax)
    ax.set_aspect("auto")  # axes have different units; not a true-scale meridional map
    ax.set_xlabel(xlabel)
    ax.set_ylabel(r"$y/a_0$")
    panel_title(ax, FIELDS[field].title, cfg=cfg)
    if cfg["tube_show_grid"]:
        ax.set_axisbelow(False)
        ax.grid(True, which="major", color=cfg.get("tube_grid_color", "#355c7d"),
                linewidth=.55, alpha=float(cfg.get("tube_grid_alpha", 0.28)), linestyle='--')
        if cfg.get("tube_grid_minor", False):
            ax.grid(True, which="minor", color=cfg.get("tube_grid_color", "#355c7d"),
                    linewidth=.35, alpha=max(0.12, 0.6 * float(cfg.get("tube_grid_alpha", 0.28))), linestyle=':')
        else:
            ax.grid(False, which="minor")
    else:
        ax.grid(False)
    ax.tick_params(which="both", top=True, right=True, direction="in")
    ax.minorticks_on()
    draw_atmosphere_regions(ax, cfg, coordinate=cfg["tube_x_coordinate"], is_map=True)


def draw_tube_maps(s: Snapshot, fields: list[str], pars: dict, cfg: dict,
                   norms: dict, *, initial=False):
    if not fields:
        return []
    ae, geometry_note = tube_area_edges(s, pars, cfg)
    layout = cfg["tube_layout"]
    if layout == "dashboard":
        groups = [fields]
    elif layout == "separate":
        groups = [[field] for field in fields]
    else:
        raise ValueError("tube_layout must be 'dashboard' or 'separate'")
    figures = []
    for group in groups:
        ncol = min(len(group), max(1, int(cfg["tube_columns"])))
        nrow = math.ceil(len(group) / ncol)
        w, h = cfg["tube_panel_size"]
        fig, axes = plt.subplots(nrow, ncol, figsize=(w*ncol, h*nrow + .75),
                                 squeeze=False, layout="constrained")
        for i, field in enumerate(group):
            draw_tube_panel(axes.flat[i], s, field, pars, cfg, norms, ae)
            panel_title(axes.flat[i], FIELDS[field].title, i if len(group)>1 else None, cfg)
        for ax in list(axes.flat)[len(group):]:
            ax.set_visible(False)
        title = "Initial profile" if initial else time_label(s, cfg)
        if cfg["show_figure_header"]:
            fig.suptitle(f"Magnetic flux tube; {title}\n"
                         "1D cell values, uniform across each cross-section; " + geometry_note,
                         fontsize=cfg["font_size"]+1, fontweight="normal")
        legend = combined_legend_spec(fig, cfg)
        if legend[3]:
            w_fig, old_height = fig.get_size_inches()
            height = old_height + legend[3]
            fig.set_size_inches(w_fig, height)
            # Constrained layout manages the panels and colorbars above this band.
            bottom = legend[3]/height
            fig.get_layout_engine().set(rect=(0., bottom, 1., 1.-bottom))
            add_combined_legend(fig, legend, y=.03/height)
        # Include the source filename to keep different times from overwriting one another.
        stem = Path(s.filename).name.replace(".", "_")
        prefix = "tube_initial" if initial else f"tube_{stem}"
        figures.append((fig, f"{prefix}_{group[0]}" if layout == "separate" else prefix))
    return figures


# ============================================================================
# SUMMARY TABLES - one source of rows for the LaTeX and image exports
# ============================================================================
@dataclass
class SummaryTable:
    stem: str
    title: str
    headers: tuple[str, ...]
    rows: list[tuple[str, ...]]
    note: str = ""


def table_number(value, cfg: dict) -> str:
    """Use significant digits, not fixed decimals (important for small rho/w)."""
    if value is None:
        return "--"
    if isinstance(value, (int, float, np.number)):
        if not np.isfinite(value):
            return "--"
        return f"{float(value):.{int(cfg['table_significant_digits'])}g}"
    return str(value) or "--"


def summary_snapshots(data: list[Snapshot], selected: list[Snapshot], cfg: dict):
    request = cfg["table_time"]
    if request == "selected":
        return selected
    if request == "all":
        return data
    if isinstance(request, (list, tuple)):
        if not request:
            raise ValueError("table_time list cannot be empty")
        return list({s.filename: s for s in (nearest_snapshot(data, t) for t in request)}.values())
    return [nearest_snapshot(data, request)]


def summary_stem(s: Snapshot) -> str:
    return "summary_" + Path(s.filename).name.replace(".", "_")


def snapshot_metadata(s: Snapshot, pars: dict):
    """Never use final run metadata as metadata of an intermediate snapshot."""
    t, step = s.time, s.step
    if s.filename == "results.txt":
        if not np.isfinite(t):
            try:
                t = float(pars.get("final_time", math.nan))
            except (TypeError, ValueError):
                t = math.nan
        if step < 0:
            try:
                step = int(pars.get("final_step", -1))
            except (TypeError, ValueError, OverflowError):
                step = -1
    return t, (None if step < 0 else str(int(step)))


def run_summary_table(s: Snapshot, pars: dict, cfg: dict) -> SummaryTable:
    fmt = lambda v: table_number(v, cfg)
    t, step = snapshot_metadata(s, pars)
    rows = [("Snapshot file", s.filename, ""),
            ("Snapshot time", fmt(t), "model units"),
            ("Snapshot time", fmt(float(t) * T_STAR_S / 3600), "h"),
            ("Snapshot step", step or "--", ""),
            ("Dissipation stiffness (eta)", fmt(s.eta), "dimensionless"),
            ("Physical cells", str(len(s['r'])), "from data"),
            ("Inner / outer radius", f"{fmt(s['r_left'][0])} / {fmt(s['r_right'][-1])}", "R_sun"),
            ("First / last cell width", f"{fmt(s['width'][0])} / {fmt(s['width'][-1])}", "R_sun"),
            ("First width ratio", fmt(s['width'][1] / s['width'][0]), "from data")]
    groups = [
        ("RIEMANN_SOLVER", "Riemann solver", ""),
        ("LIMITER_NAME", "Slope limiter", ""),
        ("SCHEME_ORDER", "Spatial scheme order", ""),
        ("TIME_INTEGRATOR", "Time integrator", ""),
        ("CFL_NUMBER", "CFL number", ""),
        ("SOURCE_CFL", "Source CFL", ""),
        ("LIMIT_SOURCE_STEP", "Source step limiter", "0/1"),
        ("NG", "Ghost layers per side", ""),
        ("GRID_RATIO", "Prescribed grid ratio", ""),
        ("GAMMA", "Gamma (adiabatic index)", ""),
        ("THETA", "Theta (equation of state)", ""),
        ("B", "B (magnetic coefficient)", ""),
        ("D", "D (dissipation coefficient)", ""),
        ("OMEGA_0", "Omega_0 (base wave energy)", ""),
        ("ENABLE_REFLECTION", "Wave reflection", "0/1"),
        ("SUPER_RADIAL_EXPANSION", "Superradial expansion", "0/1"),
        ("EXPANSION_F_MAX", "Expansion f_max", ""),
        ("EXPANSION_R", "Expansion centre", "R_sun"),
        ("EXPANSION_SIGMA", "Expansion width", "R_sun"),
        ("END_TIME", "Requested end time", "model units"),
        ("CONVERGENCE_TOL", "Convergence tolerance", ""),
        ("CONV_NEEDED", "Required convergence checks", ""),
    ]
    defaults = pars.get("_defaulted_keys", set())
    for key, label, units in groups:
        if key == "D" and "D_1" in pars:
            rows.extend([
                ("D_1 (inner)", fmt(pars["D_1"]), ""),
                ("D_2 (outer)", fmt(pars["D_2"]), ""),
                ("D_R0 (transition centre)", fmt(pars["D_R0"]), "R_sun"),
                ("D_DELTA_R (transition width)", fmt(pars["D_DELTA_R"]), "R_sun"),
                ("D at base", fmt(pars["D"]), ""),
            ])
            continue
        rows.append((label, fmt(pars.get(key)), (units + " (fallback)").strip() if key in defaults else units))
    rows.append(("Dissipation diagnostic", str(cfg["dissipation_model"]), "visualizer"))
    if cfg["table_units"] in {"physical", "both"}:
        density = float(cfg["rho_ph_kg_m3"])
        temp, _ = field_units("T", pars, dict(cfg, dimensional=True))
        mag, _ = field_units("magnetic_field", pars, dict(cfg, dimensional=True))
        rows += [("Reference density", fmt(density), "kg/m^3 (user)"),
                 ("Mean molecular weight", fmt(cfg["mean_molecular_weight"]), "user setting"),
                 ("Reference temperature", fmt(temp), "K"),
                 ("Reference velocity", fmt(U_STAR_M_S / 1000), "km/s"),
                 ("Reference time", fmt(T_STAR_S), "s"),
                 ("Magnetic conversion scale (without b)", fmt(mag), "G"),
                 ("Magnetic field at base", fmt(abs(float(pars["B"])) * mag), "G"),
                 ("Alfven speed at base (rho=A=1)", fmt(abs(float(pars["B"])) * U_STAR_M_S / 1000), "km/s"),
                 ("Correlation length at base", fmt(2 * R_STAR_M / float(pars["D"]) / 1000 if float(pars["D"]) > 0 else math.inf), "km"),
                 ("Outward wave flux at base (plasma frame)", fmt(float(pars["OMEGA_0"]) * density * U_STAR_M_S**3 * abs(float(pars["B"]))), "W/m^2"),
                 ("Base cross-section", fmt(cfg["base_area_m2"]), "m^2 (user)")]
    return SummaryTable(summary_stem(s) + "_run", "Run parameters and numerical setup",
                        ("Parameter", "Value", "Units / source"), rows,
                        "Model coefficients are dimensionless unless indicated. -- = unavailable. Fallback = visualizer default.")


# Plain-text labels shared by both exports; all conversion factors come from field_units().
TABLE_LABELS = {
    "rho": "Density (rho)", "u": "Flow speed (u)", "p": "Gas pressure (p)",
    "T": "Temperature (T)", "momentum": "Momentum density", "energy": "Total energy density",
    "w_plus": "Outward wave energy", "w_minus": "Inward wave energy", "w_sum": "Total wave energy",
    "wave_ratio": "Wave ratio (w-/w+)", "P_A": "Wave pressure", "p_total": "Total pressure (p+P_A)",
    "vA": "Alfven speed", "cs": "Sound speed", "c_hll": "HLL speed estimate", "mach_s": "Sonic Mach number",
    "mach_a": "Alfvenic Mach number", "entropy": "Entropy proxy", "mass_flux": "Mass flow / base area",
    "Q_diss": "Turbulent dissipation", "gamma_plus": "Outward damping rate", "gamma_minus": "Inward damping rate",
    "energy_thermal": "Thermal energy density", "energy_kinetic": "Kinetic energy density",
    "u_plus_va": "u + V_A", "u_minus_va": "u - V_A", "area": "Area ratio (A/A_0)",
    "magnetic_field": "Magnetic field magnitude", "expansion": "Superradial factor",
}
TABLE_PHYSICAL_UNITS = {
    "density": "kg/m^3", "velocity": "km/s", "pressure": "Pa", "temperature": "K",
    "momentum": "kg/(m^2 s)", "energy_density": "J/m^3", "entropy": "Pa/(kg/m^3)^gamma",
    "heating": "W/m^3", "frequency": "1/s", "magnetic": "G",
}


def table_field_info(key: str, pars: dict, cfg: dict, physical: bool):
    label = TABLE_LABELS.get(key, FIELDS[key].title)
    factor, _ = field_units(key, pars, dict(cfg, dimensional=physical))
    units = TABLE_PHYSICAL_UNITS.get(FIELDS[key].quantity, "--") if physical else "--"
    if key == "mass_flux":
        label = "Mass-flow invariant (A rho u)"
        if physical:
            label = "Mass flow / base area" if cfg["base_area_m2"] is None else "Mass flow"
            units = "kg/(m^2 s)" if cfg["base_area_m2"] is None else "kg/s"
    if key == "area" and physical and cfg["base_area_m2"] is not None:
        label, units = "Cross-sectional area", "m^2"
    return label, factor, units


def profile_summary_table(s: Snapshot, pars: dict, cfg: dict, physical: bool) -> SummaryTable:
    fmt = lambda v: table_number(v, cfg)
    rows = []
    for key in cfg["table_fields"]:
        label, factor, units = table_field_info(key, pars, cfg, physical)
        y = np.asarray(field_values(s, key, pars), dtype=float) * factor
        ids = np.flatnonzero(np.isfinite(y))
        if ids.size:
            imin, imax = ids[np.argmin(y[ids])], ids[np.argmax(y[ids])]
            extrema = (fmt(y[imin]), fmt(y[imax]), fmt(s['r'][imax]))
        else:
            extrema = ("--", "--", "--")
        rows.append((label, units, fmt(y[0]), fmt(y[-1]), *extrema))
    mode = "physical" if physical else "dimensionless"
    return SummaryTable(summary_stem(s) + "_" + mode, f"Physical profiles | {mode} values",
                        ("Quantity", "Unit", "First cell", "Last cell", "Minimum", "Maximum", "r at max / R_sun"),
                        rows, "All statistics use saved physical cells, not ghost cells or boundary values. -- = undefined or no unit.")


def unity_crossings(r: np.ndarray, mach: np.ndarray) -> list[float]:
    """Linear interpolation between adjacent finite centres; do not extrapolate.

    A plateau at unity is represented by its two endpoints (one if single cell).
    """
    y = np.asarray(mach) - 1.0
    roots = []
    for i in range(len(r)):
        if not np.isfinite(y[i]):
            continue
        if y[i] == 0:
            left = i == 0 or y[i-1] != 0
            right = i == len(r)-1 or y[i+1] != 0
            if left or right:
                roots.append(float(r[i]))
        if i and np.isfinite(y[i-1]) and ((y[i-1] < 0 < y[i]) or (y[i] < 0 < y[i-1])):
            roots.append(float(r[i-1] + (r[i]-r[i-1]) * (-y[i-1]) / (y[i]-y[i-1])))
    return roots


def diagnostic_summary_table(s: Snapshot, pars: dict, cfg: dict) -> SummaryTable:
    fmt = lambda v: table_number(v, cfg)
    r = s['r']
    rows = []
    # Mach=1 locations are kinematic diagnostics, not exact eigenvalue critical points.
    for field, name in [("mach_s", "Sonic"), ("mach_a", "Alfvenic")]:
        roots = unity_crossings(r, field_values(s, field, pars))
        rows.append((name + " Mach=1 locations (count)", str(len(roots)), ""))
        if roots:
            for i, root in enumerate(roots[:int(cfg["table_max_crossings"])], 1):
                rows.append((f"{name} Mach=1 location {i}", fmt(root), "R_sun"))
            if len(roots) > int(cfg["table_max_crossings"]):
                rows.append((name + " additional locations", str(len(roots)-int(cfg["table_max_crossings"])), "not listed"))
        else:
            rows.append((name + " Mach=1 location", "--", "not resolved"))
    flux = field_values(s, "mass_flux", pars)
    norm = float(np.max(np.abs(flux)))
    spread = 100 * (float(flux.max()) - float(flux.min())) / norm if norm > 0 else math.nan
    rows += [("Mass-flow relative spread", fmt(spread), "% of max |A rho u|"),
             ("Minimum A rho u", fmt(flux.min()), "model units"),
             ("Maximum A rho u", fmt(flux.max()), "model units")]
    for field, label in [("T", "Temperature maximum"), ("u", "Velocity maximum"), ("vA", "Alfven speed maximum"), ("Q_diss", "Dissipation maximum")]:
        vals = field_values(s, field, pars)
        valid = np.flatnonzero(np.isfinite(vals))
        if valid.size:
            idx = valid[np.argmax(vals[valid])]
            rows.append((label + " location", fmt(r[idx]), "R_sun"))
    va = field_values(s, "vA", pars)
    i = int(np.argmax(va))
    rows += [("Density at maximum Alfven speed", fmt(s["rho"][i]), "model units"),
             ("Area at maximum Alfven speed", fmt(s["area"][i]), "model units"),
             ("Maximum Alfven speed", fmt(va[i]), "model units")]
    if cfg["table_units"] in {"physical", "both"}:
        rows += [("Maximum Alfven speed", fmt(va[i] * U_STAR_M_S / 1000), "km/s"),
                 ("Maximum Alfven speed / c", fmt(va[i] * U_STAR_M_S / 1000 / LIGHT_SPEED_KM_S), "dimensionless")]
    q = field_values(s, "Q_diss", pars)
    integral = float(np.sum(q * s['volume']))
    rows.append(("Integrated wave-energy sink", fmt(integral), "model units"))
    if cfg["table_units"] in {"physical", "both"}:
        qfactor, _ = field_units("Q_diss", pars, dict(cfg, dimensional=True))
        physical = integral * qfactor * R_STAR_M
        if cfg['base_area_m2'] is None:
            rows.append(("Integrated wave-energy sink / base area", fmt(physical), "W/m^2"))
        else:
            rows.append(("Integrated wave-energy sink (tube)", fmt(physical * float(cfg['base_area_m2'])), "W"))
    return SummaryTable(summary_stem(s) + "_diagnostics", "Flow and conservation diagnostics",
                        ("Diagnostic", "Value", "Unit / convention"), rows,
                        "Mach=1: interpolation of |u|/c_s or |u|/V_A, not exact system critical points. Spread alone does not establish stationarity.")


def build_summary_tables(s: Snapshot, pars: dict, cfg: dict) -> list[SummaryTable]:
    units = cfg["table_units"]
    if units not in {"dimensionless", "physical", "both"}:
        raise ValueError("table_units must be dimensionless, physical or both")
    tables = [run_summary_table(s, pars, cfg)]
    if units in {"dimensionless", "both"}:
        tables.append(profile_summary_table(s, pars, cfg, False))
    if units in {"physical", "both"}:
        tables.append(profile_summary_table(s, pars, cfg, True))
    tables.append(diagnostic_summary_table(s, pars, cfg))
    return tables


def latex_escape(value: str) -> str:
    replacements = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$",
                    "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
                    "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
    return "".join(replacements.get(c, c) for c in str(value))


def latex_cell(value: str) -> str:
    # Convert standalone scientific notation into proper mathematical notation.
    import re
    match = re.fullmatch(r"([+-]?\d+(?:\.\d+)?)[eE]([+-]?\d+)", value)
    if match:
        return rf"\({match[1]}\times 10^{{{int(match[2])}}}\)"
    if value == "--":
        return r"\textemdash{}"
    return latex_escape(value)


def output_directory(directory: Path, cfg: dict) -> Path:
    path = Path(cfg["output_folder"]) if cfg["output_folder"] else directory
    if cfg["output_folder"] and not path.is_absolute():
        path = directory / path
    path.mkdir(parents=True, exist_ok=True)
    return path


def export_summary_latex(tables: list[SummaryTable], s: Snapshot, directory: Path, cfg: dict):
    path = output_directory(directory, cfg) / (summary_stem(s) + ".tex")
    lines = [r"% Include with \input{...}. Required packages: booktabs, adjustbox.",
             r"% \usepackage{booktabs,adjustbox}", ""]
    for table in tables:
        lines += [r"\begin{table}[htbp]", r"\centering", r"\small",
                  r"\caption{" + latex_escape(table.title + " | " + s.filename) + "}",
                  r"\begin{adjustbox}{max totalsize={\linewidth}{0.82\textheight},center}",
                  r"\begin{tabular}{@{}l" + "r" * (len(table.headers)-1) + "@{}}", r"\toprule",
                  " & ".join(map(latex_cell, table.headers)) + r" \\", r"\midrule"]
        lines += [" & ".join(map(latex_cell, row)) + r" \\" for row in table.rows]
        lines += [r"\bottomrule", r"\end{tabular}", r"\end{adjustbox}", r"\par\smallskip",
                  r"{\footnotesize " + latex_escape(table.note) + r"\par}", r"\end{table}", ""]
    path.write_text("\n".join(lines), encoding="utf-8")
    print("[SAVED]", path)


def draw_summary_table(table: SummaryTable, s: Snapshot, cfg: dict):
    import re
    import textwrap
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    size=float(cfg["table_font_size"])
    def display(value):
        match=re.fullmatch(r"([+-]?\d+(?:\.\d+)?)[eE]([+-]?\d+)",value)
        if match:
            return rf"${match[1]}\times 10^{{{int(match[2])}}}$"
        notation = {"kg/m^3":r"kg m$^{-3}$", "J/m^3":r"J m$^{-3}$",
                    "W/m^3":r"W m$^{-3}$", "W/m^2":r"W m$^{-2}$",
                    "kg/(m^2 s)":r"kg m$^{-2}$ s$^{-1}$", "m^2":r"m$^2$",
                    "km/s":r"km s$^{-1}$", "kg/s":r"kg s$^{-1}$",
                    "1/s":r"s$^{-1}$", "R_sun":r"$R_\odot$",
                    "r at max / R_sun":r"$r_{\max}/R_\odot$",
                    "Density (rho)":r"Density $\rho$", "Flow speed (u)":r"Flow speed $u$",
                    "Gas pressure (p)":r"Gas pressure $p$", "Temperature (T)":r"Temperature $T$",
                    "Wave ratio (w-/w+)":r"Wave ratio $w_-/w_+$", "Area ratio (A/A_0)":r"Area ratio $A/A_0$",
                    "Alfven speed":r"Alfven speed $V_A$", "Sound speed":r"Sound speed $c_s$"}
        return "-" if value=="--" else notation.get(value,value)
    rows=[tuple(display(x) for x in row) for row in table.rows]
    prop=FontProperties(family="STIXGeneral",size=size)
    def text_width(x):
        return max(0, TextPath((0,0), x or " ", prop=prop).get_extents().width) if x.strip() else 0
    headers=tuple(display(x) for x in table.headers)
    widths=np.array([max(text_width(row[j]) for row in [headers,*rows])+size*2.0
                     for j in range(len(table.headers))])
    width=max(7.5,widths.sum()/72+.6)
    note=textwrap.fill(table.note,width=max(55,int((width-.6)*72/(size*.48))))
    note_height=.19*(note.count("\n")+1)+.22
    row_height=max(.235,size/72*1.65)
    height=(len(rows)+1)*row_height+note_height+.85
    fig=plt.figure(figsize=(width,height))
    left=.3/width; right=1-left
    fig.text(left,1-.16/height,table.title,fontsize=size+2,weight="bold",va="top")
    fig.text(left,1-.43/height,f"AWSoM1D - {s.filename}",fontsize=size,color=MUTED,va="top")
    ax=fig.add_axes((left,note_height/height,right-left,(len(rows)+1)*row_height/height))
    ax.set_axis_off()
    artist=ax.table(cellText=rows,colLabels=headers,cellLoc="right",colLoc="right",
                    colWidths=widths/widths.sum(),bbox=(0,0,1,1))
    artist.auto_set_font_size(False); artist.set_fontsize(size)
    for (i,j),cell in artist.get_celld().items():
        cell.PAD=.055; cell.visible_edges=""; cell.set_facecolor("white")
        cell.get_text().set_color(INK)
        if i==0: cell.get_text().set_weight("bold")
        if j==0 or (len(table.headers)==3 and j==2) or (len(table.headers)==7 and j==1):
            cell.get_text().set_ha("left")
    for y,lw in [(1,1.15),(1-1/(len(rows)+1),.65),(0,1.15)]:
        ax.plot([0,1],[y,y],transform=ax.transAxes,color="black",lw=lw,clip_on=False)
    fig.text(left,.13/height,note,fontsize=size-1,color=INK,va="bottom")
    return fig,table.stem


def export_table_image(fig, stem: str, directory: Path, cfg: dict):
    if not cfg["save_tables"]:
        return
    folder = output_directory(directory, cfg)
    for fmt in cfg["table_image_formats"]:
        if fmt not in {"png", "pdf", "svg"}:
            raise ValueError(f"Unsupported table image format: {fmt}")
        path = folder / f"{stem}.{fmt}"
        fig.savefig(path, dpi=int(cfg["save_dpi"]), bbox_inches="tight")
        print("[SAVED]", path)


def export_if_requested(fig, stem: str, directory: Path, cfg: dict):
    if not cfg["save_figures"]:
        return
    output_dir = output_directory(directory, cfg)
    for fmt in cfg["save_formats"]:
        if fmt not in {"png", "pdf", "svg"}:
            raise ValueError(f"Unsupported format {fmt!r}; select png/pdf/svg")
        path = output_dir / f"{stem}.{fmt}"
        fig.savefig(path, dpi=int(cfg["save_dpi"]), bbox_inches="tight")
        print("[SAVED]", path)


def print_physical_diagnostics(data: list[Snapshot], initial: Snapshot | None,
                               pars: dict, cfg: dict) -> None:
    """Report actual run normalization and diagnose large speeds without clipping."""
    rho0 = float(cfg["rho_ph_kg_m3"])
    phys = dict(cfg, dimensional=True)
    b = abs(float(pars["B"]))
    d = float(pars["D"])
    omega = float(pars["OMEGA_0"])
    p0 = rho0 * U_STAR_M_S**2
    temp0, _ = field_units("T", pars, phys)
    magnetic_scale, _ = field_units("magnetic_field", pars, phys)
    field0 = b * magnetic_scale
    va0 = b * U_STAR_M_S / 1000
    l0 = 2 * R_STAR_M / d / 1000 if d > 0 else math.inf
    flux0 = omega * p0 * va0 * 1000
    print("\n===== PHYSICAL NORMALIZATION (lower boundary) =====")
    print(f"rho_* = {rho0:.10e} kg/m^3; T_* = {temp0:.8g} K")
    print(f"U_* = {U_STAR_M_S/1000:.8g} km/s; t_* = {T_STAR_S:.8g} s")
    print(f"p_* = {p0:.8g} Pa; Q_* = {p0/T_STAR_S:.8g} W/m^3")
    print(f"B_0 = {field0:.8g} G; VA_0 = {va0:.8g} km/s")
    print(f"L_perp,0 = {l0:.8g} km; S_A,0 = {flux0:.8g} W/m^2 (plasma frame)")
    if "D_1" in pars:
        print(f"D_1 = {pars['D_1']:.10g}; D_2 = {pars['D_2']:.10g}; "
              f"D_R0 = {pars['D_R0']:.10g}; D_DELTA_R = {pars['D_DELTA_R']:.10g}")
    print(f"{'D at base' if 'D_1' in pars else 'D'} = {d:.10g}; OMEGA_0 = {omega:.10g}; delta_v+ = {U_STAR_M_S/1000*math.sqrt(omega):.8g} km/s")
    print(f"Dissipation diagnostic = {pars['_dissipation_model']}")
    for key, actual in (("expected_base_field_G", field0),
                        ("expected_base_temperature_K", temp0),
                        ("expected_correlation_length_km", l0),
                        ("expected_wave_flux_W_m2", flux0)):
        expected = cfg.get(key)
        if expected is not None and not math.isclose(actual, float(expected), rel_tol=float(cfg["reference_check_rtol"]), abs_tol=0.0):
            warnings.warn(f"{key}: expected {expected}, reconstructed {actual:.8g}; using actual run coefficients, not overriding them.")
    snaps = ([initial] if initial is not None else []) + [data[-1]]
    for s in snaps:
        va_hat = field_values(s, "vA", pars)
        va_kms = va_hat * U_STAR_M_S / 1000
        rho_dim = s["rho"] * rho0
        field_T = field0 * 1e-4 / s["area"]
        va_direct = field_T / np.sqrt(MU0 * rho_dim) / 1000
        i = int(np.argmax(va_kms))
        print(f"\n===== ALFVEN SPEED: {s.filename} =====")
        print(f"cell index = {i}; r/Rsun = {s['r'][i]:.10g}; height = {(s['r'][i]-1)*R_STAR_M/1000:.8g} km")
        print(f"A/A_0 = {s['area'][i]:.8e}; rho/rho_* = {s['rho'][i]:.8e}; rho = {rho_dim[i]:.8e} kg/m^3")
        print(f"B_r = {field_T[i]*1e4:.8e} G; u = {s['u'][i]*U_STAR_M_S/1000:.8g} km/s; T = {s['T'][i]*temp0:.8g} K")
        print(f"VA_max = {va_hat[i]:.8g} (dimensionless) = {va_kms[i]:.8g} km/s; VA/c = {va_kms[i]/LIGHT_SPEED_KM_S:.8g}")
        print(f"Direct SI formula: {va_direct[i]:.8g} km/s; conversions agree: {np.allclose(va_direct, va_kms, rtol=1e-12, atol=1e-12)}")
        if va_kms[i] >= 0.1 * LIGHT_SPEED_KM_S:
            warnings.warn(f"{s.filename}: VA reaches {va_kms[i]/LIGHT_SPEED_KM_S:.3g} c; check low density and nonrelativistic model validity.")


def main_pictures() -> None:
    cfg = CONFIG
    mode = str(cfg["mode"]).lower()
    if mode not in {"1d", "2d", "both"}:
        raise ValueError("mode must be '1d', '2d' or 'both'")
    make_1d, make_2d = mode in {"1d", "both"}, mode in {"2d", "both"}
    setup_style(cfg["style"])
    if cfg["show_atmosphere_regions"]:
        atmosphere_regions(cfg)
    directory, data = collect_snapshots(Path(cfg["base_path"]), cfg["data_file"])
    check_common_grid(data)
    pars = read_parameters(directory)
    pars["_dissipation_model"] = cfg["dissipation_model"]
    if pars["_dissipation_model"] not in {"area_sqrt", "original_stencil"}:
        raise ValueError("Invalid dissipation_model")
    for key in ("GAMMA", "THETA", "B", "D", "OMEGA_0"):
        value = float(pars[key])
        if not math.isfinite(value) or (key == "GAMMA" and value <= 1) or (key == "THETA" and value <= 0) or (key in {"D", "OMEGA_0"} and value < 0) or (key == "B" and value == 0):
            raise ValueError(f"Invalid run coefficient {key} = {value}")
    if cfg["base_area_m2"] is not None and (not math.isfinite(float(cfg["base_area_m2"])) or float(cfg["base_area_m2"]) <= 0):
        raise ValueError("base_area_m2 must be positive or None")
    if cfg["dimensional"] or cfg["print_physical_diagnostics"] or (cfg["make_summary_tables"] and cfg["table_units"] in {"physical", "both"}):
        for name, value in (("rho_ph_kg_m3", cfg["rho_ph_kg_m3"]),
                            ("mean_molecular_weight", cfg["mean_molecular_weight"]),
                            ("THETA", pars["THETA"])):
            if not math.isfinite(float(value)) or float(value) <= 0:
                raise ValueError(f"{name} must be finite and positive for dimensional plots.")
    selected = chosen_snapshots(data, cfg)
    initial = None
    if (make_1d and cfg["show_initial_profiles"]) or (make_2d and cfg["tube_include_initial"]):
        initial_path = directory / "initial_conditions.txt"
        try:
            initial = read_text(initial_path)
        except FileNotFoundError:
            print(f"[SKIP] Initial profile: {initial_path} not found.")
    print(f"[INFO] Loaded {len(data)} distinct snapshot(s) from {directory}")
    print("[INFO] Plotting:", ", ".join(time_label(s, cfg).replace("$", "") for s in selected))
    print("[INFO] Profiles:", len(data[0]["r"]), "physical cells")
    print("[INFO] Plot export:", cfg["save_figures"], "| Table export:", cfg["save_tables"] and cfg["make_summary_tables"])
    if cfg["print_physical_diagnostics"]:
        print_physical_diagnostics(data, initial, pars, cfg)
    figures = []

    initial_1d = initial if cfg["show_initial_profiles"] else None
    if make_1d and cfg["make_dashboard"]:
        figures.append(draw_dashboard(cfg["dashboard_fields"], selected, pars, cfg,
                                      "Solar wind: radial profiles", "solar_wind_overview",
                                      initial=initial_1d))
    if make_1d and cfg["make_turbulence_dashboard"]:
        figures.append(draw_dashboard(cfg["turbulence_fields"], selected, pars, cfg,
                                      "Alfvenic turbulence: energy and dissipation", "turbulence_overview",
                                      initial=initial_1d))
    for key in (cfg["separate_fields"] if make_1d else []):
        figures.append(draw_separate(key, selected, pars, cfg, initial=initial_1d))
    if make_1d and cfg["make_speed_comparison"]:
        figures.append(draw_speed_comparison(cfg["speed_fields"],
                        nearest_snapshot(data, cfg["speed_time"]), pars, cfg, initial=initial_1d))
    if make_2d:
        snaps = tube_snapshots(data, selected, cfg)
        initial_tube = initial if cfg["tube_include_initial"] else None
        all_maps = [(s, False) for s in snaps]
        if initial_tube is not None:
            all_maps.insert(0, (initial_tube, True))
        fields = cfg["tube_fields"]
        shared = None
        if cfg["tube_common_color_scale"]:
            shared = {field: tube_norm(field, [s for s, _ in all_maps], pars, cfg) for field in fields}
        for s, is_initial in all_maps:
            norms = shared if shared is not None else {field: tube_norm(field, [s], pars, cfg) for field in fields}
            figures.extend(draw_tube_maps(s, fields, pars, cfg, norms, initial=is_initial))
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
    if cfg["make_summary_tables"]:
        for snap in summary_snapshots(data, selected, cfg):
            tables = build_summary_tables(snap, pars, cfg)
            if cfg["save_tables"]:
                export_summary_latex(tables, snap, directory, cfg)
            for table in tables:
                if cfg["show_figures"] or cfg["save_tables"]:
                    fig, stem = draw_summary_table(table, snap, cfg)
                    export_table_image(fig, stem, directory, cfg)
                    made += 1
                    if not cfg["show_figures"]:
                        plt.close(fig)
    print(f"[INFO] Ready: {made} figure(s), including summary table images.")
    if cfg["show_figures"]:
        plt.show()
    else:
        plt.close("all")



def main_video():
    from matplotlib.animation import FFMpegWriter
    cfg = CONFIG
    directory = Path(cfg['base_path'])
    if not directory.is_dir():
        raise FileNotFoundError(directory)
    if VIDEO['ffmpeg_path']:
        plt.rcParams['animation.ffmpeg_path'] = VIDEO['ffmpeg_path']
    if not FFMpegWriter.isAvailable():
        try:
            import imageio_ffmpeg
            plt.rcParams['animation.ffmpeg_path'] = imageio_ffmpeg.get_ffmpeg_exe()
        except ImportError:
            raise RuntimeError('Install FFmpeg or run: pip install imageio-ffmpeg')
    if not FFMpegWriter.isAvailable():
        raise RuntimeError('FFmpeg executable not found')
    setup_style(cfg['style'])
    pars = read_parameters(directory)
    pars['_dissipation_model'] = cfg['dissipation_model']
    records = []
    for path in directory.glob('results_*'):
        if not path.is_file():
            continue
        with path.open('rb') as f:
            raw = f.read(HEADER.size)
        if len(raw) < HEADER.size or raw[:8] != MAGIC:
            raise ValueError(f'Invalid binary snapshot: {path}')
        magic, version, ncols, ncells, step, t, eta = HEADER.unpack(raw)
        if version != VERSION or ncols != len(COLUMNS) or not math.isfinite(t):
            raise ValueError(f'Invalid snapshot header: {path}')
        records.append((t, step, path))
    records.sort(key=lambda rec: (rec[0], rec[1], rec[2].name))
    if not records:
        raise FileNotFoundError(f'No results_* snapshots in {directory}')
    stride = int(VIDEO['frame_stride'])
    if stride < 1 or VIDEO['fps'] <= 0:
        raise ValueError('frame_stride and fps must be positive')
    selected = records[::stride]
    if selected[-1] != records[-1]:
        selected.append(records[-1])
    fields = cfg['dashboard_fields']
    if not fields or len(set(fields)) != len(fields):
        raise ValueError('Choose a nonempty list of distinct fields')
    first = read_binary(selected[0][2])
    initial_path = directory / 'initial_conditions.txt'
    initial = read_text(initial_path) if cfg['show_initial_profiles'] and initial_path.is_file() else None
    x, xlabel = x_axis(first, cfg)
    bounds = {field: [math.inf, -math.inf] for field in fields}
    factors = {field: field_units(field, pars, cfg) for field in fields}
    def values(s, field):
        y = np.asarray(field_values(s, field, pars), dtype=float) * factors[field][0]
        valid = np.isfinite(y)
        if scale_for(field, cfg) == 'log':
            valid &= y > 0
        return np.where(valid, y, np.nan)
    def scan(s):
        check_common_grid([first, s])
        for field in fields:
            y = values(s, field)
            valid = np.isfinite(y)
            if cfg['x_limits'] is not None:
                lo, hi = cfg['x_limits']
                if lo is not None: valid &= x >= lo * distance_factor(cfg)
                if hi is not None: valid &= x <= hi * distance_factor(cfg)
            if valid.any():
                bounds[field][0] = min(bounds[field][0], float(y[valid].min()))
                bounds[field][1] = max(bounds[field][1], float(y[valid].max()))
    print(f'[INFO] {len(records)} snapshots; {len(selected)} video frames')
    for i, (_, _, path) in enumerate(selected, 1):
        scan(read_binary(path))
        if i % 100 == 0 or i == len(selected): print(f'[SCAN] {i}/{len(selected)}', flush=True)
    if initial is not None: scan(initial)
    ncol = min(len(fields), max(1, int(VIDEO['columns'])))
    nrow = math.ceil(len(fields)/ncol)
    fig, axes = plt.subplots(nrow, ncol, figsize=(5.4*ncol, 3.25*nrow+0.8), squeeze=False)
    fig.subplots_adjust(left=.11, right=.97, top=.88, bottom=.10, wspace=.34, hspace=.48)
    lines = {}
    for j, field in enumerate(fields):
        ax = axes.flat[j]
        scale = scale_for(field, cfg)
        if initial is not None:
            ax.plot(x, values(initial, field), color=INITIAL_COLOR, ls='--', lw=1.1, label='Initial profile')
        line, = ax.plot(x, values(first, field), color=FIELD_COLORS[j % len(FIELD_COLORS)] if cfg['style']=='color' else 'black', lw=cfg['line_width'], label='Current profile')
        lines[field] = line
        ax.set_ylabel(factors[field][1])
        panel_title(ax, FIELDS[field].title, j, cfg)
        prettify_axes(ax, cfg, yscale=scale, xlabel=xlabel)
        lo, hi = bounds[field]
        if field in VIDEO['y_limits']:
            lo, hi = VIDEO['y_limits'][field]
        elif not math.isfinite(lo):
            lo, hi = (1e-12, 1.) if scale == 'log' else (-1., 1.)
        elif scale == 'log':
            pad = max(.05, .05*(math.log10(hi)-math.log10(lo)))
            lo, hi = 10**(math.log10(lo)-pad), 10**(math.log10(hi)+pad)
        else:
            pad = .06*(hi-lo) if hi > lo else max(abs(lo)*.06, 1e-12)
            lo, hi = lo-pad, hi+pad
        if cfg['annotate_mach_one'] and field in {'mach_s','mach_a'}:
            ax.axhline(1., color='gray', ls=':', lw=.9)
        ax.set_ylim(lo, hi)
        ax.set_autoscale_on(False)
        draw_atmosphere_regions(ax, cfg, coordinate=cfg['x_coordinate'])
    for ax in list(axes.flat)[len(fields):]: ax.set_visible(False)
    handles, labels = axes.flat[0].get_legend_handles_labels()
    legend = combined_legend_spec(fig, cfg, handles, labels)
    add_combined_legend(fig, legend, y=.005)
    title = fig.suptitle('', fontsize=13)
    output = output_directory(directory, dict(cfg, output_folder='figures')) / VIDEO['filename']
    temporary = output.with_name(output.stem + '.partial.mp4')
    writer = FFMpegWriter(fps=VIDEO['fps'], codec='libx264', extra_args=['-pix_fmt','yuv420p','-crf','18','-movflags','+faststart'])
    try:
        with writer.saving(fig, str(temporary), VIDEO['dpi']):
            for i, (_, _, path) in enumerate(selected, 1):
                s = read_binary(path)
                check_common_grid([first, s])
                for field, line in lines.items(): line.set_ydata(values(s, field))
                title.set_text(f'Solar wind evolution | t = {s.time*T_STAR_S/3600:.5g} h | t* = {s.time:.6g}\nStep {s.step} | Frame {i}/{len(selected)}')
                writer.grab_frame()
                if i % 10 == 0 or i == len(selected): print(f'[VIDEO] {i}/{len(selected)}', flush=True)
        temporary.replace(output)
    finally:
        plt.close(fig)
    print(f'[SAVED] {output}')
    print(f'[INFO] Duration: {len(selected)/VIDEO["fps"]:.2f} s')



def main_compare():
    if any(len(items) != 2 for items in (DATA_FILES, LABELS, RUN_OVERRIDES)):
        raise ValueError("Provide two filenames, two labels and two override dictionaries.")
    cfg = CONFIG
    setup_style(cfg["style"])
    runs = []
    for path, filename, label, overrides in zip(
            [FIRST_PATH, SECOND_PATH], DATA_FILES, LABELS, RUN_OVERRIDES):
        local = dict(cfg, **overrides)
        directory, data = collect_snapshots(Path(path), filename)
        pars = read_parameters(directory)
        pars["_dissipation_model"] = local["dissipation_model"]
        snap = nearest_snapshot(data, "last")
        runs.append((snap, pars, local, label, directory))
        print(f"[INFO] {label}: {directory}; {len(snap['r'])} cells; {time_label(snap, local)}")
    if not all(r[2]["dimensional"] == cfg["dimensional"] for r in runs):
        raise ValueError("Both runs must use the same display unit mode")
    if all(np.isfinite(r[0].time) for r in runs) and not np.isclose(runs[0][0].time, runs[1][0].time):
        warnings.warn("The selected solutions have different simulation times.")
    def plot_group(fields, stem, difference=False):
        if not fields: return
        ncol = min(2, len(fields)); nrow = math.ceil(len(fields)/ncol)
        w,h = cfg["panel_size"]
        fig, axes = plt.subplots(nrow,ncol,figsize=(w*ncol,h*nrow+1.2),squeeze=False)
        for j, field in enumerate(fields):
            ax = axes.flat[j]
            scale = scale_for(field,cfg)
            units = []
            profiles = []
            for i,(snap,pars,local,label,directory) in enumerate(runs):
                x,xlabel = x_axis(snap,cfg)
                factor,ylabel = field_units(field,pars,local)
                units.append(ylabel)
                y = field_values(snap,field,pars)*factor
                profiles.append((x, y.copy()))
                if difference:
                    continue
                y = np.where(np.isfinite(y) & ((y>0) if scale=="log" else True),y,np.nan)
                color = TIME_COLORS[i] if cfg["style"]=="color" else "black"
                ax.plot(x,y,color=color,ls=["-","--"][i],lw=cfg["line_width"],label=label)
                if cfg["show_initial_profiles"] and (directory/"initial_conditions.txt").is_file():
                    initial=read_text(directory/"initial_conditions.txt")
                    xi,_=x_axis(initial,cfg)
                    yi=field_values(initial,field,pars)*factor
                    if scale=="log": yi=np.where(yi>0,yi,np.nan)
                    ax.plot(xi,yi,color=color,ls=[":","-."][i],alpha=.45,lw=1,label=label+" (initial)")
            if units[0]!=units[1]: raise ValueError(f"Incompatible units for {field}")
            if difference:
                x1, y1 = profiles[0]
                x2, y2 = profiles[1]
                # Compare on the first grid, only inside the common interval.
                mask = (x1 >= x2[0]) & (x1 <= x2[-1])
                x = x1[mask]
                if not len(x):
                    raise ValueError(f"No common grid points for {field}")
                a = y1[mask]
                b = y2 if np.array_equal(x1, x2) else np.interp(x, x2, y2)
                delta = b - a
                mode = cfg["difference_mode"]
                ylabel = r"$\Delta$ " + units[0]
                if mode == "absolute":
                    delta = np.abs(delta)
                    ylabel = r"$|\Delta|$ " + units[0]
                elif mode == "relative_percent":
                    delta = np.divide(100 * delta, np.abs(a),
                                      out=np.full_like(delta, np.nan), where=a != 0)
                    ylabel = r"$\Delta$ [%]"
                elif mode != "signed":
                    raise ValueError(f"Unknown difference_mode: {mode}")
                if not np.isfinite(delta).any():
                    warnings.warn(f"No defined differences for {field}")
                    ax.text(.5, .5, "No defined differences", transform=ax.transAxes, ha="center")
                ax.plot(x, delta, marker="." if np.isfinite(delta).sum() == 1 else None, color=TIME_COLORS[0] if cfg["style"] == "color" else "black",
                        lw=cfg["line_width"], label=f"{LABELS[1]} - {LABELS[0]} ({mode.replace('_', ' ')})")
                ax.axhline(0, color="gray", ls=":", lw=1)
                scale = "linear"
                ax.set_ylabel(ylabel)
            else:
                ax.set_ylabel(units[0])
            panel_title(ax,FIELDS[field].title,j,cfg)
            if not difference and cfg["annotate_mach_one"] and field in {"mach_s","mach_a"}: ax.axhline(1,color="gray",ls=":")
            prettify_axes(ax,cfg,yscale=scale,xlabel=xlabel)
            draw_atmosphere_regions(ax,cfg,coordinate=cfg["x_coordinate"])
        for ax in list(axes.flat)[len(fields):]: ax.set_visible(False)
        handles,labels=axes.flat[0].get_legend_handles_labels()
        legend=combined_legend_spec(fig,cfg,handles,labels)
        fig.tight_layout(rect=(0,(legend[3]+.15)/fig.get_figheight(),1,.93))
        add_combined_legend(fig,legend,y=.01)
        if cfg["show_figure_header"]: fig.suptitle("Solar wind: solution difference" if difference else "Solar wind: solution comparison")
        export_if_requested(fig,stem,runs[0][4],cfg)
        if not cfg["show_figures"]:
            plt.close(fig)
        if not difference and cfg["make_difference_plots"]:
            plot_group(fields, stem + "_difference", difference=True)
    if cfg["make_dashboard"]: plot_group(cfg["dashboard_fields"],"comparison_overview")
    if cfg["make_turbulence_dashboard"]: plot_group(cfg["turbulence_fields"],"comparison_turbulence")
    for field in cfg["separate_fields"]: plot_group([field],"comparison_"+field)
    if cfg["make_speed_comparison"]: plot_group(cfg["speed_fields"],"comparison_speeds")
    if cfg["show_figures"]: plt.show()
    else: plt.close("all")


def load_multi_runs(paths, cfg, root):
    """Keep the original grid and the local parameters of every input file."""
    if isinstance(paths, (str, Path)) or not paths:
        raise ValueError("MULTI_PATHS должен содержать список путей к расчётам.")
    runs = []
    labels = set()
    for i, item in enumerate(paths, 1):
        label = None
        if isinstance(item, (list, tuple)):
            if len(item) != 2:
                raise ValueError(f"MULTI_PATHS[{i-1}]: ожидается пара (путь, подпись).")
            item, label = item
        if not isinstance(item, (str, Path)) or not str(item).strip():
            raise ValueError(f"MULTI_PATHS[{i-1}]: укажите непустой путь.")
        path = root / Path(item).expanduser()
        if path.is_dir():
            path = path / "results.txt"
        if not path.is_file():
            raise FileNotFoundError(f"MULTI_PATHS[{i-1}]: файл не найден: {path}")
        directory, data = collect_snapshots(path, None)
        snap = data[0]  # An explicit file always contains a single profile.
        pars = read_parameters(directory)
        pars["_dissipation_model"] = cfg["dissipation_model"]
        if not label:
            folder = directory.resolve().name
            label = folder if path.name == "results.txt" else f"{folder} / {path.name}"
        base = str(label).strip() or f"Run {i}"
        if base.startswith("_"):  # Matplotlib excludes such labels from legends.
            base = f"{i}. {base}"
        label = base
        suffix = 2
        while label in labels:
            label = f"{base} ({suffix})"
            suffix += 1
        labels.add(label)
        runs.append((snap, pars, label, directory))
        print(f"[{i}] {label}: {path} | {len(snap['r'])} cells | {time_label(snap, cfg)}")
    times = [s.time for s, *_ in runs if np.isfinite(s.time)]
    if times and not np.allclose(times, times[0]):
        warnings.warn("Профили соответствуют разным моментам времени. См. список файлов выше.")
    return runs


def multi_legend(fig, ax, cfg):
    """Fit the legend below the axes without shrinking the plot for large lists."""
    handles, labels = ax.get_legend_handles_labels()
    regions, names = atmosphere_legend_entries(fig, cfg)
    handles.extend(regions)
    labels.extend(names)
    width, height = fig.get_size_inches()
    columns = min(len(labels), max(1, int(cfg["atmosphere_legend_columns"])))
    while True:
        legend = fig.legend(handles, labels, loc="lower center", ncol=columns,
                            borderaxespad=0.5, columnspacing=1.5, handletextpad=0.6)
        bounds = legend.get_window_extent().transformed(fig.dpi_scale_trans.inverted())
        if bounds.width <= width - .3 or columns == 1:
            break
        legend.remove()
        columns -= 1
    bottom = bounds.height + .22
    fig.set_size_inches(max(width, bounds.width + .3), height + bottom)
    fig.tight_layout(rect=(0, bottom / fig.get_figheight(), 1, 1))


def main_compare_multi(paths, fields, root):
    cfg = CONFIG
    if isinstance(fields, str):
        fields = [fields]
    if not fields:
        raise ValueError("Выберите хотя бы одну величину в MULTI_FIELDS.")
    fields = list(dict.fromkeys(fields))
    for field in fields:
        if field not in FIELDS:
            raise ValueError(f"Неизвестная величина {field!r}. Доступны: {', '.join(FIELDS)}")
    setup_style(cfg["style"])
    runs = load_multi_runs(paths, cfg, root)
    colors = plt.get_cmap("tab10").colors
    styles = []
    for i in range(len(runs)):
        style = curve_style(i, len(runs), cfg)
        if cfg["style"] == "color":
            style["color"] = colors[i % len(colors)]
            if i >= len(colors):
                style["linestyle"] = LINE_STYLES[(i + i // len(colors)) % len(LINE_STYLES)]
        else:
            style["color"] = "black"
        styles.append(style)

    for field in fields:
        scale = scale_for(field, cfg)
        fig, ax = plt.subplots(figsize=cfg["figure_size"])
        try:
            any_valid = False
            for (snap, pars, label, _), style in zip(runs, styles):
                x, xlabel = x_axis(snap, cfg)
                factor, ylabel = field_units(field, pars, cfg)
                y = field_values(snap, field, pars) * factor
                valid = np.isfinite(y)
                if scale == "log":
                    valid &= y > 0
                if not valid.any():
                    warnings.warn(f"{label}: нет значений {field} для шкалы {scale}.")
                    continue
                any_valid = True
                ax.plot(x, np.where(valid, y, np.nan), label=label, zorder=4, **style)
            if not any_valid:
                warnings.warn(f"График {field} пропущен: нет данных для отображения.")
                plt.close(fig)
                continue
            if cfg["annotate_mach_one"] and field in {"mach_s", "mach_a"}:
                ax.axhline(1, color="gray", ls=":", lw=1)
            ax.set_ylabel(ylabel, labelpad=7)
            panel_title(ax, FIELDS[field].title, cfg=cfg)
            if cfg["show_atmosphere_regions"]:
                ax.margins(y=.05 + cfg["atmosphere_strip_fraction"])
            prettify_axes(ax, cfg, yscale=scale, xlabel=xlabel)
            draw_atmosphere_regions(ax, cfg, coordinate=cfg["x_coordinate"])
            multi_legend(fig, ax, cfg)
            export_if_requested(fig, "multi_" + field, runs[0][3], cfg)
        except Exception:
            plt.close(fig)
            raise
        if not cfg["show_figures"]:
            plt.close(fig)
    if cfg["show_figures"]:
        plt.show()


def main(argv=None):
    global CONFIG
    mode = MODE.strip().upper()
    if mode == "PICTURES":
        CONFIG = PICTURE_CONFIG
        main_pictures()
    elif mode == "VIDEO":
        CONFIG = dict(PICTURE_CONFIG, **VIDEO_PLOT)
        main_video()
    elif mode in {"COMPARE", "COMPARISON"}:
        CONFIG = COMPARE_CONFIG
        main_compare()
    elif mode in {"COMPARE_MULTI", "COMPARE2"}:
        CONFIG = MULTI_CONFIG.copy()
        paths = MULTI_PATHS
        fields = MULTI_FIELDS
        root = Path(__file__).resolve().parent
        if argv:
            import argparse
            parser = argparse.ArgumentParser(description="Сравнение профилей AWSoM1D")
            parser.add_argument("paths", nargs="*", help="Папки расчётов или файлы профилей")
            parser.add_argument("--fields", nargs="+", choices=list(FIELDS), help="Величины для сравнения")
            parser.add_argument("--no-show", action="store_true", help="Сохранить без показа окон")
            args = parser.parse_args(argv)
            if args.paths:
                paths = args.paths
                root = Path.cwd()
            fields = args.fields or fields
            if args.no_show:
                CONFIG.update(show_figures=False, save_figures=True)
        main_compare_multi(paths, fields, root)
    else:
        raise ValueError("Select PICTURES, VIDEO, COMPARE or COMPARE_MULTI.")


if __name__ == "__main__":
    import sys
    main(sys.argv[1:])
