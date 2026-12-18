from src.mod.data import ast_
from src.mod.data.simrw import (
    GuardCondition,
    SimrwRule,
    SimrwRuleAST,
    Rewrite,
    Vars,
    Guards,
)
from src.mod.pipeline.printer.type_ import type_to_source
from src.mod.pipeline.printer.ast_ import (
    ast_to_source,
    T,
    _ast_to_source,
)
from src.mod.pipeline.printer.ast_latex import (
    ast_to_latex_source,
    _ast_to_latex_source,
    simlni,
    simlnistart,
)


@_ast_to_source.register
def _(ast: SimrwRuleAST, indent: int) -> str:
    vars_in = _ast_to_source(ast.vars_in, indent + 2)
    if vars_in:
        vars_in = T * (indent + 1) + f"vars_in:\n{T * (indent + 2)}" + vars_in + "\n"
    vars_out = _ast_to_source(ast.vars_out, indent + 2)
    if vars_out:
        vars_out = T * (indent + 1) + f"vars_out:\n{T * (indent + 2)}" + vars_out + "\n"
    rewrite = _ast_to_source(ast.rewrite, indent + 2)
    rewrite = T * (indent + 1) + f"rewrite:\n{T * (indent + 2)}" + rewrite + "\n"
    guards = _ast_to_source(ast.guards, indent + 2)
    if guards:
        guards = T * (indent + 1) + f"when:\n{T * (indent + 2)}" + guards + "\n"
    return f"rule {ast.name}:\n{vars_in}{vars_out}{rewrite}{guards}"


@_ast_to_source.register
def _(ast: Rewrite, indent: int) -> str:
    left = _ast_to_source(ast.left, indent)
    if not isinstance(ast.right, ast_.None_):
        right = _ast_to_source(ast.right, indent)
        return f"{left}\n{T * indent}~>\n{T * indent}{right}\n"
    return left + "\n"


@_ast_to_source.register
def _(ast: Vars, indent: int) -> str:
    return _ast_to_source(ast_.Statements([*ast.items]), indent)


@_ast_to_source.register
def _(ast: Guards, indent: int) -> str:
    return _ast_to_source(ast_.Statements(ast.items), indent)


def _section(body: str) -> str:
    body = body.strip("\n")
    return f"{{%\n{body}%\n}}" if body else "{}"


@_ast_to_latex_source.register
def _(ast: SimrwRuleAST, indent: int) -> str:
    lh = _ast_to_latex_source(ast.rewrite.left, indent)
    rh = _ast_to_latex_source(ast.rewrite.right, indent)
    vars_in = "".join(_ast_to_latex_source(ast.vars_in, indent))
    vars_out = "".join(_ast_to_latex_source(ast.vars_out, indent))
    guards = "".join(_ast_to_latex_source(ast.guards, indent))

    return f"\\rewrite{{{ast.name}}}" + f"{_section(lh)}{_section(rh)}" + f"{_section(vars_in)}{_section(vars_out)}{_section(guards)}"


@_ast_to_latex_source.register
def _(ast: Vars, indent: int) -> str:
    return _ast_to_latex_source(ast_.Statements([*ast.items]), indent)


@_ast_to_latex_source.register
def _(ast: Guards, indent: int) -> str:
    return _ast_to_latex_source(ast_.Statements(ast.items), indent)


def simrw_to_source(rewrite_rule: SimrwRule) -> str:
    ret = f"rule {rewrite_rule.name()}:\n"
    if rewrite_rule.vars_in:
        ret += T + "vars_in:\n"
        # TODO replacing _ with 000 to get around the assumption that types in simrw rules always have the form T[0-9]+ is a bit of a hack
        ret += f"\n".join(add_prefix_whitespace(f"{var}: {type_to_source(type_).replace("_","000")}") for var, type_ in rewrite_rule.vars_in.items())
        ret += "\n"
    if rewrite_rule.vars_out:
        ret += T + "vars_out:\n"
        # TODO replacing _ with 000 to get around the assumption that types in simrw rules always have the form T[0-9]+ is a bit of a hack
        ret += f"\n".join(add_prefix_whitespace(f"{var}: {type_to_source(type_).replace("_","000")}") for var, type_ in rewrite_rule.vars_in.items())
        ret += "\n"
    ret += T + f"rewrite:\n"
    ret += f"{add_prefix_whitespace(ast_to_source(rewrite_rule.rewrite_left))}\n"
    if rewrite_rule.rewrite_right:
        ret += T * 2 + "~>\n"
        ret += f"{add_prefix_whitespace(ast_to_source(rewrite_rule.rewrite_right))}\n"
    if rewrite_rule.guards:
        ret += T + "when:\n"
        ret += f"\n".join(add_prefix_whitespace(guard_condition_to_source(condition)) for condition in rewrite_rule.guards)
        ret += "\n"
    return ret


def guard_condition_to_source(guard_condition: GuardCondition) -> str:
    raise NotImplementedError("Guard condition to source code converter not implemented")  # TODO need to implement visitor pattern over all variable types of guards...
    return f"{guard_condition.name}()"


def add_prefix_whitespace(text: str) -> str:
    return "\n".join(T * 2 + line for line in text.splitlines())
