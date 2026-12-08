# MSE3141 — Kéo composite Cu/Ni

Bốn lõi Cu hình trụ xuyên theo y với r = 1, 3, 5, 7 ô cơ sở. Mẫu được cân bằng ở 300 K và kéo theo z đến 20%. Báo cáo tiếng Việt nằm trong thư mục `report/`.

## Chạy lại trên môi trường cloud đã thiết lập

```bash
source /workspace/materials-tools/activate.sh
python -m pip install matplotlib==3.11.2 openpyxl==3.1.5
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
# Tùy chọn tạo lại mạng nền khi chưa có simulation/nickel.lmp
# atomsk --create fcc 3.520 Ni -duplicate 16 16 16 simulation/nickel.lmp
printf '%s\n' 1 3 5 7 | xargs -P 4 -n 1 python simulation/run.py
bash simulation/finish.sh
```

`run.py` dùng LAMMPS 22 Jul 2025 Update 4 và bản sao thế `CuNi.eam.alloy` đi kèm trong `simulation/`. Nếu thư mục mẫu đã có `complete.json`, chương trình dùng lại kết quả của mẫu đó. Đổi tên thư mục kết quả của mẫu trước khi thực hiện một lần chạy độc lập mới. OVITO 3.17.2 đọc được tệp quỹ đạo `.lammpstrj` và `.lammpstrj.gz`.

Quỹ đạo sau phân tích được nén gzip theo từng mẫu để lưu trực tiếp trên GitHub. Có thể mở tệp nén bằng OVITO.

Tệp `results/Bang-du-lieu-MSE3141.xlsx` tổng hợp các bảng. Các đồ thị LAMMPS bổ sung trong `report/figures/lammps-*.pdf` biểu diễn kích thước hộp, áp suất dọc từng trục và các thông số nhiệt động khi kéo.
