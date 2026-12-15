
"""Sinh file XML JFLAP (.jff) từ bảng chuyển tiếp Python."""

import argparse
import sys
import xml.etree.ElementTree as ET

from pathlib import Path
from typing import Mapping






if __package__:
    from .transition_tables import (
        MACHINE_TABLES,
        MachineDefinition
    )
else:
    from transition_tables import (
        MACHINE_TABLES,
        MachineDefinition
    )






PROJECT_ROOT = Path(__file__).resolve().parent.parent

VALID_DIRECTIONS = frozenset({"L", "R"})

DEFAULT_OUTPUT_DIR = "machines"






def validate_machine(
    machine: MachineDefinition
) -> None:
    """Kiểm tra định nghĩa máy Turing trước khi sinh XML."""

    if not isinstance(machine, MachineDefinition):
        raise TypeError(
            "Dữ liệu máy phải là MachineDefinition."
        )

    
    
    

    states = machine.states

    if not states:
        raise ValueError(
            f"{machine.name}: Tập trạng thái Q không được rỗng."
        )

    if len(states) != len(set(states)):
        raise ValueError(
            f"{machine.name}: Tập trạng thái có phần tử trùng."
        )

    for state in states:
        if not isinstance(state, str) or not state:
            raise ValueError(
                f"{machine.name}: Tên trạng thái không hợp lệ."
            )

    state_set = set(states)

    
    
    

    sigma = machine.sigma
    gamma = machine.gamma

    if len(sigma) != len(set(sigma)):
        raise ValueError(
            f"{machine.name}: Sigma có ký hiệu trùng."
        )

    if len(gamma) != len(set(gamma)):
        raise ValueError(
            f"{machine.name}: Gamma có ký hiệu trùng."
        )

    for symbol in gamma:
        if not isinstance(symbol, str) or len(symbol) != 1:
            raise ValueError(
                f"{machine.name}: Ký hiệu Gamma không hợp lệ: "
                f"{symbol!r}."
            )

    if not set(sigma).issubset(set(gamma)):
        raise ValueError(
            f"{machine.name}: Sigma phải là tập con của Gamma."
        )

    if not isinstance(machine.blank, str):
        raise ValueError(
            f"{machine.name}: Blank phải là chuỗi."
        )

    if len(machine.blank) != 1:
        raise ValueError(
            f"{machine.name}: Blank phải có đúng một ký tự."
        )

    if machine.blank not in gamma:
        raise ValueError(
            f"{machine.name}: Blank không thuộc Gamma."
        )

    gamma_set = set(gamma)

    
    
    

    if machine.start_state not in state_set:
        raise ValueError(
            f"{machine.name}: Trạng thái bắt đầu "
            f"'{machine.start_state}' không tồn tại."
        )

    
    
    

    accept_states = machine.accept_states

    if len(accept_states) != len(set(accept_states)):
        raise ValueError(
            f"{machine.name}: Trạng thái kết thúc bị trùng."
        )

    if not set(accept_states).issubset(state_set):
        raise ValueError(
            f"{machine.name}: Có trạng thái kết thúc "
            "không tồn tại trong Q."
        )

    accept_set = set(accept_states)

    
    
    

    if not isinstance(machine.transitions, Mapping):
        raise TypeError(
            f"{machine.name}: transitions phải là dictionary "
            "hoặc mapping."
        )

    for key, transition in machine.transitions.items():

        if not isinstance(key, tuple) or len(key) != 2:
            raise ValueError(
                f"{machine.name}: Key chuyển tiếp không hợp lệ: "
                f"{key!r}."
            )

        state, read_symbol = key

        if state not in state_set:
            raise ValueError(
                f"{machine.name}: Trạng thái nguồn "
                f"'{state}' không tồn tại."
            )

        if read_symbol not in gamma_set:
            raise ValueError(
                f"{machine.name}: Ký hiệu đọc "
                f"'{read_symbol}' không thuộc Gamma."
            )

        
        if state in accept_set:
            raise ValueError(
                f"{machine.name}: Trạng thái kết thúc "
                f"'{state}' có chuyển tiếp đi ra."
            )

        if (
            not isinstance(transition, tuple)
            or len(transition) != 3
        ):
            raise ValueError(
                f"{machine.name}: Chuyển tiếp tại {key} "
                "phải có dạng (next_state, write_symbol, direction)."
            )

        next_state, write_symbol, direction = transition

        if next_state not in state_set:
            raise ValueError(
                f"{machine.name}: Trạng thái đích "
                f"'{next_state}' không tồn tại."
            )

        if write_symbol not in gamma_set:
            raise ValueError(
                f"{machine.name}: Ký hiệu ghi "
                f"'{write_symbol}' không thuộc Gamma."
            )

        if direction not in VALID_DIRECTIONS:
            raise ValueError(
                f"{machine.name}: Hướng di chuyển "
                f"'{direction}' không hợp lệ."
            )






