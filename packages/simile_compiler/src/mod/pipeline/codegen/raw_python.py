from dataclasses import dataclass
from functools import singledispatchmethod
from typing import ClassVar
from loguru import logger

from src.mod.data import ast_, types, traits
from src.mod.data.symbol_table import SymbolTable
from src.mod.pipeline.analysis import SemanticAnalysis, base_symbol_table
from src.mod.pipeline.printer import lower_to_source

from src.mod.data.simrw import RAW_PYTHON_SIMILE_LIBRARY_NAME

SIMILE_LIBRARY_PATH = "src.mod.pipeline.codegen.simile_python_raw_library"


class CodegenError(Exception):
    pass


class BuiltinOperations:
    lib_lookup: ClassVar[dict] = {
        ast_.ListOperator.AND: "and_",
        ast_.ListOperator.OR: "or_",
        #
        ast_.UnaryOperator.NOT: "not_",
        ast_.UnaryOperator.NEGATIVE: "negative",
        ast_.UnaryOperator.INVERSE: "inverse",
        #
        ast_.BinaryOperator.IMPLIES: "implies",
        # ast_.BinaryOperator.EQUIVALENT: "equivalent",
        # ast_.BinaryOperator.NOT_EQUIVALENT: "not_equivalent",
        #
        ast_.BinaryOperator.ADD: "add",
        ast_.BinaryOperator.SUBTRACT: "subtract",
        ast_.BinaryOperator.MULTIPLY: "multiply",
        ast_.BinaryOperator.DIVIDE: "divide",
        ast_.BinaryOperator.INT_DIVIDE: "int_divide",
        ast_.BinaryOperator.MODULO: "modulo",
        ast_.BinaryOperator.EXPONENT: "exponent",
        #
        ast_.BinaryOperator.LESS_THAN: "less_than",
        ast_.BinaryOperator.LESS_THAN_OR_EQUAL: "less_than_or_equal",
        ast_.BinaryOperator.GREATER_THAN: "greater_than",
        ast_.BinaryOperator.GREATER_THAN_OR_EQUAL: "greater_than_or_equal",
        #
        ast_.BinaryOperator.EQUAL: "equal",
        ast_.BinaryOperator.NOT_EQUAL: "not_equal",
        # ast_.BinaryOperator.IS: "is",
        # ast_.BinaryOperator.IS_NOT: "is_not",
        #
        ast_.BinaryOperator.IN: "in_",
        ast_.BinaryOperator.NOT_IN: "not_in",
        ast_.BinaryOperator.UNION: "union",
        ast_.BinaryOperator.INTERSECTION: "intersection",
        ast_.BinaryOperator.DIFFERENCE: "difference",
        #
        ast_.BinaryOperator.SUBSET: "subset",
        ast_.BinaryOperator.SUBSET_EQ: "subset_eq",
        ast_.BinaryOperator.SUPERSET: "superset",
        ast_.BinaryOperator.SUPERSET_EQ: "superset_eq",
        ast_.BinaryOperator.NOT_SUBSET: "not_subset",
        ast_.BinaryOperator.NOT_SUBSET_EQ: "not_subset_eq",
        ast_.BinaryOperator.NOT_SUPERSET: "not_superset",
        ast_.BinaryOperator.NOT_SUPERSET_EQ: "not_superset_eq",
        #
        ast_.BinaryOperator.MAPLET: "maplet",
        ast_.BinaryOperator.RELATION_OVERRIDING: "relation_overriding",
        ast_.BinaryOperator.COMPOSITION: "composition",
        ast_.BinaryOperator.CARTESIAN_PRODUCT: "cartesian_product",
        ast_.BinaryOperator.UPTO: "upto",
        #
        ast_.BinaryOperator.DOMAIN_SUBTRACTION: "domain_subtraction",
        ast_.BinaryOperator.DOMAIN_RESTRICTION: "domain_restriction",
        ast_.BinaryOperator.RANGE_SUBTRACTION: "range_subtraction",
        ast_.BinaryOperator.RANGE_RESTRICTION: "range_restriction",
        #
        ast_.BinaryOperator.CONCAT: "concat",
        #
        #
        #
        "exists": "exists",
    }

    @classmethod
    def lookup(cls, val: ast_.Operators | ast_.Symbol | ast_.Identifier) -> str:
        if isinstance(val, ast_.Operators):
            if val in cls.lib_lookup:
                return f"{RAW_PYTHON_SIMILE_LIBRARY_NAME}.{cls.lib_lookup[val]}"
            raise NotImplementedError(f"Builtin function not implemented for operator {val}")
        logger.error(f"FOUND ittttt: {val}")

        base_symb_table = base_symbol_table(True)
        if isinstance(val, ast_.Identifier):
            lookup_symb_table_entry = base_symb_table.lookup_identifier(val.name)
            logger.error(f"FOUND itttt: {lookup_symb_table_entry.name}")
        elif isinstance(val, ast_.Symbol):
            lookup_symb_table_entry = val.symbol_table_entry
            logger.error(f"FOUND ittt: {lookup_symb_table_entry.name}")
        else:
            raise NotImplementedError(f"Builtin function not implemented for {val} (not an identifier or symbol)")

        logger.error(f"FOUND itt: {lookup_symb_table_entry.name}")
        if lookup_symb_table_entry.name in cls.lib_lookup:
            logger.error(f"FOUND it: {lookup_symb_table_entry.name}")
            return f"{RAW_PYTHON_SIMILE_LIBRARY_NAME}.{cls.lib_lookup[lookup_symb_table_entry.name]}"
        raise NotImplementedError(f"Builtin function not implemented for {val}")


