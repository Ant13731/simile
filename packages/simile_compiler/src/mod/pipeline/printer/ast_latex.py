from dataclasses import fields
from functools import singledispatch, singledispatchmethod
import re

from src.mod.data import ast_
from src.mod.pipeline.printer.type_ import type_to_source
from src.mod.pipeline.printer.ast_ import _ast_to_source
from src.mod.pipeline.printer.precedence import Hierarchy
from src.mod.pipeline.printer.error import SimilePrinterError
from src.mod.pipeline.printer.block import BlockPrinter, BlockInside, Block
from src.mod.data.print.ast_ import (
    PrintAST,
    Text,
    Indent,
    Concat,
    Line,
    Block,
)


class LatexPrinter(BlockPrinter):
    # Latex commands
    @classmethod
    def _single_latex_operation(cls, op_name: str, op_value: str):
        return f"\\{op_name}{{{op_value}}}"

    @classmethod
    def kw(cls, keyword: str) -> str:
        return cls._single_latex_operation("kw", keyword)

    @classmethod
    def ty(cls, type: str) -> str:
        return cls._single_latex_operation("ty", type)

    @classmethod
    def sy(cls, symbol: str) -> str:
        return cls._single_latex_operation("sy", symbol)

    @classmethod
    def op(cls, operator: str) -> str:
        return cls._single_latex_operation("op", operator)

    @classmethod
    def simexpr(cls, expr: str, with_parens: bool = False) -> str:
        if with_parens:
            expr = f"({expr})"
        return cls._single_latex_operation("simexpr", expr)

    @classmethod
    def rewrite(cls, name: str, lh: str, rh: str, vars_in: str, vars_out: str, guards: str) -> str:
        ret = f"\n\\rewrite{{{name}}}{{%"
        ret += lh + "%\n}{%"
        ret += rh + "%\n}{%"
        ret += vars_in + "%\n}{%"
        ret += vars_out + "%\n}{%"
        ret += guards + "%\n}\n"
        return ret

    def _render_single_line(self, line: str, indent_level: int) -> str:
        if not line:
            return f"\\simlni{{0}}{{}}\n"
        return f"\\simlni{{{indent_level}}}{{{line}}}\n"

    def empty_block(self) -> None:
        self.line(self.kw(ast_.ControlFlowOperator.SKIP.to_source()))

    # Expr
    def expr(self, ast: ast_.ASTNode, parent_ast: ast_.ASTNode | None = None, slot_of_parent: int = 0) -> str:
        needs_parens = False
        if parent_ast:
            needs_parens = Hierarchy.needs_parens(ast, parent_ast, slot_of_parent)
        return self.simexpr(self._expr(ast), needs_parens)

    @singledispatchmethod
    def _expr(self, ast: ast_.ASTNode) -> str:  # Really only ast_.Expr types are allowed but mypy complains...
        raise SimilePrinterError(f"Missing _expr definition for AST type {type(ast)}", ast)

    @_expr.register
    def _(self, ast: ast_.Symbol | ast_.Identifier) -> str:
        name = _ast_to_source(ast, 0)
        # Convert numbered vars into a subscript
        match = re.fullmatch(r"(.*?[A-Za-z])_?(\d+)", name)
        base, digits = match.groups() if match else (name, "")
        base = base.replace("_", r"\_")
        subscript = f"$_{{{digits}}}$" if digits else ""
        return self.sy(f"{base}{subscript}")

    @_expr.register
    def _(self, ast: ast_.True_ | ast_.False_ | ast_.None_) -> str:
        return self.sy(_ast_to_source(ast, 0))

    @_expr.register
    def _(self, ast: ast_.Int | ast_.Float) -> str:
        return ast.value

    @_expr.register
    def _(self, ast: ast_.String) -> str:
        return f'\\text{{\\textquotedbl{{}}{ast.value}\\textquotedbl}}"'

    @_expr.register
    def _(self, ast: ast_.MapletIdentifier | ast_.MapletSymbol) -> str:
        return f"{self.expr(ast.left, ast, 0)} \\mapsto {self.expr(ast.right, ast, 1)}"

    @_expr.register
    def _(self, ast: ast_.TupleIdentifier | ast_.TupleSymbol) -> str:
        if len(ast.items) == 1:
            return self.expr(ast.items[0], ast, 0)
        return f"({', '.join(self.expr(item, ast, i) for i, item in enumerate(ast.items))})"

    @_expr.register
    def _(self, ast: ast_.BinaryOp | ast_.RelationOp) -> str:
        left_str = self.expr(ast.left, ast, 0)
        right_str = self.expr(ast.right, ast, 1)

        if ast.op_type == ast_.BinaryOperator.EXPONENT:
            return f"{left_str}^{{{right_str}}}"
        return f"{left_str} {ast.op_type.to_latex_source()} {right_str}"

    @_expr.register
    def _(self, ast: ast_.UnaryOp) -> str:
        if ast.op_type == ast_.UnaryOperator.INVERSE:
            return f"{self.expr(ast.value, ast, 0)}{ast.op_type.to_latex_source()}"
        return f"{ast.op_type.to_latex_source()}{self.expr(ast.value, ast, 0)}"

    @_expr.register
    def _(self, ast: ast_.ListOp) -> str:
        if len(ast.items) == 0:
            return ""
        if len(ast.items) == 1:
            return self.expr(ast.items[0], ast, 0)
        return f" {ast.op_type.to_latex_source()} ".join(self.expr(item, ast, i) for i, item in enumerate(ast.items))

    @_expr.register
    def _(self, ast: ast_.Enumeration) -> str:
        return f"{ast.op_type.to_latex_source()}{{{', '.join(self.expr(item, ast, i) for i, item in enumerate(ast.items))}}}"

    @_expr.register
    def _(self, ast: ast_.TupleLiteral) -> str:
        if len(ast.items) == 1:
            return f"({self.expr(ast.items[0], ast, 0)},)"
        return f"({', '.join(self.expr(item, ast, i) for i, item in enumerate(ast.items))})"

    @_expr.register
    def _(self, ast: ast_.Quantifier3) -> str:
        quantifier_body = self._expr(ast.body)
        cmd = ast.op_type.to_latex_source()
        return f"{cmd}{quantifier_body}"

    @_expr.register
    def _(self, ast: ast_.QuantifierBody) -> str:
        generators = ", ".join(self.expr(gen) for gen in ast.generators)
        expr = self.expr(ast.expr, ast, 1)
        return f"{{{generators}}}{{{expr}}}"

    @_expr.register
    def _(self, ast: ast_.Generator) -> str:
        generator = f"{self.expr(ast.identifiers, ast, 0)} \\in {self.expr(ast.set_, ast, 1)}"
        if not isinstance(ast.predicate, ast_.True_):
            generator += f" \\cdot {self.expr(ast.predicate, ast, 3)}"
        return f"{{{generator}}}"

    @_expr.register
    def _(self, ast: ast_.Fold) -> str:
        init_accumulator = self._assignment(ast.accumulator_init)
        body = self.expr(ast.body)
        return f"\\Fold{{{init_accumulator}}}{{{body}}}"

    @_expr.register
    def _(self, ast: ast_.Iter) -> str:
        generators = ", ".join(self._expr(gen) for gen in ast.generators)
        if isinstance(ast.body, ast_.Statements):
            body = self._flat_statements(ast.body)  # FIXME allow for Iter to have full blocks
        else:
            body = self.expr(ast.body, ast, 1)
        return_value = self.expr(ast.return_value, ast, 2)
        return f"\\Iter{{{generators}}}{{{return_value}}}{{{body}}}"

    @_expr.register
    def _(self, ast: ast_.IterGenerator) -> str:
        assignments = "; ".join(self._assignment(assignment) for assignment in ast.assignments)
        return f"{self._expr(ast.generator)} : {assignments}"

    @_expr.register
    def _(self, ast: ast_.LambdaDefIdentifier | ast_.LambdaDefSymbol) -> str:
        params_str = ", ".join(map(lambda param: self.expr(param, ast, 0), ast.params))
        predicate_str = self.expr(ast.predicate, ast, 1)
        expression_str = self.expr(ast.expression, ast, 2)
        return f"\\LambdaQ{{{params_str}}}{{{predicate_str}}}{{{expression_str}}}"

    @_expr.register
    def _(self, ast: ast_.Access) -> str:
        return f"{self.expr(ast.record, ast, 0)}.{self.expr(ast.field, ast, 1)}"

    @_expr.register
    def _(self, ast: ast_.Call) -> str:
        args_str = ", ".join(self.expr(arg, ast, 1) for arg in ast.args)
        return f"{self.expr(ast.target, ast, 0)}({args_str})"

    @_expr.register
    def _(self, ast: ast_.Image) -> str:
        args_str = ", ".join(self.expr(arg, ast, 1) for arg in ast.indices)
        return f"{self.expr(ast.target, ast, 0)}[{args_str}]"

    def _assignment(self, ast: ast_.Assignment) -> str:
        if ast.choice_assignment:
            return f"{self.expr(ast.target)} " + simexpr(":\\in") + f" {self.expr(ast.value, ast, 1)}"
        return f"{self.expr(ast.target)} := {self.expr(ast.value, ast, 1)}"

    def _flat_statements(self, ast: ast_.Statements) -> str:
        # FIXME This will break on non-expr statements
        return "; ".join(self.expr(stmt) for stmt in ast.items)

    # TODO:
    # - fill out the rest of the statements
    # - figure out how to deal with multi-line expressions. right now, we are restricted to one line since each str should only have one line
    #   perhaps there is a better way? Can we use another AST/IR dedicated for printing (that only knows about text-related things?)
    # Idea for PrinterAST: Text(str) | Indent(PrinterAST) | Block(list[PrinterAST]) | Line(list[PrinterAST]) | Concat(list[PrinterAST])
    # where Line elements can be broken vertically (all or nothing) and Concat elements must remain on one line

    # Statements
    def lower(self, ast: ast_.ASTNode) -> None: ...


