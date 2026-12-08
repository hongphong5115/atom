"""Generate Vietnamese LaTeX results from verified simulation data."""
import json

import numpy as np

from analyze import RADII, RESULTS, load_csv
from run import ROOT

REPORT = ROOT / "report"


def decimal(value, digits=2):
    if value is None:
        return "—"
    return f"{value:.{digits}f}".replace(".", "{,}")


def pct(value, digits=2):
    return "—" if value is None else f"${decimal(100*value, digits)}$\\%"


def scalar(value, digits=2):
    return "—" if value is None else f"${decimal(value, digits)}$"


def generate():
    metrics = [json.loads((RESULTS / f"r{r}/mechanics.json").read_text()) for r in RADII]
    blocks = {}
    blocks["balanceresults"] = lines = [
        r"\begin{table}[H]\centering",
        r"\caption{Thành phần và trạng thái cuối cân bằng. Nhiệt độ là trung bình 5 ps cuối.}",
        r"\begin{tabular}{rrrrrr}\toprule",
        r"$r$ & Cu & Ni & Tỷ phần Cu & Thời gian (ps) & $T$ (K)\\\midrule",
    ]
    for case in metrics:
        stable = "" if case["stable"] else r"\textsuperscript{*}"
        total = case["copper"] + case["nickel"]
        lines.append(" & ".join([str(case["radius"]), str(case["copper"]), str(case["nickel"]),
                                 pct(case["copper"]/total), scalar(case["equilibration_ps"], 0),
                                 scalar(case["average_T_K"]) + stable]) + r"\\")
    lines.extend([
        r"\bottomrule\end{tabular}\end{table}",
        r"\plot{equilibrium.pdf}{0.92}{Tổng thế năng và nhiệt độ trong quá trình cân bằng. Đường chấm là mức 300 K.}",
    ])
    blocks["modelresults"] = [
        r"\plot{models-3d.pdf}{0.83}{Phối cảnh 3D từ tọa độ Atomsk. Màu vàng là Cu. Chỉ hiện một phần nguyên tử Ni ở mặt ngoài để thấy lõi.}",
        r"\plot{models.pdf}{0.73}{Tiết diện qua tâm của bốn mô hình ban đầu. Lõi Cu xuyên theo trục $y$.}",
    ]
    unstable = [str(c["radius"]) for c in metrics if not c["stable"]]
    if unstable:
        lines.append("Dấu * chỉ mẫu chưa đạt tiêu chí cân bằng ở 100 ps. "
                     + "Các mẫu có bán kính " + ", ".join(unstable) + " cần được diễn giải với giới hạn này.")
    else:
        lines.append("Cả bốn mẫu đạt các tiêu chí ổn định giữa hai cửa sổ 5 ps cuối. "
                     "Tổng thế năng phụ thuộc vào thành phần và được dùng để theo dõi sự ổn định của từng mẫu.")
    blocks["tensionresults"] = lines = [
        r"\section{Đáp ứng cơ học}",
        r"\plot{stress.pdf}{1}{Ứng suất kéo theo biến dạng kỹ thuật. Dấu tròn đánh dấu cực đại, dấu chéo là điểm chảy quy ước.}",
        r"\plot{elastic-fit.pdf}{1}{Đường hồi quy tuyến tính trong cửa sổ biến dạng 0--0,5\%. Phương trình dùng biến dạng dạng tỷ số và ứng suất GPa. Độ dốc là mô-đun Young.}",
        r"\plot{yield-offset.pdf}{1}{Đường song song với hồi quy đàn hồi, dịch 0,2 điểm phần trăm theo biến dạng. Dấu chéo chỉ giao điểm dùng để xác định ứng suất chảy.}",
        r"\begin{table}[H]\centering",
        r"\caption{Cơ tính xác định từ quỹ đạo của mỗi mẫu.}",
        r"\begin{tabular}{rrrrrrr}\toprule",
        r"$r$ & $E$ (GPa) & $R^2$ & $\sigma_{0.2}$ (GPa) & $\varepsilon_{0.2}$ & $\sigma_{\max}$ (GPa) & $\varepsilon_{\max}$\\\midrule",
    ]
    for c in metrics:
        lines.append(" & ".join([str(c["radius"]), scalar(c["E_GPa"]), scalar(c["fit_r2"], 3),
                                 scalar(c["yield_GPa"]), pct(c["yield_strain"]),
                                 scalar(c["peak_GPa"]), pct(c["peak_strain"])]) + r"\\")
    lines.append(r"\bottomrule\end{tabular}\end{table}")
    for key, label in (("E_GPa", "Mô-đun Young"), ("peak_GPa", "Ứng suất cực đại")):
        values = [c[key] for c in metrics]
        lo = min(metrics, key=lambda c: c[key])
        hi = max(metrics, key=lambda c: c[key])
        trend = ("tăng theo bán kính" if np.all(np.diff(values) > 0) else
                 "giảm theo bán kính" if np.all(np.diff(values) < 0) else "biến thiên không đơn điệu theo bán kính")
        lines.append(f"{label} {trend}, từ {scalar(lo[key])} GPa ($r={lo['radius']}$) "
                     f"đến {scalar(hi[key])} GPa ($r={hi['radius']}$).")
    if any(c["yield_GPa"] is None for c in metrics):
        lines.append(r"Dấu gạch ngang chỉ mẫu chưa có giao điểm lệch 0,2\% theo tiêu chí đã đặt.")
    if any(c["peak_at_end"] for c in metrics):
        lines.append(r"Mẫu có cực đại tại 20\% vẫn có thể đạt ứng suất lớn hơn nếu kéo tiếp.")
    blocks["structureresults"] = lines = [
        r"\section{Sự biến thiên cấu trúc và lệch mạng}",
        r"\plot{phases.pdf}{1}{Tỷ phần môi trường tinh thể cục bộ theo thời gian kéo, phân loại bằng OVITO PTM.}",
        r"\plot{dxa-networks.pdf}{0.88}{Hình chiếu theo trục $y$ của đường lệch ở khung có mật độ DXA lớn nhất. Màu phân biệt các đường.}",
        r"\plot{dislocations.pdf}{0.94}{Tổng chiều dài và mật độ đường lệch nhận dạng bằng OVITO DXA.}",
    ]
    for c in metrics:
        r = c["radius"]
        micro = load_csv(RESULTS / f"r{r}/microstructure.csv")
        index = int(np.argmin(abs(micro["strain"] - c["peak_strain"])))
        fcc = [pct(micro["FCC"][i], 1) for i in (0, index, -1)]
        non_zero = np.flatnonzero(micro["length_A"] > 0)
        if len(non_zero):
            first = int(non_zero[0])
            if abs(first - index) <= 1:
                timing = "gần"
            else:
                timing = "trước" if first < index else "sau"
            onset = (f"DXA nhận dạng đường lệch lần đầu ở {pct(micro['strain'][first], 1)}, "
                     f"{timing} cực đại ứng suất. ")
        else:
            onset = "DXA không nhận dạng được đường lệch trên các khung đã lưu. "
        cu = c["copper"]
        hcp_max = pct(micro["HCP"].max(), 1)
        bcc_max = pct(micro["BCC"].max(), 1)
        density = scalar(micro["density_m2"].max() / 1e16)
        lines.append(f"\\textbf{{$r={r}$ ({cu} nguyên tử Cu).}} "
                     f"Tỷ phần FCC sau cân bằng là {fcc[0]}, tại khung gần cực đại ứng suất là {fcc[1]}, "
                     f"và tại 20\\% là {fcc[2]}. Tỷ phần HCP và BCC lớn nhất lần lượt là {hcp_max} và {bcc_max}. "
                     f"{onset}Mật độ đường lệch cực đại là {density} $\\times 10^{{16}}$ m$^{{-2}}$.")
        lines.append(f"\\plot{{structure-r{r}.png}}{{0.74}}{{Bản đồ PTM trên mặt cắt giữa theo $y$ của mẫu $r={r}$. "
                     "Các mốc được ghép với khung quỹ đạo gần nhất.}")
    lines.append("So sánh các mốc trên cùng trục biến dạng cho phép kiểm tra đường lệch và sự mất trật tự FCC "
                 "xuất hiện trước, gần hay sau cực đại ứng suất. Độ phân giải của quỹ đạo là 0,2 điểm phần trăm biến dạng.")
    lines.append(r"\input{discussion.tex}")
    blocks["conclusionresults"] = lines = []
    weakest = min(metrics, key=lambda c: c["peak_GPa"])
    strongest = max(metrics, key=lambda c: c["peak_GPa"])
    swing = strongest["peak_GPa"] - weakest["peak_GPa"]
    lines.append(
        f"Trong bốn mô hình lõi Cu, ứng suất kéo cực đại thay đổi "
        f"{scalar(swing)} GPa giữa mẫu $r={weakest['radius']}$ và mẫu $r={strongest['radius']}$. "
        f"Tỷ phần Cu tăng từ {pct(metrics[0]['copper']/16384)} lên {pct(metrics[-1]['copper']/16384)} "
        "khi tăng bán kính từ 1 lên 7 ô cơ sở. "
        "Các bản đồ PTM và kết quả DXA cho biết thời điểm và vị trí biến dạng cục bộ "
        "trong cùng quá trình mà các đường ứng suất--biến dạng mô tả."
    )
    definitions = [
        "\\newcommand{\\" + name + "}{%\n" + "\n\n".join(content) + "\n}"
        for name, content in blocks.items()
    ]
    (REPORT / "observations.tex").write_text("\n\n".join(definitions) + "\n")


if __name__ == "__main__":
    generate()
