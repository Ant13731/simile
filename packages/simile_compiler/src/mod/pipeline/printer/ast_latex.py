from dataclasses import fields
from functools import singledispatch, singledispatchmethod
import re
from typing import Iterable

from src.mod.data import ast_
from src.mod.pipeline.printer.type_ import type_to_source
from src.mod.pipeline.printer.ast_ import _ast_to_source
from src.mod.pipeline.printer.precedence import Hierarchy
from src.mod.pipeline.printer.error import SimilePrinterError
from src.mod.pipeline.printer.block import BlockPrinter, BlockInside
from src.mod.data.print.ast_ import (
    PrintAST,
    Text,
    Indent,
    Concat,
    Line,
    Block,
)
from src.mod.data.helpers import insert_between, map_by_2


def _single_latex_operation(op_name: str, op_value: PrintAST) -> Concat:
    # TODO take in separators here - ex this concat and the one in simexpr
    # should have no spaces separating these items
    return Concat([Text(f"\\{op_name}{{"), op_value, Text("}")])


def kw(keyword: PrintAST) -> PrintAST:
    return _single_latex_operation("kw", keyword)


def ty(type: PrintAST) -> PrintAST:
    return _single_latex_operation("ty", type)


def sy(symbol: PrintAST) -> PrintAST:
    return _single_latex_operation("sy", symbol)


def op(operator: PrintAST) -> PrintAST:
    return _single_latex_operation("op", operator)


def simexpr(expr: PrintAST, with_parens: bool = False) -> PrintAST:
    if with_parens:
        expr = Concat([Text("("), expr, Text(")")])
    return _single_latex_operation("simexpr", expr)


def rewrite(name: PrintAST, lh: PrintAST, rh: PrintAST, vars_in: PrintAST, vars_out: PrintAST, guards: PrintAST) -> PrintAST:
    return Block(
        [
            Concat([Text("\n\\rewrite{"), name, Text("}{%")]),
            Concat([lh, Text("%\n}{%")]),
            Concat([rh, Text("%\n}{%")]),
            Concat([vars_in, Text("%\n}{%")]),
            Concat([vars_out, Text("%\n}{%")]),
            Concat([guards, Text("%\n}\n")]),
        ]
    )


def expr(ast: ast_.ASTNode, parent_ast: ast_.ASTNode | None = None, slot_of_parent: int = 0) -> PrintAST:
    needs_parens = False
    if parent_ast:
        needs_parens = Hierarchy.needs_parens(ast, parent_ast, slot_of_parent)
    return simexpr(lower(ast), needs_parens)


@singledispatch
def lower(ast: ast_.ASTNode) -> PrintAST:
    raise SimilePrinterError(f"Missing lowering definition for AST type {type(ast)}", ast)


@lower.register
def _(ast: ast_.Symbol | ast_.Identifier) -> PrintAST:
    name = _ast_to_source(ast, 0)
    # Convert numbered vars into a subscript
    match = re.fullmatch(r"(.*?[A-Za-z])_?(\d+)", name)
    base, digits = match.groups() if match else (name, "")
    base = base.replace("_", r"\_")
    subscript = f"$_{{{digits}}}$" if digits else ""
    return sy(Text(f"{base}{subscript}"))


@lower.register
def _(ast: ast_.True_ | ast_.False_ | ast_.None_) -> PrintAST:
    return sy(Text(_ast_to_source(ast, 0)))


@lower.register
def _(ast: ast_.Int | ast_.Float) -> PrintAST:
    return Text(ast.value)


@lower.register
def _(ast: ast_.String) -> PrintAST:
    return Text(f'\\text{{\\textquotedbl{{}}{ast.value}\\textquotedbl}}"')


@lower.register
def _(ast: ast_.MapletIdentifier | ast_.MapletSymbol) -> PrintAST:
    left = expr(ast.left, ast, 0)
    right = expr(ast.right, ast, 1)
    return Concat([left, Text(" \\mapsto "), right])


def concat_to_each(item_to_add_at_end: PrintAST, elements: Iterable[PrintAST]) -> list[PrintAST]:
    """Append a value to each element in the list, except to the last element.
    Ex:
    ```python
    >>> concat_to_each(z, [])
    []
    >>> concat_to_each(z, [a])
    [a]
    >>> concat_to_each(z, [a, b])
    [az, b]
    ```
    """
    return map_by_2(lambda fst, snd: Concat([fst, snd]), insert_between(item_to_add_at_end, elements))


