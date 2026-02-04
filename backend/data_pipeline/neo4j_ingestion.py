"""Neo4j data ingestion for IMDB data."""

import logging
from typing import Any

from neo4j import Driver
import pandas as pd

logger = logging.getLogger(__name__)


class Neo4jIngestion:
    """Ingest IMDB data into Neo4j."""

    def __init__(self, driver: Driver):
        self.driver = driver

    def create_constraints_and_indexes(self):
        """Create constraints and indexes for optimal performance."""
        logger.info("Creating constraints and indexes...")

        constraints = [
            "CREATE CONSTRAINT person_id IF NOT EXISTS FOR (p:Person) REQUIRE p.id IS UNIQUE",
            "CREATE CONSTRAINT movie_id IF NOT EXISTS FOR (m:Movie) REQUIRE m.id IS UNIQUE",
            "CREATE CONSTRAINT genre_name IF NOT EXISTS FOR (g:Genre) REQUIRE g.name IS UNIQUE",
        ]

        indexes = [
            "CREATE INDEX person_name IF NOT EXISTS FOR (p:Person) ON (p.name)",
            "CREATE INDEX movie_title IF NOT EXISTS FOR (m:Movie) ON (m.title)",
            "CREATE INDEX movie_year IF NOT EXISTS FOR (m:Movie) ON (m.year)",
            "CREATE INDEX movie_rating IF NOT EXISTS FOR (m:Movie) ON (m.rating)",
        ]

        with self.driver.session() as session:
            for constraint in constraints:
                try:
                    session.run(constraint)
                    logger.info(f"Created: {constraint[:50]}...")
                except Exception as e:
                    logger.warning(f"Constraint may already exist: {e}")

            for index in indexes:
                try:
                    session.run(index)
                    logger.info(f"Created: {index[:50]}...")
                except Exception as e:
                    logger.warning(f"Index may already exist: {e}")

    def ingest_genres(self, genres: set[str]):
        """Ingest genre nodes."""
        logger.info(f"Ingesting {len(genres)} genres...")

        query = """
        UNWIND $genres AS genre_name
        MERGE (g:Genre {name: genre_name})
        """

        with self.driver.session() as session:
            session.run(query, genres=list(genres))

        logger.info("Genres ingested")

    def ingest_movies(self, movies_df: pd.DataFrame, batch_size: int = 5000):
        """Ingest movie nodes."""
        total = len(movies_df)
        logger.info(f"Ingesting {total} movies...")

        query = """
        UNWIND $movies AS movie
        MERGE (m:Movie {id: movie.id})
        SET m.title = movie.title,
            m.originalTitle = movie.originalTitle,
            m.year = movie.year,
            m.runtime = movie.runtime,
            m.rating = movie.rating,
            m.votes = movie.votes,
            m.type = movie.type
        """

        with self.driver.session() as session:
            for i in range(0, total, batch_size):
                batch = movies_df.iloc[i : i + batch_size]
                movies = batch.to_dict("records")

                # Clean NaN values
                for movie in movies:
                    for key, value in movie.items():
                        if pd.isna(value):
                            movie[key] = None

                session.run(query, movies=movies)
                logger.info(f"Ingested movies {i + 1} to {min(i + batch_size, total)}")

    def ingest_movie_genres(self, movies_df: pd.DataFrame, batch_size: int = 5000):
        """Create relationships between movies and genres."""
        logger.info("Creating movie-genre relationships...")

        query = """
        UNWIND $rels AS rel
        MATCH (m:Movie {id: rel.movie_id})
        MATCH (g:Genre {name: rel.genre})
        MERGE (m)-[:HAS_GENRE]->(g)
        """

        with self.driver.session() as session:
            rels = []
            for _, row in movies_df.iterrows():
                if pd.notna(row["genres"]):
                    for genre in row["genres"].split(","):
                        genre = genre.strip()
                        if genre:
                            rels.append({"movie_id": row["id"], "genre": genre})

                if len(rels) >= batch_size:
                    session.run(query, rels=rels)
                    logger.info(f"Created {len(rels)} movie-genre relationships")
                    rels = []

            if rels:
                session.run(query, rels=rels)
                logger.info(f"Created {len(rels)} movie-genre relationships")

    def ingest_persons(self, persons_df: pd.DataFrame, batch_size: int = 5000):
        """Ingest person nodes."""
        total = len(persons_df)
        logger.info(f"Ingesting {total} persons...")

        query = """
        UNWIND $persons AS person
        MERGE (p:Person {id: person.id})
        SET p.name = person.name,
            p.birthYear = person.birthYear,
            p.deathYear = person.deathYear,
            p.professions = person.professions
        """

        with self.driver.session() as session:
            for i in range(0, total, batch_size):
                batch = persons_df.iloc[i : i + batch_size]
                persons = batch.to_dict("records")

                # Clean NaN values
                for person in persons:
                    for key, value in person.items():
                        if pd.isna(value):
                            person[key] = None

                session.run(query, persons=persons)
                logger.info(f"Ingested persons {i + 1} to {min(i + batch_size, total)}")

    def ingest_principals(self, principals_df: pd.DataFrame, batch_size: int = 5000):
        """Ingest cast/crew relationships."""
        total = len(principals_df)
        logger.info(f"Ingesting {total} principal relationships...")

        # Map IMDB categories to relationship types
        category_to_rel = {
            "actor": "ACTED_IN",
            "actress": "ACTED_IN",
            "director": "DIRECTED",
            "writer": "WROTE",
            "producer": "PRODUCED",
            "composer": "COMPOSED",
            "cinematographer": "CINEMATOGRAPHY",
            "editor": "EDITED",
            "self": "ACTED_IN",  # Documentary appearances
        }

        with self.driver.session() as session:
            for i in range(0, total, batch_size):
                batch = principals_df.iloc[i : i + batch_size]

                for category, rel_type in category_to_rel.items():
                    category_batch = batch[batch["category"] == category]
                    if len(category_batch) == 0:
                        continue

                    # Build relationships
                    rels = []
                    for _, row in category_batch.iterrows():
                        rel = {
                            "person_id": row["person_id"],
                            "title_id": row["title_id"],
                            "ordering": row["ordering"],
                        }
                        # Parse characters for actors
                        if category in ("actor", "actress", "self") and pd.notna(
                            row.get("characters")
                        ):
                            chars = row["characters"]
                            if chars.startswith("[") and chars.endswith("]"):
                                # Parse JSON-like array
                                chars = chars[1:-1].replace('"', "").split(",")
                                rel["characters"] = [c.strip() for c in chars if c.strip()]
                        rels.append(rel)

                    if rel_type == "ACTED_IN":
                        query = """
                        UNWIND $rels AS rel
                        MATCH (p:Person {id: rel.person_id})
                        MATCH (m:Movie {id: rel.title_id})
                        MERGE (p)-[r:ACTED_IN]->(m)
                        SET r.ordering = rel.ordering,
                            r.characters = rel.characters
                        """
                    else:
                        query = f"""
                        UNWIND $rels AS rel
                        MATCH (p:Person {{id: rel.person_id}})
                        MATCH (m:Movie {{id: rel.title_id}})
                        MERGE (p)-[r:{rel_type}]->(m)
                        SET r.ordering = rel.ordering
                        """

                    session.run(query, rels=rels)

                logger.info(
                    f"Ingested principals {i + 1} to {min(i + batch_size, total)}"
                )

    def get_stats(self) -> dict[str, Any]:
        """Get statistics about the ingested data."""
        with self.driver.session() as session:
            # Count nodes
            person_count = session.run(
                "MATCH (p:Person) RETURN count(p) as count"
            ).single()["count"]
            movie_count = session.run(
                "MATCH (m:Movie) RETURN count(m) as count"
            ).single()["count"]
            genre_count = session.run(
                "MATCH (g:Genre) RETURN count(g) as count"
            ).single()["count"]

            # Count relationships
            acted_in_count = session.run(
                "MATCH ()-[r:ACTED_IN]->() RETURN count(r) as count"
            ).single()["count"]
            directed_count = session.run(
                "MATCH ()-[r:DIRECTED]->() RETURN count(r) as count"
            ).single()["count"]
            has_genre_count = session.run(
                "MATCH ()-[r:HAS_GENRE]->() RETURN count(r) as count"
            ).single()["count"]

            return {
                "nodes": {
                    "Person": person_count,
                    "Movie": movie_count,
                    "Genre": genre_count,
                },
                "relationships": {
                    "ACTED_IN": acted_in_count,
                    "DIRECTED": directed_count,
                    "HAS_GENRE": has_genre_count,
                },
            }
