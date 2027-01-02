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

    def _render_single_line(self, line: str, indent_level: int) -> str:
        if not line:
            return ""
        return "    " * indent_level + line

    def render(self, ast: PrintAST) -> str:
        # ast = self.normalize(ast)
        # if not isinstance(ast, Block):
        #     raise NotImplementedError

        rendered_lines = []
        ast_as_lines = self._lines(ast)
        for line, indent_level in ast_as_lines:
            # indent_level = 0
            # while isinstance(item, Indent):
            #     indent_level += 1
            #     item = item.value
            # if not isinstance(item, Text):
            #     raise SimilePrinterError(f"Text is not in expected normalized form. Found a non-text non-indent object within a Block. Item: {item}. Full normalized ast: {ast}")

            rendered_lines.append(self._render_single_line(line, indent_level))
        return "\n".join(rendered_lines)

    def _lines(self, ast: PrintAST, indent_level: int = 0) -> list[tuple[str, int]]:
        match ast:
            case Text(value):
                return [(value, indent_level)]
            case Indent(value):
                return self._lines(value, indent_level + 1)
            case Block(items):
                return [l for i in items for l in self._lines(i, indent_level)]
            case Concat(items) | Line(items):  # Treat Line as Concat for now to keep things simple
                rendered_items: list[tuple[str, int]] = []
                for item in items:
                    rendered_item = self._lines(item, indent_level)
                    if rendered_items and rendered_item:
                        last_rendered_item, last_rendered_indentation = rendered_items.pop()
                        first_of_rendered_item, _ = rendered_item.pop(0)
                        rendered_items.append((last_rendered_item + first_of_rendered_item, last_rendered_indentation))

                    rendered_items.extend(rendered_item)

                if not rendered_items:  # This is just a blank line
                    return [("", indent_level)]
                return rendered_items
        raise SimilePrinterError(f"Missing PrintAST-to-lines definition for {type(ast)}. Value: {ast}")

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
                self.run_normalization = True
                return Block([Indent(self._normalize(item)) for item in items])
            case Indent(value):
                return Indent(self._normalize(value))
            case Line(items):
                return self._normalize(Concat(items))
            case Concat([Indent(value), *rest]):
                return Indent(self._normalize(Concat([value, *rest])))
            case Concat(items):
                if len(items) == 0:
                    return Text("")

                items_pre_block: list[PrintAST] = []
                items_post_block: list[PrintAST] = []
                block_item = None
                for item in items:
                    normalized_item = self._normalize(item)
                    if isinstance(normalized_item, Block) and block_item is None:
                        block_item = normalized_item
                        continue

                    if block_item is None:
                        items_pre_block.append(normalized_item)
                    else:
                        items_post_block.append(normalized_item)
                if block_item is not None:
                    if len(block_item.items) == 0:
                        logger.warning(f"Block item was empty within Concat object. Pre-block: {items_pre_block}. Post-block: {items_post_block}")
                        return self._normalize(Concat(items_pre_block + items_post_block))
                    if len(block_item.items) == 1:  # A block with one value is just a line/concat, so simplify
                        return self._normalize(Concat([*items_pre_block, block_item.items[0], *items_post_block]))
                    block_item.items[0] = Concat([*items_pre_block, block_item.items[0]])
                    block_item.items[-1] = Concat([block_item.items[-1], *items_post_block])
                    return self._normalize(block_item)  # Normalize with the block item on the outside of the Concat

                # If block item is none, then all values should be in items_pre_block
                concat_as_str = self.flattened_concat_items_to_str(items_pre_block)
                return Text(concat_as_str)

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
