from enum import Enum, auto


class TokenType(Enum):
    """Valid token types for the Simile language."""

    # Formatting
    EOF = auto()  # End of file
    INDENT = auto()
    DEDENT = auto()
    NEWLINE = auto()

    # Imports
    FROM = auto()
    IMPORT = auto()

    # Primitives
    INTEGER = auto()
    FLOAT = auto()
    STRING = auto()
    TRUE = auto()
    FALSE = auto()
    NONE = auto()

    # Identifiers
    IDENTIFIER = auto()

    # Notation
    ASSIGN = auto()
    CHOICE_ASSIGN = auto()  # nondeterministic choice assignment - hilbert's choice
    CDOT = auto()
    DOT = auto()
    COMMA = auto()
    COLON = auto()
    SEMICOLON = auto()
    VBAR = auto()

    COMMENT = auto()

    # Keywords
    IF = auto()
    ELSE = auto()
    FOR = auto()  # purposefully no while loop?
    WHILE = auto()

    RECORD = auto()
    ENUM = auto()

    PROCEDURE = auto()
    RIGHTARROW = auto()
    LAMBDA = auto()

    RETURN = auto()
    BREAK = auto()
    CONTINUE = auto()
    SKIP = auto()
    TRAIT = auto()

    # Brackets
    L_PAREN = auto()
    R_PAREN = auto()
    L_BRACKET = auto()
    R_BRACKET = auto()
    L_BRACE = auto()
    R_BRACE = auto()
    L_DOUBLE_BRACKET = auto()
    R_DOUBLE_BRACKET = auto()

    # Operators
    EQUALS = auto()
    NOT_EQUALS = auto()
    IS = auto()
    IS_NOT = auto()

    # Logical
    AND = auto()
    OR = auto()
    NOT = auto()
    IMPLIES = auto()
    EQUIVALENT = auto()
    NOT_EQUIVALENT = auto()

    FORALL = auto()
    EXISTS = auto()
    SUM = auto()
    PRODUCT = auto()
    GENERAL_UNION = auto()
    GENERAL_INTERSECTION = auto()
    FOLD = auto()
    ITER = auto()
    MAX = auto()
    MIN = auto()

    # Numbers
    PLUS = auto()
    MINUS = auto()
    MULT = auto()  # multiply
    DIV = auto()  # divide
    INT_DIV = auto()
    MOD = auto()  # mod
    EXPONENT = auto()  # exponentiation

    LT = auto()
    GT = auto()
    LE = auto()
    GE = auto()

    # Sets
    IN = auto()  # also used for in
    NOT_IN = auto()  # also used for not in
    UNION = auto()
    INTERSECTION = auto()
    SET_DIFFERENCE = auto()  # set difference

    CARTESIAN_PRODUCT = auto()

    SUBSET = auto()
    SUBSET_EQ = auto()
    SUPERSET = auto()
    SUPERSET_EQ = auto()

    NOT_SUBSET = auto()
    NOT_SUPERSET = auto()
    NOT_SUBSET_EQ = auto()
    NOT_SUPERSET_EQ = auto()

    # Relations
    MAPLET = auto()

    RELATION_OVERRIDING = auto()
    COMPOSITION = auto()
    INVERSE = auto()

    DOMAIN_SUBTRACTION = auto()
    DOMAIN_RESTRICTION = auto()
    RANGE_SUBTRACTION = auto()
    RANGE_RESTRICTION = auto()

    RELATION = auto()
    TOTAL_RELATION = auto()
    SURJECTIVE_RELATION = auto()
    TOTAL_SURJECTIVE_RELATION = auto()
    PARTIAL_FUNCTION = auto()
    TOTAL_FUNCTION = auto()
    PARTIAL_INJECTION = auto()
    TOTAL_INJECTION = auto()
    PARTIAL_SURJECTION = auto()
    TOTAL_SURJECTION = auto()
    BIJECTION = auto()

    UPTO = auto()
    CONCAT = auto()

    # SimRW
    RULE = auto()
    VARS_IN = auto()
    VARS_OUT = auto()
    REWRITE = auto()
    REWRITE_ARROW = auto()
    WHEN = auto()

    def __repr__(self) -> str:
        return f"TokenType.{self.name}"

    def __str__(self) -> str:
        return self.name


