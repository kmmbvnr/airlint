"""Command line: ``airlint check PATH... [options]``.

Exit codes: 0 = no findings, 1 = findings, 2 = error (bad config, unreadable input, ...).
"""

from __future__ import annotations

import argparse
import os
import sys

from airlint import __version__
from airlint.breath_map import format_html, format_svg
from airlint.config import DURATION_BACKENDS, MODES, ConfigError, load_config
from airlint.lang import UnsupportedLanguageError, available_languages, get_backend
from airlint.linter import LintResult, lint, resolve_duration_backend
from airlint.models import ModelError
from airlint.report import format_explain, format_json, format_text
from airlint.rules import REGISTRY
from airlint.sources import SourceError, expand_paths, read_source

EXIT_CLEAN, EXIT_FINDINGS, EXIT_ERROR = 0, 1, 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="airlint", description="A prose linter that reads aloud.")
    parser.add_argument("--version", action="version", version=f"airlint {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser(
        "check",
        help="lint .txt/.md/.rst files, directories, or stdin (-)",
        epilog="For English dependency parsing, run: airlint models download spacy-en-core-web-sm. "
        "Without the model, English uses built-in syntax rules.",
    )
    check.add_argument("paths", nargs="+", metavar="PATH")
    check.add_argument("--format", choices=("text", "json", "html", "svg"), default="text")
    check.add_argument("--config", metavar="FILE", help="YAML file merged over the defaults")
    check.add_argument("--lang", help=f"language ({', '.join(available_languages())}; default: en)")
    check.add_argument("--mode", choices=MODES)
    check.add_argument("--parser", choices=("spacy", "stanza"), help="Russian dependency parser")
    check.add_argument(
        "--stdin-format",
        choices=("text", "md", "rst"),
        default="text",
        help="how to read stdin (-): plain text, Markdown or reStructuredText",
    )
    check.add_argument(
        "--no-syntax",
        action="store_true",
        help="ignore the dependency parse: breathe at punctuation only (#8)",
    )
    check.add_argument(
        "--backend",
        choices=DURATION_BACKENDS,
        help="duration model: auto (prefer installed TTS), rules, or tts (require Silero/Kokoro)",
    )
    check.add_argument(
        "--explain", action="store_true", help="print the breath-group timeline of each text"
    )
    models_cmd = sub.add_parser("models", help="download or list the optional models (#10)")
    models_sub = models_cmd.add_subparsers(dest="models_command", required=True)
    dl = models_sub.add_parser("download", help="download a model into the cache")
    dl.add_argument("name", nargs="?", default="silero-v5-cis-base")
    dl.add_argument("--force", action="store_true", help="download again even if present")
    models_sub.add_parser("list", help="list models and whether they are downloaded")
    return parser


def run_models(args: argparse.Namespace) -> int:
    from airlint import models

    if args.models_command == "list":
        for info in models.MODELS.values():
            path = models.model_path(info.name)
            state = f"downloaded: {path}" if path.exists() else "not downloaded"
            print(f"{info.name}  {info.size_mb} MB  {info.license}  {state}\n  {info.purpose}")
        return EXIT_CLEAN
    try:
        print(f"airlint: downloading {args.name} into {models.cache_dir()} ...", file=sys.stderr)
        path = models.download(args.name, force=args.force)
    except models.ModelError as exc:
        _error(str(exc))
        return EXIT_ERROR
    print(path)
    return EXIT_CLEAN


def _error(message: str) -> None:
    print(f"airlint: error: {message}", file=sys.stderr)


def _offer_download(model: str) -> bool:
    print(f"Download {model} for TTS? [y/N] ", file=sys.stderr, end="", flush=True)
    return sys.stdin.readline().strip().lower() in {"y", "yes"}


def run_check(args: argparse.Namespace) -> int:
    try:
        config = load_config(
            args.config,
            known_rules=set(REGISTRY),
            overrides={
                "lang": args.lang,
                "mode": args.mode,
                "parser": args.parser,
                "syntax": {"enabled": False} if args.no_syntax else None,
                "duration_backend": args.backend,
            },
        )
        get_backend(config.lang, stress_backend=config.stress_backend)
    except (ConfigError, UnsupportedLanguageError) as exc:
        _error(str(exc))
        return EXIT_ERROR

    paths = expand_paths(args.paths)
    if not paths:
        _error("no .txt, .md or .rst files found")
        return EXIT_ERROR

    interactive = (
        "-" not in paths
        and sys.stdin.isatty()
        and sys.stderr.isatty()
        and sys.stdout.isatty()
        and not os.environ.get("CI")
        and not os.environ.get("AIRLINT_OFFLINE")
    )
    if config.raw["duration_backend"] == "auto":
        selected = resolve_duration_backend(
            config,
            offer_download=_offer_download if interactive else None,
            warn=lambda message: print(f"airlint: warning: {message}", file=sys.stderr),
        )
        config = config.with_overrides({"duration_backend": selected}, known_rules=set(REGISTRY))

    results: list[LintResult] = []
    had_error = False
    for path in paths:
        try:
            results.append(lint(read_source(path, args.stdin_format), config))
        except SourceError as exc:
            _error(str(exc))
            had_error = True
        except ModelError as exc:  # --backend tts without the model or the extra
            _error(str(exc))
            return EXIT_ERROR

    if args.explain and args.format == "text":
        sys.stdout.write(format_explain(results))
    render = {"text": format_text, "json": format_json, "html": format_html, "svg": format_svg}
    sys.stdout.write(render[args.format](results))
    if had_error:
        return EXIT_ERROR
    return EXIT_FINDINGS if any(r.diagnostics for r in results) else EXIT_CLEAN


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:  # argparse exits 2 on usage errors, 0 on --help/--version
        return int(exc.code or 0)
    if args.command == "check":
        return run_check(args)
    if args.command == "models":
        return run_models(args)
    parser.error(f"unknown command {args.command}")  # pragma: no cover
    return EXIT_ERROR  # pragma: no cover
