"""Export full recorded data to Excel and supplemental LAMMPS plots."""
import csv
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from openpyxl import Workbook
from openpyxl.chart import Reference, ScatterChart, Series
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

    mechanics = workbook.create_sheet("Tính cơ tính")
    mechanics.append(("r", "E (GPa)", "Hệ số chặn (GPa)", "R²", "Chảy 0,2% (GPa)",
                      "Biến dạng chảy", "Cực đại (GPa)", "Biến dạng cực đại"))
    marks = workbook.create_sheet("Mốc ảnh PTM")
    marks.append(("r", "Mốc", "Bước", "Thời gian (ps)", "Biến dạng kỹ thuật",
                  "FCC", "BCC", "HCP", "Others", "Mật độ đường lệch (m⁻²)"))
    charts = workbook.create_sheet("Đồ thị cơ học")
    chart = ScatterChart()
    chart.title = "Ứng suất kéo theo biến dạng"
    chart.x_axis.title = "Biến dạng kỹ thuật"
    chart.y_axis.title = "Ứng suất kéo (GPa)"
    chart.x_axis.numFmt = "0%"
    chart.width, chart.height = 25, 14
    for radius in RADII:
        folder = RESULTS / f"r{radius}"
        meta = json.loads((folder / "mechanics.json").read_text())
        mechanics.append(tuple(meta[key] for key in (
            "radius", "E_GPa", "intercept_GPa", "fit_r2", "yield_GPa", "yield_strain", "peak_GPa", "peak_strain")))
        data = load_csv(folder / "tension.csv")
        calc = workbook.create_sheet(f"Offset r{radius}")
        calc.append(("Bước", "Biến dạng", "Ứng suất (GPa)", "Hồi quy đàn hồi (GPa)",
                     "Đường lệch 0,2% (GPa)", "Chênh ứng suất (GPa)", "Dùng hồi quy"))
        for index, observation in enumerate(data, 2):
            strain, stress = float(observation["strain"]), float(observation["stress_GPa"])
            row = mechanics.max_row
            offset = 0.002
            calc.append((int(observation["step"]), strain, stress,
                         f"='Tính cơ tính'!B{row}*B{index}+'Tính cơ tính'!C{row}",
                         f"='Tính cơ tính'!B{row}*(B{index}-{offset})+'Tính cơ tính'!C{row}",
                         f"=C{index}-E{index}", strain <= 0.005 + 1e-10))
        elastic_count = int(sum(data["strain"] <= 0.005 + 1e-10))
        limit = (min(float(data["strain"][-1]), 1.18 * meta["yield_strain"])
                 if meta["yield_strain"] is not None else float(data["strain"][-1]))
        yield_count = int(sum(data["strain"] <= limit))
        for title, column, count, start, position in (
            ("Hồi quy đàn hồi (0–0,5%)", 4, elastic_count, 2, "I2"),
            ("Ứng suất chảy theo đường lệch 0,2%", 5, yield_count, 22, "I29"),
        ):
            detail = ScatterChart(scatterStyle="line")
            detail.title = f"{title} · r={radius}"
            detail.x_axis.title = "Biến dạng kỹ thuật"
            detail.x_axis.numFmt = "0.0%"
            detail.y_axis.title = "Ứng suất kéo (GPa)"
            detail.x_axis.scaling.min = 0
            detail.x_axis.scaling.max = 0.005 if column == 4 else limit
            detail.width, detail.height = 21, 13
            for y_col, first_row, label, rgb in (
                (3, 2, "Mô phỏng", "3574A5"),
                (column, start, "Hồi quy" if column == 4 else "Đường lệch 0,2%", "C45F1A"),
            ):
                trace = Series(Reference(calc, min_col=y_col, min_row=first_row, max_row=count+1),
                               Reference(calc, min_col=2, min_row=first_row, max_row=count+1), title=label)
                trace.graphicalProperties.line.solidFill = rgb
                if y_col != 3:
                    trace.graphicalProperties.line.prstDash = "dash"
                detail.series.append(trace)
            calc.add_chart(detail, position)
        tension = workbook[f"Kéo r{radius}"]
        series = Series(Reference(tension, min_col=12, min_row=2, max_row=tension.max_row),
                        Reference(tension, min_col=11, min_row=2, max_row=tension.max_row), title=f"r={radius}")
        series.graphicalProperties.line.width = 16000
        chart.series.append(series)
        local = load_csv(folder / "microstructure.csv")
        for state in meta["snapshots"]:
            datum = local[state["step"] // 200]
            marks.append((radius, state["title"], state["step"], float(datum["time_ps"]),
                          state["strain"], *(float(datum[key]) for key in ("FCC", "BCC", "HCP", "Others", "density_m2"))))
    charts["A1"] = "Đường ứng suất–biến dạng từ bốn bảng kéo."
    charts.add_chart(chart, "A3")
    guide.append(("Tính cơ tính / Offset rN", "Hệ số hồi quy, điểm chảy, cực đại và công thức đường lệch theo từng hàng."))
    guide.append(("Mốc ảnh PTM", "Khung quỹ đạo, tỷ phần cấu trúc và mật độ đường lệch tương ứng với ảnh trong PDF."))
    guide.append(("Đồ thị cơ học", "Biểu đồ XY dùng trực tiếp các cột biến dạng và ứng suất trong bốn bảng kéo."))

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
