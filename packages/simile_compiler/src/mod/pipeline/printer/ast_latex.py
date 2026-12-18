from dataclasses import fields
from functools import singledispatch

from src.mod.data import ast_
from src.mod.pipeline.printer.type_ import type_to_source
from src.mod.pipeline.printer.ast_ import _ast_to_source


def simlnistart(indent: int) -> str:
    return f"\n\\simlni{{{indent}}}{{"


def simlni(line: str, indent: int) -> str:
    return simlnistart(indent) + line + "}"


def simexpr(expr: str) -> str:
    return f"\\simexpr{{{expr}}}"


def ast_to_latex_source(ast: ast_.ASTNode) -> str:
    """Convert an AST node to latex code for rendering."""
    return _ast_to_latex_source(ast, 0)


@singledispatch
def _ast_to_latex_source(ast: ast_.ASTNode, indent: int, no_newline: bool = False) -> str:
    raise Exception(f"Compiler error: missing ast_to_latex_source definition for AST type {ast.__class__.__name__}", ast)


@_ast_to_latex_source.register
def _(ast: ast_.Symbol | ast_.Identifier | ast_.True_ | ast_.False_ | ast_.None_, indent: int) -> str:
    return simexpr(f"\\sy{{{_ast_to_source(ast, indent)}}}")


@_ast_to_latex_source.register
def _(ast: ast_.TupleIdentifier | ast_.TupleSymbol, indent: int) -> str:
    if len(ast.items) == 1:
        return simexpr(_ast_to_latex_source(ast.items[0], indent))
    return simexpr(f"({', '.join(_ast_to_latex_source(item, indent) for item in ast.items)})")


@_ast_to_latex_source.register
def _(ast: ast_.MapletIdentifier | ast_.MapletSymbol, indent: int) -> str:
    return simexpr(f"{_ast_to_latex_source(ast.left, indent)} \\mapsto {_ast_to_latex_source(ast.right, indent)}")


@_ast_to_latex_source.register
def _(ast: ast_.Int | ast_.Float, indent: int) -> str:
    return simexpr(ast.value)


@_ast_to_latex_source.register
def _(ast: ast_.String, indent: int) -> str:
    return simexpr(f'\\text{{\\textquotedbl{{}}{ast.value}\\textquotedbl}}"')


@_ast_to_latex_source.register
def _(ast: ast_.BinaryOp | ast_.RelationOp, indent: int) -> str:
    left_str = _ast_to_latex_source(ast.left, indent)
    right_str = _ast_to_latex_source(ast.right, indent)

    if ast.op_type == ast_.BinaryOperator.EXPONENT:
        return simexpr(f"{left_str}^{{{right_str}}}")
    return simexpr(f"({left_str} {ast.op_type.to_latex_source()} {right_str})")


@_ast_to_latex_source.register
def _(ast: ast_.UnaryOp, indent: int) -> str:
    if ast.op_type == ast_.UnaryOperator.INVERSE:
        return simexpr(f"({_ast_to_latex_source(ast.value, indent)}{ast.op_type.to_latex_source()})")
    return simexpr(f"({ast.op_type.to_latex_source()}{_ast_to_latex_source(ast.value, indent)})")


@_ast_to_latex_source.register
def _(ast: ast_.ListOp, indent: int) -> str:
    if len(ast.items) == 0:
        return ""
    if len(ast.items) == 1:
        return simexpr(_ast_to_latex_source(ast.items[0], indent))
    return simexpr("(" + f" {ast.op_type.to_latex_source()} ".join(_ast_to_latex_source(item, indent) for item in ast.items) + ")")


@_ast_to_latex_source.register
def _(ast: ast_.Quantifier3, indent: int) -> str:
    quantifier_body = _ast_to_latex_source(ast.body, indent)
    cmd = ast.op_type.to_latex_source()
    if ast.op_type.is_collection_operator():  # collection operators already wrap the quantification, no parenthesis needed
        return simexpr(f"{cmd}{quantifier_body}")
    return simexpr(f"({cmd}{quantifier_body})")


