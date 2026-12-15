# Turing Machine Simulator

## Cấu trúc

- `run.py`, `gui.py`: `run.py` là khởi động ứng dụng; `gui.py` tạo cửa sổ, các tab và điều phối thao tác mô phỏng.
- `turing/`: chứa logic chính của ứng dụng. `machine.py` mô phỏng từng bước và quản lý băng; `jff_loader.py` đọc máy từ file JFLAP; `reference.py` cung cấp kết quả đối chiếu cho M1 và M2; `batch.py` xử lý chạy nhiều input và benchmark; `stats.py` thống kê, xuất lịch sử; các file `visualizers` phụ trách hiển thị riêng cho M1 và M2.
- `ui/`: chứa các thành phần giao diện tách riêng. `batch_test.py` quản lý nhập CSV, chạy batch, xem kết quả và benchmark; `state_diagram.py` vẽ sơ đồ trạng thái, cho chọn node/cạnh và hiển thị inspector.
- `tools/`: `transition_tables.py` khai báo bảng chuyển của các máy; `build_machines.py` dùng các bảng này để tạo file máy theo định dạng JFLAP `.jff`.
- `machines/`: chứa các file máy JFLAP `m1.jff`, `m2.jff`, `sample_adder.jff` để mô phỏng hoặc nạp vào chương trình, cùng file `turing_history.csv` làm log mẫu.
- `data/`: chứa dữ liệu kiểm thử và kết quả, gồm ba thư mục con:
  - `input/`: chứa `test_M1.csv` và `test_M2.csv`, danh sách input dùng để chạy batch test cho máy M1 và M2.
  - `benchmark/`: chứa `benchmark_M1.csv` và `benchmark_M2.csv`, dữ liệu benchmark của hai máy.
  - `ket_qua/`: chứa `batch_report_M1.csv` và `batch_report_M2.csv`, báo cáo kết quả batch test của hai máy.
- `tests/`: chứa các bài kiểm thử cho mô phỏng, đọc JFF, reference và batch; `test_data/` lưu bộ input mẫu dạng JSON cho M1 và M2.

## Chạy từ source

Cần Python 3.10 trở lên có Tkinter. Tải thư mục source, chạy:

"python run.py"

## Build file EXE tren Windows

Cần Python 3.10 trở lên. Tải thư mục source, chạy:

"python -m pip install -r requirements-build.txt"

"pyinstaller --noconfirm TuringMachineSimulator.spec"

File chạy được tạo tại "dist/TuringMachineSimulator.exe". 