# @dataclass
# class ASTLowering:
#     symbol_table: SymbolTable

#     @singledispatchmethod
#     def lower_ast(self, ast: ast_.ASTNode) -> ast_.ASTNode:
#         # For lowering simile-only concepts into python-like concepts,
#         # simile types into python types, simile operators into python operators, etc.
#         #
#         # Concepts that dont translate directly will be simplified here, matching semantics as close as possible to simile
#         return ast

#     @lower_ast.register
#     def _(self, ast: ast_.Fold) -> ast_.ASTNode:
#         target = ast.accumulator_init.target
#         if isinstance(ast.quantifier_body.end_or_branch, list):
#             statements = []
#             for iter_body in ast.quantifier_body.end_or_branch:
#                 statements.append(self.lower_ast(iter_body))
#             body: ast_.ASTNode = ast_.Statements(statements)
#         else:
#             body = ast_.Assignment(target, ast.quantifier_body.end_or_branch, False)

#         for generator in reversed(ast.quantifier_body.generators):
#             body = self.create_fold_loop(generator, body)
#         return ast_.Statements([ast.accumulator_init, body])

#     def create_fold_loop(self, generator: ast_.Generator, body: ast_.ASTNode) -> ast_.ASTNode:
#         return ast_.For(
#             generator.identifiers,
#             generator.set_,
#             ast_.If(generator.predicate, body),
#         )

#     @lower_ast.register
#     def _(self, ast: ast_.Iter) -> ast_.ASTNode:
#         return self.lower_ast(ast.body)

#     @lower_ast.register
#     def _(self, ast: ast_.IterBody) -> ast_.ASTNode:
#         if isinstance(ast.end_or_branch, list):
#             statements = []
#             for iter_body in ast.end_or_branch:
#                 statements.append(self.lower_ast(iter_body))
#             body: ast_.ASTNode = ast_.Statements(statements)
#         else:
#             body = ast.end_or_branch.body

#         for generator in reversed(ast.generators):
#             body = self.create_iter_loop(generator, body)
#         return body

#     def create_iter_loop(self, generator: ast_.IterGenerator, body: ast_.ASTNode) -> ast_.ASTNode:
#         statements: list[ast_.ASTNode] = []
#         statements.append(
#             ast_.Assignment(
#                 generator.generator.identifiers,
#                 generator.generator.set_,
#                 choice_assignment=True,
#             )
#         )
#         for assignment in generator.assignments:
#             statements.append(assignment)
#         statements.append(
#             ast_.For(
#                 generator.generator.identifiers,
#                 ast_.Difference(generator.generator.set_, ast_.SetEnumeration([generator.generator.identifiers])),
#                 ast_.If(generator.generator.predicate, body),
#             )
#         )
#         return ast_.Statements(statements)


