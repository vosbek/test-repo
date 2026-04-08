from typing import Optional
import logging

logger = logging.getLogger(__name__)

# tree-sitter language registry
_PARSERS: dict = {}


def _get_parser(language: str):
    """Lazy-load tree-sitter parser for a language."""
    if language in _PARSERS:
        return _PARSERS[language]

    try:
        from tree_sitter import Language, Parser

        lang_map: dict = {}

        try:
            import tree_sitter_python as tspython
            lang_map["python"] = Language(tspython.language())
        except Exception as e:
            logger.debug(f"tree-sitter-python unavailable: {e}")

        try:
            import tree_sitter_javascript as tsjs
            lang_map["javascript"] = Language(tsjs.language())
        except Exception as e:
            logger.debug(f"tree-sitter-javascript unavailable: {e}")

        try:
            import tree_sitter_typescript as tsts
            lang_map["typescript"] = Language(tsts.language_typescript())
        except Exception as e:
            logger.debug(f"tree-sitter-typescript unavailable: {e}")

        try:
            import tree_sitter_java as tsjava
            lang_map["java"] = Language(tsjava.language())
        except Exception as e:
            logger.debug(f"tree-sitter-java unavailable: {e}")

        try:
            import tree_sitter_go as tsgo
            lang_map["go"] = Language(tsgo.language())
        except Exception as e:
            logger.debug(f"tree-sitter-go unavailable: {e}")

        try:
            import tree_sitter_rust as tsrust
            lang_map["rust"] = Language(tsrust.language())
        except Exception as e:
            logger.debug(f"tree-sitter-rust unavailable: {e}")

        for lang_name, lang_obj in lang_map.items():
            p = Parser(lang_obj)
            _PARSERS[lang_name] = p

    except Exception as e:
        logger.warning(f"tree-sitter setup failed: {e}")

    return _PARSERS.get(language)


class ASTParser:
    def parse(self, source: str, language: str):
        parser = _get_parser(language)
        if parser is None:
            return None
        try:
            return parser.parse(bytes(source, "utf-8"))
        except Exception as e:
            logger.warning(f"Parse failed for {language}: {e}")
            return None