@_ast_to_latex_source.register
def _(ast: ast_.Generator, indent: int) -> str:
    generator = f"{_ast_to_latex_source(ast.identifiers, indent)} \\in {_ast_to_latex_source(ast.set_, indent)}"
    if not isinstance(ast.predicate, ast_.True_):
        generator += f" \\cdot {_ast_to_latex_source(ast.predicate, indent)}"
    return f"{{{generator}}}"


@_ast_to_latex_source.register
def _(ast: ast_.QuantifierBody, indent: int) -> str:
    generators = ", ".join(_ast_to_latex_source(gen, indent) for gen in ast.generators)
    expr = _ast_to_latex_source(ast.expr, indent)
    return f"{{{generators}}}{{{expr}}}"


@_ast_to_latex_source.register
def _(ast: ast_.Fold, indent: int) -> str:
    init_accumulator = _ast_to_latex_source(ast.accumulator_init, indent)
    body = _ast_to_latex_source(ast.body, indent)
    return simexpr(f"\\Fold{{{init_accumulator}}}{{{body}}}")


@_ast_to_latex_source.register
def _(ast: ast_.Iter, indent: int) -> str:
    generators = ", ".join(_ast_to_latex_source(gen, indent) for gen in ast.generators)
    body = _ast_to_latex_source(ast.body, indent)
    return_value = _ast_to_latex_source(ast.return_value, indent)
    return simexpr(f"\\Iter{{{generators}}}{{{return_value}}}{{{body}}}")


@_ast_to_latex_source.register
def _(ast: ast_.IterGenerator, indent: int) -> str:
    assignments = "; ".join(_ast_to_latex_source(assignment, indent) for assignment in ast.assignments)
    return f"{_ast_to_latex_source(ast.generator, indent)} : {assignments}"


@_ast_to_latex_source.register
def _(ast: ast_.Enumeration, indent: int) -> str:
    return f"{ast.op_type.to_latex_source()}{{{', '.join(_ast_to_latex_source(item, indent) for item in ast.items)}}}"


@_ast_to_latex_source.register
def _(ast: ast_.TupleLiteral, indent: int) -> str:
    if len(ast.items) == 1:
        return f"({_ast_to_latex_source(ast.items[0], indent)},)"
    return f"({', '.join(_ast_to_latex_source(item, indent) for item in ast.items)})"


@_ast_to_latex_source.register
def _(ast: ast_.Type_, indent: int) -> str:
    generic_parameters = [_ast_to_latex_source(param, indent) for param in ast.generics]
    if not generic_parameters:
        return simexpr(f"\\ty{{{_ast_to_latex_source(ast.type_, indent)}}}")
    return simexpr(f"\\ty{{{_ast_to_latex_source(ast.type_, indent)}[{', '.join(generic_parameters)}]}}")


@_ast_to_latex_source.register
def _(ast: ast_.LambdaDefIdentifier, indent: int) -> str:
    params_str = ", ".join(map(lambda param: _ast_to_latex_source(param, indent), ast.params))
    predicate_str = _ast_to_latex_source(ast.predicate, indent)
    expression_str = _ast_to_latex_source(ast.expression, indent)
    return simexpr(f"\\LambdaQ{{{params_str}}}{{{predicate_str}}}{{{expression_str}}}")


@_ast_to_latex_source.register
def _(ast: ast_.LambdaDefSymbol, indent: int) -> str:
    # TODO same as ProcedureDefSymbol, missing type info (tho we could get it from the derived types?)
    params_str = ", ".join(map(lambda param: _ast_to_latex_source(param, indent), ast.params))
    predicate_str = _ast_to_latex_source(ast.predicate, indent)
    expression_str = _ast_to_latex_source(ast.expression, indent)
    return simexpr(f"\\LambdaQ{{{params_str}}}{{{predicate_str}}}{{{expression_str}}}")


@_ast_to_latex_source.register
def _(ast: ast_.Access, indent: int) -> str:
    return f"{_ast_to_latex_source(ast.record, indent)}.{_ast_to_latex_source(ast.field, indent)}"


@_ast_to_latex_source.register
def _(ast: ast_.Call, indent: int) -> str:
    args_str = ", ".join(_ast_to_latex_source(arg, indent) for arg in ast.args)
    return f"{_ast_to_latex_source(ast.target, indent)}({args_str})"


