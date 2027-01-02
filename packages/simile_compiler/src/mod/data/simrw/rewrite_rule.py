from __future__ import annotations
from typing import Any, Callable, Sequence, ClassVar
from dataclasses import dataclass, field
from copy import deepcopy
from typing import TYPE_CHECKING
from functools import wraps

from loguru import logger

from src.mod.data import ast_

from src.mod.data.simrw.structure_matcher import StructureMatcher
from src.mod.data.simrw.guard_condition import PatternMatchVars, GuardCondition, GUARD_CONDITIONS
from src.mod.data.print import PrintAST

if TYPE_CHECKING:
    from src.mod.pipeline.analysis.type_synthesizer import TypeSynthesizer


class RewriteRuleError(Exception):
    pass


@dataclass(kw_only=True)
class RewriteRule:
    class_name: ClassVar[str]
    rewrite_var_counter: ClassVar[int] = 0

    num_matches_attempted: int = 0
    num_matches_applied: int = 0

    def apply(self, ast: ast_.ASTNode, type_synthesizer: TypeSynthesizer) -> ast_.ASTNode | None:
        from src.mod.pipeline.printer.ast_ import lower_to_source

        self.num_matches_attempted += 1
        logger.debug(f"Applying rewrite rule {self.name()} to AST: {lower_to_source(ast)}")
        result = self._apply(ast, type_synthesizer)
        if result is not None:
            self.num_matches_applied += 1
            logger.debug(f"Rewrite rule result: {lower_to_source(result)}")

        return result

    def _apply(self, ast: ast_.ASTNode, type_synthesizer: TypeSynthesizer) -> ast_.ASTNode | None:
        raise NotImplementedError

    def name(self) -> str:
        return self.class_name

    @classmethod
    def fresh_var(cls) -> str:
        RewriteRule.rewrite_var_counter += 1
        return f"simrw_var_{RewriteRule.rewrite_var_counter}"

    def to_latex(self) -> PrintAST:
        raise NotImplementedError(f"RewriteRule to latex not implemented for {type(self)}")


@dataclass
class SimrwRule(RewriteRule):
    # Class name is for rewrite rules with overriding apply statements (basically hardcoded)
    # here we use normal name since rewrites will be instances of this class
    class_name: ClassVar[str] = "SimrwRule"

    _name: str
    vars_in: PatternMatchVars
    vars_out: PatternMatchVars
    rewrite_left: ast_.ASTNode
    rewrite_right: ast_.ASTNode | None
    # These should be guarding functions that accept vars_
    guards: list[GuardCondition]

    _raw_ast: ast_.ASTNode | None = field(compare=False, default=None)

    def name(self) -> str:
        return self._name

    def _apply(self, ast: ast_.ASTNode, type_synthesizer: TypeSynthesizer) -> ast_.ASTNode | None:
        # Attempt to structurally pattern match with the LH side
        # Collect the substituted vars in a dict for reversal later - assign a str to part of the AST
        structure_matcher = StructureMatcher(set(self.vars_in.keys()))
        substitutions = structure_matcher.match(ast, self.rewrite_left)
        if not substitutions:
            logger.debug(f"Failed to match {self.name()}: couldn't find substitutions")
            return None

        # Check against typed vars (ast types should be a subset of the rewrite types)
        for name, matched_ast in substitutions.items():
            matched_ast_type = type_synthesizer.synthesize_type(matched_ast)
            expected_var_type = self.vars_in[name]
            if not matched_ast_type.is_subtype(expected_var_type):
                logger.debug(f"Failed to match {self.name()}: matched AST type is not a subtype of expected var type")
                return None

        # Check guard conditions
        for guard_condition in self.guards:
            if not guard_condition.guard(ast, self.vars_in):
                logger.debug(f"Failed to match {self.name()}: guard condition {guard_condition.name}")
                return None

        # Apply the type rewrites
        for var_name, var_type in self.vars_out.items():
            ast_up_for_type_substitution = substitutions.get(var_name)
            if not ast_up_for_type_substitution:
                logger.warning(f"Failed to substitute type for {var_name} (couldn't find entry in the substitution dict)")
                continue
            if not isinstance(ast_up_for_type_substitution, ast_.Symbol):
                logger.warning(f"Cannot apply type substitution {self.vars_in.get(var_name)} -> {var_type} to a non-symbol ASTNode {type(ast_up_for_type_substitution)}")
                continue
            ast_up_for_type_substitution.symbol_table_entry.declared_type = var_type

        # Apply the right hand structural match
        # Substitute vars if needed
        if not self.rewrite_right:
            logger.debug(f"Rule {self.name()} matched with no replacement ast. Returning input AST")
            return ast

        replacement_ast = deepcopy(self.rewrite_right)
        for name, matched_ast in substitutions.items():
            replacement_ast = replacement_ast.find_and_replace(ast_.Identifier(name), matched_ast)
        logger.info(f"Rewrite rule {self.name()} applied successfully")
        return replacement_ast

    def to_latex(self) -> PrintAST:
        from src.mod.pipeline.printer.ast_latex import lower_to_latex

        if self._raw_ast is None:
            raise ValueError(f"Simrw Rule {self.name()} has no raw_ast value. Full rule is: {self}")

        return lower_to_latex(self._raw_ast)