@lower.register
def _(ast: ast_.TupleIdentifier | ast_.TupleSymbol) -> PrintAST:
    if len(ast.items) == 1:
        return expr(ast.items[0], ast, 0)
    lowered_elements = (expr(item, ast, i) for i, item in enumerate(ast.items))
    return Line(
        [
            Text("("),
            *concat_to_each(Text(", "), lowered_elements),
            Text(")"),
        ]
    )


@lower.register
def _(ast: ast_.BinaryOp | ast_.RelationOp) -> PrintAST:
    left = expr(ast.left, ast, 0)
    right = expr(ast.right, ast, 1)

    if ast.op_type == ast_.BinaryOperator.EXPONENT:
        return Concat([left, Text("^{"), right, Text("}")])
    return Concat([left, Text(f" {ast.op_type.to_latex_source()} "), right])


@lower.register
def _(ast: ast_.UnaryOp) -> PrintAST:
    if ast.op_type == ast_.UnaryOperator.INVERSE:
        return Concat([expr(ast.value, ast, 0), Text(ast.op_type.to_latex_source())])
    return Concat([Text(ast.op_type.to_latex_source()), expr(ast.value, ast, 0)])


@lower.register
def _(ast: ast_.ListOp) -> PrintAST:
    if len(ast.items) == 0:
        return Text("")
    if len(ast.items) == 1:
        return expr(ast.items[0], ast, 0)
    return Concat(
        insert_between(
            Text(f" {ast.op_type.to_latex_source()} "),
            [expr(item, ast, i) for i, item in enumerate(ast.items)],
        )
    )


@lower.register
def _(ast: ast_.Enumeration) -> PrintAST:
    lowered_elements = (expr(item, ast, i) for i, item in enumerate(ast.items))
    return Concat([Text(ast.op_type.to_latex_source()), *concat_to_each(Text(", "), lowered_elements)])


@lower.register
def _(ast: ast_.TupleLiteral) -> PrintAST:
    if len(ast.items) == 1:
        return Concat([Text("("), expr(ast.items[0], ast, 0), Text(",)")])
    lowered_elements = (expr(item, ast, i) for i, item in enumerate(ast.items))
    return Line(
        [
            Text("("),
            *concat_to_each(Text(", "), lowered_elements),
            # TODO group the comma with the elem before it
            Text(")"),
        ]
    )


@lower.register
def _(ast: ast_.Quantifier3) -> PrintAST:
    quantifier_body = lower(ast.body)
    # Code supplies its own separation logic, so we only use the 1-arg case here
    return _single_latex_operation(ast.op_type.to_latex_source(), quantifier_body)


@lower.register
def _(ast: ast_.QuantifierBody) -> PrintAST:
    generators = concat_to_each(Text(", "), (expr(gen) for gen in ast.generators))
    _expr = expr(ast.expr, ast, 1)
    return Concat([*generators, Text(" \\mid "), _expr])


@lower.register
def _(ast: ast_.Generator) -> PrintAST:
    generator_items = [expr(ast.identifiers, ast, 0), Text(" \\in "), expr(ast.set_, ast, 1)]
    if not isinstance(ast.predicate, ast_.True_):
        generator_items.extend([Text(" \\cdot "), expr(ast.predicate, ast, 3)])
    return Concat(generator_items)


@lower.register
def _(ast: ast_.Fold) -> PrintAST:
    init_accumulator = lower(ast.accumulator_init)
    body = expr(ast.body)
    # Now the code uses the proper latex macros
    return _single_latex_operation("Fold", Concat([init_accumulator, Text(" : "), body]))


@lower.register
def _(ast: ast_.Iter) -> PrintAST:
    generators = concat_to_each(Text(", "), (lower(gen) for gen in ast.generators))
    return_value = expr(ast.return_value, ast, 2)
    if isinstance(ast.body, ast_.Statements):
        body = lower(ast.body)  # For bodies that need full blocks
        return Block(
            [
                Concat(
                    [
                        Text("("),
                        _single_latex_operation("Iter", Concat([*generators, Text(" \\rightarrow "), return_value])),
                    ]
                ),
                Indent(body),
                Text(")"),
            ]
        )
    else:
        body = expr(ast.body, ast, 1)
        return _single_latex_operation(
            "Iter",
            Concat([*generators, Text(" \\rightarrow "), return_value, Text(" \\mid "), body]),
        )


