"""Extract mechanical properties and OVITO PTM/DXA results."""
import argparse
import json
from itertools import combinations, product
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np
from ovito.io import import_file
from ovito.modifiers import DislocationAnalysisModifier, PolyhedralTemplateMatchingModifier

from run import N_ATOMS, ROOT, write_csv

RADII = (1, 3, 5, 7)
RESULTS = ROOT / "results"
FIGURES = ROOT / "report/figures"
PHASES = ("FCC", "BCC", "HCP", "Others")
COLORS = ("#3574a5", "#c45f1a", "#459053", "#72748a")
PHASE_COLORS = ("#d9dde0", *COLORS[1:])


def load_csv(path):
    return np.genfromtxt(path, delimiter=",", names=True)


def mechanical(data):
    strain, stress = data["strain"], data["stress_GPa"]
    elastic = strain <= 0.005 + 1e-10
    slope, intercept = np.polyfit(strain[elastic], stress[elastic], 1)
    fitted = slope * strain[elastic] + intercept
    r2 = 1 - np.sum((stress[elastic]-fitted)**2) / np.sum((stress[elastic]-stress[elastic].mean())**2)
    offset = stress - (slope * (strain - 0.002) + intercept)
    # Require five consecutive samples below the offset line to reject short thermal excursions.
    yield_strain = yield_stress = None
    for k in range(1, len(strain) - 4):
        if strain[k] >= 0.002 and offset[k-1] >= 0 and offset[k] < 0 and np.all(offset[k:k+5] < 0):
            fraction = offset[k-1] / (offset[k-1] - offset[k])
            yield_strain = float(strain[k-1] + fraction * (strain[k] - strain[k-1]))
            yield_stress = float(stress[k-1] + fraction * (stress[k] - stress[k-1]))
            break
    peak = int(np.argmax(stress))
    return dict(E_GPa=float(slope), intercept_GPa=float(intercept), fit_r2=float(r2),
                yield_strain=yield_strain, yield_GPa=yield_stress, peak_GPa=float(stress[peak]),
                peak_strain=float(strain[peak]), peak_at_end=bool(peak == len(strain)-1))


def phase_types(data):
    structure = np.asarray(data.particles["Structure Type"])
    types = PolyhedralTemplateMatchingModifier.Type
    labels = np.full(structure.size, 3)
    for i, kind in enumerate((types.FCC, types.BCC, types.HCP)):
        labels[structure == int(kind)] = i
    return labels


