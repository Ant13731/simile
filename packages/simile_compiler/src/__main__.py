import argparse
from loguru import logger
from pathlib import Path
import os

from src.mod.data.standard_library import STANDARD_LIBRARY_FILES
from src.mod.pipeline.optimizer.v2 import (
    RAW_PYTHON_LOWERING_PHASE,
    GENERIC_NUMERIC_PHASE,
    GENERIC_DESUGARING_PHASE,
    GENERIC_COMPREHENSION_CONSTRUCTION_PHASE,
    GENERIC_BOOL_NORMALIZATION_PHASE,
    RewritePhase,
)

from src.mod.pipeline.scanner import scan
from src.mod.pipeline.parser import parse, parse_simrw
from src.mod.pipeline.printer import lower_to_source, simrw_to_source, lower_to_latex, PrintASTRenderer, LatexPrintASTRenderer
from src.mod.pipeline.analysis import SemanticAnalysis, semantic_analysis, base_symbol_table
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
    parser.add_argument("--output_as", type=str, help="Output simile code as: raw_simile_ast, raw_simile, simile, raw_python, python, rust, latex")
    parser.add_argument("--simrw", action="store_true", help="Parse file as SimRW instead of Simile")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    simile_input = None
    if args.cli:
        logger.info("Reading input from command line:", args.cli)
        simile_input = args.cli
    elif not args.input:
        logger.info("No input provided. Please specify an input file or a command line string.")
        return

    if args.input.startswith("phase:"):
        phase_name = args.input.split("phase:", 1)[1]
        logger.info(f"Using SimRW phase {phase_name}")
        phases_by_name_map = {
            phase.name: phase
            for phase in [
                RAW_PYTHON_LOWERING_PHASE,
                GENERIC_NUMERIC_PHASE,
                GENERIC_DESUGARING_PHASE,
                GENERIC_COMPREHENSION_CONSTRUCTION_PHASE,
                GENERIC_BOOL_NORMALIZATION_PHASE,
            ]
        }
        phase = phases_by_name_map.get(phase_name)
        if phase is None:
            raise ValueError(f"Failed to find rewrite phase {phase_name}. Expected one of {set(phases_by_name_map.keys())}")
        output = main_rewrite_phases(phase, args)
        return write_output(output, args)

    if args.input.startswith("stdlib:"):
        lib_name = args.input.split("stdlib:", 1)[1]
        standard_library_files_map = {lib_file.stem: lib_file for lib_file in STANDARD_LIBRARY_FILES}
        input_file = standard_library_files_map.get(lib_name)
        if input_file is None:
            raise ValueError(f"Failed to find library file to use for input {input_file}. Input was {lib_name}, expected one of {standard_library_files_map}")
        logger.info(f"Using Simile stdlib file {lib_name} as input")
        simile_input = read_input_file(input_file)
        output = main_simile(simile_input, args)
        return write_output(output, args)

    simile_input = read_input_file(args.input)
    if args.simrw:
        output = main_simrw(simile_input, args)
    else:
        output = main_simile(simile_input, args)
    return write_output(output, args)


def read_input_file(input_file: str | Path) -> str:
    logger.info("Reading input from file:", input_file)
    with open(input_file, "r", encoding="utf-8") as file:
        return file.read()


def write_output(output: str, args: argparse.Namespace) -> None:
    logger.info(f"Base symb table: {base_symbol_table(True)}")
    logger.info("Output is:")
    logger.info(output)
    if args.output and output:
        logger.info(f"Writing output to {args.output}")
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(output, encoding="utf-8")


def main_simile(source: str, args: argparse.Namespace) -> str:
    if args.tokenize:
        logger.info("Tokenizing input:", source)
        logger.info("Output:")
        logger.info(scan(source))

    ast = parse(source)
    if args.parse_tree:
        logger.info("Parsing input and pretty printing parse tree:")
        logger.info(ast)

    match args.output_as:
        case "raw_simile_ast":
            return lower_to_source(ast)
        case "latex":
            try:
                return LatexPrintASTRenderer.render(lower_to_latex(ast))
            except Exception as e:
                return f"\\errmessage{{Simile generation failed for source {source}}}"
        case _:
            pass

    sem_analysis = semantic_analysis(ast)
    match args.output_as:
        case "raw_python":
            lowered_raw_semantic_analysis = lower_for_raw_python(sem_analysis)
            return lower_to_raw_python(lowered_raw_semantic_analysis)
        case "raw_simile":
            return lower_to_source(sem_analysis.ast)
        case "simile":
            optimized_ast = optimize(sem_analysis)
            return lower_to_source(optimized_ast)
        case _:
            raise NotImplementedError(f"Output format {args.output_as} not supported (yet)")


def main_simrw(source: str, args: argparse.Namespace) -> str:
    asts = parse_simrw(source)
    match args.output_as:
        case "raw_simile_ast":
            return "\n".join(list(map(lower_to_source, asts)))
        case "latex":
            try:
                return "".join((LatexPrintASTRenderer.render(lower_to_latex(ast)) for ast in asts))
            except Exception as e:
                return f"\\errmessage{{Simile generation failed for simrw source {source}}}"
        case _:
            raise NotImplementedError(f"Output format for simrw {args.output_as} not supported (yet)")


def main_rewrite_phases(phase: RewritePhase, args: argparse.Namespace) -> str:
    return "".join(list(map(lambda rule: LatexPrintASTRenderer.render(rule.to_latex()), phase.rules())))


if __name__ == "__main__":
    main()
