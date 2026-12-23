from dataclasses import dataclass
from enum import IntEnum
from typing import ClassVar

from loguru import logger

from src.mod.data import ast_


class GRule(IntEnum):
    EXPR = 0
    PREDICATE = 1
    IMPLICATION = 2
    DISJUNCTION = 3
    CONJUNCTION = 4
    NEGATION = 5
    ATOM_BOOL = 6
    PAIR_EXPR = 7
    REL_SET_EXPR = 8
    SET_EXPR = 9
    INTERVAL_EXPR = 10
    ARITHMETIC_EXPR = 11
    TERM = 12
    FACTOR = 13
    POWER = 14
    PRIMARY = 15
    ATOM = 16


@dataclass
class HierarchyEntry:
    ast_type: type[ast_.ASTNode]
    ast_level: GRule
    operand_levels: tuple[GRule, ...]  # last level repeats
    left_chain: bool = False  # multiple occurrences of this operator are left associative and unparenthesized


@dataclass
class Hierarchy:
    # Map of ASTs to their parents.
    # A smaller number ast wrapping a larger number ast means no parenthesis is needed.
    # Larger number wrapping a smaller number means parenthesis is needed.
    HIERARCHY: ClassVar[dict[type[ast_.ASTNode], HierarchyEntry]] = {
        entry.ast_type: entry
        for entry in [
            HierarchyEntry(ast_.Quantifier3, GRule.EXPR, (GRule.EXPR,)),
            HierarchyEntry(ast_.LambdaDefIdentifier, GRule.EXPR, (GRule.EXPR,)),
            HierarchyEntry(ast_.LambdaDefSymbol, GRule.EXPR, (GRule.EXPR,)),
            HierarchyEntry(ast_.Equivalent, GRule.PREDICATE, (GRule.PREDICATE, GRule.IMPLICATION)),
            HierarchyEntry(ast_.NotEquivalent, GRule.PREDICATE, (GRule.PREDICATE, GRule.IMPLICATION)),
            HierarchyEntry(ast_.Implies, GRule.IMPLICATION, (GRule.DISJUNCTION, GRule.IMPLICATION)),
            HierarchyEntry(ast_.And, GRule.DISJUNCTION, (GRule.CONJUNCTION,)),
            HierarchyEntry(ast_.Or, GRule.CONJUNCTION, (GRule.NEGATION,)),
            HierarchyEntry(ast_.Not, GRule.NEGATION, (GRule.ATOM_BOOL,)),
            *[
                HierarchyEntry(ast_type, GRule.ATOM_BOOL, (GRule.PAIR_EXPR, GRule.PAIR_EXPR))
                for ast_type in [
                    ast_.Equal,
                    ast_.NotEqual,
                    ast_.GreaterThan,
                    ast_.LessThan,
                    ast_.GreaterThanOrEqual,
                    ast_.LessThanOrEqual,
                    ast_.In,
                    ast_.NotIn,
                    ast_.Subset,
                    ast_.SubsetEq,
                    ast_.Superset,
                    ast_.SupersetEq,
                    ast_.NotSubset,
                    ast_.NotSubsetEq,
                    ast_.NotSuperset,
                    ast_.NotSupersetEq,
                ]
            ],
            HierarchyEntry(ast_.Maplet, GRule.PAIR_EXPR, (GRule.PAIR_EXPR, GRule.REL_SET_EXPR)),
            *[
                HierarchyEntry(ast_type, GRule.REL_SET_EXPR, (GRule.SET_EXPR, GRule.REL_SET_EXPR))
                for ast_type in [
                    ast_.Relation,
                    ast_.TotalRelation,
                    ast_.SurjectiveRelation,
                    ast_.TotalSurjectiveRelation,
                    ast_.PartialFunction,
                    ast_.TotalFunction,
                    ast_.PartialInjection,
                    ast_.TotalInjection,
                    ast_.PartialSurjection,
                    ast_.TotalSurjection,
                    ast_.Bijection,
                ]
            ],
            *[
                HierarchyEntry(ast_type, GRule.SET_EXPR, (GRule.INTERVAL_EXPR, GRule.INTERVAL_EXPR))
                for ast_type in [
                    ast_.DomainSubtraction,
                    ast_.DomainRestriction,
                    ast_.RangeSubtraction,
                    ast_.RangeRestriction,
                ]
            ],
            *[
                HierarchyEntry(ast_type, GRule.SET_EXPR, (GRule.INTERVAL_EXPR, GRule.INTERVAL_EXPR), True)
                for ast_type in [
                    ast_.Union,
                    ast_.Intersection,
                    ast_.Difference,
                    ast_.CartesianProduct,
                    ast_.RelationOverriding,
                    ast_.Composition,
                    ast_.Concat,
                ]
            ],
            HierarchyEntry(ast_.Upto, GRule.INTERVAL_EXPR, (GRule.ARITHMETIC_EXPR,)),
            *[
                HierarchyEntry(ast_type, GRule.ARITHMETIC_EXPR, (GRule.ARITHMETIC_EXPR, GRule.TERM))
                for ast_type in [
                    ast_.Add,
                    ast_.Subtract,
                ]
            ],
            *[
                HierarchyEntry(ast_type, GRule.TERM, (GRule.TERM, GRule.FACTOR))
                for ast_type in [
                    ast_.Multiply,
                    ast_.Divide,
                    ast_.IntDivide,
                    ast_.Modulo,
                ]
            ],
            HierarchyEntry(ast_.Negative, GRule.FACTOR, (GRule.POWER,)),
            HierarchyEntry(ast_.Exponent, GRule.POWER, (GRule.PRIMARY, GRule.FACTOR)),
            HierarchyEntry(ast_.Call, GRule.PRIMARY, (GRule.PRIMARY, GRule.EXPR)),
            HierarchyEntry(ast_.Image, GRule.PRIMARY, (GRule.PRIMARY, GRule.EXPR)),
            HierarchyEntry(ast_.Access, GRule.PRIMARY, (GRule.PRIMARY, GRule.EXPR)),
            *[
                HierarchyEntry(ast_type, GRule.ATOM, ())
                for ast_type in [
                    ast_.Int,
                    ast_.Float,
                    ast_.String,
                    ast_.True_,
                    ast_.False_,
                    ast_.None_,
                    ast_.Identifier,
                ]
            ],
            *[
                HierarchyEntry(ast_type, GRule.ATOM, (GRule.EXPR,))
                for ast_type in [
                    ast_.SetComprehension,
                    ast_.SetEnumeration,
                    ast_.SequenceComprehension,
                    ast_.SequenceEnumeration,
                    ast_.BagComprehension,
                    ast_.BagEnumeration,
                    ast_.TupleLiteral,
                ]
            ],
        ]
    }

    @classmethod
    def needs_parens(cls, ast: ast_.ASTNode, parent_ast: ast_.ASTNode, slot_of_parent: int) -> bool:
        default_entry = HierarchyEntry(ast_.ASTNode, GRule.ATOM, (GRule.ATOM,))
        if type(ast) not in cls.HIERARCHY:
            logger.warning(f"Parenthesis hierarchy not established for {type(ast)}")
            return False
        if type(parent_ast) not in cls.HIERARCHY:
            logger.warning(f"Parenthesis hierarchy not established for parent {type(parent_ast)}")
            return False

        ast_entry = cls.HIERARCHY.get(type(ast), default_entry)
        parent_ast_entry = cls.HIERARCHY.get(type(parent_ast), default_entry)

        if parent_ast_entry.left_chain and slot_of_parent == 0 and type(ast) == type(parent_ast):
            return False
        return ast_entry.ast_level < parent_ast_entry.operand_levels[min(slot_of_parent, len(parent_ast_entry.operand_levels) - 1)]
