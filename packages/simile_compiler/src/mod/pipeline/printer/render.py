from functools import singledispatch, singledispatchmethod
from loguru import logger

from src.mod.data.print.ast_ import (
    PrintAST,
    Text,
    Indent,
    Concat,
    Line,
    Block,
)
from src.mod.pipeline.printer.error import SimilePrinterError


class PrintASTRenderer:
    @classmethod
    def _render_single_line(cls, line: str, indent_level: int) -> str:
        if not line:
            return ""
        return "    " * indent_level + line

    @classmethod
    def render(cls, ast: PrintAST) -> str:
        return "\n".join(cls._render_single_line(*line_with_indent_level) for line_with_indent_level in cls.render_lines_with_indent_level(ast))

    @classmethod
    def render_lines_with_indent_level(cls, ast: PrintAST, indent_level: int = 0) -> list[tuple[str, int]]:
        match ast:
            case Text(value):
                return [(value, indent_level)]
            case Indent(value):
                return cls.render_lines_with_indent_level(value, indent_level + 1)
            case Block(items):
                return [l for i in items for l in cls.render_lines_with_indent_level(i, indent_level)]
            case Concat(items) | Line(items):  # Treat Line as Concat for now to keep things simple
                rendered_items: list[tuple[str, int]] = []
                for item in items:
                    rendered_item = cls.render_lines_with_indent_level(item, indent_level)
                    if rendered_items and rendered_item:
                        last_rendered_item, last_rendered_indentation = rendered_items.pop()
                        first_of_rendered_item, _ = rendered_item.pop(0)
                        rendered_items.append((last_rendered_item + first_of_rendered_item, last_rendered_indentation))

                    rendered_items.extend(rendered_item)

                if not rendered_items:  # This is just a blank line
                    return [("", indent_level)]
                return rendered_items
        raise SimilePrinterError(f"Missing PrintAST-to-lines definition for {type(ast)}. Value: {ast}")


class LatexPrintASTRenderer(PrintASTRenderer):
    @classmethod
    def _render_single_line(cls, line: str, indent_level: int) -> str:
        if not line:
            return f"\\simlni{{0}}{{}}"
        return f"\\simlni{{{indent_level}}}{{{line}}}"
