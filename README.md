# Mô phỏng kéo composite Cu/Ni bằng động lực học phân tử

[![Phiên bản](https://img.shields.io/github/v/tag/hongphong5115/atom?label=phi%C3%AAn%20b%E1%BA%A3n)](https://github.com/hongphong5115/atom/releases/latest)
[![LAMMPS](https://img.shields.io/badge/LAMMPS-22Jul2025%20Update%204-1f6feb)](https://www.lammps.org/)
[![OVITO](https://img.shields.io/badge/OVITO-3.17.2-238636)](https://www.ovito.org/)

Dự án học phần **MSE3141 — Mô hình hóa và Mô phỏng vật liệu** tại Đại học Bách khoa Hà Nội. Nghiên cứu khảo sát ảnh hưởng của bán kính lõi Cu đến ứng xử kéo của composite Cu/Ni bằng LAMMPS và phân tích cấu trúc nguyên tử bằng OVITO.

**[Đọc báo cáo PDF](report/main.pdf)** · **[Tải bảng số liệu Excel](results/Bang-du-lieu-MSE3141.xlsx)** · **[Xem bản phát hành](https://github.com/hongphong5115/atom/releases/latest)**

<p align="center">
  <img src="report/figures/ovito-render/r7-model.png" width="42%" alt="Mô hình ban đầu với lõi Cu màu vàng và các mặt Ni màu xanh">
  <img src="report/figures/ovito-render/r7-20pct.png" width="42%" alt="Cấu trúc nguyên tử của mẫu r=7 sau khi kéo đến 20%, tô màu theo phân loại PTM">
</p>

*Mẫu $r=7$ trước kéo (trái) và ở biến dạng 20% (phải). Ảnh trái hiển thị một phần nền Ni để lộ lõi. Ảnh phải tô màu theo PTM, với FCC xám trắng, HCP xanh lục, BCC cam và các cấu trúc còn lại xám tím.*

## Mô hình và kết quả

- Khối nền Ni có kích thước **16 × 16 × 16 ô cơ sở FCC**, tổng cộng **16.384 nguyên tử**. Lõi Cu hình trụ xuyên theo trục **y**, với bán kính **1, 3, 5 và 7 ô cơ sở**.
- Cân bằng ở **300 K**, sau đó kéo theo trục **z** đến **20%** ở tốc độ biến dạng kỹ thuật **10¹⁰ s⁻¹**. Cả bốn mẫu đạt tiêu chí cân bằng sau **30 ps**. Giai đoạn kéo kéo dài **20 ps** với bước thời gian **1 fs**.
- Tương tác Cu–Ni sử dụng thế EAM hợp kim. PTM phân loại FCC, BCC, HCP và *Others*. DXA theo dõi tổng chiều dài và mật độ đường lệch.

| Bán kính lõi (ô cơ sở) | Tỷ phần Cu (%) | Mô-đun Young (GPa) | Ứng suất chảy 0,2% (GPa) | Ứng suất cực đại (GPa) |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 1,27 | 123,84 | 9,55 | 13,25 |
| 3 | 11,04 | 123,52 | 5,33 | 11,83 |
| 5 | 30,96 | 109,90 | 2,59 | 9,98 |
| 7 | 59,86 | 81,01 | 5,26 | 7,76 |

Trong bốn phép mô phỏng, mô-đun Young và ứng suất cực đại giảm khi bán kính lõi tăng. Ứng suất chảy quy ước đạt giá trị thấp nhất ở mẫu bán kính 5 ô cơ sở. Mỗi bán kính được mô phỏng một lần, nên bảng mô tả các quỹ đạo đã chạy. Số liệu đầy đủ nằm trong [bảng tổng hợp CSV](results/summary.csv).

| Xem chi tiết | Tệp |
| --- | --- |
| Ứng xử cơ học | [Ứng suất–biến dạng](report/figures/stress.pdf) · [Hồi quy đàn hồi 0–0,5%](report/figures/elastic-fit.pdf) · [Đường lệch 0,2%](report/figures/yield-offset.pdf) |
| Cân bằng nhiệt | [Thế năng và nhiệt độ theo thời gian](report/figures/equilibrium.pdf) |
| Cấu trúc và lệch mạng | [Tỷ phần cấu trúc PTM](report/figures/phases.pdf) · [Chiều dài và mật độ đường lệch](report/figures/dislocations.pdf) · [Mạng đường lệch DXA](report/figures/dxa-networks.pdf) |
| Tệp để mở trong OVITO | [Quỹ đạo mẫu r=1](results/r1/tension.lammpstrj.gz) · [Các khung XYZ](results/ovito-views/) · [Ảnh render](report/figures/ovito-render/) |

## Cấu trúc kho

| Thư mục | Nội dung |
| --- | --- |
| [`simulation/`](simulation/) | Tệp đầu vào LAMMPS, tham số EAM, dựng mô hình, phân tích số liệu, tạo ảnh và quy trình tái lập. |
| [`results/`](results/) | Mỗi thư mục `r1`, `r3`, `r5`, `r7` chứa cấu hình ban đầu, log cân bằng và kéo, restart, quỹ đạo nén, CSV nhiệt động và kết quả PTM/DXA. |
| [`report/`](report/) | Bản PDF, nguồn LaTeX và các hình đưa vào báo cáo. |

## Tái lập kết quả

### Chạy quy trình đầy đủ trong Codex Cloud

Sử dụng môi trường đã cài Atomsk, Python 3.12, LAMMPS 22 Jul 2025 Update 4, OVITO 3.17.2, Blender 4.3 và XeLaTeX. Hướng dẫn dưới đây bắt đầu từ một bản sao của kho.

```bash
git clone https://github.com/hongphong5115/atom.git
cd atom
bash simulation/reproduce.sh
```

Script dùng môi trường tại `/workspace/materials-tools`. Nó cài các phiên bản Matplotlib và openpyxl đã ghim, phân tích quỹ đạo, tạo bảng và hình, rồi biên dịch báo cáo. Nếu mẫu có `complete.json`, bước mô phỏng dùng lại kết quả đã lưu. Để thực hiện một phép chạy độc lập, dùng ví dụ bên dưới.

### Chạy riêng một mẫu bằng LAMMPS

Chạy từ thư mục gốc của kho với `lmp` trên `PATH`. Có thể thay `r1` bằng `r3`, `r5` hoặc `r7`. Các tệp mới được ghi vào thư mục tạm do lệnh tạo.

```bash
out_dir=$(mktemp -d)
lmp -in simulation/in.cuni -var case r1 -var out "$out_dir" -log "$out_dir/balance.log"
printf 'Kết quả: %s\n' "$out_dir"
```

### Biên dịch lại PDF từ số liệu đã có

Cài XeLaTeX, font Noto Serif và Noto Sans Mono, cùng `minted` 3 và `latexminted`. Bản TeX Live cần cho phép `latexminted` chạy qua restricted shell escape.

```bash
cd report
for pass in 1 2 3; do
  xelatex -halt-on-error -interaction=nonstopmode main.tex || exit 1
done
```

## Tác giả và nguồn trích dẫn

**Lê Hồng Phong** · Học phần MSE3141 · Đại học Bách khoa Hà Nội. Thông tin trích dẫn của dự án có trong [`CITATION.cff`](CITATION.cff).

Thế Cu–Ni được trích dẫn là Berk Onat và Sondan Durukanoğlu, *Journal of Physics: Condensed Matter*, **26**, 035404 (2014). Thông tin nguồn được giữ trong [tệp thế EAM](simulation/CuNi.eam.alloy). Logo HUST lấy từ [trang chính thức của trường](https://hust.edu.vn/uploads/sys/logo-dhbk-1-02_130_191.png).
