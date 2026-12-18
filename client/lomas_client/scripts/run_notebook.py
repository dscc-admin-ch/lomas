import argparse
import importlib.util
import subprocess
import sys
from pathlib import Path

try:
    from lomas_server.administration.scripts.lomas_demo_setup import (
        lomas_demo_setup,
    )
    from lomas_server.models.config import ServerConfig
except ImportError:
    pass

NOTEBOOK_TIMEOUT = 60 * 5
DOCS_NOTEBOOKS_DIR = Path(__file__).parent.joinpath("../../../docs/notebooks").resolve()
DOCS_HTML_DIR = DOCS_NOTEBOOKS_DIR / "html"


def get_client_notebook_files() -> list[Path]:
    """
    Returns a list of the client notebook file names (absolute paths).

    Assumes the file layout is the same as in the code repository.
    """
    return sorted(nb.resolve() for nb in Path(__file__).parent.glob("../../notebooks/marimo/*.py"))


def get_docs_notebook_files() -> list[Path]:
    """
    Returns the client notebooks embedded in the docs (absolute paths).

    Each page in ``docs/notebooks/`` embeds the notebook of the same name.
    Assumes the file layout is the same as in the code repository.
    """
    notebooks = {nb.stem: nb for nb in get_client_notebook_files()}
    return [notebooks[page.stem] for page in sorted(DOCS_NOTEBOOKS_DIR.glob("*.md"))]


def run_notebook(notebook_file: Path, run_demo_setup: bool, save_output: bool = False) -> None:
    """Runs the marimo notebook in the given file.

    The notebook runs in its own process, from its own folder. Assumes all
    services in the process compose are up and the file layout is the same
    as in the code repository.

    Args:
        notebook_file (Path): Path to the marimo notebook.
        run_demo_setup (bool): Runs the lomas_demo_setup before running the notebook.
        save_output (bool, optional): Saves the notebook with its outputs as HTML in
            ``docs/notebooks/html/``, for the docs, if it ran without error. Defaults to False.

    Raises:
        subprocess.CalledProcessError: If a cell of the notebook fails.
    """
    # Reset demo users and budgets
    if run_demo_setup:
        if importlib.util.find_spec("lomas_server") is None:
            raise ImportError("lomas_server library not found, cannot run lomas_demo_setup.")

        config = ServerConfig()
        config.database.wipe()
        config.database.set_bootstrap(config.bootstrap)

        lomas_demo_setup()

    notebook_file = notebook_file.resolve()
    if not save_output:
        # A marimo notebook is a Python script: any failing cell exits non zero.
        subprocess.run(
            [sys.executable, str(notebook_file)],
            cwd=notebook_file.parent,
            check=True,
            timeout=NOTEBOOK_TIMEOUT,
        )
        return

    # Runs the notebook once and exports it with its outputs. marimo writes the file
    # even when a cell fails, so export to a temporary file and keep it only on success.
    html_file = DOCS_HTML_DIR / f"{notebook_file.stem}.html"
    html_file.parent.mkdir(parents=True, exist_ok=True)
    tmp_file = html_file.with_suffix(".html.tmp")
    try:
        subprocess.run(
            [
                sys.executable,
                "-m",
                "marimo",
                "export",
                "html",
                str(notebook_file),
                "--output",
                str(tmp_file),
                "--force",
            ],
            cwd=notebook_file.parent,
            check=True,
            timeout=NOTEBOOK_TIMEOUT,
        )
        tmp_file.replace(html_file)
    finally:
        tmp_file.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser("Run client notebooks")
    parser.add_argument("--notebook", type=Path, help="Path to notebook to run.")
    parser.add_argument(
        "--all", "-a", action="store_true", help="Run all notebooks. Ignores the --notebook option."
    )
    parser.add_argument(
        "--docs",
        action="store_true",
        help="Run the notebooks embedded in the docs. Ignores the --notebook option.",
    )
    parser.add_argument(
        "--run_demo_setup",
        "-d",
        action="store_true",
        help="Run the lomas demo setup before every notebook run.",
    )
    parser.add_argument(
        "--save_output",
        "-s",
        action="store_true",
        help="Save the notebook with its outputs as HTML for the docs.",
    )

    args = parser.parse_args()

    # use the notebook given in argument otherwise discover the client ones
    if args.all:
        notebooks = get_client_notebook_files()
    elif args.docs:
        notebooks = get_docs_notebook_files()
    else:
        notebooks = [args.notebook]

    for file in notebooks:
        print(f"Running {file.name}.")
        run_notebook(file, run_demo_setup=args.run_demo_setup, save_output=args.save_output)
