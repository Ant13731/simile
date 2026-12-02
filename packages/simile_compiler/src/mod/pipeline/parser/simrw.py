from __future__ import annotations
from typing import Any, ClassVar
from dataclasses import dataclass
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, ClassVar, Any, NoReturn, TypeVar, Mapping

from loguru import logger

from src.mod.pipeline.parser.simile import Parser as SimileParser, store_derivation, ParseException, ParseError
from src.mod.pipeline.scanner import Token, TokenType, scan_simrw, TOKENS_THAT_CAN_ACT_AS_TYPE_IDENTIFIERS
from src.mod.data import ast_
from src.mod.data.simrw.ast_ import SimrwRuleAST, Vars, Rewrite, Guards


@dataclass
class SimrwParser(SimileParser):
    first_sets: ClassVar[Mapping[str, set[str | TokenType]]] = {
        **SimileParser.first_sets,
        "start_simrw": {"simrw_rule"},
        "simrw_rule": {TokenType.RULE},
        "vars_in": {TokenType.VARS_IN},
        "vars_out": {TokenType.VARS_OUT},
        "var": {"typed_name"},
        "rewrite": {TokenType.REWRITE},
        "guards": {TokenType.WHEN},
    }

    @store_derivation
    def start_simrw(self) -> list[SimrwRuleAST]:
        if not self.tokens or self.eof:
            return []
        rewrite_rule_asts = []
        while self.peek().type_ in self.get_first_set("simrw_rule"):
            try:
                if self.match(TokenType.COMMENT):
                    continue
                rewrite_rule_asts.append(self.simrw_rule())
            except ParseException:
                self.synchronize()
        try:
            if not self.eof and self.peek().type_ != TokenType.NEWLINE and self.peek(1).type_ != TokenType.EOF:
                self.error(
                    f"Unexpected token(s) after parsing SimRW statements (all tokens should be consumed by this point). Leftover tokens: {self.tokens[self.current_index :]}"
                )
        except ParseException:
            pass

        return rewrite_rule_asts

    @store_derivation
    def simrw_rule(self) -> SimrwRuleAST:
        self.consume(TokenType.RULE, "Expected rewrite rule marker")
        t = self.advance()
        if t.type_ not in {TokenType.IDENTIFIER, *TOKENS_THAT_CAN_ACT_AS_TYPE_IDENTIFIERS}:
            self.error("Simrw rule missing an identifier name")
        name = t.value
        self.consume(TokenType.COLON, "Expected colon after rewrite rule marker")
        self.consume(TokenType.NEWLINE, "rewrite rule block must start on a newline")
        self.consume(TokenType.INDENT, "rewrite rule block must be indented")
        vars_in: Vars = Vars([])
        if self.peek().type_ in self.get_first_set("vars_in"):
            vars_in = self.vars_in()

        vars_out: Vars = Vars([])
        if self.peek().type_ in self.get_first_set("vars_out"):
            vars_out = self.vars_out()

        rewrite = self.rewrite()

        guards: Guards = Guards([])
        if self.peek().type_ in self.get_first_set("guards"):
            guards = self.guards()
        self.consume(TokenType.DEDENT, "rewrite rule must be followed by a dedent")
        return SimrwRuleAST(name, vars_in, vars_out, rewrite, guards)

    @store_derivation
    def vars_in(self) -> Vars:
        self.consume(TokenType.VARS_IN, "Expected vars_in section marker")
        self.consume(TokenType.COLON, "Expected colon after vars_in marker")
        self.consume(TokenType.NEWLINE, "vars_in block must start on a newline")
        self.consume(TokenType.INDENT, "vars_in block must be indented")
        vars_ = [self.var()]
        while self.match(TokenType.NEWLINE) and self.peek().type_ != TokenType.DEDENT:
            vars_.append(self.var())
        self.consume(TokenType.DEDENT, "vars_in block must be followed by a dedent")
        return Vars(vars_)

    @store_derivation
    def vars_out(self) -> Vars:
        self.consume(TokenType.VARS_OUT, "Expected vars_out section marker")
        self.consume(TokenType.COLON, "Expected colon after vars_out marker")
        self.consume(TokenType.NEWLINE, "vars_out block must start on a newline")
        self.consume(TokenType.INDENT, "vars_out block must be indented")
        vars_ = [self.var()]
        while self.match(TokenType.NEWLINE) and self.peek().type_ != TokenType.DEDENT:
            vars_.append(self.var())
        self.consume(TokenType.DEDENT, "vars_out block must be followed by a dedent")
        return Vars(vars_)

    @store_derivation
    def rewrite(self) -> Rewrite:
        self.consume(TokenType.REWRITE, "Expected rewrite section marker")
        self.consume(TokenType.COLON, "Expected colon after rewrite marker")
        self.consume(TokenType.NEWLINE, "rewrite block must start on a newline")
        self.consume(TokenType.INDENT, "rewrite block must be indented")

        backtrack_ctx = self.prep_backtrack()
        try:
            left = self.statements(False)
        except ParseException:
            self.backtrack_from_error(*backtrack_ctx)
            # Allow rewrite rules to be written as L ~> R and
            # L
            # ~>
            # R
            left = ast_.Statements([self.simple_stmt()])

        if self.match(TokenType.REWRITE_ARROW):
            self.match(TokenType.NEWLINE)  # Optional newline before the right hand side
            # Statements should always match and consume the NEWLINE at the end here, even for single line L ~> R rewrites
            # try:
            right = self.statements(False)
            # except ParseException:
            #     self.backtrack_from_error(*backtrack_ctx)
            #     right = ast_.Statements([self.expr()])

            self.consume(TokenType.DEDENT, "rewrite block must be followed by a dedent")
            return Rewrite(left, right)

        self.consume(TokenType.DEDENT, "rewrite block must be followed by a dedent")
        return Rewrite(left, ast_.None_())

    @store_derivation
    def guards(self) -> Guards:
        self.consume(TokenType.WHEN, "Expected guards section marker")
        self.consume(TokenType.COLON, "Expected colon after guards marker")
        self.consume(TokenType.NEWLINE, "guards block must start on a newline")
        self.consume(TokenType.INDENT, "guards block must be indented")
        exprs = [self.expr()]
        while self.match(TokenType.NEWLINE) and self.peek().type_ != TokenType.DEDENT:
            exprs.append(self.expr())
        self.consume(TokenType.DEDENT, "guards block must be followed by a dedent")
        return Guards(exprs)

    @store_derivation
    def var(self) -> ast_.TypedName | ast_.TraitApplication:
        typed_name = self.typed_name()
        backtrack_ctx = self.prep_backtrack()
        try:
            attempted_traits_parse = self.trait_stmt()
            return ast_.TraitApplication(typed_name, attempted_traits_parse)
        except ParseException:
            self.backtrack_from_error(*backtrack_ctx)
        return typed_name


