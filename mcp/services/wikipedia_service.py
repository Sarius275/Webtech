"""
Service für Wikipedia-Abfragen.
Ermöglicht LLM-Tools den Zugriff auf Wikipedia-Inhalte für mythologische Kontexte.
"""
import asyncio
import wikipedia
from typing import Optional, List, Dict, Any
from loguru import logger

from mcp.config import WIKIPEDIA_LANGUAGE, WIKIPEDIA_SENTENCES


class WikipediaService:
    """
    Service für Wikipedia-Recherche und -Abfragen.
    Optimiert für mythologische und historische Inhalte.
    """

    def __init__(self):
        self.language = WIKIPEDIA_LANGUAGE
        self.default_sentences = WIKIPEDIA_SENTENCES
        self._setup_wikipedia()

    def _setup_wikipedia(self):
        """Konfiguriert Wikipedia-API."""
        try:
            wikipedia.set_lang(self.language)
            logger.info(f"Wikipedia-Sprache auf '{self.language}' gesetzt")
        except Exception as setup_error:
            logger.error(f"Fehler bei Wikipedia-Setup: {setup_error}")
            # Fallback auf Deutsch
            wikipedia.set_lang("de")

    async def search_articles(self, query: str, max_results: int = 10) -> List[str]:
        """
        Sucht nach Wikipedia-Artikeln zu einem Thema.

        Args:
            query: Suchbegriff
            max_results: Maximale Anzahl Ergebnisse

        Returns:
            List[str]: Liste der gefundenen Artikel-Titel
        """
        try:
            search_results = await asyncio.to_thread(
                wikipedia.search,
                query,
                results=max_results
            )
            logger.debug(f"Wikipedia-Suche für '{query}': {len(search_results)} Ergebnisse")
            return search_results

        except Exception as search_error:
            logger.warning(f"Wikipedia-Suche für '{query}' fehlgeschlagen: {search_error}")
            return []

    async def get_article_summary(
        self,
        title: str,
        sentences: Optional[int] = None
    ) -> Optional[str]:
        """
        Holt Zusammenfassung eines Wikipedia-Artikels.

        Args:
            title: Titel des Wikipedia-Artikels
            sentences: Anzahl Sätze (Standard: aus Config)

        Returns:
            Optional[str]: Artikel-Zusammenfassung oder None bei Fehler
        """
        sentences = sentences or self.default_sentences

        try:
            summary = await asyncio.to_thread(
                wikipedia.summary,
                title,
                sentences=sentences,
                auto_suggest=True,
                redirect=True
            )
            logger.debug(f"Wikipedia-Zusammenfassung für '{title}' abgerufen ({len(summary)} Zeichen)")
            return summary

        except wikipedia.exceptions.DisambiguationError as disambiguation_error:
            # Bei Mehrdeutigkeit ersten Vorschlag verwenden
            logger.info(f"Mehrdeutiger Artikel '{title}', verwende: {disambiguation_error.options[0]}")
            try:
                summary = await asyncio.to_thread(
                    wikipedia.summary,
                    disambiguation_error.options[0],
                    sentences=sentences
                )
                return summary
            except Exception as fallback_error:
                logger.warning(f"Fallback für '{title}' fehlgeschlagen: {fallback_error}")
                return None

        except wikipedia.exceptions.PageError:
            logger.warning(f"Wikipedia-Artikel '{title}' nicht gefunden")
            return None

        except Exception as general_error:
            logger.error(f"Fehler beim Abrufen von '{title}': {general_error}")
            return None

    async def get_mythology_context(self, mythology_name: str) -> Dict[str, Any]:
        """
        Holt umfassenden Kontext zu einer Mythologie.

        Args:
            mythology_name: Name der Mythologie (z.B. "Griechische Mythologie")

        Returns:
            Dict[str, Any]: Kontext-Informationen zur Mythologie
        """
        context = {
            "mythology": mythology_name,
            "main_article": None,
            "related_articles": [],
            "summary": None
        }

        try:
            # Hauptartikel zur Mythologie
            main_summary = await self.get_article_summary(mythology_name, sentences=5)
            if main_summary:
                context["main_article"] = mythology_name
                context["summary"] = main_summary

            # Verwandte Artikel suchen
            related_searches = [
                f"{mythology_name} Götter",
                f"{mythology_name} Mythologie",
                f"{mythology_name.split()[0]} Götter"  # z.B. "Griechische Götter"
            ]

            for search_term in related_searches:
                articles = await self.search_articles(search_term, max_results=3)
                context["related_articles"].extend(articles)

            # Duplikate entfernen
            context["related_articles"] = list(set(context["related_articles"]))

            logger.info(f"Mythologie-Kontext für '{mythology_name}' erstellt: {len(context['related_articles'])} verwandte Artikel")

        except Exception as context_error:
            logger.error(f"Fehler beim Erstellen des Mythologie-Kontexts für '{mythology_name}': {context_error}")

        return context

    async def get_god_information(self, god_name: str, mythology: str) -> Dict[str, Any]:
        """
        Holt spezifische Informationen zu einem Gott.

        Args:
            god_name: Name des Gottes
            mythology: Zugehörige Mythologie

        Returns:
            Dict[str, Any]: Informationen zum Gott
        """
        god_info = {
            "name": god_name,
            "mythology": mythology,
            "summary": None,
            "related_topics": []
        }

        try:
            # Verschiedene Suchvarianten probieren
            search_variants = [
                god_name,
                f"{god_name} ({mythology})",
                f"{god_name} Gott",
                f"{god_name} Mythologie"
            ]

            for variant in search_variants:
                summary = await self.get_article_summary(variant, sentences=4)
                if summary:
                    god_info["summary"] = summary
                    break

            # Verwandte Themen suchen
            related_articles = await self.search_articles(f"{god_name} {mythology}", max_results=5)
            god_info["related_topics"] = related_articles

            logger.info(f"Gott-Informationen für '{god_name}' ({mythology}) gesammelt")

        except Exception as god_info_error:
            logger.error(f"Fehler beim Sammeln von Gott-Informationen für '{god_name}': {god_info_error}")

        return god_info

    async def search_mythological_concepts(self, concept: str) -> List[Dict[str, str]]:
        """
        Sucht nach mythologischen Konzepten und Begriffen.

        Args:
            concept: Mythologisches Konzept (z.B. "Unterwelt", "Schicksal")

        Returns:
            List[Dict[str, str]]: Liste mit Titel und Kurzbeschreibung
        """
        concepts = []

        try:
            search_results = await self.search_articles(concept, max_results=8)

            for article_title in search_results:
                # Erste Zeile der Zusammenfassung als Kurzbeschreibung
                summary = await self.get_article_summary(article_title, sentences=1)
                if summary:
                    concepts.append({
                        "title": article_title,
                        "description": summary
                    })

            logger.info(f"Mythologische Konzepte für '{concept}' gefunden: {len(concepts)}")

        except Exception as concept_error:
            logger.error(f"Fehler bei der Konzept-Suche für '{concept}': {concept_error}")

        return concepts
