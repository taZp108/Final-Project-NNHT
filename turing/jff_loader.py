
"""Bộ nạp máy Turing từ file XML JFLAP (.jff)."""

from pathlib import Path
import xml.etree.ElementTree as ET

from turing.machine import TuringMachine






DEFAULT_BLANK = "□"

SUPPORTED_DIRECTIONS = frozenset({"L", "R"})

SPECIAL_SYMBOLS = frozenset({"~", "!"})






class JffLoadError(Exception):
    """Lỗi xảy ra trong quá trình đọc và phân tích file JFLAP."""






def _local_name(tag: str) -> str:
    """Lấy tên thẻ XML, bỏ namespace nếu có."""
    return tag.rsplit("}", 1)[-1]


def _children(
    element: ET.Element,
    tag: str
) -> list[ET.Element]:
    """Lấy các thẻ con trực tiếp có tên tương ứng."""
    return [
        child
        for child in list(element)
        if _local_name(child.tag) == tag
    ]


def _one_child(
    element: ET.Element,
    tag: str,
    required: bool = True
) -> ET.Element | None:
    """Lấy một thẻ con."""
    elements = _children(element, tag)

    if len(elements) > 1:
        raise JffLoadError(
            f"File JFLAP không hợp lệ: thẻ <{tag}> "
            "xuất hiện nhiều lần."
        )

    if not elements:
        if required:
            raise JffLoadError(
                f"File JFLAP không hợp lệ: thiếu thẻ <{tag}>."
            )

        return None

    return elements[0]






def _parse_states(
    automaton: ET.Element
) -> tuple[
    set[str],
    dict[str, str],
    str,
    set[str]
]:
    """Đọc tập trạng thái, trạng thái bắt đầu và trạng thái kết thúc."""
    states: set[str] = set()
    id_to_name: dict[str, str] = {}

    initial_states: list[str] = []
    accept_states: set[str] = set()

    state_elements = _children(automaton, "state")

    if not state_elements:
        raise JffLoadError(
            "File JFLAP không có trạng thái nào."
        )

    for state_element in state_elements:

        state_id = state_element.get("id")
        state_name = state_element.get("name")

        if state_id is None or not state_id.strip():
            raise JffLoadError(
                "Một trạng thái không có thuộc tính id hợp lệ."
            )

        state_id = state_id.strip()

        if state_id in id_to_name:
            raise JffLoadError(
                f"ID trạng thái '{state_id}' bị trùng."
            )

        if state_name is None or not state_name.strip():
            state_name = state_id
        else:
            state_name = state_name.strip()

        if state_name in states:
            raise JffLoadError(
                f"Tên trạng thái '{state_name}' bị trùng."
            )

        id_to_name[state_id] = state_name
        states.add(state_name)

        if _children(state_element, "initial"):
            initial_states.append(state_name)

        if _children(state_element, "final"):
            accept_states.add(state_name)

    if len(initial_states) == 0:
        raise JffLoadError(
            "Không tìm thấy trạng thái bắt đầu (<initial/>)."
        )

    if len(initial_states) > 1:
        raise JffLoadError(
            "File JFLAP có nhiều hơn một trạng thái bắt đầu."
        )

    return (
        states,
        id_to_name,
        initial_states[0],
        accept_states
    )







def _parse_symbol(
    element: ET.Element | None,
    field_name: str,
    blank: str
) -> str:
    """Đọc một ký hiệu đơn từ thẻ read hoặc write."""

    if element is None:
        return blank

    value = element.text

    if value is None or value == "":
        return blank

    if value == "~" or value.startswith("!"):
        raise JffLoadError(
            f"Ký hiệu wildcard '{value}' trong thẻ "
            f"<{field_name}> không được hỗ trợ."
        )

    if len(value) != 1:
        raise JffLoadError(
            f"Ký hiệu trong thẻ <{field_name}> không hợp lệ: "
            f"{value!r}. Mỗi ô chỉ chứa một ký hiệu."
        )

    return value






def _validate_single_tape(
    root: ET.Element,
    structure: ET.Element
) -> None:
    """Kiểm tra file chỉ mô tả máy Turing một băng."""

    
    if any(
        _local_name(element.tag) == "block"
        for element in root.iter()
    ):
        raise JffLoadError(
            "Tính năng building block không được hỗ trợ."
        )

    
    tapes_elements = _children(structure, "tapes")

    if len(tapes_elements) > 1:
        raise JffLoadError(
            "File JFLAP khai báo số băng không hợp lệ."
        )

    if tapes_elements:
        tape_text = (tapes_elements[0].text or "").strip()

        try:
            tape_count = int(tape_text)
        except ValueError as error:
            raise JffLoadError(
                "Số lượng băng trong thẻ <tapes> không hợp lệ."
            ) from error

        if tape_count != 1:
            raise JffLoadError(
                "Chỉ hỗ trợ máy Turing một băng."
            )


def _validate_tape_attribute(
    element: ET.Element,
    field_name: str
) -> None:
    """Kiểm tra thuộc tính tape của read/write/move."""
    tape_value = element.get("tape", "1")

    if tape_value != "1":
        raise JffLoadError(
            f"Thẻ <{field_name}> tham chiếu đến băng "
            f"{tape_value}. Chỉ hỗ trợ băng số 1."
        )