SIMILE_OPERATOR_TABLE = {
    "·": TokenType.CDOT,
    ".:": TokenType.CDOT,
    ".": TokenType.DOT,
    ",": TokenType.COMMA,
    ":": TokenType.COLON,
    ";": TokenType.SEMICOLON,
    "|": TokenType.VBAR,
    "λ": TokenType.LAMBDA,
    "(": TokenType.L_PAREN,
    ")": TokenType.R_PAREN,
    "⟨": TokenType.L_BRACKET,
    "[": TokenType.L_BRACKET,
    "<<": TokenType.L_BRACKET,
    "⟩": TokenType.R_BRACKET,
    "]": TokenType.R_BRACKET,
    ">>": TokenType.R_BRACKET,
    "{": TokenType.L_BRACE,
    "}": TokenType.R_BRACE,
    "⟦": TokenType.L_DOUBLE_BRACKET,
    "〚": TokenType.L_DOUBLE_BRACKET,
    "[|": TokenType.L_DOUBLE_BRACKET,
    "⟧": TokenType.R_DOUBLE_BRACKET,
    "〛": TokenType.R_DOUBLE_BRACKET,
    "|]": TokenType.R_DOUBLE_BRACKET,
    "=": TokenType.EQUALS,
    "≠": TokenType.NOT_EQUALS,
    "!=": TokenType.NOT_EQUALS,
    "¬": TokenType.NOT,
    "!": TokenType.NOT,
    "∧": TokenType.AND,
    "∨": TokenType.OR,
    "⇒": TokenType.IMPLIES,
    "==>": TokenType.IMPLIES,
    "≡": TokenType.EQUIVALENT,
    "==": TokenType.EQUIVALENT,
    "≢": TokenType.NOT_EQUIVALENT,
    "!==": TokenType.NOT_EQUIVALENT,
    "+": TokenType.PLUS,
    "-": TokenType.MINUS,
    "*": TokenType.MULT,
    "/": TokenType.DIV,
    "^": TokenType.EXPONENT,
    "<": TokenType.LT,
    "≤": TokenType.LE,
    "<=": TokenType.LE,
    ">": TokenType.GT,
    "≥": TokenType.GE,
    ">=": TokenType.GE,
    "∈": TokenType.IN,
    "∉": TokenType.NOT_IN,
    "∪": TokenType.UNION,
    "\\/": TokenType.UNION,
    "∩": TokenType.INTERSECTION,
    "/\\": TokenType.INTERSECTION,
    "∖": TokenType.SET_DIFFERENCE,
    "\\": TokenType.SET_DIFFERENCE,
    "×": TokenType.CARTESIAN_PRODUCT,
    "><": TokenType.CARTESIAN_PRODUCT,
    "⊂": TokenType.SUBSET,
    "<<:": TokenType.SUBSET,
    "⊆": TokenType.SUBSET_EQ,
    "<:": TokenType.SUBSET_EQ,
    "⊃": TokenType.SUPERSET,
    ":>>": TokenType.SUPERSET,
    "⊇": TokenType.SUPERSET_EQ,
    ":>": TokenType.SUPERSET_EQ,
    "⊄": TokenType.NOT_SUBSET,
    "!<<:": TokenType.NOT_SUBSET,
    "⊈": TokenType.NOT_SUBSET_EQ,
    "!<:": TokenType.NOT_SUBSET_EQ,
    "⊅": TokenType.NOT_SUPERSET,
    "!:>>": TokenType.NOT_SUPERSET,
    "⊉": TokenType.NOT_SUPERSET_EQ,
    "!:>": TokenType.NOT_SUPERSET_EQ,
    "↦": TokenType.MAPLET,
    "|->": TokenType.MAPLET,
    "⊕": TokenType.RELATION_OVERRIDING,
    "<+>": TokenType.RELATION_OVERRIDING,
    "∘": TokenType.COMPOSITION,
    "<>": TokenType.COMPOSITION,
    "⧺": TokenType.CONCAT,
    "++": TokenType.CONCAT,
    "⁻¹": TokenType.INVERSE,
    "~": TokenType.INVERSE,
    "◁": TokenType.DOMAIN_RESTRICTION,
    "<|": TokenType.DOMAIN_RESTRICTION,
    "⩤": TokenType.DOMAIN_SUBTRACTION,
    "<<|": TokenType.DOMAIN_SUBTRACTION,
    "▷": TokenType.RANGE_RESTRICTION,
    "|>": TokenType.RANGE_RESTRICTION,
    "⩥": TokenType.RANGE_SUBTRACTION,
    "|>>": TokenType.RANGE_SUBTRACTION,
    "↔": TokenType.RELATION,
    "<->": TokenType.RELATION,
    "<<->": TokenType.TOTAL_RELATION,  # TODO unicode version
    "": TokenType.TOTAL_RELATION,
    "<->>": TokenType.SURJECTIVE_RELATION,  # TODO unicode version
    "": TokenType.SURJECTIVE_RELATION,
    "<<->>": TokenType.TOTAL_SURJECTIVE_RELATION,  # TODO unicode version
    "": TokenType.TOTAL_SURJECTIVE_RELATION,
    "⇸": TokenType.PARTIAL_FUNCTION,
    "+->": TokenType.PARTIAL_FUNCTION,
    # needed to choose this unicode differently to not clash with RIGHTARROW
    "⇾": TokenType.TOTAL_FUNCTION,
    "-->": TokenType.TOTAL_FUNCTION,
    "⤔": TokenType.PARTIAL_INJECTION,
    ">+>": TokenType.PARTIAL_INJECTION,
    "↣": TokenType.TOTAL_INJECTION,
    ">->": TokenType.TOTAL_INJECTION,
    "⤀": TokenType.PARTIAL_SURJECTION,
    "+->>": TokenType.PARTIAL_SURJECTION,
    "↠": TokenType.TOTAL_SURJECTION,
    "-->>": TokenType.TOTAL_SURJECTION,
    "⤖": TokenType.BIJECTION,
    ">->>": TokenType.BIJECTION,
    "..": TokenType.UPTO,
    "ℙ": TokenType.IDENTIFIER,
    "ℙ₁": TokenType.IDENTIFIER,
    "ℤ": TokenType.IDENTIFIER,
    "ℕ": TokenType.IDENTIFIER,
    "ℕ₁": TokenType.IDENTIFIER,
    "∀": TokenType.FORALL,
    "∃": TokenType.EXISTS,
    "∑": TokenType.SUM,
    "∏": TokenType.PRODUCT,
    "⋃": TokenType.GENERAL_UNION,
    "⋂": TokenType.GENERAL_INTERSECTION,
    "↑": TokenType.MAX,
    "↓": TokenType.MIN,
    "≔": TokenType.ASSIGN,
    ":=": TokenType.ASSIGN,
    ":∈": TokenType.CHOICE_ASSIGN,
    "::": TokenType.CHOICE_ASSIGN,
    "→": TokenType.RIGHTARROW,
    "->": TokenType.RIGHTARROW,
}