@lower.register
def _(ast: ast_.IterGenerator) -> PrintAST:
    assignments = concat_to_each(Text(", "), (lower(assignment) for assignment in ast.assignments))
    return Concat([lower(ast.generator), Text(" : "), *assignments])


@lower.register
def _(ast: ast_.LambdaDefIdentifier | ast_.LambdaDefSymbol) -> PrintAST:
    params = concat_to_each(Text(", "), (expr(param, ast, 0) for param in ast.params))
    predicate = expr(ast.predicate, ast, 1)
    expression = expr(ast.expression, ast, 2)
    return Concat(
        [
            Text("\\LambdaQ{"),
            *params,
            Text("}{"),
            predicate,
            Text("}{"),
            expression,
            Text("}"),
        ]
    )


@lower.register
def _(ast: ast_.Access) -> PrintAST:
    return Concat(
        [
            expr(ast.record, ast, 0),
            Text("."),
            expr(ast.field, ast, 1),
        ]
    )


@lower.register
def _(ast: ast_.Call) -> PrintAST:
    args = concat_to_each(Text(", "), (expr(arg, ast, 1) for arg in ast.args))
    return Line(
        [
            Concat([expr(ast.target, ast, 0), Text("(")]),
            *args,
            Text(")"),
        ]
    )


@lower.register
def _(ast: ast_.Image) -> PrintAST:
    args = concat_to_each(Text(", "), (expr(arg, ast, 1) for arg in ast.indices))
    return Line(
        [
            Concat([expr(ast.target, ast, 0), Text("[")]),
            *args,
            Text("]"),
        ]
    )


@lower.register
def _(ast: ast_.Type_) -> PrintAST:
    generic_parameters = [expr(param, ast, 1) for param in ast.generics]
    base_type = expr(ast.type_, ast, 0)
    if not generic_parameters:
        return ty(base_type)
    return ty(
        Concat(
            [
                base_type,
                Text("["),
                *concat_to_each(Text(", "), generic_parameters),
                Text("]"),
            ]
        )
    )


@lower.register
def _(ast: ast_.TypedName) -> PrintAST:
    return Concat([lower(ast.name), Text(": "), lower(ast.type_)])


@lower.register
def _(ast: ast_.TraitApplication) -> PrintAST:
    target = lower(ast.target)
    if not ast.traits:
        return target

    trait_clauses: list[PrintAST] = [Concat([Text("\\kw{trait}"), lower(clause)]) for clause in ast.traits]
    return Block(
        [
            target,
            Indent(Block(trait_clauses)),
        ]
    )


@lower.register
def _(ast: ast_.Assignment) -> PrintAST:
    _target = lower(ast.target)
    _value = expr(ast.value, ast, 1)
    assignment_operator = " := "
    if ast.choice_assignment:
        assignment_operator = " :\\in "
    return Concat([_target, simexpr(Text(assignment_operator)), _value])


@lower.register
def _(ast: ast_.Return) -> PrintAST:
    if isinstance(ast.value, ast_.None_):
        return kw(Text("return"))
    return Concat([kw(Text("return ")), expr(ast.value)])


@lower.register
def _(ast: ast_.ControlFlowStmt) -> PrintAST:
    return kw(Text(ast.op_type.to_source()))


@lower.register
def _(ast: ast_.Statements) -> PrintAST:
    return Block([lower(item) for item in ast.items])