@_ast_to_latex_source.register
def _(ast: ast_.Image, indent: int) -> str:
    args_str = ", ".join(_ast_to_latex_source(arg, indent) for arg in ast.indices)
    return f"{_ast_to_latex_source(ast.target, indent)}[{args_str}]"


@_ast_to_latex_source.register
def _(ast: ast_.TypedName, indent: int) -> str:
    return f"{_ast_to_latex_source(ast.name, indent)}: {_ast_to_latex_source(ast.type_, indent)}"


@_ast_to_latex_source.register
def _(ast: ast_.TraitApplication, indent: int) -> str:
    target = _ast_to_latex_source(ast.target, indent)
    if ast.traits:
        trait_clause_str = ""
        for clause in ast.traits:
            trait_clause_str += "}"
            trait_clause_str += simlnistart(indent + 1)
            trait_clause_str += f"\\kw{{trait}} " + _ast_to_latex_source(clause, indent + 1)
        return f"{target}{trait_clause_str}"
    return target + "}" + simlnistart(indent)


@_ast_to_latex_source.register
def _(ast: ast_.Assignment, indent: int) -> str:
    if ast.choice_assignment:
        return f"{_ast_to_latex_source(ast.target, indent)} " + simexpr(":\\in") + f" {_ast_to_latex_source(ast.value, indent)}"
    return f"{_ast_to_latex_source(ast.target, indent)} := {_ast_to_latex_source(ast.value, indent)}"


@_ast_to_latex_source.register
def _(ast: ast_.Return, indent: int) -> str:
    if isinstance(ast.value, ast_.None_):
        return "\\kw{{return}}"
    return f"\\kw{{return}} {_ast_to_latex_source(ast.value, indent)}"


@_ast_to_latex_source.register
def _(ast: ast_.ControlFlowStmt, indent: int) -> str:
    return ast.op_type.to_latex_source()


@_ast_to_latex_source.register
def _(ast: ast_.Statements, indent: int) -> str:
    statements = ""
    for item in ast.items:
        statements += simlni(_ast_to_latex_source(item, indent), indent)
    return statements


@_ast_to_latex_source.register
def _(ast: ast_.Else, indent: int) -> str:
    return f"\\kw{{else}}:}}{simlnistart(indent+1)}{_ast_to_latex_source(ast.body, indent+1)}\n"


@_ast_to_latex_source.register
def _(ast: ast_.If, indent: int) -> str:
    ret = f"\\kw{{if}} {_ast_to_latex_source(ast.condition, indent)}:}}"
    ret += simlni(_ast_to_latex_source(ast.body, indent + 1), indent + 1)
    if isinstance(ast.else_body, ast_.None_):
        return simlnistart(indent)
    ret += simlni(_ast_to_latex_source(ast.else_body, indent), indent)
    ret += simlnistart(indent)
    return ret


@_ast_to_latex_source.register
def _(ast: ast_.ElseIf, indent: int) -> str:
    ret = f"\\kw{{else}} \\kw{{if}} {_ast_to_latex_source(ast.condition, indent)}:}}"
    ret += simlni(_ast_to_latex_source(ast.body, indent + 1), indent + 1)
    if isinstance(ast.else_body, ast_.None_):
        return simlnistart(indent)
    ret += simlni(_ast_to_latex_source(ast.else_body, indent), indent)
    ret += simlnistart(indent)
    return ret


@_ast_to_latex_source.register
def _(ast: ast_.For, indent: int) -> str:
    iterable_str = _ast_to_latex_source(ast.iterable, indent)
    names_str = _ast_to_latex_source(ast.iterable_names, indent)
    body_str = _ast_to_latex_source(ast.body, indent + 1)
    return f"\\kw{{for}} {names_str} \\kw{{in}} {iterable_str}:}}{body_str}{simlnistart(indent)}"


@_ast_to_latex_source.register
def _(ast: ast_.While, indent: int) -> str:
    condition_str = _ast_to_latex_source(ast.condition, indent)
    body_str = _ast_to_latex_source(ast.body, indent + 1)
    return f"\\kw{{while}} {condition_str}:}}{body_str}{simlnistart(indent)}"