def analyze_case(radius):
    work = RESULTS / f"r{radius}"
    meta = json.loads((work / "complete.json").read_text())
    data = load_csv(work / "tension.csv")
    metrics = mechanical(data)
    trajectory = work / "tension.lammpstrj"
    if not trajectory.exists():
        trajectory = trajectory.with_suffix(".lammpstrj.gz")
    ptm = import_file(str(trajectory))
    ptm.modifiers.append(PolyhedralTemplateMatchingModifier(rmsd_cutoff=0.1))
    dxa = import_file(str(trajectory))
    dxa.modifiers.append(DislocationAnalysisModifier(input_crystal_structure=DislocationAnalysisModifier.Lattice.FCC))
    assert ptm.source.num_frames == dxa.source.num_frames == 101
    rows = []
    for frame in range(ptm.source.num_frames):
        structure = ptm.compute(frame)
        labels = phase_types(structure)
        counts = np.bincount(labels, minlength=4)
        assert len(labels) == counts.sum() == N_ATOMS
        species = np.asarray(structure.particles["Particle Type"])
        assert np.count_nonzero(species == 2) == meta["copper"]
        defects = dxa.compute(frame)
        length = float(defects.attributes["DislocationAnalysis.total_line_length"])
        step = int(structure.attributes["Timestep"])
        assert step == 200 * frame
        strain = float(data["strain"][step // 10])
        assert abs(structure.cell[2, 2] / data["Lz_A"][0] - (1 + strain)) < 1e-8
        rows.append([step, step * 0.001, strain, *map(int, counts), *(counts / N_ATOMS),
                     length, length / defects.cell.volume * 1e20])
    write_csv(work / "microstructure.csv",
              "step time_ps strain FCC_count BCC_count HCP_count Others_count FCC BCC HCP Others length_A density_m2".split(),
              rows)
    peak_dxa_frame = int(np.argmax(np.array(rows)[:, -1]))
    defect_state = dxa.compute(peak_dxa_frame)
    center = np.asarray(defect_state.cell)[:, 3] + np.asarray(defect_state.cell)[:, :3].diagonal() / 2
    lines = []
    for line_index, line in enumerate(defect_state.dislocations.lines):
        points = np.asarray(line.points) - center
        for point_index, (x, y, z) in enumerate(points):
            lines.append((line_index, point_index, x, y, z))
    write_csv(work / "dxa-peak-lines.csv", ["line", "point", "x_A", "y_A", "z_A"], lines)
    metrics["max_density_frame_strain"] = rows[peak_dxa_frame][2]
    states = [("Sau cân bằng", 0.), ("Cực đại", metrics["peak_strain"]), ("Cuối phép kéo", 0.2)]
    if metrics["yield_strain"] is not None:
        states.insert(1, ("Gần điểm chảy", metrics["yield_strain"]))
    snapshots = []
    frame_strains = np.array(rows)[:, 2]
    for title, value in states:
        frame = int(np.argmin(np.abs(frame_strains - value)))
        snapshots.append(dict(title=title, step=rows[frame][0], strain=rows[frame][2]))
    plot_structure(radius, ptm, snapshots)
    (work / "mechanics.json").write_text(json.dumps({**meta, **metrics, "snapshots": snapshots}, ensure_ascii=False, indent=2))


def plot_structure(radius, ptm, snapshots):
    figure, axes = plt.subplots(2, 2, figsize=(8.2, 7.6), layout="constrained")
    legend = [plt.Line2D([], [], marker="o", color=color, markeredgecolor="#92999f" if name == "FCC" else color,
                         linestyle="none", label=name)
              for color, name in zip(PHASE_COLORS, PHASES)]
    for ax in axes.flat:
        ax.set_visible(False)
    for ax, state in zip(axes.flat, snapshots):
        structure = ptm.compute(state["step"] // 200)
        positions = np.asarray(structure.particles.positions)
        cell = np.asarray(structure.cell)
        centered = positions - (cell[:, 3] + cell[:, :3].diagonal() / 2)
        slab = abs(centered[:, 1]) <= 1.76
        labels = phase_types(structure)
        ax.set_visible(True)
        for index, color in enumerate(PHASE_COLORS):
            selected = slab & (labels == index)
            ax.scatter(centered[selected, 0], centered[selected, 2], c=color, s=6,
                       linewidths=.25 if index == 0 else 0, edgecolors="#92999f" if index == 0 else "none")
        ax.set(xlim=(-35, 35), ylim=(-35, 35), xlabel="x (Å)", ylabel="z (Å)",
               title=f"{state['title']} · ε = {100*state['strain']:.1f}%", aspect="equal")
    figure.legend(handles=legend, loc="outside lower center", ncols=4)
    figure.savefig(FIGURES / f"structure-r{radius}.png", dpi=170)
    plt.close(figure)


def plot_models():
    fig, axes = plt.subplots(2, 2, figsize=(7, 6), sharex=True, sharey=True, layout="constrained")
    for radius, ax in zip(RADII, axes.flat):
        path = RESULTS / f"r{radius}/structure.lmp"
        rows = path.read_text().split("Atoms # atomic", 1)[1]
        atoms = np.loadtxt(rows.splitlines())
        center = 56.32 / 2
        slab = abs(atoms[:, 3] - center) < 1.76
        for kind, label, color in ((1, "Ni", "#3574a5"), (2, "Cu", "#e4a11b")):
            selected = slab & (atoms[:, 1] == kind)
            ax.scatter(atoms[selected, 2] - center, atoms[selected, 4] - center,
                       color=color, label=label, s=8, linewidths=0)
        ax.set_title(f"r = {radius}")
        ax.set_aspect("equal")
    fig.supxlabel("x (Å)")
    fig.supylabel("z (Å)")
    fig.legend(*axes.flat[0].get_legend_handles_labels(), loc="outside upper center", ncols=2)
    fig.savefig(FIGURES / "models.pdf")
    plt.close(fig)



def plot_models_3d():
    fig, axes = plt.subplots(2, 2, figsize=(8.2, 8.2), subplot_kw={"projection": "3d"},
                             layout="constrained")
    side = 16 * 3.520
    corners = np.array(list(product((0, side), repeat=3)))
    for radius, ax in zip(RADII, axes.flat):
        path = RESULTS / f"r{radius}/structure.lmp"
        atoms = np.loadtxt(path.read_text().split("Atoms # atomic", 1)[1].splitlines())
        copper = atoms[atoms[:, 1] == 2, 2:]
        nickel = atoms[atoms[:, 1] == 1, 2:]
        # Draw three outer lattice planes sparsely so the core remains visible.
        shell = (nickel[:, 0] == 0) | (nickel[:, 1] == 0) | (nickel[:, 2] == 0)
        ax.scatter(*nickel[shell][::3].T, s=3, color="#3574a5", alpha=0.22, depthshade=False)
        ax.scatter(*copper.T, s=2, color="#e4a11b", alpha=0.76, depthshade=False, rasterized=True)
        for first, second in combinations(corners, 2):
            if np.count_nonzero(first != second) == 1:
                ax.plot(*np.stack((first, second)).T, color="#3574a5", linewidth=0.7, alpha=0.6)
        ax.set(xlim=(0, side), ylim=(0, side), zlim=(0, side), title=f"r = {radius}",
               xlabel="x (Å)", ylabel="y (Å)", zlabel="z (Å)")
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=23, azim=-62)
    fig.legend(handles=[
        plt.Line2D([], [], color="#3574a5", marker="o", linestyle="none", label="Ni (một phần mặt ngoài)"),
        plt.Line2D([], [], color="#e4a11b", marker="o", linestyle="none", label="Cu"),
    ], loc="outside lower center", ncols=2)
    fig.savefig(FIGURES / "models-3d.pdf", dpi=200)
    plt.close(fig)


def plot_dislocation_images():
    figure, axes = plt.subplots(2, 2, figsize=(8.2, 7.5), layout="constrained")
    for radius, ax in zip(RADII, axes.flat):
        work = RESULTS / f"r{radius}"
        result = json.loads((work / "mechanics.json").read_text())
        line_path = work / "dxa-peak-lines.csv"
        data = np.atleast_1d(load_csv(line_path)) if len(line_path.read_text().splitlines()) > 1 else []
        if len(data):
            for line in np.unique(data["line"]):
                points = data[data["line"] == line]
                ax.plot(points["x_A"], points["z_A"], linewidth=0.8, alpha=0.8)
        else:
            ax.text(0.5, 0.5, "DXA không phát hiện đường lệch", ha="center", transform=ax.transAxes)
        ax.set(title=f"r = {radius} · ε = {100*result['max_density_frame_strain']:.1f}%",
               xlabel="x (Å)", ylabel="z (Å)", aspect="equal", xlim=(-38, 38), ylim=(-38, 38))
        ax.grid(alpha=0.2)
    figure.savefig(FIGURES / "dxa-networks.pdf")
    plt.close(figure)


def plot_elastic_fits():
    fit_fig, fit_axes = plt.subplots(2, 2, figsize=(8.2, 6.2), layout="constrained")
    yield_fig, yield_axes = plt.subplots(2, 2, figsize=(8.2, 6.2), layout="constrained")
    for radius, fit_ax, yield_ax in zip(RADII, fit_axes.flat, yield_axes.flat):
        work = RESULTS / f"r{radius}"
        data = load_csv(work / "tension.csv")
        metrics = json.loads((work / "mechanics.json").read_text())
        strain, stress = data["strain"], data["stress_GPa"]
        slope, intercept = metrics["E_GPa"], metrics["intercept_GPa"]
        elastic = (strain >= -1e-10) & (strain <= 0.005 + 1e-10)
        fit_ax.scatter(strain[elastic], stress[elastic], s=12, color="#3574a5", label="Điểm mô phỏng")
        x_fit = np.array([0, 0.005])
        fit_ax.plot(x_fit, slope*x_fit + intercept, "--", color="#c45f1a", label="Hồi quy tuyến tính")
        sign = "+" if intercept >= 0 else "−"
        annotation = f"σ = {slope:.2f}ε {sign} {abs(intercept):.3f}\nR² = {metrics['fit_r2']:.3f}"
        fit_ax.text(.04, .94, annotation, transform=fit_ax.transAxes, va="top", fontsize=9,
                    bbox=dict(facecolor="white", alpha=.9, edgecolor="none"))
        fit_ax.set_ylim(top=max(stress[elastic]) + .30)
        fit_ax.set_xlim(-.0002, .0052)
        point = metrics["yield_strain"]
        end = min(strain[-1], (point * 1.18 if point is not None else strain[-1]))
        select = strain <= end
        yield_ax.plot(strain[select], stress[select], color="#3574a5", label="Đường mô phỏng")
        offset_x = np.array([0.002, end])
        yield_ax.plot(offset_x, slope*(offset_x - 0.002) + intercept, "--", color="#c45f1a",
                      label="Đường lệch 0,2%")
        if point is not None:
            y = metrics["yield_GPa"]
            yield_ax.scatter(point, y, color="#c45f1a", marker="x", s=55, zorder=4)
            yield_ax.annotate(f"{y:.2f} GPa", (point, y), xytext=(-5, -14),
                              textcoords="offset points", ha="right", fontsize=9)
        yield_ax.set_xlim(0, end)
        for ax in (fit_ax, yield_ax):
            ax.set(title=f"r = {radius}", xlabel="Biến dạng kỹ thuật", ylabel="Ứng suất (GPa)")
            ax.xaxis.set_major_formatter(PercentFormatter(xmax=1))
            ax.grid(alpha=.2)
    for figure, axes, name in ((fit_fig, fit_axes, "elastic-fit"), (yield_fig, yield_axes, "yield-offset")):
        figure.legend(*axes.flat[0].get_legend_handles_labels(), ncols=2, loc="outside upper center")
        figure.savefig(FIGURES / f"{name}.pdf")
        plt.close(figure)


def plot_summary():
    plot_elastic_fits()
    plot_models()
    plot_models_3d()
    plot_dislocation_images()
    eq_fig, eq_axes = plt.subplots(2, 1, figsize=(8.5, 6.5), sharex=True, layout="constrained")
    stress_fig, stress_ax = plt.subplots(figsize=(8.5, 4.7), layout="constrained")
    phase_fig, phase_axes = plt.subplots(2, 2, figsize=(8.5, 6), sharex=True, sharey=True, layout="constrained")
    defect_fig, defect_axes = plt.subplots(2, 1, figsize=(8.5, 6.5), sharex=True, layout="constrained")
    metrics = []
    for radius, color, ax in zip(RADII, COLORS, phase_axes.flat):
        work = RESULTS / f"r{radius}"
        eq = load_csv(work / "equilibrium.csv")
        tension = load_csv(work / "tension.csv")
        phases = load_csv(work / "microstructure.csv")
        result = json.loads((work / "mechanics.json").read_text())
        metrics.append(result)
        label = f"r = {radius}"
        for eq_ax, field in zip(eq_axes, ("PE_eV", "T_K")):
            eq_ax.plot(eq["time_ps"], eq[field], color=color, label=label, linewidth=0.85)
        stress_ax.plot(tension["strain"], tension["stress_GPa"], color=color, label=label, linewidth=0.85)
        for marker, suffix in (("o", "peak"), ("x", "yield")):
            if result[f"{suffix}_strain"] is not None:
                stress_ax.scatter(result[f"{suffix}_strain"], result[f"{suffix}_GPa"], color=color, marker=marker, s=30)
        for name, phase_color in zip(PHASES, ("#92999f", *PHASE_COLORS[1:])):
            ax.plot(phases["time_ps"], phases[name], color=phase_color, label=name)
        ax.set_title(label)
        ax.yaxis.set_major_formatter(PercentFormatter(xmax=1))
        for defect_ax, field in zip(defect_axes, ("length_A", "density_m2")):
            defect_ax.plot(phases["strain"], phases[field], color=color, label=label)
    for ax, title in zip(eq_axes, ("Tổng thế năng (eV)", "Nhiệt độ (K)")):
        ax.set_ylabel(title)
    eq_axes[0].legend(ncols=4)
    eq_axes[1].axhline(300, linestyle=":", color="gray", linewidth=0.8)
    eq_axes[-1].set_xlabel("Thời gian cân bằng (ps)")
    stress_ax.set(xlabel="Biến dạng kỹ thuật", ylabel="Ứng suất kéo (GPa)")
    stress_ax.xaxis.set_major_formatter(PercentFormatter(xmax=1))
    stress_ax.legend()
    phase_fig.supxlabel("Thời gian kéo (ps)")
    phase_fig.supylabel("Tỷ phần nguyên tử")
    phase_fig.legend(*phase_axes.flat[0].get_legend_handles_labels(), loc="outside upper center", ncols=4)
    defect_axes[0].set_ylabel("Chiều dài đường lệch (Å)")
    defect_axes[1].set_ylabel("Mật độ đường lệch (m⁻²)")
    defect_axes[1].set_xlabel("Biến dạng kỹ thuật")
    defect_axes[1].xaxis.set_major_formatter(PercentFormatter(xmax=1))
    defect_axes[0].legend(ncols=4)
    for figure, name in zip((eq_fig, stress_fig, phase_fig, defect_fig), ("equilibrium", "stress", "phases", "dislocations")):
        for ax in figure.axes:
            ax.grid(alpha=0.2)
        figure.savefig(FIGURES / f"{name}.pdf")
        plt.close(figure)
    fields = ["radius", "copper", "nickel", "equilibration_ps", "stable", "average_T_K",
              "E_GPa", "fit_r2", "yield_strain", "yield_GPa", "peak_strain", "peak_GPa", "peak_at_end"]
    write_csv(RESULTS / "summary.csv", fields, [[case[key] for key in fields] for case in metrics])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=["1", "3", "5", "7", "summary"])
    case = parser.parse_args().case
    FIGURES.mkdir(parents=True, exist_ok=True)
    if case == "summary":
        plot_summary()
    else:
        analyze_case(int(case))
