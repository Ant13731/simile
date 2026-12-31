from typing import ClassVar, Generator
from contextlib import contextmanager
from dataclasses import fields, dataclass
from functools import singledispatch

from src.mod.data import ast_
from src.mod.pipeline.printer.type_ import type_to_source

type BlockInside = str | list[BlockInside]
type Block = list[BlockInside]


class BlockPrinter:
    def __init__(self, separate_compound_statements: bool = True) -> None:
        self.root: Block = []
        self._current_block: Block = self.root
        self._current_line: str = ""
        self.separate_compound_statements = separate_compound_statements

    # Infra/helpers
    def line(self, text: str = "") -> None:
        self._current_block.append(text)

    @contextmanager
    def indented(self) -> Generator[Block]:
        parent = self._current_block
        # child is the "indented" Block
        child: Block = []
        parent.append(child)

        self._current_block = child
        try:
            yield child
        finally:
            self._current_block = parent

    @contextmanager
    def line_then_indent(self, line: str) -> Generator[None]:
        self.line(line)
        with self.indented() as indented_block:
            yield  # caller within "with" block adds their lines here
            if not indented_block:  # If the caller did not add anything, we populate an empty block with some value (like "pass" for python)
                self.empty_block()

    # Actual lowering logic (for statements, exprs treated separately)
    def lower(self, ast: ast_.ASTNode) -> None:
        raise NotImplementedError

    def expr(self, ast: ast_.ASTNode, parent_ast: ast_.ASTNode | None = None, slot_of_parent: int = 0) -> BlockInside:
        raise NotImplementedError

    def empty_block(self) -> None:
        # ex. for python, self.line("pass")
        raise NotImplementedError

    # Rendering
    def render(self, block: Block | None = None, indent_level: int = 0) -> str:
        lines = ""
        if block is None:
            block = self.root
        for line in block:
            if isinstance(line, list):
                lines += self.render(line, indent_level + 1)
                continue

            lines += self._render_single_line(line, indent_level)
        return lines

    def _render_single_line(self, line: str, indent_level: int) -> str:
        raise NotImplementedError


class PlainBlockPrinter(BlockPrinter):
    def _render_single_line(self, line: str, indent_level: int) -> str:
        if not line:
            return "\n"
        return "    " * indent_level + line + "\n"
