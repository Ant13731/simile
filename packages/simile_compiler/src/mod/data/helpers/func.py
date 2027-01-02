from dataclasses import fields, is_dataclass
from typing import TypeVar, Callable, Any, Iterable

T = TypeVar("T")
V = TypeVar("V")


def flatten(xss: Iterable[Iterable[T]]) -> list[T]:
    return [x for xs in xss for x in xs]


def insert_between(separator: T, elements: Iterable[T]) -> list[T]:
    return [x for elem in elements for x in (elem, separator)][:-1]


def map_by_2(func: Callable[[T, T], T], elements: Iterable[T]) -> list[T]:
    ret = []
    current = []
    for elem in elements:
        current.append(elem)
        if len(current) >= 2:
            ret.append(func(*current))
            current = []
    if len(current) == 1:
        ret.append(current[0])
    return ret