def create_jff_tree(
    machine: MachineDefinition
) -> ET.ElementTree:
    """Tạo cây XML JFLAP từ định nghĩa máy Turing."""

    validate_machine(machine)

    
    
    

    root = ET.Element("structure")

    ET.SubElement(
        root,
        "type"
    ).text = "turing"

    automaton = ET.SubElement(
        root,
        "automaton"
    )

    
    
    

    state_to_id: dict[str, str] = {
        state: str(index)
        for index, state in enumerate(machine.states)
    }

    
    
    

    GRID_COLUMNS = 5
    X_SPACING = 160
    Y_SPACING = 110
    X_ORIGIN = 100
    Y_ORIGIN = 100

    for index, state_name in enumerate(machine.states):

        column = index % GRID_COLUMNS
        row = index // GRID_COLUMNS

        x = X_ORIGIN + column * X_SPACING
        y = Y_ORIGIN + row * Y_SPACING

        state_element = ET.SubElement(
            automaton,
            "state",
            {
                "id": state_to_id[state_name],
                "name": state_name
            }
        )

        ET.SubElement(
            state_element,
            "x"
        ).text = str(x)

        ET.SubElement(
            state_element,
            "y"
        ).text = str(y)

        if state_name == machine.start_state:
            ET.SubElement(
                state_element,
                "initial"
            )

        if state_name in machine.accept_states:
            ET.SubElement(
                state_element,
                "final"
            )

    
    
    

    for (
        state_name,
        read_symbol
    ), (
        next_state,
        write_symbol,
        direction
    ) in machine.transitions.items():

        transition_element = ET.SubElement(
            automaton,
            "transition"
        )

        ET.SubElement(
            transition_element,
            "from"
        ).text = state_to_id[state_name]

        ET.SubElement(
            transition_element,
            "to"
        ).text = state_to_id[next_state]

        
        read_element = ET.SubElement(
            transition_element,
            "read"
        )

        if read_symbol != machine.blank:
            read_element.text = read_symbol

        write_element = ET.SubElement(
            transition_element,
            "write"
        )

        if write_symbol != machine.blank:
            write_element.text = write_symbol

        ET.SubElement(
            transition_element,
            "move"
        ).text = direction

    return ET.ElementTree(root)






def save_jff(
    machine: MachineDefinition,
    output_path: str | Path
) -> Path:
    """Sinh và lưu một máy Turing thành file .jff."""

    output_path = Path(output_path)

    if output_path.suffix.lower() != ".jff":
        raise ValueError(
            "File đầu ra phải có phần mở rộng .jff."
        )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    tree = create_jff_tree(machine)

    
    ET.indent(
        tree,
        space="    "
    )

    tree.write(
        output_path,
        encoding="utf-8",
        xml_declaration=True
    )

    return output_path






def build_all(
    output_dir: str | Path,
    machines: Mapping[
        str,
        MachineDefinition | None
    ] = MACHINE_TABLES
) -> tuple[list[Path], list[str]]:
    """Sinh tất cả máy có bảng chuyển tiếp."""

    output_dir = Path(output_dir)

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    generated: list[Path] = []
    skipped: list[str] = []

    for machine_name, machine in machines.items():

        if machine is None:
            skipped.append(machine_name)
            continue

        if machine.name != machine_name:
            raise ValueError(
                f"Tên máy không khớp: registry '{machine_name}', "
                f"definition '{machine.name}'."
            )

        output_path = output_dir / f"{machine_name}.jff"

        saved_path = save_jff(
            machine,
            output_path
        )

        generated.append(saved_path)

    return generated, skipped






def main(
    argv: list[str] | None = None
) -> int:
    """Điểm khởi chạy CLI."""

    parser = argparse.ArgumentParser(
        description=(
            "Sinh file JFLAP .jff từ bảng chuyển tiếp Python."
        )
    )

    parser.add_argument(
        "--out",
        type=str,
        default=DEFAULT_OUTPUT_DIR,
        help="Thư mục lưu file JFF."
    )

    args = parser.parse_args(argv)

    output_dir = Path(args.out).expanduser()

    
    if not output_dir.is_absolute():
        output_dir = PROJECT_ROOT / output_dir

    try:

        generated, skipped = build_all(
            output_dir,
            MACHINE_TABLES
        )

    except (OSError, TypeError, ValueError) as error:

        print(
            f"[ERROR] Không thể sinh máy Turing: {error}",
            file=sys.stderr
        )

        return 1

    print("\n===== TURING MACHINE BUILDER =====\n")

    for path in generated:
        print(f"[CREATED] {path}")

    for machine_name in skipped:
        print(
            f"[SKIPPED] {machine_name}: "
            "Chưa có bảng chuyển tiếp."
        )

    print("\n==================================")

    print(
        f"Tổng số file đã sinh: {len(generated)}"
    )

    print(
        f"Tổng số máy bị bỏ qua: {len(skipped)}"
    )

    return 0






if __name__ == "__main__":
    raise SystemExit(main())
