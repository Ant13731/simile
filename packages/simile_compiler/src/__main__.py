import argparse
from loguru import logger

from src.mod.pipeline.scanner import scan
from src.mod.pipeline.parser import parse, parse_simrw
from src.mod.pipeline.printer import ast_to_source, simrw_to_source
from src.mod.pipeline.analysis import SemanticAnalysis, semantic_analysis
from src.mod.pipeline.optimizer.v2 import lower_for_raw_python, optimize
from src.mod.pipeline.codegen import lower_to_raw_python


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Simile Compiler")

    # DEBUG
    parser.add_argument("-t", "--tokenize", action="store_true", help="Print tokenized input")
    parser.add_argument("--parse_tree", action="store_true", help="Print parse tree")
    # parser.add_argument("-opt", "--optimize_ast", action="store_true", help="Print optimized AST")

    # Actual compilation options
    parser.add_argument("-c", "--cli", type=str, help="Parse the input string on the command line (overrides --input file)")
    parser.add_argument("-i", "--input", type=str, help="Input file name")
    parser.add_argument("-o", "--output", type=str, help="Output to a file with name")
    # TODO only simile, raw_python intended to work now
    parser.add_argument("--output_as", type=str, help="Output simile code as: raw_simile_ast, raw_simile, simile, raw_python, python, rust")
    parser.add_argument("--simrw", action="store_true", help="Parse file as SimRW instead of Simile")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    simile_input = None
    if args.cli:
        logger.info("Reading input from command line:", args.cli)
        simile_input = args.cli
    elif args.input:
        logger.info("Reading input from file:", args.input)
        with open(args.input, "r", encoding="utf-8") as file:
            simile_input = file.read()
    else:
        logger.info("No input provided. Please specify an input file or a command line string.")
        return

    if args.simrw:
        output = main_simrw(simile_input, args)
    else:
        output = main_simile(simile_input, args)

    if args.output and output:
        logger.info(f"Writing raw python output to {args.output}")
        with open(args.output, "w") as fh:
            fh.write(output)
        logger.info("Wrote output:")
        logger.info(output)


def main_simile(source: str, args: argparse.Namespace) -> str:
    if args.tokenize:
        logger.info("Tokenizing input:", source)
        logger.info("Output:")
        logger.info(scan(source))

    ast = parse(source)
    if args.parse_tree:
        logger.info("Parsing input and pretty printing parse tree:")
        logger.info(ast)

    if args.output_as == "raw_simile_ast":
        return ast_to_source(ast)

    sem_analysis = semantic_analysis(ast)
    match args.output_as:
        case "raw_python":
            lowered_raw_semantic_analysis = lower_for_raw_python(sem_analysis)
            return lower_to_raw_python(lowered_raw_semantic_analysis)
        case "raw_simile":
            return ast_to_source(sem_analysis.ast)
        case "simile":
            optimized_ast = optimize(sem_analysis)
            return ast_to_source(optimized_ast)
        case _:
            raise NotImplementedError(f"Output format {args.output_as} not supported (yet)")


def main_simrw(source: str, args: argparse.Namespace) -> str:
    asts = parse_simrw(source)
    return "\n".join(list(map(ast_to_source, asts)))


if __name__ == "__main__":
    main()
