
"""Lõi mô phỏng máy Turing đơn định, một băng và vô hạn hai phía."""


from dataclasses import dataclass
from time import perf_counter
from typing import Iterable, Mapping, Literal, TypeAlias






class Status:
    """Các trạng thái kết quả của quá trình mô phỏng."""

    ACCEPT = "ACCEPT"
    REJECT = "REJECT"
    UNKNOWN = "UNKNOWN"
    RUNNING = "RUNNING"


StatusValue: TypeAlias = Literal[
    "ACCEPT",
    "REJECT",
    "UNKNOWN",
    "RUNNING"
]

TransitionKey: TypeAlias = tuple[str, str]
TransitionValue: TypeAlias = tuple[str, str, str]

TransitionMap: TypeAlias = Mapping[
    TransitionKey,
    TransitionValue
]

TAPE_VIEW_RADIUS = 10
VALID_DIRECTIONS = frozenset({"L", "R"})






class Tape:
    """Băng của máy Turing vô hạn về hai phía."""

    def __init__(
        self,
        input_str: str,
        blank: str = "□"
    ) -> None:
        """Khởi tạo băng và ghi input từ vị trí index 0."""
        if not isinstance(input_str, str):
            raise TypeError("Input phải là chuỗi.")

        if not isinstance(blank, str):
            raise TypeError("Ký hiệu blank phải là chuỗi.")

        if len(blank) != 1:
            raise ValueError(
                "Ký hiệu blank phải có đúng một ký tự."
            )

        self.blank: str = blank
        self._cells: dict[int, str] = {}

        for index, symbol in enumerate(input_str):
            self.set(index, symbol)

    def get(self, index: int) -> str:
        """Đọc ký hiệu tại một vị trí."""
        if not isinstance(index, int):
            raise TypeError("Chỉ số băng phải là số nguyên.")

        return self._cells.get(index, self.blank)

    def set(self, index: int, symbol: str) -> None:
        """Ghi một ký hiệu vào vị trí được chỉ định."""
        if not isinstance(index, int):
            raise TypeError("Chỉ số băng phải là số nguyên.")

        if not isinstance(symbol, str):
            raise TypeError("Ký hiệu ghi vào băng phải là chuỗi.")

        if len(symbol) != 1:
            raise ValueError(
                "Mỗi ô băng chỉ chứa đúng một ký hiệu."
            )

        if symbol == self.blank:
            self._cells.pop(index, None)
        else:
            self._cells[index] = symbol

    def to_string(
        self,
        min_index: int,
        max_index: int
    ) -> str:
        """Chuyển một đoạn băng thành chuỗi."""
        if not isinstance(min_index, int):
            raise TypeError("min_index phải là số nguyên.")

        if not isinstance(max_index, int):
            raise TypeError("max_index phải là số nguyên.")

        if max_index < min_index:
            return ""

        return "".join(
            self.get(index)
            for index in range(min_index, max_index + 1)
        )

    def leftmost_nonblank(self) -> int:
        """Trả về vị trí ngoài cùng bên trái chứa ký hiệu khác blank."""
        if not self._cells:
            return 0

        return min(self._cells)

    def range(self) -> tuple[int, int]:
        """Trả về khoảng chỉ số từ ô khác blank trái nhất."""
        if not self._cells:
            return (0, 0)

        return (
            min(self._cells),
            max(self._cells)
        )

    def compact_string(self) -> str:
        """Trả về phần băng chứa dữ liệu, bỏ blank ở hai đầu."""
        if not self._cells:
            return ""

        min_index, max_index = self.range()

        return self.to_string(min_index, max_index)

    def is_empty(self) -> bool:
        """Kiểm tra băng có hoàn toàn chứa blank hay không."""
        return not self._cells

    @property
    def nonblank_count(self) -> int:
        """Số ô băng đang chứa ký hiệu khác blank."""
        return len(self._cells)






@dataclass(frozen=True)
class StepRecord:
    """Lưu thông tin một lần thực hiện chuyển tiếp."""

    step_no: int
    state_before: str
    read_symbol: str
    write_symbol: str
    direction: str
    state_after: str
    head_pos: int






@dataclass(frozen=True)
class RunResult:
    """Lưu kết quả cuối cùng của một lần mô phỏng."""

    status: StatusValue
    steps: int
    final_state: str
    final_head: int
    final_tape_str: str
    history: list[StepRecord]
    elapsed_time_ms: float = 0.0






