from __future__ import annotations
from collections import OrderedDict
from typing import Any, Sequence

from loguru import logger

from src.mod.data import ast_, traits, types
from src.mod.data.helpers.dataclass import dataclass_traverse
from src.mod.data.simrw import SimrwRuleAST, SimrwRule, GuardCondition, GUARD_CONDITIONS

from src.mod.pipeline.analysis import (
    TypeAnnotationResolver,
    normalize_ast,
    base_symbol_table,
    PopulateSymbolTable,
    TraitResolver,
)


def convert_simrw_to_rewrite_rules(rewrite_rule_asts: list[SimrwRuleAST]) -> list[SimrwRule]:
    rewrite_rules: list[SimrwRule] = []
    for rewrite_rule_ast in rewrite_rule_asts:
        logger.debug(f"Converting simrw rule {rewrite_rule_ast.name} to rewrite rule")

        # TODO how do we convert typed_vars and rewrite_left_ast into additional guard conditions?
        # Effectively need to pattern match on the structure of LH first, then further match type structures, keeping track of replaced variable names
        typed_vars_in: dict[str, types.BaseType] = collect_typed_vars(rewrite_rule_ast.vars_in.items)
        typed_vars_out: dict[str, types.BaseType] = collect_typed_vars(rewrite_rule_ast.vars_out.items)
        guard_conditions = list(map(collect_guard_condition, rewrite_rule_ast.guards.items))
        rewrite_right: ast_.ASTNode | None = rewrite_rule_ast.rewrite.right
        if isinstance(rewrite_right, ast_.None_):
            rewrite_right = None

        rewrite_rule = SimrwRule(
            _name=rewrite_rule_ast.name,
            vars_in=typed_vars_in,
            vars_out=typed_vars_out,
            rewrite_left=rewrite_rule_ast.rewrite.left,
            rewrite_right=rewrite_right,
            guards=guard_conditions,
            _raw_ast=rewrite_rule_ast,
        )
        rewrite_rules.append(rewrite_rule)
    return rewrite_rules


def collect_guard_condition(guard_ast: ast_.ASTNode) -> GuardCondition:
    if not isinstance(guard_ast, ast_.Call):
        raise ValueError(f"Expected a Call AST node, got {type(guard_ast)}")
    if not isinstance(guard_ast.target, ast_.Identifier):
        raise ValueError(f"Expected a Identifier AST node on the left side of Call, got {type(guard_ast.target)}")
    guard_condition_name = guard_ast.target.name
    if guard_condition_name not in GUARD_CONDITIONS:
        raise ValueError(f"Guard condition {guard_condition_name} is not defined in GUARD_CONDITIONS")
    return GUARD_CONDITIONS[guard_condition_name](*guard_ast.args)


def collect_typed_vars(var_asts: Sequence[ast_.ASTNode]) -> dict[str, types.BaseType]:
    ast_vars: dict[str, ast_.Type_] = {}
    ast_var_traits: dict[str, traits.Traits | None] = {}
    symb_table = base_symbol_table(True)
    for var_ast in var_asts:
        trait_collection = None
        if isinstance(var_ast, ast_.TraitApplication):
            trait_clauses = var_ast.traits
            trait_collection = TraitResolver.resolve_traits(trait_clauses, symb_table)
            var_ast = var_ast.target

        if not isinstance(var_ast, ast_.TypedName):
            raise ValueError(f"Expected a TypedName AST node, got {type(var_ast)}")
        if not isinstance(var_ast.name, ast_.Identifier):
            raise ValueError(f"Expected a Identifier AST node on the left side of TypedName, got {type(var_ast)}")
        if not isinstance(var_ast.type_, ast_.Type_):
            raise ValueError(f"Simrw vars must have a corresponding type of the form `x: type` (got: {var_ast})")
        # Unwrap and collect LH variable identifiers
        ast_vars[var_ast.name.name] = var_ast.type_
        ast_var_traits[var_ast.name.name] = trait_collection

    # Search types for identifiers of the form T[0-9]*. These identifiers are reserved for generic types
    # If one of the LH var identifiers matches T[0-9]*, throw an error (and suggest that any variable names use T_... instead)
    for var_name in ast_vars:
        if var_name.startswith("T") and var_name[1:].isdigit():
            raise ValueError(f"Variable names matching T[0-9]* (like '{var_name}') are reserved for (implicit) generic types. Please use a different name (e.g., T_...).")

    # Need to keep these loops separate bc we want to dedupe generic type defs
    generic_type_vars: list[str] = []
    for type_ast in ast_vars.values():
        generic_type_vars.extend(set(filter(None, dataclass_traverse(type_ast, _is_implicitly_defined_generic_type))))
    # cant use sets here since order matters when we determine symbols in the symbol table.
    # from_keys keeps order while eliminating duplicates
    generic_type_vars_deduped = list(OrderedDict.fromkeys(generic_type_vars))
    generic_type_assignments: list[ast_.ASTNode] = list(map(_name_to_generic_type_assignment, generic_type_vars_deduped))

    # Add required generic types to the symbol table (all other types are expected to be builtins)
    symb_table_populator = PopulateSymbolTable(symb_table)
    symb_table_populator.populate(ast_.Statements(generic_type_assignments))

    # Synthesize types for each var identifier (remember to handle traits)
    typed_vars: dict[str, types.BaseType] = {}
    for var_name, type_ast in ast_vars.items():
        trait_collection = ast_var_traits.get(var_name)
        var_type = TypeAnnotationResolver.resolve_type_annotation(type_ast, symb_table)
        if trait_collection:
            var_type.traits = var_type.traits.merge_copy(trait_collection)
        typed_vars[var_name] = var_type

    return typed_vars


def _is_implicitly_defined_generic_type(ast: Any) -> str | None:
    if not isinstance(ast, ast_.Identifier) or not ast.name.startswith("T") or not ast.name[1:].isdigit():
        return None
    return ast.name


def _name_to_generic_type_assignment(name: str) -> ast_.ASTNode:
    return normalize_ast(
        ast_.Assignment(
            ast_.TypedName(
                ast_.Identifier(name),
                ast_.Type_(ast_.Identifier("type"), []),
            ),
            ast_.Identifier("generic"),
            False,
        )
    )
