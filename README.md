# Turing Machine Simulator

## C?u tr?c

- `run.py`, `gui.py`: kh?i ch?y v? giao di?n ch?nh.
- `turing/`: l?i m? ph?ng, ??c JFF, reference, batch v? th?ng k?.
- `ui/`: giao di?n s? ?? tr?ng th?i v? Batch Test.
- `tools/`: b?ng chuy?n v? c?ng c? sinh file JFF.
- `machines/`: c?c m?y Turing v? log m?u.
- `data/`: d? li?u input, benchmark v? k?t qu? m?u.
- `tests/`: ki?m th? v? d? li?u ca m?u.

## Ch?y t? source

C?n Python 3.10 tr? l?n c? Tkinter. T?i th? m?c source, ch?y:

```powershell
python run.py
```

## Build file EXE tr?n Windows

C?n Python 3.10 tr? l?n. T?i th? m?c source, ch?y:

```powershell
python -m pip install -r requirements-build.txt
pyinstaller --noconfirm TuringMachineSimulator.spec
```

File ch?y ???c t?o t?i `dist/TuringMachineSimulator.exe`. EXE ??ng g?i Python, Tkinter c?ng n?i dung `machines/`, `tests/` v? `data/`; m?y ??ch kh?ng c?n c?i Python.
