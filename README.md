# Turing Machine Simulator

## Cấu trúc

- `run.py`, `gui.py`: khởi chạy và giao diện chính.
- `turing/`: lõi mô phỏng, đọc JFF, reference, batch và thống kê.
- `ui/`: giao diện sơ đồ trạng thái và Batch Test.
- `tools/`: bảng chuyển và công cụ sinh file JFF.
- `machines/`: các máy Turing và log mẫu.
- `data/`: dữ liệu input, benchmark và kết quả mẫu.
- `tests/`: kiểm thử và dữ liệu ca mẫu.

## Chạy từ source

Cần Python 3.10 trở lên có Tkinter. Tải thư mục source, chạy:

"python run.py"

## Build file EXE tren Windows

Cần Python 3.10 trở lên. Tải thư mục source, chạy:

"python -m pip install -r requirements-build.txt"

"pyinstaller --noconfirm TuringMachineSimulator.spec"

File chạy được tạo tại "dist/TuringMachineSimulator.exe". EXE đóng gói Python, Tkinter cùng nội dung "machines/", "tests/" va "data/", không cần cài Python.
