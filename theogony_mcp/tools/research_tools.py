"""
MCP-Tools für Wissensrecherche.
Ermöglicht LLM-Zugriff auf Wikipedia und DBpedia für mythologischen Kontext.
"""
from typing import Dict, Optional, Any, Annotated
from fastmcp import Context
from pydantic import Field
from loguru import logger

from theogony_mcp.services.wikipedia_service import WikipediaService
from theogony_mcp.services.dbpedia_service import DbpediaService


class ResearchTools:
    """
    MCP-Tools für Wikipedia- und DBpedia-Recherche.
    """

    def __init__(self, wikipedia_service: WikipediaService, dbpedia_service: DbpediaService):
        self.wikipedia_service = wikipedia_service
        self.dbpedia_service = dbpedia_service
        logger.info("ResearchTools initialisiert.")

    async def search_wikipedia(
        self,
        context: Context,
        search_query: Annotated[str, Field(description="Wikipedia-Suchbegriff")],
        max_results: Annotated[int, Field(default=10, description="Maximale Anzahl Suchergebnisse")] = 10,
    ) -> Dict[str, Any]:
        """
        Sucht in Wikipedia nach Artikeln zu einem Thema.

        Tool für LLM um relevante Wikipedia-Artikel zu finden.
        """
        try:
            logger.info(f"Starte Wikipedia-Suche für '{search_query}', request_id: {context.request_id}")
            await context.info(f"Wikipedia-Suche für '{search_query}', request_id: {context.request_id}")

            search_results = await self.wikipedia_service.search_articles(search_query, max_results)
            logger.debug(f"Wikipedia-Suche abgeschlossen: {len(search_results)} Ergebnisse für '{search_query}'")

            await context.debug(f"Wikipedia-Suche abgeschlossen: {len(search_results)} Ergebnisse für '{search_query}', request_id: {context.request_id}")

            return {
                "success": True,
                "search_query": search_query,
                "result_count": len(search_results),
                "articles": search_results,
                "request_id": str(context.request_id)
            }

        except Exception as wikipedia_search_error:
            logger.exception(f"Fehler bei Wikipedia-Suche für '{search_query}'")
            await context.error(f"Fehler bei Wikipedia-Suche für '{search_query}': {wikipedia_search_error}, request_id: {context.request_id}")
            return {
                "success": False,
                "error": f"Fehler bei Wikipedia-Suche: {wikipedia_search_error}",
                "request_id": str(context.request_id)
            }

    async def get_wikipedia_summary(
        self,
        context: Context,
        article_title: Annotated[str, Field(description="Titel des Wikipedia-Artikels")],
        sentence_count: Annotated[int, Field(default=3, description="Anzahl Sätze in der Zusammenfassung")] = 3,
    ) -> Dict[str, Any]:
        """
        Holt Wikipedia-Zusammenfassung für einen Artikel.

        Tool für LLM um detaillierte Informationen zu einem Thema zu erhalten.
        """
        try:
            logger.info(f"Lade Wikipedia-Zusammenfassung für '{article_title}', request_id: {context.request_id}")
            await context.info(f"Lade Wikipedia-Zusammenfassung für '{article_title}', request_id: {context.request_id}")

            summary = await self.wikipedia_service.get_article_summary(article_title, sentence_count)

            if summary:
                logger.debug(f"Wikipedia-Zusammenfassung geladen: {len(summary)} Zeichen für '{article_title}'")
                await context.debug(f"Wikipedia-Zusammenfassung geladen: {len(summary)} Zeichen für '{article_title}', request_id: {context.request_id}")
                return {
                    "success": True,
                    "article_title": article_title,
                    "summary": summary,
                    "character_count": len(summary),
                    "sentence_count": sentence_count,
                    "request_id": str(context.request_id)
                }
            else:
                logger.warning(f"Keine Wikipedia-Zusammenfassung gefunden für '{article_title}'")
                await context.warning(f"Keine Wikipedia-Zusammenfassung gefunden für '{article_title}', request_id: {context.request_id}")
                return {
                    "success": False,
                    "error": f"Artikel '{article_title}' nicht gefunden oder nicht verfügbar",
                    "request_id": str(context.request_id)
                }

        except Exception as wikipedia_summary_error:
            logger.exception(f"Fehler beim Laden der Wikipedia-Zusammenfassung für '{article_title}'")
            await context.error(f"Fehler beim Laden der Wikipedia-Zusammenfassung für '{article_title}': {wikipedia_summary_error}, request_id: {context.request_id}")
            return {
                "success": False,
                "error": f"Fehler beim Laden der Wikipedia-Zusammenfassung: {wikipedia_summary_error}",
                "request_id": str(context.request_id)
            }

    async def research_mythology(
        self,
        mythology_name: Annotated[str, Field(description="Name der Mythologie (z.B. 'Griechische Mythologie')")],
        context: Context
    ) -> Dict[str, Any]:
        """
        Führt umfassende Recherche zu einer Mythologie durch (Wikipedia + DBpedia).

        Tool für LLM um detaillierten Kontext über mythologische Traditionen zu erhalten.
        """
        try:
            logger.info(f"Starte Mythologie-Recherche für '{mythology_name}', request_id: {context.request_id}")
            await context.info(f"Umfassende Mythologie-Recherche für '{mythology_name}', request_id: {context.request_id}")

            wikipedia_context = await self.wikipedia_service.get_mythology_context(mythology_name)
            dbpedia_overview = await self.dbpedia_service.get_mythology_overview(mythology_name.split()[0])

            logger.debug(f"Mythologie-Recherche für '{mythology_name}' abgeschlossen")
            await context.debug(f"Mythologie-Recherche für '{mythology_name}' abgeschlossen, request_id: {context.request_id}")

            return {
                "success": True,
                "mythology": mythology_name,
                "wikipedia_context": wikipedia_context,
                "dbpedia_overview": dbpedia_overview,
                "research_summary": {
                    "main_article_found": bool(wikipedia_context.get("summary")),
                    "related_articles_count": len(wikipedia_context.get("related_articles", [])),
                    "dbpedia_facts_count": len(dbpedia_overview.get("facts", [])),
                    "mythological_places_count": len(dbpedia_overview.get("places", []))
                },
                "request_id": str(context.request_id)
            }

        except Exception as mythology_research_error:
            logger.exception(f"Fehler bei Mythologie-Recherche für '{mythology_name}'")
            await context.error(f"Fehler bei Mythologie-Recherche für '{mythology_name}': {mythology_research_error}, request_id: {context.request_id}")
            return {
                "success": False,
                "error": f"Fehler bei Mythologie-Recherche: {mythology_research_error}",
                "request_id": str(context.request_id)
            }

    async def research_deity(
        self,
        deity_name: Annotated[str, Field(description="Name der Gottheit")],
        mythology: Annotated[str, Field(description="Zugehörige Mythologie")],
        context: Context
    ) -> Dict[str, Any]:
        """
        Führt spezifische Recherche zu einer Gottheit durch.

        Tool für LLM um authentische Informationen über existierende Götter zu sammeln.
        """
        try:
            logger.info(f"Starte Gottheit-Recherche für '{deity_name}' ({mythology}), request_id: {context.request_id}")
            await context.info(f"Gottheit-Recherche für '{deity_name}' ({mythology}), request_id: {context.request_id}")

            god_info = await self.wikipedia_service.get_god_information(deity_name, mythology)
            deity_relations = await self.dbpedia_service.get_deity_relations(deity_name)
            entity_facts = await self.dbpedia_service.get_entity_facts(deity_name)

            logger.debug(f"Gottheit-Recherche für '{deity_name}' abgeschlossen")
            await context.debug(f"Gottheit-Recherche für '{deity_name}' abgeschlossen, request_id: {context.request_id}")

            return {
                "success": True,
                "deity_name": deity_name,
                "mythology": mythology,
                "wikipedia_info": god_info,
                "dbpedia_relations": deity_relations,
                "entity_facts": entity_facts,
                "research_summary": {
                    "wikipedia_summary_found": bool(god_info.get("summary")),
                    "related_topics_count": len(god_info.get("related_topics", [])),
                    "family_relations_count": len(deity_relations.get("family", [])),
                    "domains_count": len(deity_relations.get("domains", [])),
                    "symbols_count": len(deity_relations.get("symbols", [])),
                    "entity_facts_count": len(entity_facts)
                },
                "request_id": str(context.request_id)
            }

        except Exception as deity_research_error:
            logger.exception(f"Fehler bei Gottheit-Recherche für '{deity_name}'")
            await context.error(f"Fehler bei Gottheit-Recherche für '{deity_name}': {deity_research_error}, request_id: {context.request_id}")
            return {
                "success": False,
                "error": f"Fehler bei Gottheit-Recherche: {deity_research_error}",
                "request_id": str(context.request_id)
            }

    async def search_mythological_concepts(
        self,
        context: Context,
        concept: Annotated[str, Field(description="Mythologisches Konzept (z.B. 'Unterwelt', 'Schicksal')")],
        culture: Annotated[Optional[str], Field(default=None, description="Spezifische Kultur (optional)")] = None,
    ) -> Dict[str, Any]:
        """
        Sucht nach mythologischen Konzepten und Begriffen.

        Tool für LLM um thematische Zusammenhänge in Mythologien zu verstehen.
        """
        try:
            logger.info(f"Suche mythologische Konzepte für '{concept}' (Kultur: {culture or 'alle'}), request_id: {context.request_id}")
            await context.info(f"Suche mythologische Konzepte für '{concept}' (Kultur: {culture or 'alle'}), request_id: {context.request_id}")

            wikipedia_concepts = await self.wikipedia_service.search_mythological_concepts(concept)
            dbpedia_concepts = await self.dbpedia_service.search_cultural_concepts(concept, culture)

            logger.debug(f"Konzept-Suche für '{concept}' abgeschlossen")
            await context.debug(f"Konzept-Suche für '{concept}' abgeschlossen, request_id: {context.request_id}")

            return {
                "success": True,
                "concept": concept,
                "culture_filter": culture,
                "wikipedia_concepts": wikipedia_concepts,
                "dbpedia_concepts": dbpedia_concepts,
                "concept_summary": {
                    "wikipedia_results_count": len(wikipedia_concepts),
                    "dbpedia_results_count": len(dbpedia_concepts),
                    "total_concepts_found": len(wikipedia_concepts) + len(dbpedia_concepts)
                },
                "request_id": str(context.request_id)
            }

        except Exception as concept_search_error:
            logger.exception(f"Fehler bei Konzept-Suche für '{concept}'")
            await context.error(f"Fehler bei Konzept-Suche für '{concept}': {concept_search_error}, request_id: {context.request_id}")
            return {
                "success": False,
                "error": f"Fehler bei Konzept-Suche: {concept_search_error}",
                "request_id": str(context.request_id)
            }

    async def find_mythological_places(
        self,
        mythology: Annotated[str, Field(description="Mythologie (z.B. 'Greek', 'Norse')")],
        context: Context
    ) -> Dict[str, Any]:
        """
        Findet mythologische Orte einer bestimmten Mythologie.

        Tool für LLM um geografische und mystische Kontexte zu verstehen.
        """
        try:
            logger.info(f"Suche mythologische Orte für '{mythology}', request_id: {context.request_id}")
            await context.info(f"Suche mythologische Orte für '{mythology}', request_id: {context.request_id}")

            mythological_places = await self.dbpedia_service.search_mythological_places(mythology)

            logger.debug(f"Mythologische Orte für '{mythology}' gefunden: {len(mythological_places)}")
            await context.debug(f"Mythologische Orte für '{mythology}' gefunden: {len(mythological_places)}, request_id: {context.request_id}")

            return {
                "success": True,
                "mythology": mythology,
                "places": mythological_places,
                "places_count": len(mythological_places),
                "request_id": str(context.request_id)
            }

        except Exception as places_search_error:
            logger.exception(f"Fehler bei Suche nach mythologischen Orten für '{mythology}'")
            await context.error(f"Fehler bei Suche nach mythologischen Orten für '{mythology}': {places_search_error}, request_id: {context.request_id}")
            return {
                "success": False,
                "error": f"Fehler bei Suche nach mythologischen Orten: {places_search_error}",
                "request_id": str(context.request_id)
            }