@lower.register
def _(ast: ast_.Else, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> PrintAST:
    body = expr(ast.body)
    return Block(
        [
            Concat([kw(Text("else")), Text(":")]),
            Indent(body),
        ]
    )


@lower.register
def _(ast: ast_.If | ast_.ElseIf, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> PrintAST:
    keyword = kw(Text("if"))
    if isinstance(ast, ast_.ElseIf):
        keyword = Concat([kw(Text("else ")), kw(Text("if"))])

    condition = expr(ast.condition)
    body = expr(ast.body)
    if isinstance(ast.else_body, ast_.None_):
        return Block(
            [
                Concat([keyword, Text(" "), condition, Text(":")]),
                Indent(body),
            ]
        )

    else_block = expr(ast.else_body)
    return Block(
        [
            Concat([keyword, Text(" "), condition, Text(":")]),
            Indent(body),
            else_block,
        ]
    )


@lower.register
def _(ast: ast_.For, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> PrintAST:
    iterable = expr(ast.iterable)
    names = expr(ast.iterable_names)
    body = expr(ast.body)
    return Block(
        [
            # TODO check that spacing still renders (for simexpr)
            Concat([kw(Text("for ")), names, simexpr(Text(" \\in ")), iterable, Text(":")]),
            Indent(body),
        ]
    )


@lower.register
def _(ast: ast_.While, parent_ast: ast_.ASTNode, slot_of_parent: int, indent: int) -> PrintAST:
    condition = expr(ast.condition)
    body = expr(ast.body)
    return Block(
        [
            Concat([kw(Text("while ")), condition, Text(":")]),
            Indent(body),
        ]
    )


@lower.register
def _(ast: ast_.RecordDefIdentifier) -> PrintAST:
    field_body = kw(Text("skip"))
    if ast.items:
        fields = [lower(item) for item in ast.items]
        field_body = Indent(Block(fields))
    return Block(
        [
            Concat([kw(Text("record ")), lower(ast.name), Text(":")]),
            Indent(field_body),
        ]
    )


@lower.register
def _(ast: ast_.RecordDefSymbol) -> PrintAST:
    field_body = kw(Text("skip"))
    if ast.fields:
        fields: list[PrintAST] = [Concat([Text(field), Text(": "), Text(type_to_source(typ))]) for field, typ in ast.fields.items()]
        field_body = Indent(Block(fields))
    return Block(
        [
            Concat([kw(Text("record ")), lower(ast.name), Text(":")]),
            Indent(field_body),
        ]
    )


@lower.register
def _(ast: ast_.ProcedureDefIdentifier) -> PrintAST:
    # TODO: add back in when whitespace becomes available (and only do it when the other string variation would exceed 120 chars)
    params = Line(
        [
            Text("("),
            *concat_to_each(Text(", "), (lower(param) for param in ast.params)),
            Text(")"),
        ]
    )
    return_type = lower(ast.return_type)
    body = lower(ast.body)
    return Block(
        [
            Concat([kw(Text("procedure ")), lower(ast.name), params, simexpr(Text(" \\rightarrow ")), return_type, Text(":")]),
            Indent(body),
        ]
    )


@lower.register
def _(ast: ast_.ProcedureDefSymbol) -> PrintAST:
    params = Line(
        [
            Text("("),
            *concat_to_each(Text(", "), (lower(param) for param in ast.args)),
            Text(")"),
        ]
    )
    body = lower(ast.body)
    return Block(
        [
            # FIXME: the symbolic version of procedure def loses the return typ info, so we just use any
            Concat([kw(Text("procedure ")), lower(ast.name), params, simexpr(Text(" \\rightarrow ")), ty(Text("any")), Text(":")]),
            Indent(body),
        ]
    )


@lower.register
def _(ast: ast_.Import) -> PrintAST:
    path = lower(ast_.String(str(ast.module_file_path.absolute())))
    match ast.operator:
        case ast_.ImportOperator.ALL_NAMES:
            return Concat([kw(Text("from ")), path, kw(Text(" import ")), Text("*")])
        case ast_.ImportOperator.MODULE_NAME:
            return Concat([kw(Text("import ")), path])
        case ast_.ImportOperator.SPECIFIC_NAMES:
            import_objects = concat_to_each(Text(", "), (Text(import_object) for import_object in ast.import_objects))
            return Concat([kw(Text("from ")), path, kw(Text(" import ")), *import_objects])


@lower.register
def _(ast: ast_.Start) -> PrintAST:
    if isinstance(ast.body, ast_.Statements):
        return lower(ast.body)
    return Text("")


@lower.register
def _(ast: ast_.GeneratorSelection | ast_.CombinedGeneratorSelection | ast_.SingleGeneratorSelection) -> PrintAST:
    return lower(ast.flatten())


@lower.register
def _(ast: ast_.Loop) -> PrintAST:
    predicate = lower(ast.predicate)
    body = lower(ast.body)
    return Block(
        [
            Concat([kw(Text("loop ")), predicate, Text(":")]),
            Indent(body),
        ]
    )