class TuringMachine:
    """Biểu diễn một máy Turing đơn định."""

    def __init__(
        self,
        states: Iterable[str],
        sigma: Iterable[str],
        gamma: Iterable[str],
        transitions: TransitionMap,
        start_state: str,
        blank: str,
        accept_states: Iterable[str]
    ) -> None:
        """Khởi tạo máy Turing."""
        if not isinstance(transitions, Mapping):
            raise TypeError(
                "transitions phải là một mapping."
            )

        self.states: frozenset[str] = frozenset(states)
        self.sigma: frozenset[str] = frozenset(sigma)
        self.gamma: frozenset[str] = frozenset(gamma)

        self.transitions: dict[
            TransitionKey,
            TransitionValue
        ] = dict(transitions)

        self.start_state: str = start_state
        self.blank: str = blank

        self.accept_states: frozenset[str] = frozenset(
            accept_states
        )

        self.validate_deterministic()

    def validate_deterministic(self) -> None:
        """Kiểm tra tính hợp lệ và tính đơn định của máy."""
        if not self.states:
            raise ValueError(
                "Máy Turing phải có ít nhất một trạng thái."
            )

        if not isinstance(self.start_state, str):
            raise TypeError(
                "Trạng thái bắt đầu phải là chuỗi."
            )

        if not isinstance(self.blank, str):
            raise TypeError(
                "Ký hiệu blank phải là chuỗi."
            )

        if len(self.blank) != 1:
            raise ValueError(
                "Ký hiệu blank phải có đúng một ký tự."
            )

        if self.blank not in self.gamma:
            raise ValueError(
                "Ký hiệu blank phải thuộc bảng chữ cái băng Gamma."
            )

        if not self.sigma.issubset(self.gamma):
            raise ValueError(
                "Bảng chữ cái đầu vào Sigma phải là tập con của Gamma."
            )

        for symbol in self.gamma:
            if not isinstance(symbol, str):
                raise TypeError(
                    "Các ký hiệu trong Gamma phải là chuỗi."
                )

            if len(symbol) != 1:
                raise ValueError(
                    f"Ký hiệu băng không hợp lệ: {symbol!r}. "
                    "Mỗi ký hiệu phải có đúng một ký tự."
                )

        for state in self.states:
            if not isinstance(state, str) or not state:
                raise ValueError(
                    "Tên trạng thái phải là chuỗi không rỗng."
                )

        if self.start_state not in self.states:
            raise ValueError(
                f"Trạng thái bắt đầu '{self.start_state}' "
                "không tồn tại trong Q."
            )

        if not self.accept_states.issubset(self.states):
            invalid_states = (
                self.accept_states - self.states
            )

            raise ValueError(
                "Trạng thái kết thúc không tồn tại trong Q: "
                f"{sorted(invalid_states)}"
            )

        seen_keys: set[TransitionKey] = set()

        for key, transition in self.transitions.items():

            
            if (
                not isinstance(key, tuple)
                or len(key) != 2
            ):
                raise ValueError(
                    f"Key chuyển tiếp không hợp lệ: {key!r}."
                )

            state, read_symbol = key

            if key in seen_keys:
                raise ValueError(
                    f"Chuyển tiếp không đơn định tại "
                    f"({state}, {read_symbol})."
                )

            seen_keys.add(key)

            if state not in self.states:
                raise ValueError(
                    f"Trạng thái nguồn '{state}' "
                    "không tồn tại trong Q."
                )

            if read_symbol not in self.gamma:
                raise ValueError(
                    f"Ký hiệu đọc '{read_symbol}' "
                    "không thuộc Gamma."
                )

            
            if state in self.accept_states:
                raise ValueError(
                    f"Trạng thái kết thúc '{state}' "
                    "không được có chuyển tiếp đi ra."
                )

            
            if (
                not isinstance(transition, tuple)
                or len(transition) != 3
            ):
                raise ValueError(
                    f"Chuyển tiếp tại {key} phải có dạng "
                    "(next_state, write_symbol, direction)."
                )

            next_state, write_symbol, direction = transition

            if next_state not in self.states:
                raise ValueError(
                    f"Trạng thái đích '{next_state}' "
                    "không tồn tại trong Q."
                )

            if write_symbol not in self.gamma:
                raise ValueError(
                    f"Ký hiệu ghi '{write_symbol}' "
                    "không thuộc Gamma."
                )

            if direction not in VALID_DIRECTIONS:
                raise ValueError(
                    f"Hướng di chuyển '{direction}' không hợp lệ. "
                    "Chỉ chấp nhận L hoặc R."
                )

    def get_info(self) -> dict[str, object]:
        """Trả về thông tin tổng quan của máy Turing."""
        return {
            "states_count": len(self.states),
            "transitions_count": len(self.transitions),
            "states": sorted(self.states),
            "alphabet": sorted(self.sigma),
            "sigma": sorted(self.sigma),
            "gamma": sorted(self.gamma),
            "start_state": self.start_state,
            "blank": self.blank,
            "accept_states": sorted(self.accept_states)
        }






