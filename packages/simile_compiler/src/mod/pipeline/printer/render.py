from functools import singledispatch, singledispatchmethod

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

    def _render_single_line(self, line: str, indent_level: int) -> str:
        if not line:
            return ""
        return "    " * indent_level + line

    def render(self, ast: PrintAST) -> str:
        ast = self.normalize(ast)
        if not isinstance(ast, Block):
            raise NotImplementedError
        ret = ""
        for item in ast.items:
            indent_level = 0
            while isinstance(item, Indent):
                indent_level += 1
                item = item.value
            if not isinstance(item, Text):
                raise SimilePrinterError(f"Text is not in expected normalized form. Found a non-text non-indent object within a Block. Item: {item}. Full normalized ast: {ast}")

            ret += self._render_single_line(item.value, indent_level)
        return ret

    def normalize(self, ast: PrintAST) -> PrintAST:
        self.run_normalization = True
        while self.run_normalization:
            self.run_normalization = False
            ast = self._normalize(ast)
        return ast

    def _normalize(self, ast: PrintAST) -> PrintAST:
        # Normalized form: a single Block(Indent(Text) | Text)
        match ast:
            case Text(_):
                return ast
            case Indent(Block(items)):
                _block_items: list[PrintAST] = []
                for item in items:
                    _block_items.append(Indent(self._normalize(item)))
                return Block(_block_items)
            case Indent(_):
                return Indent(self._normalize(ast))
            case Line(items):
                return self._normalize(Concat(items))
            case Concat(items):
                if len(items) == 0:
                    return Text("")

                concat_items = []
                for item in items[:-1]:
                    normalized_item = self._normalize(item)
                    if isinstance(normalized_item, Block):
                        raise SimilePrinterError(f"Unexpected block entry in concat: {item} within {ast}")
                    if isinstance(normalized_item, Concat):
                        concat_items.extend(normalized_item.items)
                    else:
                        concat_items.append(normalized_item)

                final_item = self._normalize(items[-1])
                if not isinstance(final_item, Block):
                    if isinstance(final_item, Concat):
                        concat_items.extend(final_item.items)
                    else:
                        concat_items.append(final_item)

                    # Normalize concats to a text when all top levels are eliminated
                    concat_as_str = self.flattened_concat_items_to_str(concat_items)
                    return Text(concat_as_str)
                    # return Concat(concat_items)

                if len(final_item.items) == 0:
                    return Concat(concat_items)

                # The final item is a Block
                concat_items.append(final_item.items[0])
                rest_of_block_items = final_item.items[1:]
                self.run_normalization = True
                return Block([Concat(concat_items), *rest_of_block_items])
            case Block(items):
                _items = []
                for item in items:
                    normalized_item = self._normalize(item)
                    if isinstance(normalized_item, Block):
                        _items.extend(normalized_item.items)
                    else:
                        _items.append(normalized_item)
                return Block(_items)
        raise SimilePrinterError(f"Missing normalization definition for AST type {type(ast)}")

    def flattened_concat_items_to_str(self, concat_items: list[PrintAST]) -> str:
        concat_items_as_strs = []
        for item in concat_items:
            if not isinstance(item, Text):
                raise SimilePrinterError(f"Expected Concat items to be a list of Text objects during normalization. Got {type(item)} of value {item} within list {concat_items}")

            concat_items_as_strs.append(item.value)
        return "".join(concat_items_as_strs)


class LatexPrintASTRenderer(PrintASTRenderer):
    def _render_single_line(self, line: str, indent_level: int) -> str:
        if not line:
            return f"\\simlni{{0}}{{}}\n"
        return f"\\simlni{{{indent_level}}}{{{line}}}\n"