@dataclass
class Printer:

    @singledispatchmethod
    def lower_type(self, typ: types.BaseType) -> str:
        raise NotImplementedError(f"Lowering not implemented for type {typ}")

    @lower_type.register
    def _(self, typ: types.BoolType) -> str:
        return "bool"

    @lower_type.register
    def _(self, typ: types.AnyType_) -> str:
        return "Any"

    @lower_type.register
    def _(self, typ: types.NoneType_) -> str:
        return "None"

    @lower_type.register
    def _(self, typ: types.StringType) -> str:
        return "str"

    @lower_type.register
    def _(self, typ: types.IntType) -> str:
        return "int"

    @lower_type.register
    def _(self, typ: types.FloatType) -> str:
        return "float"

    @lower_type.register
    def _(self, typ: types.SetType) -> str:
        return f"set[{self.lower_type(typ.element_type)}]"

    @lower_type.register
    def _(self, typ: types.RelationType) -> str:
        return f"{RAW_PYTHON_SIMILE_LIBRARY_NAME}.Relation[{self.lower_type(typ.left)}, {self.lower_type(typ.right)}]"

    @lower_type.register
    def _(self, typ: types.BagType) -> str:
        return f"Counter[{self.lower_type(typ.element_type)}]"

    @lower_type.register
    def _(self, typ: types.SequenceType) -> str:
        return f"tuple[{self.lower_type(typ.element_type)}, ...]"

    @lower_type.register
    def _(self, typ: types.TupleType) -> str:
        tuple_types = [self.lower_type(t) for t in typ.items]
        return f"tuple[{', '.join(tuple_types)}]"

    @lower_type.register
    def _(self, typ: types.GenericType) -> str:
        return f"T_sc{typ.scope_id}_sy{typ.symbol_id}"

    @lower_type.register
    def _(self, typ: types.TypeOfType) -> str:
        return f"type[{self.lower_type(typ.type_of)}]"

    @lower_type.register
    def _(self, typ: types.ProcedureType) -> str:
        arg_types = ", ".join(list(map(self.lower_type, typ.arg_types.items)))
        return f"Callable[[{arg_types}], {self.lower_type(typ.return_type)}]"

    @lower_type.register
    def _(self, typ: types.RecordType) -> str:
        # TODO fix this with proper dataclass names, Any suffices for now
        return "Any"

    #### PRINTING ####
    def i(self, indent: int) -> str:
        # indentation
        return "    " * indent

    def print(self, ast: ast_.ASTNode) -> str:
        # Assume the ast has already been lowered into python-like attrs
        return self._print(ast, 0)

    @singledispatchmethod
    def _print(self, ast: ast_.ASTNode, i: int) -> str:
        raise NotImplementedError(f"Lowering not implemented for {type(ast)}: {lower_to_source(ast)}")

    @_print.register
    def _(self, ast: ast_.Identifier, i: int) -> str:
        # Optimizer may introduce new identifiers that we want to keep naming consistent for
        try:
            return BuiltinOperations.lookup(ast)
        except Exception as e:
            logger.warning(f"Identifier lookup exception {e}")
            pass
        return f"{ast.name}"

    @_print.register
    def _(self, ast: ast_.Symbol, i: int) -> str:
        try:
            return BuiltinOperations.lookup(ast)
        except Exception as e:
            logger.warning(f"Symbol lookup exception {e}")
            pass
        return f"{ast.symbol_table_entry.name}_{ast.symbol_table_entry.scope}_{ast.symbol_table_entry.id_}"

    @_print.register
    def _(self, ast: ast_.TupleSymbol, i: int) -> str:
        symbols = [self._print(item, i) for item in ast.items]
        return f"({', '.join(symbols)})"

    @_print.register
    def _(self, ast: ast_.RecordDefSymbol, i: int) -> str:
        record_name = self._print(ast.name, i)
        record_def_lines = [
            "@dataclass",
            f"class {record_name}:",
        ]

        for field, typ in ast.fields.items():
            type_str = self.lower_type(typ)
            record_def_lines.append(f"{self.i(1)}{field}: {type_str}")
        return f"{self.i(i)}\n".join(record_def_lines)

    @_print.register
    def _(self, ast: ast_.ProcedureDefSymbol, i: int) -> str:
        args = []
        for arg in ast.args:
            arg_name = self._print(arg, i)
            arg_type = self.lower_type(arg.symbol_table_entry.declared_type)
            args.append(f"{arg_name}: {arg_type}")
        return f"{self.i(i)}def {self._print(ast.name, i)}({', '.join(args)}):\n{self._print(ast.body, i + 1)}"

    @_print.register
    def _(self, ast: ast_.Int | ast_.Float | ast_.String, i: int) -> str:
        return ast.value

    @_print.register
    def _(self, ast: ast_.True_, i: int) -> str:
        return "True"

    @_print.register
    def _(self, ast: ast_.False_, i: int) -> str:
        return "False"

    @_print.register
    def _(self, ast: ast_.None_, i: int) -> str:
        return "None"

    @_print.register
    def _(self, ast: ast_.BinaryOp, i: int) -> str:
        left = self._print(ast.left, i)
        right = self._print(ast.right, i)
        return f"{BuiltinOperations.lookup(ast.op_type)}({left}, {right})"

    @_print.register
    def _(self, ast: ast_.UnaryOp, i: int) -> str:
        value = self._print(ast.value, i)
        return f"{BuiltinOperations.lookup(ast.op_type)}({value})"

    @_print.register
    def _(self, ast: ast_.ListOp, i: int) -> str:
        ast_items = [self._print(item, i) for item in ast.items]
        return f"{BuiltinOperations.lookup(ast.op_type)}([{', '.join(ast_items)}])"

    @_print.register
    def _(self, ast: ast_.ControlFlowStmt, i: int) -> str:
        match ast.op_type:
            case ast_.ControlFlowOperator.BREAK:
                return f"{self.i(i)}break"
            case ast_.ControlFlowOperator.CONTINUE:
                return f"{self.i(i)}continue"
            case ast_.ControlFlowOperator.SKIP:
                return f"{self.i(i)}pass"

    @_print.register
    def _(self, ast: ast_.Enumeration, i: int) -> str:
        l, r = self.collection_brackets(ast.op_type)
        return f"{l}{', '.join([self._print(item, i) for item in ast.items])}{r}"

    def collection_brackets(self, op_type: ast_.CollectionOperator) -> tuple[str, str]:
        match op_type:
            case ast_.CollectionOperator.SET:
                return "{", "}"
            case ast_.CollectionOperator.SEQUENCE:
                return "[", "]"
            case ast_.CollectionOperator.TUPLE:
                return "(", ")"
            case ast_.CollectionOperator.BAG:
                return "Counter([", "])"
            case ast_.CollectionOperator.RELATION:
                return f"{RAW_PYTHON_SIMILE_LIBRARY_NAME}.Relation.from_set_tuple({{", "})"

    @_print.register
    def _(self, ast: ast_.Quantifier3, i: int) -> str:
        py_generators = ""
        conditions = "True"
        for generator in ast.body.generators:
            py_generators += f" for {self._print(generator.identifiers, i)} in {RAW_PYTHON_SIMILE_LIBRARY_NAME}.iter({self._print(generator.set_, i)})"
            conditions += f" and {self._print(generator.predicate, i)}"
        op_type = ast_.CollectionOperator.from_quantifier_operator(ast.op_type)
        if op_type is None:
            raise CodegenError(f"Failed to convert quantifier operator {ast.op_type} to collection operator (expected python-compatible ASTs at this point)")
        l, r = self.collection_brackets(op_type)
        return f"{l}{self._print(ast.body.expr, i)}{py_generators} if {conditions}{r}"

    # TODO instead of trying to handle folds and iter statements mechanically above, just pass them into a python-sim library function
    # ex: def fold(init_state, iterable, fold_function):

    @_print.register
    def _(self, ast: ast_.Type_, i: int) -> str:
        type_name = self._print(ast.type_, i)
        if type_name.startswith("(") and type_name.endswith(")"):
            type_name = f"tuple[{type_name[1:-1]}]"
        if not ast.generics:
            return type_name
        return f"{type_name}[{', '.join([self._print(generic, i) for generic in ast.generics])}]"

    # @_lower.register
    # def _(self, ast: ast_.LambdaDef, i: int) -> str: ...
    @_print.register
    def _(self, ast: ast_.Access, i: int) -> str:
        return f"{self._print(ast.record, i)}.{self._print(ast.field, i)}"

    @_print.register
    def _(self, ast: ast_.Call, i: int) -> str:
        # TODO what about relational function call?
        args = [self._print(arg, i) for arg in ast.args]
        return f"{self._print(ast.target, i)}({', '.join(args)})"

    @_print.register
    def _(self, ast: ast_.TypedName, i: int) -> str:
        name = self._print(ast.name, i)
        typ = self._print(ast.type_, i)
        return name
        # return f"{name}: {typ}"

    @_print.register
    def _(self, ast: ast_.Image, i: int) -> str:
        indices = self._print(ast_.SequenceEnumeration(ast.indices), i)
        target = self._print(ast.target, i)
        return f"{RAW_PYTHON_SIMILE_LIBRARY_NAME}.image({target}, {indices})"

    @_print.register
    def _(self, ast: ast_.Assignment, i: int) -> str:
        # Ignore type assignments
        if isinstance(ast.target, ast_.TypedName) and not isinstance(ast.target.type_, ast_.None_):
            if isinstance(ast.target.type_.type_, ast_.Symbol) and ast.target.type_.type_.symbol_table_entry.name == "type":
                return ""
            if isinstance(ast.target.type_.type_, ast_.Identifier) and ast.target.type_.type_.name == "type":
                return ""

        target = self._print(ast.target, i)
        value = self._print(ast.value, i)
        if ast.choice_assignment:
            return f"{self.i(i)}{target} = next(iter({value}))"
        return f"{self.i(i)}{target} = {value}"

    @_print.register
    def _(self, ast: ast_.TraitApplication, i: int) -> str:
        return self._print(ast.target, i)

    @_print.register
    def _(self, ast: ast_.Return, i: int) -> str:
        return f"{self.i(i)}return {self._print(ast.value, i)}"

    @_print.register
    def _(self, ast: ast_.Statements, i: int) -> str:
        if not ast.items:
            return ""
        return f"\n".join([self._print(stmt, i) for stmt in ast.items])

    @_print.register
    def _(self, ast: ast_.Else, i: int) -> str:
        return f"{self.i(i)}else:\n{self._print(ast.body, i + 1)}"

    @_print.register
    def _(self, ast: ast_.If, i: int) -> str:
        return f"{self.i(i)}if {self._print(ast.condition, i)}:\n{self._print(ast.body, i + 1)}"

    @_print.register
    def _(self, ast: ast_.ElseIf, i: int) -> str:
        return f"{self.i(i)}elif {self._print(ast.condition, i)}:\n{self._print(ast.body, i + 1)}"

    @_print.register
    def _(self, ast: ast_.For, i: int) -> str:
        iterable = self._print(ast.iterable, i)
        return f"{self.i(i)}for {self._print(ast.iterable_names, i)} in {RAW_PYTHON_SIMILE_LIBRARY_NAME}.iter({iterable}):\n{self._print(ast.body, i + 1)}"

    @_print.register
    def _(self, ast: ast_.While, i: int) -> str:
        return f"{self.i(i)}while {self._print(ast.condition, i)}:\n{self._print(ast.body, i + 1)}"

    @_print.register
    def _(self, ast: ast_.TupleLiteral, i: int) -> str:
        items = [self._print(item, i) for item in ast.items]
        return f"({', '.join(items)})"

    @_print.register
    def _(self, ast: ast_.Start, i: int) -> str:
        main_body = self._print(ast.body, i + 1)
        return f"""
from typing import Any, Callable

from dataclasses import dataclass
from collections import Counter

import {SIMILE_LIBRARY_PATH} as {RAW_PYTHON_SIMILE_LIBRARY_NAME}

def main():
{main_body}

if __name__ == "__main__":
    main()
"""

    # fold
    # We cant make temp functions since these can be used in place of expressions
    # We cant make global functions and call them instead since scope rules mean quantifications must be allowed to see the surrounding scope
    # fold a := i : generators | expr
    # ~>
    # expr must be able to see these. we need to find a way to get it into this form: fold a := i : b in S | f(a,b)
    # So we can do:
    # generators = a in S .: P, b in S .: Q, ... = {(a,b,...) for a in S for b in S for ... if P and Q and ...}
    # expr holds outer scope vars and a,b. Should be able to rewrite as (lambda a,b: expr)(x,y), so only the lambda contains the names from simile
    # then:
    # fold(start_value, generator_set, expr_lambda)
    # where:
    # def fold(start_value, generator_set, expr_lambda):
    #    p_accumulator_variable = start_value
    #    for p_idents in generator_set:
    #        p_accumulator_variable = expr_lambda(p_accumulator_variable, p_idents)
    #    return p_accumulator_variable
    @_print.register
    def _(self, ast: ast_.Fold, i: int) -> str:
        starting_identifier = self._print(ast.accumulator_init.target, i)
        starting_value = self._print(ast.accumulator_init.value, i)
        generator_set = self._print(ast_.SetComprehension(ast.body), i)
        iterator_identifiers = self._print(self.extract_iterators(ast.body.generators), i)
        expr_lambda = f"lambda {starting_identifier}, {iterator_identifiers}: {self._print(ast.body.expr, i)}"
        return f"{RAW_PYTHON_SIMILE_LIBRARY_NAME}.fold({starting_value}, {generator_set}, {expr_lambda})"

    def extract_iterators(self, generators: list[ast_.Generator]) -> ast_.SymbolListTypes:
        iterators = []
        for generator in generators:
            assert isinstance(generator.identifiers, ast_.SymbolListTypes)
            iterators.append(generator.identifiers)
        if len(iterators) == 1:
            return iterators[0]
        return ast_.TupleSymbol(tuple(iterators))


# TODO iter
# iter is an expression, but how will we translate it into a python expr...
