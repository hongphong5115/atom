# MSE3141 — Kéo composite Cu/Ni

Bốn lõi Cu hình trụ xuyên theo y với r = 1, 3, 5, 7 ô cơ sở. Mẫu được cân bằng ở 300 K và kéo theo z đến 20%. Báo cáo tiếng Việt nằm trong thư mục `report/`.

## Chạy lại trên môi trường cloud đã thiết lập

```bash
source /workspace/materials-tools/activate.sh
python -m pip install matplotlib==3.11.2
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
# Tùy chọn tạo lại mạng nền khi chưa có simulation/nickel.lmp
# atomsk --create fcc 3.520 Ni -duplicate 16 16 16 simulation/nickel.lmp
printf '%s\n' 1 3 5 7 | xargs -P 4 -n 1 python simulation/run.py
for r in 1 3 5 7; do python simulation/analyze.py "$r"; done
python simulation/analyze.py summary
python simulation/report.py
(cd report && xelatex -halt-on-error main.tex && xelatex -halt-on-error main.tex)
```

`run.py` dùng LAMMPS 22 Jul 2025 Update 4 và thế `CuNi.eam.alloy` trong bản phân phối LAMMPS. Nếu thư mục mẫu đã có `complete.json`, chương trình dùng lại kết quả của mẫu đó. Đổi tên thư mục kết quả của mẫu trước khi thực hiện một lần chạy độc lập mới. OVITO 3.17.2 đọc được tệp quỹ đạo `.lammpstrj` và `.lammpstrj.gz`.
