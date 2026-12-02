from dataclasses import dataclass
from src.mod.data.ast_ import ASTNode, TypedName, TraitApplication, None_, Statements, Expr

# @dataclass
# class SimrwAST:
#     name: str
#     vars_: str
#     rewrite_left: str
#     rewrite_right: str
#     when: list[str]


@dataclass
class SimrwRuleAST(ASTNode):
    name: str
    vars_in: Vars
    vars_out: Vars
    rewrite: Rewrite
    guards: Guards


@dataclass
class Vars(ASTNode):
    items: list[TypedName | TraitApplication]


@dataclass
class Guards(ASTNode):
    items: list[ASTNode]


@dataclass
class Rewrite(ASTNode):
    left: ASTNode
    right: ASTNode | None_
