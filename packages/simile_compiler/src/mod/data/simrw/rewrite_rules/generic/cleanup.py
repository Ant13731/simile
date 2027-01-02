from __future__ import annotations
from typing import Any, Callable, Sequence, ClassVar


from src.mod.data import ast_
from src.mod.data.simrw.rewrite_rule import RewriteRule, RewriteRuleError

from src.mod.pipeline.analysis.type_synthesizer import TypeSynthesizer
from src.mod.data.print import PrintAST, Text


class NestedStatementCollapseRule(RewriteRule):
    class_name: ClassVar[str] = "nested_statement_collapse"

    def _apply(self, ast: ast_.ASTNode, type_synthesizer: TypeSynthesizer) -> ast_.ASTNode | None:
        if not isinstance(ast, ast_.Statements):
            return None

        statement_items: list[ast_.ASTNode] = []
        nested_statement_seen = False
        for statement_item in statement_items:
            if isinstance(statement_item, ast_.Statements):
                statement_items.extend(statement_item.items)
            else:
                statement_items.append(statement_item)

        if nested_statement_seen:
            return ast_.Statements(statement_items)
        return None

    def to_latex(self) -> PrintAST:
        from src.mod.pipeline.printer.ast_latex import lower_to_latex, rewrite

        lh_ast = ast_.Call(
            ast_.Identifier("ast_.Statements"),
            [
                ast_.Call(
                    ast_.Identifier("ast_.Statements"),
                    [ast_.Identifier("x")],
                )
            ],
        )
        rh_ast = ast_.Call(
            ast_.Identifier("ast_.Statements"),
            [ast_.Identifier("x")],
        )

        return rewrite(
            Text(self.name()),
            lower_to_latex(lh_ast),
            lower_to_latex(rh_ast),
            Text(""),
            Text(""),
            Text(""),
        )
