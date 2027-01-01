from dataclasses import dataclass


@dataclass
class PrintAST:
    pass


@dataclass
class Text(PrintAST):
    value: str


@dataclass
class Indent(PrintAST):
    value: PrintAST


@dataclass
class Concat(PrintAST):
    """Items written on one line"""

    items: list[PrintAST]


@dataclass
class Line(PrintAST):
    """Items written on one line if they fit, otherwise each item gets its own line (ie. this is a Concat that may be split into a block)"""

    items: list[PrintAST]


@dataclass
class Block(PrintAST):
    """Items start on a newline each"""

    items: list[PrintAST]