# OLD
# from lark import Lark, Transformer, Token
# from lark.indenter import PythonIndenter

# from src.mod.data.simrw.ast_ import SimrwAST


# class RewriteTransformer(Transformer):
#     def start(self, items) -> list[SimrwAST]:
#         return items

#     def rule(self, items: tuple[Token, tuple[str, str, str, list[str]]]) -> SimrwAST:
#         return SimrwAST(
#             items[0].value,
#             items[1][0],
#             items[1][1],
#             items[1][2],
#             items[1][3],
#         )

#     def vars_and_rest(self, items) -> tuple[str, str, str, list[str]]:
#         return items[0], *items[1]

#     def rewrite_and_rest(self, items) -> tuple[str, str, list[str]]:
#         if items[2] is None:
#             return items[0], items[1], []
#         return items[0], items[1], items[2]

#     def when_and_rest(self, items: list[list[str]]) -> list[str]:
#         return items[0]

#     def vars(self, items) -> str:
#         return "\n".join([_strip_expected_prefix_whitespace(i) for i in items]).strip()

#     def rewrite_left(self, items) -> str:
#         return "\n".join([_strip_expected_prefix_whitespace(i) for i in items]).strip()

#     def rewrite_right(self, items: list[Token]) -> str:
#         return "\n".join([_strip_expected_prefix_whitespace(i) for i in items]).strip()

#     def when(self, items: list[Token]) -> list[str]:
#         return [_strip_expected_prefix_whitespace(i) for i in items]


# def _strip_expected_prefix_whitespace(s_any: Any) -> str:
#     # FIXME TODO: SIMRW's PARSER DOES NOT HANDLE MULTILINE OR INDENTED EXPRESSIONS. When it can, this func may be needed
#     return str(s_any)
#     # s = str(s_any)
#     # if s.startswith(" " * 8):
#     #     logger.debug(f"Stripping 8 spaces from line: {s}")
#     #     return s[8:]
#     # logger.warning(f"Expected rewrite rule line to start with 8 spaces, but got: {s}")
#     # return s


def parse_simrw(source_text: str, source_file_path: Path | None = None) -> list[SimrwRuleAST]:
    tokens = scan_simrw(source_text)
    tokens_without_comments = list(filter(lambda t: t.type_ != TokenType.COMMENT, tokens))
    parser = SimrwParser(tokens_without_comments, source_text, source_file_path)
    res = parser.start_simrw()

    if not parser.errors:
        return res

    raise ParseError(parser)


def parse_simrw_file(file_path: Path) -> list[SimrwRuleAST]:
    logger.debug(f"Parsing simrw file {file_path}")
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    return parse_simrw(content, file_path)