@_ast_to_latex_source.register(ast_.RecordDefIdentifier)
def _(ast: ast_.RecordDefIdentifier, indent: int) -> str:
    items_str = simlni(f"\\kw{{skip}}", indent)
    if ast.items:
        items_str = ""
        for item in ast.items:
            items_str = simlni(_ast_to_latex_source(item, indent + 1), indent + 1)

    return f"\\kw{{record}} {_ast_to_latex_source(ast.name, indent)}:}}{items_str}{simlnistart(indent)}"


@_ast_to_latex_source.register
def _(ast: ast_.RecordDefSymbol, indent: int) -> str:
    items_str = simlni(f"\\kw{{skip}}", indent)
    if ast.fields:
        for field, typ in ast.fields.items():
            items_str += simlni(f"{field}: {type_to_source(typ)}", indent + 1)

    return f"\\kw{{record}} {_ast_to_latex_source(ast.name, indent)}:}}{items_str}{simlnistart(indent)}"


@_ast_to_latex_source.register
def _(ast: ast_.ProcedureDefIdentifier, indent: int) -> str:
    # TODO: add back in when whitespace becomes available (and only do it when the other string variation would exceed 120 chars)
    # args_str = "\n" + f",\n{T*(indent + 1)}".join(_ast_to_source(arg, indent + 1) for arg in ast.args) + "\n"
    args_str = f", ".join(_ast_to_latex_source(arg, indent) for arg in ast.params)
    body_str = _ast_to_latex_source(ast.body, indent + 1)
    return_type_str = _ast_to_latex_source(ast.return_type, indent)
    return f"\\kw{{procedure}} {_ast_to_latex_source(ast.name, indent)}({args_str}) " + simexpr("\\rightarrow") + f" {return_type_str}:}}{body_str}{simlnistart(indent)}"


@_ast_to_latex_source.register
def _(ast: ast_.ProcedureDefSymbol, indent: int) -> str:
    args_str = f", ".join(_ast_to_latex_source(arg, indent + 1) for arg in ast.args)
    body_str = _ast_to_latex_source(ast.body, indent + 1)
    # FIXME: the symbolic version of procedure def loses the return typ info, so we just use any
    return f"\\kw{{procedure}} {_ast_to_latex_source(ast.name, indent)}({args_str}) " + simexpr("\\rightarrow") + f" \\ty{{any}}:}}{body_str}{simlnistart(indent)}"


@_ast_to_latex_source.register
def _(ast: ast_.Import, indent: int) -> str:
    match ast.operator:
        case ast_.ImportOperator.ALL_NAMES:
            return f"\\kw{{from}} {_ast_to_latex_source(ast_.String(str(ast.module_file_path.absolute())), indent)} \\kw{{import}} *"
        case ast_.ImportOperator.MODULE_NAME:
            return f"\\kw{{import}} {_ast_to_latex_source(ast_.String(str(ast.module_file_path.absolute())), indent)}"
        case ast_.ImportOperator.SPECIFIC_NAMES:
            return f'\\kw{{from}} {_ast_to_latex_source(ast_.String(str(ast.module_file_path.absolute())), indent)} \\kw{{import}} {", ".join(ast.import_objects)}'


@_ast_to_latex_source.register
def _(ast: ast_.Start, indent: int) -> str:
    return _ast_to_latex_source(ast.body, indent) if isinstance(ast.body, ast_.Statements) else ""


@_ast_to_latex_source.register
def _(ast: ast_.GeneratorSelection | ast_.CombinedGeneratorSelection | ast_.SingleGeneratorSelection, indent: int) -> str:
    return _ast_to_latex_source(ast.flatten(), indent)


@_ast_to_latex_source.register
def _(ast: ast_.Loop, indent: int) -> str:
    predicate = _ast_to_latex_source(ast.predicate, indent)
    body = _ast_to_latex_source(ast.body, indent + 1)
    return f"\\kw{{loop}} {predicate}:}}{body}{simlnistart(indent)}"
