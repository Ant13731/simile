from __future__ import annotations

from pathlib import Path
from loguru import logger
import itertools

import pytest

from src.mod.data.ast_ import ASTNode
from src.mod.data import ast_
from src.mod.pipeline.parser import parse
from src.mod.pipeline.printer import ast_to_source
from src.mod.data.standard_library import STANDARD_LIBRARY_FILES
from tests.mod.examples import EXAMPLES_FILES

from tests.mod.parser_test import (
    BASIC_EXPRESSION_CASES,
    TYPE_EXPRESSION_CASES,
    SIMPLE_STATEMENT_CASES,
    MULTI_SIMPLE_STATEMENT_CASES,
    COMPOUND_STATEMENT_CASES,
    STRUCTURED_PROGRAM_CASES,
    COMPREHENSION_CASES,
    RELATION_SUBTYPE_CASES,
    SET_RELATION_OPERATION_CASES,
    COLLECTION_NEWLINE_CASES,
    ADVANCED_EXPRESSION_CASES,
    ADVANCED_STATEMENT_CASES,
    QUANTIFICATION_AND_TYPING_CASES,
    start_with_body,
    start_with_statements,
    normalize_source,
)


def round_trip_parse(source: str) -> ASTNode:
    """Parse the source code, convert the AST back to source code, and parse it again."""
    ast = parse(source, Path("test_source_file_path"))
    source_from_ast = ast_to_source(ast)
    return parse(source_from_ast, Path("test_source_file_path"))


class TestASTToSourceHappyPath:
    @pytest.mark.parametrize(
        "source, expected_body",
        BASIC_EXPRESSION_CASES,
    )
    def test_parse_basic_expressions(self, source: str, expected_body: ASTNode):
        assert round_trip_parse(source) == start_with_body(source, expected_body)

    @pytest.mark.parametrize(
        "source, expected_body",
        TYPE_EXPRESSION_CASES,
    )
    def test_parse_type_expressions(self, source: str, expected_body: ASTNode):
        assert round_trip_parse(source) == start_with_body(source, expected_body)

    @pytest.mark.parametrize(
        "source, expected_body",
        SIMPLE_STATEMENT_CASES,
    )
    def test_parse_simple_statements(self, source: str, expected_body: ASTNode):
        assert round_trip_parse(source) == start_with_body(source, expected_body)

    @pytest.mark.parametrize(
        "source, expected_body",
        MULTI_SIMPLE_STATEMENT_CASES,
    )
    def test_parse_multiple_simple_statements(self, source: str, expected_body: list[ASTNode]):
        assert round_trip_parse(source) == start_with_statements(source, expected_body)

    @pytest.mark.parametrize(
        "source, expected_body",
        COMPOUND_STATEMENT_CASES,
    )
    def test_parse_compound_statements(self, source: str, expected_body: ASTNode):
        assert round_trip_parse(source) == start_with_body(source, expected_body)

    @pytest.mark.parametrize(
        "source, expected_body",
        STRUCTURED_PROGRAM_CASES,
    )
    def test_parse_structured_programs(self, source: str, expected_body: ASTNode):
        source = normalize_source(source)
        assert round_trip_parse(source) == start_with_body(source, expected_body)

    @pytest.mark.parametrize(
        "source, expected_body",
        COMPREHENSION_CASES,
    )
    def test_parse_comprehensions(self, source: str, expected_body: ASTNode):
        assert round_trip_parse(source) == start_with_body(source, expected_body)

    @pytest.mark.parametrize(
        "source, expected_body",
        RELATION_SUBTYPE_CASES,
    )
    def test_parse_relation_subtypes(self, source: str, expected_body: ASTNode):
        assert round_trip_parse(source) == start_with_body(source, expected_body)

    @pytest.mark.parametrize(
        "source, expected_body",
        SET_RELATION_OPERATION_CASES,
    )
    def test_parse_set_and_relation_operations(self, source: str, expected_body: ASTNode):
        assert round_trip_parse(source) == start_with_body(source, expected_body)

    @pytest.mark.parametrize(
        "source, expected_body",
        COLLECTION_NEWLINE_CASES,
    )
    def test_parse_collections_with_newlines(self, source: str, expected_body: ASTNode):
        source = normalize_source(source)
        assert round_trip_parse(source) == start_with_body(source, expected_body)

    @pytest.mark.parametrize(
        "source, expected_body",
        ADVANCED_EXPRESSION_CASES,
    )
    def test_parse_advanced_expressions(self, source: str, expected_body: ASTNode):
        assert round_trip_parse(source) == start_with_body(source, expected_body)

    @pytest.mark.parametrize(
        "source, expected_body",
        ADVANCED_STATEMENT_CASES,
    )
    def test_parse_advanced_statements(self, source: str, expected_body: ASTNode):
        assert round_trip_parse(source) == start_with_body(source, expected_body)

    @pytest.mark.parametrize(
        "source, expected_body",
        QUANTIFICATION_AND_TYPING_CASES,
    )
    def test_parse_quantification_and_typing_forms(self, source: str, expected_body: ASTNode):
        assert round_trip_parse(source) == start_with_body(source, expected_body)


class TestSimileFiles:
    @pytest.mark.parametrize("source_path", STANDARD_LIBRARY_FILES + EXAMPLES_FILES)
    def test_parses_to_source_without_exceptions(self, source_path: Path):
        with open(source_path, "r", encoding="utf-8") as f:
            source = f.read()
        ast = parse(source, source_path)
        source_from_ast = ast_to_source(ast)
        round_trip_ast = parse(source_from_ast, source_path)
        assert ast == round_trip_ast


