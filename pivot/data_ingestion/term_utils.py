from __future__ import annotations

from dataclasses import dataclass


TERM_ORDER = {
    "SP": 1,
    "SU": 2,
    "FA": 3,
}

ORDER_TO_TERM = {value: key for key, value in TERM_ORDER.items()}


@dataclass(frozen=True, order=True)
class AcademicTerm:
    year: int
    season_order: int

    @property
    def suffix(self) -> str:
        return ORDER_TO_TERM[self.season_order]

    @property
    def code(self) -> str:
        return f"{self.year}{self.suffix}"


def parse_term_code(term_code: str) -> AcademicTerm:
    normalized = str(term_code).strip().upper()
    if len(normalized) != 6:
        raise ValueError(f"Invalid term code format: {term_code}")
    year = int(normalized[:4])
    suffix = normalized[4:]
    if suffix not in TERM_ORDER:
        raise ValueError(f"Unknown term suffix: {term_code}")
    return AcademicTerm(year=year, season_order=TERM_ORDER[suffix])


def term_sort_key(term_code: str) -> tuple[int, int]:
    term = parse_term_code(term_code)
    return (term.year, term.season_order)


def compare_terms(left: str, right: str) -> int:
    left_key = term_sort_key(left)
    right_key = term_sort_key(right)
    if left_key < right_key:
        return -1
    if left_key > right_key:
        return 1
    return 0


def next_term(term_code: str) -> str:
    current = parse_term_code(term_code)
    if current.suffix == "FA":
        return f"{current.year + 1}SP"
    return f"{current.year}{ORDER_TO_TERM[current.season_order + 1]}"


def previous_term(term_code: str) -> str:
    current = parse_term_code(term_code)
    if current.suffix == "SP":
        return f"{current.year - 1}FA"
    return f"{current.year}{ORDER_TO_TERM[current.season_order - 1]}"


def academic_year_label(term_code: str) -> str:
    current = parse_term_code(term_code)
    if current.suffix == "FA":
        return f"{current.year}-{current.year + 1}"
    return f"{current.year - 1}-{current.year}"

