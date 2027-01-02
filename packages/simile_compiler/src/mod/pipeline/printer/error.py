from src.mod.data.ast_.base import ASTNode


class SimilePrinterError(Exception):
    """Custom exception for Simile type errors."""

    def __init__(self, message: str, node: ASTNode | None = None) -> None:
        message = f"SimilePrinterError: {message}"
        self.node = node
        super().__init__(message)
        if node is not None:
            self.add_ast(node)

    def add_ast(self, node: ASTNode):
        """Add an AST node to the error message."""
        from src.mod.pipeline.printer.ast_ import lower_to_source

        self.node = node
        self.add_note(f"Error at node {node.get_location()}: {lower_to_source(node)}, {node}")
