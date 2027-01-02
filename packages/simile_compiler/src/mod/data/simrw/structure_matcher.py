from functools import singledispatchmethod
from dataclasses import dataclass, field
from loguru import logger
from copy import copy

from src.mod.data import ast_


@dataclass
class StructureMatcher:
    match_identifier_names: set[str]

    _matched_so_far: dict[str, ast_.ASTNode] = field(default_factory=lambda: {})

    def match(self, ast: ast_.ASTNode, against: ast_.ASTNode) -> dict[str, ast_.ASTNode] | None:
        # NOTE: params are swapped to work with single dispatch method
        if self._match(against, ast):
            return self._matched_so_far
        return None

    @singledispatchmethod
    def _match(self, against: ast_.ASTFieldChildren, ast: ast_.ASTFieldChildren) -> bool:
        # Matching rules for simrw need to consider statement rules vs expr rules.
        # Every rule's left side is initially wrapped in a Statements node.
        # If it has 1 item, it is an expr rule, else it is a statement rule
        raise NotImplementedError(f"Structural match not implemented for {type(ast)}. Attempted matching {ast} against {against}. Matched so far: {self._matched_so_far}")

    @_match.register
    def _(self, against: ast_.Identifier, ast: ast_.ASTFieldChildren) -> bool:
        from src.mod.pipeline.printer.ast_ import lower_to_source

        if not isinstance(ast, ast_.ASTNode):
            return False
        logger.debug(f"Matching against identifier: {against.name} with AST: {lower_to_source(ast)}")
        if against.name not in self.match_identifier_names:
            return False
        if against.name not in self._matched_so_far:
            self._matched_so_far[against.name] = ast
            logger.debug(f"Matched identifier: {against.name} to AST: {lower_to_source(ast)}")

        return self._matched_so_far[against.name] == ast

    @_match.register
    def _(self, against: ast_.Statements, ast: ast_.ASTFieldChildren) -> bool:
        from src.mod.pipeline.printer.ast_ import lower_to_source

        statements_to_match = len(against.items)
        if statements_to_match == 1:
            # Delegate to the expr rule handling
            return self._match(against.items[0], ast)

        # Statement rules only apply to statements
        if not isinstance(ast, ast_.Statements):
            return False

        matched_prior_to_statement_rule = copy(self._matched_so_far)
        for i in range(len(ast.items) - statements_to_match + 1):
            if self._match(against.items, ast.items[i : i + statements_to_match]):
                return True
            # Reset substitutions from a failed match
            self._matched_so_far = copy(matched_prior_to_statement_rule)
        return False

    @_match.register
    def _(self, against: ast_.ASTNode, ast: ast_.ASTFieldChildren) -> bool:
        from src.mod.pipeline.printer.ast_ import lower_to_source

        if not isinstance(ast, ast_.ASTNode):
            return False
        logger.debug(f"Matching against ASTNode: {lower_to_source(against)} with AST: {lower_to_source(ast)}")
        # Use a purely structural match, but at least one side must be a subclass or eq to the other
        if not issubclass(type(against), type(ast)) and not issubclass(type(ast), type(against)):
            return False
        return self._match(list(against.children()), list(ast.children()))

    @_match.register
    def _(self, against: list, ast: ast_.ASTFieldChildren) -> bool:
        from src.mod.pipeline.printer.ast_ import lower_to_source

        if not isinstance(ast, list):
            return False
        logger.debug(f"Matching against list: {against} with AST: {list(map(lambda a: lower_to_source(a) if isinstance(a, ast_.ASTNode) else a, ast))}")
        if len(against) != len(ast):
            return False
        for against_item, ast_item in zip(against, ast):
            if not self._match(against_item, ast_item):
                return False
        return True

    @_match.register
    def _(self, against: ast_.Operators, ast: ast_.ASTFieldChildren) -> bool:
        if isinstance(ast, ast_.Operators):
            logger.debug(f"Matching against operator: {against} with AST: {ast}")
        return against == ast

    @_match.register
    def _(self, against: bool, ast: ast_.ASTFieldChildren) -> bool:
        return against == ast
