# MSE3141 — Kéo composite Cu/Ni

Bốn lõi Cu hình trụ xuyên theo y với r = 1, 3, 5, 7 ô cơ sở. Mẫu được cân bằng ở 300 K và kéo theo z đến 20%. Báo cáo tiếng Việt nằm trong thư mục `report/`.

## Chạy lại trên môi trường cloud đã thiết lập

```bash
bash simulation/reproduce.sh
```

`run.py` dùng LAMMPS 22 Jul 2025 Update 4 và bản sao thế `CuNi.eam.alloy` đi kèm trong `simulation/`. Nếu thư mục mẫu đã có `complete.json`, chương trình dùng lại kết quả của mẫu đó. Đổi tên thư mục kết quả của mẫu trước khi thực hiện một lần chạy độc lập mới. OVITO 3.17.2 đọc được tệp quỹ đạo `.lammpstrj` và `.lammpstrj.gz`.

Quỹ đạo sau phân tích được nén gzip theo từng mẫu để lưu trực tiếp trên GitHub. Có thể mở tệp nén bằng OVITO.

Tệp `results/Bang-du-lieu-MSE3141.xlsx` tổng hợp các bảng. Các đồ thị LAMMPS bổ sung trong `report/figures/lammps-*.pdf` biểu diễn kích thước hộp, áp suất dọc từng trục và các thông số nhiệt động khi kéo.

## Bản báo cáo hoàn chỉnh

- [PDF](report/main.pdf), [nguồn LaTeX](report/main.tex) và [bảng Excel](results/Bang-du-lieu-MSE3141.xlsx).
- [Ảnh chụp OVITO GUI và phối cảnh](report/figures/ovito-gui/) cùng [các tệp XYZ mở lại bằng OVITO](results/ovito-views/).
- [Quy trình đầy đủ từ dữ liệu đến PDF](simulation/reproduce.sh) và [tệp input LAMMPS](simulation/in.cuni) cho một phép chạy độc lập. Để chụp lại ảnh cần OVITO Basic 3.17.2, Xvfb, xdotool và ImageMagick trên môi trường cloud đã thiết lập.
- Logo được lấy từ [trang chính thức Đại học Bách khoa Hà Nội](https://hust.edu.vn/uploads/sys/logo-dhbk-1-02_130_191.png).

Các hình phối cảnh nền trắng trong PDF được Blender Cycles dựng từ tọa độ và nhãn PTM trong các tệp XYZ của OVITO. Chạy `blender -b -t 4 --python-exit-code 1 --python simulation/render_views.py -- results/ovito-views report/figures/ovito-render` để tạo lại các ảnh. Ảnh chụp GUI gốc vẫn có trong `report/figures/ovito-gui/`.

Phần mã Python trong PDF dùng `minted` 3 và `latexminted` để tô màu cú pháp; tệp LAMMPS dùng `listings`. Biên dịch với XeLaTeX từ thư mục `report/` và cho phép `latexminted` chạy qua cơ chế restricted shell escape của TeX Live.
