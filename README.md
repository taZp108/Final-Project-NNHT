# Turing Machine Simulator

## Cau truc

- `run.py`, `gui.py`: khoi chay va giao dien chinh.
- `turing/`: loi mo phong, doc JFF, reference, batch va thong ke.
- `ui/`: giao dien so do trang thai va Batch Test.
- `tools/`: bang chuyen va cong cu sinh file JFF.
- `machines/`: cac may Turing va log mau.
- `data/`: du lieu input, benchmark va ket qua mau.
- `tests/`: kiem thu va du lieu ca mau.

## Chay tu source

Can Python 3.10 tro len co Tkinter. Tai thu muc source, chay:

"python run.py"

## Build file EXE tren Windows

Can Python 3.10 tro len. Tai thu muc source, chay:


"python -m pip install -r requirements-build.txt"

"pyinstaller --noconfirm TuringMachineSimulator.spec"


File chay duoc tao tai "dist/TuringMachineSimulator.exe". EXE dong goi Python, Tkinter cung noi dung "machines/", "tests/" va "data/", khong can cai Python.
