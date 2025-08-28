"""
Service für DBpedia SPARQL-Abfragen.
Ermöglicht strukturierte Datenabfragen für mythologische Entitäten und Relationen.
Optimiert für bessere Treffer bei Entitätsnamen, Orten und Götter-Relations.
"""
import asyncio
from typing import List, Dict, Any, Optional
from SPARQLWrapper import SPARQLWrapper, JSON
from urllib.parse import quote
from loguru import logger

from theogony_mcp.config import DBPEDIA_SPARQL_ENDPOINT, DBPEDIA_MAX_RESULTS


class DbpediaService:
    """
    Service für strukturierte SPARQL-Abfragen an DBpedia.
    Optimiert für mythologische Entitäten, Orte und Relationen.
    """

    def __init__(self):
        self.endpoint = DBPEDIA_SPARQL_ENDPOINT
        self.max_results = DBPEDIA_MAX_RESULTS
        self.sparql = SPARQLWrapper(self.endpoint)
        self.sparql.setReturnFormat(JSON)
        logger.info(f"DBpedia-Service initialisiert mit Endpoint: {self.endpoint}")

    async def _execute_sparql_query(self, query: str) -> List[Dict[str, Any]]:
        """
        Führt SPARQL-Query aus und gibt Ergebnisse zurück.
        """
        try:
            def run_query():
                self.sparql.setQuery(query)
                return self.sparql.query().convert()

            result = await asyncio.to_thread(run_query)
            bindings = result.get("results", {}).get("bindings", [])

            simplified_results = []
            for binding in bindings:
                row = {key: value_obj.get("value", "") for key, value_obj in binding.items()}
                simplified_results.append(row)

            logger.debug(f"SPARQL-Query erfolgreich: {len(simplified_results)} Ergebnisse")
            return simplified_results

        except Exception as query_error:
            logger.error(f"SPARQL-Query fehlgeschlagen: {query_error}")
            return []

    async def get_entity_facts(self, entity_name: str) -> List[Dict[str, Any]]:
        """
        Holt grundlegende Fakten zu einer Entität.
        """
        dbpedia_uri = quote(entity_name.replace(" ", "_"))

        query = f"""
        SELECT ?property ?value ?valueLabel WHERE {{
            dbr:{dbpedia_uri} ?property ?value .
            OPTIONAL {{ ?value rdfs:label ?valueLabel . FILTER(langMatches(lang(?valueLabel), "de")) }}
            FILTER (
                langMatches(lang(str(?value)), "de") || 
                langMatches(lang(str(?value)), "en") || 
                !isLiteral(?value)
            )
        }}
        LIMIT {self.max_results}
        """

        results = await self._execute_sparql_query(query)

        facts = []
        for result in results:
            property_uri = result.get("property", "")
            value = result.get("value", "")
            value_label = result.get("valueLabel", "")

            property_name = property_uri.split("/")[-1] if "/" in property_uri else property_uri
            display_value = value_label if value_label else value

            facts.append({
                "property": property_name,
                "value": display_value,
                "raw_value": value
            })

        logger.info(f"Entitäts-Fakten für '{entity_name}' abgerufen: {len(facts)} Fakten")
        return facts

    async def search_mythological_places(self, mythology: str) -> List[Dict[str, Any]]:
        """
        Sucht nach mythologischen Orten einer bestimmten Mythologie.
        Nutzt Kategorie-basiertes Filtern für höhere Trefferquote.
        """
        query = f"""
        SELECT DISTINCT ?place ?placeLabel ?description WHERE {{
            ?place rdf:type dbo:MythologicalLocation ;
                   rdfs:label ?placeLabel ;
                   dbo:abstract ?description .
            ?place dct:subject ?category .
            FILTER (
                langMatches(lang(?placeLabel), "de") &&
                langMatches(lang(?description), "de") &&
                CONTAINS(LCASE(STR(?category)), LCASE("{mythology}"))
            )
        }}
        LIMIT {self.max_results}
        """

        results = await self._execute_sparql_query(query)

        places = [{
            "name": r.get("placeLabel", ""),
            "description": r.get("description", ""),
            "uri": r.get("place", "")
        } for r in results]

        logger.info(f"Mythologische Orte für '{mythology}' gefunden: {len(places)}")
        return places

    async def get_deity_relations(self, deity_name: str) -> Dict[str, List[str]]:
        """
        Holt Beziehungen eines Gottes zu anderen Entitäten.
        """
        dbpedia_uri = quote(deity_name.replace(" ", "_"))

        query = f"""
        SELECT ?relationType ?relatedEntity ?relatedLabel WHERE {{
            {{
                dbr:{dbpedia_uri} dbo:parent ?relatedEntity . BIND("parent" AS ?relationType)
            }} UNION {{
                dbr:{dbpedia_uri} dbo:child ?relatedEntity . BIND("child" AS ?relationType)
            }} UNION {{
                dbr:{dbpedia_uri} dbo:spouse ?relatedEntity . BIND("spouse" AS ?relationType)
            }} UNION {{
                dbr:{dbpedia_uri} dbo:consort ?relatedEntity . BIND("spouse" AS ?relationType)
            }} UNION {{
                dbr:{dbpedia_uri} dbo:domain ?relatedEntity . BIND("domain" AS ?relationType)
            }} UNION {{
                dbr:{dbpedia_uri} dbo:symbol ?relatedEntity . BIND("symbol" AS ?relationType)
            }}
            OPTIONAL {{ ?relatedEntity rdfs:label ?relatedLabel . FILTER(langMatches(lang(?relatedLabel), "de")) }}
        }}
        LIMIT {self.max_results}
        """

        results = await self._execute_sparql_query(query)

        relations = {"family": [], "domains": [], "symbols": [], "other": []}
        for result in results:
            relation_type = result.get("relationType", "")
            related_label = result.get("relatedLabel", "")
            related_entity = result.get("relatedEntity", "")
            display_name = related_label if related_label else related_entity.split("/")[-1]

            if relation_type in ["parent", "child", "spouse"]:
                relations["family"].append(display_name)
            elif relation_type == "domain":
                relations["domains"].append(display_name)
            elif relation_type == "symbol":
                relations["symbols"].append(display_name)
            else:
                relations["other"].append(display_name)

        logger.info(f"Gottheit-Beziehungen für '{deity_name}' abgerufen")
        return relations

    async def search_cultural_concepts(self, concept: str, culture: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Sucht nach kulturellen Konzepten in DBpedia.
        """
        culture_filter = f'FILTER (CONTAINS(LCASE(?abstract), LCASE("{culture}")))' if culture else ""
        query = f"""
        SELECT DISTINCT ?concept ?conceptLabel ?abstract WHERE {{
            ?concept rdfs:label ?conceptLabel ;
                     dbo:abstract ?abstract .
            FILTER (
                langMatches(lang(?conceptLabel), "de") && 
                langMatches(lang(?abstract), "de") &&
                CONTAINS(LCASE(?conceptLabel), LCASE("{concept}"))
            )
            {culture_filter}
        }}
        LIMIT {self.max_results}
        """

        results = await self._execute_sparql_query(query)

        concepts = [{
            "name": r.get("conceptLabel", ""),
            "description": r.get("abstract", "")[:300] + "...",
            "full_description": r.get("abstract", ""),
            "uri": r.get("concept", "")
        } for r in results]

        logger.info(f"Kulturelle Konzepte für '{concept}' gefunden: {len(concepts)}")
        return concepts

    async def get_mythology_overview(self, mythology_name: str) -> Dict[str, Any]:
        """
        Holt umfassende Übersicht zu einer Mythologie.
        """
        overview = {"mythology": mythology_name, "deities": [], "places": [], "concepts": [], "facts": []}

        try:
            overview["facts"] = await self.get_entity_facts(f"{mythology_name}_mythology")
            overview["places"] = await self.search_mythological_places(mythology_name)
            overview["concepts"] = await self.search_cultural_concepts("mythology", mythology_name)
            logger.info(f"Mythologie-Übersicht für '{mythology_name}' erstellt")
        except Exception as overview_error:
            logger.error(f"Fehler bei Mythologie-Übersicht für '{mythology_name}': {overview_error}")

        return overview
