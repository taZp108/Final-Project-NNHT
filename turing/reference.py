
"""Các bộ giải reference độc lập dùng để đối chứng M1 và M2."""

import re

from turing.machine import Status






M1_PATTERN = re.compile(
    r"[01]+(?:#[+-][01]+)*"
)

M2_PATTERN = re.compile(
    r"[01]{5}-[01]{5}(?:,[01]{5}-[01]{5})*"
)

MAX_TIME_VALUE = 24






def reference_m1(
    input_str: str
) -> tuple[str, str | None]:
    """Giải bài toán M1 bằng phép toán số nguyên."""

    if not isinstance(input_str, str):
        return Status.REJECT, None

    if M1_PATTERN.fullmatch(input_str) is None:
        return Status.REJECT, None

    
    
    

    tokens = input_str.split("#")

    try:
        balance = int(tokens[0], 2)

        
        
        

        for transaction in tokens[1:]:

            operation = transaction[0]
            amount = int(transaction[1:], 2)

            if operation == "+":
                balance += amount

            elif operation == "-":

                
                if amount <= balance:
                    balance -= amount

        
        
        

        output = format(balance, "b")

        return Status.ACCEPT, output

    except ValueError:
        
        return Status.REJECT, None






def reference_m2(
    input_str: str
) -> str:
    """Giải bài toán M2 bằng Python thuần."""

    if not isinstance(input_str, str):
        return Status.REJECT

    if M2_PATTERN.fullmatch(input_str) is None:
        return Status.REJECT

    intervals: list[tuple[int, int]] = []

    
    
    

    for item in input_str.split(","):

        begin_str, end_str = item.split("-")

        begin = int(begin_str, 2)
        end = int(end_str, 2)

        
        if begin >= end:
            return Status.REJECT

        
        if begin < 0 or end > MAX_TIME_VALUE:
            return Status.REJECT

        intervals.append((begin, end))

    
    if not intervals:
        return Status.REJECT

    
    
    

    interval_count = len(intervals)

    for i in range(interval_count):

        begin_i, end_i = intervals[i]

        for j in range(i + 1, interval_count):

            begin_j, end_j = intervals[j]

            
            
            if (
                begin_i < end_j
                and begin_j < end_i
            ):
                return Status.REJECT

    return Status.ACCEPT