def formulate_test_str(
    l_op: ast_.BinaryOperator | ast_.RelationOperator | ast_.UnaryOperator | ast_.ListOperator | ast_.QuantifierOperator,
    r_op: ast_.BinaryOperator | ast_.RelationOperator | ast_.UnaryOperator | ast_.ListOperator | ast_.QuantifierOperator,
    l_paren: bool = False,
    r_paren: bool = False,
) -> str | None:
    if isinstance(l_op, ast_.UnaryOperator) and isinstance(r_op, ast_.UnaryOperator):
        return None
    if isinstance(l_op, ast_.UnaryOperator) and r_paren:
        return None
    if isinstance(r_op, ast_.UnaryOperator) and l_paren:
        return None
    if l_paren and r_paren:
        return None

    if isinstance(r_op, ast_.UnaryOperator):
        if r_op == ast_.UnaryOperator.INVERSE:
            r_str = f"y{r_op.to_source()}"
        else:
            r_str = f"{r_op.to_source()}y"
        if r_paren:
            r_str = f"({r_str})"
        return f"x {l_op.to_source()} {r_str}"
    if isinstance(l_op, ast_.UnaryOperator):
        if l_op == ast_.UnaryOperator.INVERSE:
            l_str = f"x{l_op.to_source()}"
        else:
            l_str = f"{l_op.to_source()}x"
        if l_paren:
            l_str = f"({l_str})"
        return f"{l_str} {r_op.to_source()} y"

    if l_paren:
        return f"(x {l_op.to_source()} y) {r_op.to_source()} z"
    if r_paren:
        return f"x {l_op.to_source()} (y {r_op.to_source()} z)"
    return f"x {l_op.to_source()} y {r_op.to_source()} z"


IGNORE_OPERATORS = {
    ast_.QuantifierOperator.SEQUENCE,
    ast_.QuantifierOperator.SET,
    ast_.QuantifierOperator.RELATION,
    ast_.QuantifierOperator.BAG,
}
OPERATOR_LIST: set[ast_.BinaryOperator | ast_.RelationOperator | ast_.UnaryOperator | ast_.ListOperator | ast_.QuantifierOperator] = {
    *set(ast_.BinaryOperator),
    *set(ast_.RelationOperator),
    *set(ast_.UnaryOperator),
    *set(ast_.ListOperator),
    *set(ast_.QuantifierOperator),
}.difference(
    IGNORE_OPERATORS
)  # type: ignore
OPERATOR_PAIRS_LIST: list[
    tuple[
        ast_.BinaryOperator | ast_.RelationOperator | ast_.UnaryOperator | ast_.ListOperator | ast_.QuantifierOperator,
        ast_.BinaryOperator | ast_.RelationOperator | ast_.UnaryOperator | ast_.ListOperator | ast_.QuantifierOperator,
    ]
] = list(itertools.product(OPERATOR_LIST, OPERATOR_LIST))

INPUT_PRECEDENCE_STRINGS = sorted(list(filter(None, (map(lambda ops: formulate_test_str(ops[0], ops[1]), OPERATOR_PAIRS_LIST)))))
INPUT_PRECEDENCE_STRINGS_L_PAREN = sorted(list(filter(None, (map(lambda ops: formulate_test_str(ops[0], ops[1], l_paren=True), OPERATOR_PAIRS_LIST)))))
INPUT_PRECEDENCE_STRINGS_R_PAREN = sorted(list(filter(None, (map(lambda ops: formulate_test_str(ops[0], ops[1], r_paren=True), OPERATOR_PAIRS_LIST)))))


class TestPrecedencePrinterOrder:
    # This test ensures that the ast_to_source funcs dont remove parenthesis that are actually needed

    @pytest.mark.parametrize("source", INPUT_PRECEDENCE_STRINGS)
    def test_precedence(self, source: str):
        logger.debug(f"Testing {source}")
        try:
            ast = parse(source, Path("test_source_file_path"))
        except Exception as e:
            pytest.skip(f"Failed to parse original input: {source}. Got {e}")

        source_from_ast = ast_to_source(ast)
        round_trip_ast = parse(source_from_ast, Path("test_source_file_path"))
        assert ast == round_trip_ast

    @pytest.mark.parametrize("source", INPUT_PRECEDENCE_STRINGS_L_PAREN + INPUT_PRECEDENCE_STRINGS_R_PAREN)
    def test_precedence_l_paren(self, source: str):
        logger.debug(f"Testing {source}")
        try:
            ast = parse(source, Path("test_source_file_path"))
        except Exception as e:
            pytest.skip(f"Failed to parse original input: {source}. Got {e}")

        source_from_ast = ast_to_source(ast)
        round_trip_ast = parse(source_from_ast, Path("test_source_file_path"))
        assert ast == round_trip_ast

    @pytest.mark.parametrize("source", INPUT_PRECEDENCE_STRINGS_R_PAREN)
    def test_precedence_r_paren(self, source: str):
        logger.debug(f"Testing {source}")
        try:
            ast = parse(source, Path("test_source_file_path"))
        except Exception as e:
            pytest.skip(f"Failed to parse original input: {source}. Got {e}")

        source_from_ast = ast_to_source(ast)
        round_trip_ast = parse(source_from_ast, Path("test_source_file_path"))
        assert ast == round_trip_ast