def simlnistart(indent: int) -> str:
    return f"\n\\simlni{{{indent}}}{{"


def simlni(line: str, indent: int) -> str:
    return simlnistart(indent) + line + "}"


def simexpr(expr: str, with_parens: bool = False) -> str:
    if with_parens:
        return f"\\simexpr{{({expr})}}"
    return f"\\simexpr{{{expr}}}"


def rewrite(name: str, lh: str, rh: str, vars_in: str, vars_out: str, guards: str) -> str:
    ret = ""
    ret += f"\n\\rewrite{{{name}}}{{%"
    ret += lh + "%\n"
    ret += "}{%"
    ret += rh + "%\n"
    ret += "}{%"
    ret += vars_in + "%\n"
    ret += "}{%"
    ret += vars_out + "%\n"
    ret += "}{%"
    ret += guards + "%\n"
    ret += "}\n"
    return ret


def ast_to_latex_source(ast: ast_.ASTNode) -> str:
    """Convert an AST node to latex code for rendering."""
    latex = _ast_to_latex_source(ast, ast_.Start(ast_.None_(), ""), 0, 0)
    # Drop the empty line left after each nested block, but keep gaps between top-level definitions
    # TODO fix this properly instead of going back over the string afterwards
    # TODO if a procedure signature line or call line is too long, split the arguments into newlines similar to python formatting
    latex = re.sub(r"\n\\simlni\{[1-9]\d*\}\{\}", "", latex)
    return latex.removesuffix("\n\\simlni{0}{}")


