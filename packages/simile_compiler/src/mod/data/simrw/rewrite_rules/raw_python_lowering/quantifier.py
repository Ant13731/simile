from __future__ import annotations
from typing import Any, Callable, Sequence, ClassVar


from src.mod.data import ast_
from src.mod.data.helpers import insert_between
from src.mod.data.simrw.rewrite_rule import RewriteRule, RewriteRuleError
from src.mod.data.simrw.ast_ import Vars

from src.mod.pipeline.analysis.type_synthesizer import TypeSynthesizer
from src.mod.data.print import (
    PrintAST,
    Text,
    Indent,
    Concat,
    Line,
    Block,
)


class QuantifierLoweringRewriteRule(RewriteRule):
    class_name: ClassVar[str] = "quantifier_lowering"
    quantification_op_lookup: ClassVar[dict[ast_.QuantifierOperator, str]] = {
        ast_.QuantifierOperator.FORALL: "forall",
        ast_.QuantifierOperator.EXISTS: "exists",
        ast_.QuantifierOperator.UNION_ALL: "union",
        ast_.QuantifierOperator.INTERSECTION_ALL: "intersection",
        ast_.QuantifierOperator.SUM: "sum",
        ast_.QuantifierOperator.PRODUCT: "product",
        ast_.QuantifierOperator.MAX: "max",
        ast_.QuantifierOperator.MIN: "min",
    }

    def _apply(self, ast: ast_.ASTNode, type_synthesizer: TypeSynthesizer) -> ast_.ASTNode | None:
        if not isinstance(ast, ast_.Quantifier3):
            return None
        if not ast.op_type.is_collection_operator():
            return ast_.Call(
                ast_.Symbol(
                    type_synthesizer.symbol_table.lookup_identifier(self.quantification_op_lookup[ast.op_type]),
                ),
                # FIXME Needs to be a bag and not a set to account for duplicates, but this probably wont work...
                [ast_.BagComprehension(ast.body)],
            )
        return None

    def to_latex(self) -> PrintAST:
        from src.mod.pipeline.printer.ast_latex import lower_to_latex, rewrite

        quantifier_body = ast_.QuantifierBody(
            [
                ast_.Generator(
                    ast_.Identifier("x"),
                    ast_.Identifier("S"),
                    ast_.True_(),
                ),
            ],
            ast_.Identifier("x"),
        )
        vars_in = Vars(
            [
                ast_.TypedName(
                    ast_.Identifier("x"),
                    ast_.Type_(ast_.Identifier("T1")),
                ),
                ast_.TypedName(
                    ast_.Identifier("S"),
                    ast_.Type_(
                        ast_.Identifier("set"),
                        [
                            ast_.Identifier("T1"),
                        ],
                    ),
                ),
            ]
        )

        rendered_rewrites = []
        for op in self.quantification_op_lookup.keys():
            lh_ast = ast_.Quantifier3(
                quantifier_body,
                op,
            )
            rh_ast = ast_.Call(
                ast_.Identifier(self.quantification_op_lookup[op]),
                [quantifier_body],
            )
            rendered_rewrites.append(
                rewrite(
                    Text(f"{self.name()}_{self.quantification_op_lookup[op]}"),
                    lower_to_latex(lh_ast),
                    lower_to_latex(rh_ast),
                    lower_to_latex(vars_in),
                    Text(""),
                    Text(""),
                )
            )
        return Block(rendered_rewrites)