def _parse_transitions(
    automaton: ET.Element,
    id_to_name: dict[str, str],
    blank: str
) -> tuple[
    dict[tuple[str, str], tuple[str, str, str]],
    set[str]
]:
    """Phân tích các chuyển tiếp từ XML."""
    transitions: dict[
        tuple[str, str],
        tuple[str, str, str]
    ] = {}

    gamma: set[str] = {blank}

    transition_elements = _children(
        automaton,
        "transition"
    )

    for index, transition_element in enumerate(
        transition_elements,
        start=1
    ):

        
        
        

        from_element = _one_child(
            transition_element,
            "from"
        )

        to_element = _one_child(
            transition_element,
            "to"
        )

        assert from_element is not None
        assert to_element is not None

        from_id = (from_element.text or "").strip()
        to_id = (to_element.text or "").strip()

        if not from_id or from_id not in id_to_name:
            raise JffLoadError(
                f"Chuyển tiếp thứ {index} tham chiếu "
                f"đến trạng thái nguồn '{from_id}' không tồn tại."
            )

        if not to_id or to_id not in id_to_name:
            raise JffLoadError(
                f"Chuyển tiếp thứ {index} tham chiếu "
                f"đến trạng thái đích '{to_id}' không tồn tại."
            )

        from_state = id_to_name[from_id]
        to_state = id_to_name[to_id]

        
        
        

        read_element = _one_child(
            transition_element,
            "read",
            required=False
        )

        write_element = _one_child(
            transition_element,
            "write",
            required=False
        )

        if read_element is not None:
            _validate_tape_attribute(
                read_element,
                "read"
            )

        if write_element is not None:
            _validate_tape_attribute(
                write_element,
                "write"
            )

        read_symbol = _parse_symbol(
            read_element,
            "read",
            blank
        )

        write_symbol = _parse_symbol(
            write_element,
            "write",
            blank
        )

        gamma.add(read_symbol)
        gamma.add(write_symbol)

        
        
        

        move_element = _one_child(
            transition_element,
            "move",
            required=False
        )

        
        
        if move_element is None:
            direction = "R"

        else:
            _validate_tape_attribute(
                move_element,
                "move"
            )

            direction = (
                move_element.text or ""
            ).strip().upper()

            if not direction:
                direction = "R"

        if direction not in SUPPORTED_DIRECTIONS:
            raise JffLoadError(
                f"Hướng di chuyển '{direction}' không hợp lệ "
                f"ở chuyển tiếp thứ {index}. "
                "Chỉ hỗ trợ L và R, không hỗ trợ S."
            )

        
        
        

        key = (
            from_state,
            read_symbol
        )

        if key in transitions:
            raise JffLoadError(
                "Máy Turing không đơn định: "
                f"chuyển tiếp từ trạng thái '{from_state}' "
                f"khi đọc ký hiệu '{read_symbol}' bị trùng."
            )

        transitions[key] = (
            to_state,
            write_symbol,
            direction
        )

    return transitions, gamma






def load_jff(
    path: str | Path,
    blank: str = DEFAULT_BLANK
) -> TuringMachine:
    """Đọc file .jff và chuyển thành đối tượng TuringMachine."""
    if not isinstance(blank, str) or len(blank) != 1:
        raise JffLoadError(
            "Ký hiệu blank phải là một chuỗi có đúng một ký tự."
        )

    try:
        file_path = Path(path)
    except (TypeError, ValueError) as error:
        raise JffLoadError(
            "Đường dẫn file JFLAP không hợp lệ."
        ) from error

    if not file_path.exists():
        raise JffLoadError(
            f"Không tìm thấy file JFLAP: {file_path}"
        )

    if not file_path.is_file():
        raise JffLoadError(
            f"Đường dẫn không phải file: {file_path}"
        )

    
    
    

    try:
        tree = ET.parse(file_path)

    except PermissionError as error:
        raise JffLoadError(
            f"Không có quyền đọc file: {file_path}"
        ) from error

    except OSError as error:
        raise JffLoadError(
            f"Không thể đọc file: {file_path}. Chi tiết: {error}"
        ) from error

    except ET.ParseError as error:
        raise JffLoadError(
            f"File XML bị lỗi cú pháp: {error}"
        ) from error

    root = tree.getroot()

    
    
    

    if _local_name(root.tag) != "structure":
        raise JffLoadError(
            "XML không có thẻ gốc <structure> hợp lệ."
        )

    type_element = _one_child(
        root,
        "type"
    )

    assert type_element is not None

    machine_type = (
        type_element.text or ""
    ).strip().lower()

    if machine_type != "turing":
        raise JffLoadError(
            f"Loại máy '{machine_type}' không được hỗ trợ. "
            "Chỉ chấp nhận type=turing."
        )

    automaton = _one_child(
        root,
        "automaton"
    )

    assert automaton is not None

    
    
    

    _validate_single_tape(
        root,
        root
    )

    
    
    

    (
        states,
        id_to_name,
        start_state,
        accept_states
    ) = _parse_states(automaton)

    
    
    

    transitions, gamma = _parse_transitions(
        automaton,
        id_to_name,
        blank
    )

    
    
    

    sigma = gamma - {blank}

    
    
    

    try:
        tm = TuringMachine(
            states=states,
            sigma=sigma,
            gamma=gamma,
            transitions=transitions,
            start_state=start_state,
            blank=blank,
            accept_states=accept_states
        )

    except (TypeError, ValueError) as error:
        raise JffLoadError(
            f"Máy Turing trong file JFLAP không hợp lệ: {error}"
        ) from error

    return tm