@singledispatch
def _ast_to_latex_source(ast: ast_.ASTNode, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    raise Exception(f"Compiler error: missing ast_to_latex_source definition for AST type {ast.__class__.__name__}", ast)


@_ast_to_latex_source.register
def _(ast: ast_.Symbol | ast_.Identifier, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    name = _ast_to_source(ast, indent)
    # Convert numbered vars into a subscript
    match = re.fullmatch(r"(.*?[A-Za-z])_?(\d+)", name)
    base, digits = match.groups() if match else (name, "")
    base = base.replace("_", r"\_")
    subscript = f"$_{{{digits}}}$" if digits else ""
    return simexpr(f"\\sy{{{base}{subscript}}}")


@_ast_to_latex_source.register
def _(ast: ast_.True_ | ast_.False_ | ast_.None_, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    return simexpr(f"\\sy{{{_ast_to_source(ast, indent)}}}")


@_ast_to_latex_source.register
def _(ast: ast_.TupleIdentifier | ast_.TupleSymbol, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    if len(ast.items) == 1:
        return simexpr(_ast_to_latex_source(ast.items[0], ast, 0, indent))
    return simexpr(f"({', '.join(_ast_to_latex_source(item, ast, i, indent) for i, item in enumerate(ast.items))})")


@_ast_to_latex_source.register
def _(ast: ast_.MapletIdentifier | ast_.MapletSymbol, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    needs_parens = Hierarchy.needs_parens(ast, parent_ast, slot_of_parent)
    return simexpr(f"{_ast_to_latex_source(ast.left, ast, 0, indent)} \\mapsto {_ast_to_latex_source(ast.right, ast, 1, indent)}", needs_parens)


@_ast_to_latex_source.register
def _(ast: ast_.Int | ast_.Float, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    needs_parens = Hierarchy.needs_parens(ast, parent_ast, slot_of_parent)
    return simexpr(ast.value, needs_parens)


@_ast_to_latex_source.register
def _(ast: ast_.String, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    needs_parens = Hierarchy.needs_parens(ast, parent_ast, slot_of_parent)
    return simexpr(f'\\text{{\\textquotedbl{{}}{ast.value}\\textquotedbl}}"', needs_parens)


@_ast_to_latex_source.register
def _(ast: ast_.BinaryOp | ast_.RelationOp, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    left_str = _ast_to_latex_source(ast.left, ast, 0, indent)
    right_str = _ast_to_latex_source(ast.right, ast, 1, indent)

    if ast.op_type == ast_.BinaryOperator.EXPONENT:
        return simexpr(f"{left_str}^{{{right_str}}}")
    needs_parens = Hierarchy.needs_parens(ast, parent_ast, slot_of_parent)
    return simexpr(f"{left_str} {ast.op_type.to_latex_source()} {right_str}", needs_parens)


@_ast_to_latex_source.register
def _(ast: ast_.UnaryOp, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    needs_parens = Hierarchy.needs_parens(ast, parent_ast, slot_of_parent)
    if ast.op_type == ast_.UnaryOperator.INVERSE:
        return simexpr(f"{_ast_to_latex_source(ast.value, ast, 0, indent)}{ast.op_type.to_latex_source()}", needs_parens)
    return simexpr(f"{ast.op_type.to_latex_source()}{_ast_to_latex_source(ast.value, ast, 0, indent)}", needs_parens)


@_ast_to_latex_source.register
def _(ast: ast_.ListOp, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    if len(ast.items) == 0:
        return ""
    if len(ast.items) == 1:
        return simexpr(_ast_to_latex_source(ast.items[0], ast, 0, indent))
    needs_parens = Hierarchy.needs_parens(ast, parent_ast, slot_of_parent)
    return simexpr(f" {ast.op_type.to_latex_source()} ".join(_ast_to_latex_source(item, ast, i, indent) for i, item in enumerate(ast.items)), needs_parens)


@_ast_to_latex_source.register
def _(ast: ast_.Quantifier3, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    needs_parens = Hierarchy.needs_parens(ast, parent_ast, slot_of_parent)
    quantifier_body = _ast_to_latex_source(ast.body, ast, 0, indent)
    cmd = ast.op_type.to_latex_source()
    # if ast.op_type.is_collection_operator():  # collection operators already wrap the quantification, no parenthesis needed
    #     return simexpr(f"{cmd}{quantifier_body}")
    return simexpr(f"{cmd}{quantifier_body}", needs_parens)


@_ast_to_latex_source.register
def _(ast: ast_.Generator, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    generator = f"{_ast_to_latex_source(ast.identifiers, ast, 0, indent)} \\in {_ast_to_latex_source(ast.set_, ast, 1, indent)}"
    if not isinstance(ast.predicate, ast_.True_):
        generator += f" \\cdot {_ast_to_latex_source(ast.predicate, ast, 3, indent)}"
    return f"{{{generator}}}"


@_ast_to_latex_source.register
def _(ast: ast_.QuantifierBody, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    generators = ", ".join(_ast_to_latex_source(gen, ast, 0, indent) for gen in ast.generators)
    expr = _ast_to_latex_source(ast.expr, ast, 1, indent)
    return f"{{{generators}}}{{{expr}}}"


@_ast_to_latex_source.register
def _(ast: ast_.Fold, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    needs_parens = Hierarchy.needs_parens(ast, parent_ast, slot_of_parent)
    init_accumulator = _ast_to_latex_source(ast.accumulator_init, ast, 0, indent)
    body = _ast_to_latex_source(ast.body, ast, 1, indent)
    return simexpr(f"\\Fold{{{init_accumulator}}}{{{body}}}", needs_parens)


@_ast_to_latex_source.register
def _(ast: ast_.Iter, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    needs_parens = Hierarchy.needs_parens(ast, parent_ast, slot_of_parent)
    generators = ", ".join(_ast_to_latex_source(gen, ast, 0, indent) for gen in ast.generators)
    body = _ast_to_latex_source(ast.body, ast, 1, indent)
    return_value = _ast_to_latex_source(ast.return_value, ast, 2, indent)
    return simexpr(f"\\Iter{{{generators}}}{{{return_value}}}{{{body}}}", needs_parens)


@_ast_to_latex_source.register
def _(ast: ast_.IterGenerator, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    assignments = "; ".join(_ast_to_latex_source(assignment, ast, 1, indent) for assignment in ast.assignments)
    return f"{_ast_to_latex_source(ast.generator, ast, 0, indent)} : {assignments}"


@_ast_to_latex_source.register
def _(ast: ast_.Enumeration, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    return f"{ast.op_type.to_latex_source()}{{{', '.join(_ast_to_latex_source(item, ast, 0, indent) for item in ast.items)}}}"


@_ast_to_latex_source.register
def _(ast: ast_.TupleLiteral, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    if len(ast.items) == 1:
        return f"({_ast_to_latex_source(ast.items[0], ast, 0, indent)},)"
    return f"({', '.join(_ast_to_latex_source(item, ast, i, indent) for i, item in enumerate(ast.items))})"


@_ast_to_latex_source.register
def _(ast: ast_.Type_, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    needs_parens = Hierarchy.needs_parens(ast, parent_ast, slot_of_parent)
    generic_parameters = [_ast_to_latex_source(param, ast, 1, indent) for param in ast.generics]
    if not generic_parameters:
        return simexpr(f"\\ty{{{_ast_to_latex_source(ast.type_, ast, 0, indent)}}}", needs_parens)
    return simexpr(f"\\ty{{{_ast_to_latex_source(ast.type_, ast, 0, indent)}[{', '.join(generic_parameters)}]}}", needs_parens)


@_ast_to_latex_source.register
def _(ast: ast_.LambdaDefIdentifier, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    needs_parens = Hierarchy.needs_parens(ast, parent_ast, slot_of_parent)
    params_str = ", ".join(map(lambda param: _ast_to_latex_source(param, ast, 0, indent), ast.params))
    predicate_str = _ast_to_latex_source(ast.predicate, ast, 1, indent)
    expression_str = _ast_to_latex_source(ast.expression, ast, 2, indent)
    return simexpr(f"\\LambdaQ{{{params_str}}}{{{predicate_str}}}{{{expression_str}}}", needs_parens)


@_ast_to_latex_source.register
def _(ast: ast_.LambdaDefSymbol, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    needs_parens = Hierarchy.needs_parens(ast, parent_ast, slot_of_parent)
    # TODO same as ProcedureDefSymbol, missing type info (tho we could get it from the derived types?)
    params_str = ", ".join(map(lambda param: _ast_to_latex_source(param, ast, 0, indent), ast.params))
    predicate_str = _ast_to_latex_source(ast.predicate, ast, 1, indent)
    expression_str = _ast_to_latex_source(ast.expression, ast, 2, indent)
    return simexpr(f"\\LambdaQ{{{params_str}}}{{{predicate_str}}}{{{expression_str}}}", needs_parens)


@_ast_to_latex_source.register
def _(ast: ast_.Access, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    return f"{_ast_to_latex_source(ast.record, ast, 0, indent)}.{_ast_to_latex_source(ast.field, ast, 1, indent)}"


@_ast_to_latex_source.register
def _(ast: ast_.Call, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    args_str = ", ".join(_ast_to_latex_source(arg, ast, 1, indent) for arg in ast.args)
    return f"{_ast_to_latex_source(ast.target, ast, 0, indent)}({args_str})"


@_ast_to_latex_source.register
def _(ast: ast_.Image, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    args_str = ", ".join(_ast_to_latex_source(arg, ast, 1, indent) for arg in ast.indices)
    return f"{_ast_to_latex_source(ast.target, ast, 0, indent)}[{args_str}]"


@_ast_to_latex_source.register
def _(ast: ast_.TypedName, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    return f"{_ast_to_latex_source(ast.name, ast, 0, indent)}: {_ast_to_latex_source(ast.type_,ast, 1, indent)}"


@_ast_to_latex_source.register
def _(ast: ast_.TraitApplication, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    target = _ast_to_latex_source(ast.target, ast, 0, indent)
    if ast.traits:
        trait_clause_str = ""
        for clause in ast.traits:
            trait_clause_str += "}"
            trait_clause_str += simlnistart(indent + 1)
            trait_clause_str += f"\\kw{{trait}} " + _ast_to_latex_source(clause, ast, 1, indent + 1)
        return f"{target}{trait_clause_str}"
    return target + "}" + simlnistart(indent)


@_ast_to_latex_source.register
def _(ast: ast_.Assignment, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    if ast.choice_assignment:
        return f"{_ast_to_latex_source(ast.target, ast, 0, indent)} " + simexpr(":\\in") + f" {_ast_to_latex_source(ast.value, ast, 1, indent)}"
    return f"{_ast_to_latex_source(ast.target, ast, 0, indent)} := {_ast_to_latex_source(ast.value, ast, 1, indent)}"


@_ast_to_latex_source.register
def _(ast: ast_.Return, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    if isinstance(ast.value, ast_.None_):
        return "\\kw{{return}}"
    return f"\\kw{{return}} {_ast_to_latex_source(ast.value, ast, 0, indent)}"


@_ast_to_latex_source.register
def _(ast: ast_.ControlFlowStmt, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    return ast.op_type.to_latex_source()


@_ast_to_latex_source.register
def _(ast: ast_.Statements, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    statements = ""
    for item in ast.items:
        statements += simlni(_ast_to_latex_source(item, ast, 0, indent), indent)
    return statements


@_ast_to_latex_source.register
def _(ast: ast_.Else, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    body_str = _ast_to_latex_source(ast.body, ast, 0, indent + 1)
    return f"\\kw{{else}}:}}{body_str}{simlnistart(indent)}"


@_ast_to_latex_source.register
def _(ast: ast_.If | ast_.ElseIf, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    keyword = "\\kw{else} \\kw{if}" if isinstance(ast, ast_.ElseIf) else "\\kw{if}"
    condition_str = _ast_to_latex_source(ast.condition, ast, 0, indent)
    body_str = _ast_to_latex_source(ast.body, ast, 1, indent + 1)
    ret = f"{keyword} {condition_str}:}}{body_str}{simlnistart(indent)}"
    if not isinstance(ast.else_body, ast_.None_):
        ret += _ast_to_latex_source(ast.else_body, ast, 2, indent)
    return ret


@_ast_to_latex_source.register
def _(ast: ast_.For, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    iterable_str = _ast_to_latex_source(ast.iterable, ast, 0, indent)
    names_str = _ast_to_latex_source(ast.iterable_names, ast, 1, indent)
    body_str = _ast_to_latex_source(ast.body, ast, 2, indent + 1)
    return f"\\kw{{for}} {names_str} $\\in$ {iterable_str}:}}{body_str}{simlnistart(indent)}"


@_ast_to_latex_source.register
def _(ast: ast_.While, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    condition_str = _ast_to_latex_source(ast.condition, ast, 0, indent)
    body_str = _ast_to_latex_source(ast.body, ast, 1, indent + 1)
    return f"\\kw{{while}} {condition_str}:}}{body_str}{simlnistart(indent)}"


@_ast_to_latex_source.register(ast_.RecordDefIdentifier)
def _(ast: ast_.RecordDefIdentifier, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    items_str = simlni(f"\\kw{{skip}}", indent)
    if ast.items:
        items_str = ""
        for item in ast.items:
            items_str = simlni(_ast_to_latex_source(item, ast, 1, indent + 1), indent + 1)

    return f"\\kw{{record}} {_ast_to_latex_source(ast.name, ast, 0,indent)}:}}{items_str}{simlnistart(indent)}"


@_ast_to_latex_source.register
def _(ast: ast_.RecordDefSymbol, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    items_str = simlni(f"\\kw{{skip}}", indent)
    if ast.fields:
        for field, typ in ast.fields.items():
            items_str += simlni(f"{field}: {type_to_source(typ)}", indent + 1)

    return f"\\kw{{record}} {_ast_to_latex_source(ast.name, ast, 0,indent)}:}}{items_str}{simlnistart(indent)}"


@_ast_to_latex_source.register
def _(ast: ast_.ProcedureDefIdentifier, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    # TODO: add back in when whitespace becomes available (and only do it when the other string variation would exceed 120 chars)
    # args_str = "\n" + f",\n{T*(indent + 1)}".join(_ast_to_source(arg, indent + 1) for arg in ast.args) + "\n"
    args_str = f", ".join(_ast_to_latex_source(arg, ast, 1, indent) for arg in ast.params)
    body_str = _ast_to_latex_source(ast.body, ast, 2, indent + 1)
    return_type_str = _ast_to_latex_source(ast.return_type, ast, 3, indent)
    return f"\\kw{{procedure}} {_ast_to_latex_source(ast.name, ast, 0,indent)}({args_str}) " + simexpr("\\rightarrow") + f" {return_type_str}:}}{body_str}{simlnistart(indent)}"


@_ast_to_latex_source.register
def _(ast: ast_.ProcedureDefSymbol, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    args_str = f", ".join(_ast_to_latex_source(arg, ast, 1, indent + 1) for arg in ast.args)
    body_str = _ast_to_latex_source(ast.body, ast, 2, indent + 1)
    # FIXME: the symbolic version of procedure def loses the return typ info, so we just use any
    return f"\\kw{{procedure}} {_ast_to_latex_source(ast.name, ast, 0, indent)}({args_str}) " + simexpr("\\rightarrow") + f" \\ty{{any}}:}}{body_str}{simlnistart(indent)}"


@_ast_to_latex_source.register
def _(ast: ast_.Import, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    match ast.operator:
        case ast_.ImportOperator.ALL_NAMES:
            return f"\\kw{{from}} {_ast_to_latex_source(ast_.String(str(ast.module_file_path.absolute())), ast, 0, indent)} \\kw{{import}} *"
        case ast_.ImportOperator.MODULE_NAME:
            return f"\\kw{{import}} {_ast_to_latex_source(ast_.String(str(ast.module_file_path.absolute())), ast, 0, indent)}"
        case ast_.ImportOperator.SPECIFIC_NAMES:
            return f'\\kw{{from}} {_ast_to_latex_source(ast_.String(str(ast.module_file_path.absolute())), ast, 0, indent)} \\kw{{import}} {", ".join(ast.import_objects)}'


@_ast_to_latex_source.register
def _(ast: ast_.Start, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    return _ast_to_latex_source(ast.body, ast, 0, indent) if isinstance(ast.body, ast_.Statements) else ""


@_ast_to_latex_source.register
def _(ast: ast_.GeneratorSelection | ast_.CombinedGeneratorSelection | ast_.SingleGeneratorSelection, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    return _ast_to_latex_source(ast.flatten(), ast, 0, indent)


@_ast_to_latex_source.register
def _(ast: ast_.Loop, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> str:
    predicate = _ast_to_latex_source(ast.predicate, ast, 0, indent)
    body = _ast_to_latex_source(ast.body, ast, 1, indent + 1)
    return f"\\kw{{loop}} {predicate}:}}{body}{simlnistart(indent)}"