class Simulation:
    """Điều khiển quá trình mô phỏng một máy Turing."""

    def __init__(
        self,
        tm: TuringMachine,
        input_str: str,
        step_limit: int = 100000
    ) -> None:
        """Khởi tạo một phiên mô phỏng."""
        if not isinstance(tm, TuringMachine):
            raise TypeError(
                "tm phải là một đối tượng TuringMachine."
            )

        if not isinstance(input_str, str):
            raise TypeError(
                "input_str phải là chuỗi."
            )

        if not isinstance(step_limit, int):
            raise TypeError(
                "step_limit phải là số nguyên."
            )

        if step_limit < 1:
            raise ValueError(
                "step_limit phải lớn hơn hoặc bằng 1."
            )

        self.tm: TuringMachine = tm
        self.input_str: str = input_str
        self.step_limit: int = step_limit

        self.tape: Tape = Tape(
            input_str=input_str,
            blank=tm.blank
        )

        self._state: str = tm.start_state
        self._head: int = 0
        self._steps: int = 0

        self._history: list[StepRecord] = []

        
        self._elapsed_seconds: float = 0.0

        
        self._status: StatusValue = Status.RUNNING

    
    
    

    @property
    def history(self) -> list[StepRecord]:
        """Trả về bản sao lịch sử các bước đã thực hiện."""
        return list(self._history)

    @property
    def current_state(self) -> str:
        """Trả về trạng thái hiện tại."""
        return self._state

    @property
    def head_position(self) -> int:
        """Trả về vị trí hiện tại của đầu đọc."""
        return self._head

    @property
    def steps(self) -> int:
        """Trả về tổng số chuyển tiếp đã thực hiện."""
        return self._steps

    @property
    def status(self) -> StatusValue:
        """Trả về trạng thái hiện tại của phiên mô phỏng."""
        return self._status

    
    
    

    def _evaluate_status(self) -> StatusValue:
        """Kiểm tra trạng thái kết thúc theo đúng thứ tự quy định."""

        
        if self._state in self.tm.accept_states:
            return Status.ACCEPT

        
        read_symbol = self.tape.get(self._head)

        
        transition = self.tm.transitions.get(
            (self._state, read_symbol)
        )

        if transition is None:
            return Status.REJECT

        
        if self._steps >= self.step_limit:
            return Status.UNKNOWN

        return Status.RUNNING

    
    
    

    def step(self) -> StatusValue:
        """Thực hiện đúng một chuyển tiếp."""
        started = perf_counter()

        try:
            
            current_status = self._evaluate_status()

            if current_status != Status.RUNNING:
                self._status = current_status
                return self._status

            
            state_before = self._state
            read_symbol = self.tape.get(self._head)

            
            next_state, write_symbol, direction = (
                self.tm.transitions[
                    (state_before, read_symbol)
                ]
            )

            
            self.tape.set(
                self._head,
                write_symbol
            )

            
            if direction == "R":
                self._head += 1
            else:
                self._head -= 1

            
            self._state = next_state

            
            self._steps += 1

            
            record = StepRecord(
                step_no=self._steps,
                state_before=state_before,
                read_symbol=read_symbol,
                write_symbol=write_symbol,
                direction=direction,
                state_after=next_state,
                head_pos=self._head
            )

            self._history.append(record)

            
            self._status = self._evaluate_status()

            return self._status

        finally:
            
            self._elapsed_seconds += (
                perf_counter() - started
            )

    
    
    

    def run(
        self,
        max_steps: int | None = None
    ) -> StatusValue:
        """Chạy máy cho đến khi kết thúc hoặc đạt giới hạn."""
        if max_steps is not None:

            if not isinstance(max_steps, int):
                raise TypeError(
                    "max_steps phải là số nguyên hoặc None."
                )

            if max_steps < 0:
                raise ValueError(
                    "max_steps không được nhỏ hơn 0."
                )

        executed_steps = 0

        while True:

            
            current_status = self._evaluate_status()
            self._status = current_status

            if current_status != Status.RUNNING:
                return current_status

            
            if (
                max_steps is not None
                and executed_steps >= max_steps
            ):
                return Status.RUNNING

            previous_steps = self._steps

            
            result_status = self.step()

            
            if self._steps > previous_steps:
                executed_steps += 1

            if result_status != Status.RUNNING:
                return result_status

    
    
    

    def reset(self) -> None:
        """Khởi động lại phiên mô phỏng."""
        self.tape = Tape(
            input_str=self.input_str,
            blank=self.tm.blank
        )

        self._state = self.tm.start_state
        self._head = 0
        self._steps = 0

        self._history.clear()

        self._elapsed_seconds = 0.0

        self._status = Status.RUNNING

    
    
    

    def snapshot(self) -> dict[str, object]:
        """Lấy ảnh chụp trạng thái hiện tại của máy."""
        min_index = self._head - TAPE_VIEW_RADIUS
        max_index = self._head + TAPE_VIEW_RADIUS

        return {
            "state": self._state,
            "head": self._head,
            "tape_view": self.tape.to_string(
                min_index,
                max_index
            ),
            "tape_view_start": min_index,
            "tape_view_end": max_index,
            "steps": self._steps,
            "status": self._status
        }

    
    
    
    def get_result(self) -> RunResult:
        """Trả về kết quả hiện tại của phiên mô phỏng."""
        self._status = self._evaluate_status()

        return RunResult(
            status=self._status,
            steps=self._steps,
            final_state=self._state,
            final_head=self._head,
            final_tape_str=self.tape.compact_string(),
            history=list(self._history),
            elapsed_time_ms=self._elapsed_seconds * 1000
        )





    




























    