SIMILE_KEYWORD_TABLE = {
    # Primitive objects
    "true": TokenType.TRUE,
    "false": TokenType.FALSE,
    # "none": TokenType.NONE,
    # Programming constructs
    "if": TokenType.IF,
    "else": TokenType.ELSE,
    "for": TokenType.FOR,
    "while": TokenType.WHILE,
    "record": TokenType.RECORD,
    "enum": TokenType.ENUM,
    "procedure": TokenType.PROCEDURE,
    "is": TokenType.IS,
    "is not": TokenType.IS_NOT,
    "return": TokenType.RETURN,
    "break": TokenType.BREAK,
    "continue": TokenType.CONTINUE,
    "from": TokenType.FROM,
    "import": TokenType.IMPORT,
    "skip": TokenType.SKIP,
    "trait": TokenType.TRAIT,
    "fold": TokenType.FOLD,
    "iter": TokenType.ITER,
    # Aliases for above symbols
    "lambda": TokenType.LAMBDA,
    "not": TokenType.NOT,
    "and": TokenType.AND,
    "or": TokenType.OR,
    "div": TokenType.INT_DIV,
    "mod": TokenType.MOD,
    "in": TokenType.IN,
    "not in": TokenType.NOT_IN,
    "forall": TokenType.FORALL,
    "exists": TokenType.EXISTS,
    "sum": TokenType.SUM,
    "product": TokenType.PRODUCT,
    "union": TokenType.GENERAL_UNION,
    "intersection": TokenType.GENERAL_INTERSECTION,
    "max": TokenType.MAX,
    "min": TokenType.MIN,
    # "circ": TokenType.COMPOSITION,
    # "powerset": TokenType.POWERSET,
    # "powerset1": TokenType.NONEMPTY_POWERSET,
}


# Done for two reasons:
# 1. Simpler parsing of quantifiers
# 2. These have special unicode symbols
TOKENS_THAT_CAN_ACT_AS_IDENTIFIERS = [
    TokenType.FOLD,
    TokenType.ITER,
    TokenType.FORALL,
    TokenType.EXISTS,
    TokenType.SUM,
    TokenType.PRODUCT,
    TokenType.GENERAL_UNION,
    TokenType.GENERAL_INTERSECTION,
    TokenType.MAX,
    TokenType.MIN,
]
TOKENS_THAT_CAN_ACT_AS_TYPE_IDENTIFIERS = [
    *TOKENS_THAT_CAN_ACT_AS_IDENTIFIERS,
    TokenType.PROCEDURE,
    TokenType.ENUM,
    TokenType.TRAIT,
    TokenType.RECORD,
]

SIMRW_OPERATOR_TABLE = {
    **SIMILE_OPERATOR_TABLE,
    "⇝": TokenType.REWRITE_ARROW,
    "~>": TokenType.REWRITE_ARROW,
}
SIMRW_KEYWORD_TABLE = {
    **SIMILE_KEYWORD_TABLE,
    "rule": TokenType.RULE,
    "vars_in": TokenType.VARS_IN,
    "vars_out": TokenType.VARS_OUT,
    "rewrite": TokenType.REWRITE,
    "when": TokenType.WHEN,
}
