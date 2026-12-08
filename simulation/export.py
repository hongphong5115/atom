"""Export full recorded data to Excel and supplemental LAMMPS plots."""
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from analyze import COLORS, FIGURES, RADII, RESULTS, load_csv


def export_workbook():
    workbook = Workbook()
    guide = workbook.active
    guide.title = "Hướng dẫn"
    for row in [
        ("Bảng", "Nội dung"),
        ("Tổng hợp", "Thành phần, ổn định nhiệt và cơ tính; strain là biến dạng kỹ thuật dạng tỷ số."),
        ("CB rN", "Nhiệt động LAMMPS trong giai đoạn cân bằng; lấy mẫu 0,1 ps."),
        ("Kéo rN", "Nhiệt động LAMMPS trong giai đoạn kéo; lấy mẫu 0,01 ps."),
        ("OVITO rN", "Phân tích PTM và DXA; lấy mẫu 0,2 ps. FCC/BCC/HCP/Others là tỷ phần dạng tỷ số."),
        ("Đơn vị", "ps (thời gian), K (nhiệt độ), eV (tổng thế năng), Å (chiều dài), bar (áp suất), GPa (ứng suất), m⁻² (mật độ)."),
        ("Dấu ứng suất", "stress_GPa = -Pzz_bar/10 000. Dấu dương biểu thị kéo."),
    ]:
        guide.append(row)

    def add_sheet(title, path):
        sheet = workbook.create_sheet(title)
        with path.open(newline="") as stream:
            rows = csv.reader(stream)
            sheet.append(next(rows))
            for row in rows:
                values = []
                for value in row:
                    if value == "":
                        values.append(None)
                    elif value in {"True", "False"}:
                        values.append(value == "True")
                    else:
                        values.append(float(value) if any(c in value.lower() for c in ".e") else int(value))
                sheet.append(values)
        sheet.auto_filter.ref = sheet.dimensions

    add_sheet("Tổng hợp", RESULTS / "summary.csv")
    for radius in RADII:
        folder = RESULTS / f"r{radius}"
        for prefix, filename in (("CB", "equilibrium"), ("Kéo", "tension"), ("OVITO", "microstructure")):
            add_sheet(f"{prefix} r{radius}", folder / f"{filename}.csv")

    for sheet in workbook:
        sheet.freeze_panes = "A2"
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="24527A")
            width = (100 if cell.column == 2 else 20) if sheet == guide else max(14, len(cell.value) + 2)
            sheet.column_dimensions[cell.column_letter].width = width
    path = RESULTS / "Bang-du-lieu-MSE3141.xlsx"
    workbook.save(path)


def export_thermo():
    for stage, label in (("equilibrium", "cân bằng"), ("tension", "kéo")):
        groups = (
            (("Lx_A", "Ly_A", "Lz_A"), ("Lx (Å)", "Ly (Å)", "Lz (Å)"), "box"),
            (("Pxx_bar", "Pyy_bar", "Pzz_bar"), ("Pxx (bar)", "Pyy (bar)", "Pzz (bar)"), "pressure"),
        )
        if stage == "tension":
            groups += ((("T_K", "PE_eV", "strain"),
                        ("Nhiệt độ (K)", "Tổng thế năng (eV)", "Biến dạng kỹ thuật"), "state"),)
        cases = [load_csv(RESULTS / f"r{radius}/{stage}.csv") for radius in RADII]
        for fields, labels, name in groups:
            figure, axes = plt.subplots(3, 1, figsize=(8.2, 7.6), sharex=True, layout="constrained")
            for ax, field, ylabel in zip(axes, fields, labels):
                for radius, color, data in zip(RADII, COLORS, cases):
                    ax.plot(data["time_ps"], data[field], linewidth=0.75, color=color, label=f"r = {radius}")
                ax.set_ylabel(ylabel)
                ax.grid(alpha=0.2)
            axes[0].legend(ncols=4)
            axes[-1].set_xlabel(f"Thời gian {label} (ps)")
            figure.savefig(FIGURES / f"lammps-{stage}-{name}.pdf")
            plt.close(figure)


if __name__ == "__main__":
    export_workbook()
    export_thermo()
