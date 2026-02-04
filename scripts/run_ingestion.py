#!/usr/bin/env python3
"""Run the full IMDB data ingestion pipeline."""

import argparse
import logging
import os
import sys
from pathlib import Path

# Add backend to path - handle both local and Docker execution
# In Docker: backend is mounted at /app
# Locally: backend is at ../backend relative to this script
if Path("/app/data_pipeline").exists():
    sys.path.insert(0, "/app")
else:
    sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from dotenv import load_dotenv
from neo4j import GraphDatabase
import chromadb
from langchain_openai import OpenAIEmbeddings

from data_pipeline.imdb_loader import IMDBLoader
from data_pipeline.neo4j_ingestion import Neo4jIngestion
from data_pipeline.vector_ingestion import VectorIngestion

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description="Ingest IMDB data into Neo4j and ChromaDB")
    parser.add_argument(
        "--data-dir",
        default="./data/raw",
        help="Directory containing IMDB TSV files",
    )
    parser.add_argument(
        "--min-votes",
        type=int,
        default=500,
        help="Minimum number of votes for movies to include",
    )
    parser.add_argument(
        "--skip-neo4j",
        action="store_true",
        help="Skip Neo4j ingestion",
    )
    parser.add_argument(
        "--skip-vectors",
        action="store_true",
        help="Skip vector embedding ingestion",
    )
    parser.add_argument(
        "--neo4j-uri",
        default=os.getenv("NEO4J_URI", "bolt://localhost:7687"),
        help="Neo4j connection URI",
    )
    parser.add_argument(
        "--neo4j-user",
        default=os.getenv("NEO4J_USER", "neo4j"),
        help="Neo4j username",
    )
    parser.add_argument(
        "--neo4j-password",
        default=os.getenv("NEO4J_PASSWORD", "graphrag2024"),
        help="Neo4j password",
    )
    parser.add_argument(
        "--chroma-host",
        default=os.getenv("CHROMA_HOST", "localhost"),
        help="ChromaDB host",
    )
    parser.add_argument(
        "--chroma-port",
        type=int,
        default=int(os.getenv("CHROMA_PORT", "8001")),
        help="ChromaDB port",
    )

    args = parser.parse_args()

    # Load environment variables
    load_dotenv()

    # Validate data directory
    data_dir = Path(args.data_dir)
    if not data_dir.exists():
        logger.error(f"Data directory not found: {data_dir}")
        logger.error("Run scripts/download_imdb.sh first to download the data")
        sys.exit(1)

    required_files = [
        "name.basics.tsv.gz",
        "title.basics.tsv.gz",
        "title.principals.tsv.gz",
        "title.ratings.tsv.gz",
    ]
    for file in required_files:
        if not (data_dir / file).exists():
            logger.error(f"Required file not found: {data_dir / file}")
            logger.error("Run scripts/download_imdb.sh first to download the data")
            sys.exit(1)

    logger.info("=" * 60)
    logger.info("IMDB Data Ingestion Pipeline")
    logger.info("=" * 60)
    logger.info(f"Data directory: {data_dir}")
    logger.info(f"Minimum votes: {args.min_votes}")

    # Load IMDB data
    logger.info("\n1. Loading IMDB data...")
    loader = IMDBLoader(str(data_dir))

    # Load movies first
    movies_df = loader.load_titles(min_votes=args.min_votes)
    logger.info(f"   Loaded {len(movies_df)} movies")

    # Get title IDs for filtering
    title_ids = set(movies_df["id"])

    # Load persons who worked on these movies
    persons_df = loader.load_persons(title_ids=title_ids)
    logger.info(f"   Loaded {len(persons_df)} persons")

    # Load principals (relationships)
    principals_df = loader.load_principals(title_ids=title_ids)
    logger.info(f"   Loaded {len(principals_df)} principals")

    # Get genres
    genres = loader.get_genres(movies_df)
    logger.info(f"   Found {len(genres)} genres")

    # Neo4j ingestion
    if not args.skip_neo4j:
        logger.info("\n2. Ingesting into Neo4j...")

        driver = GraphDatabase.driver(
            args.neo4j_uri,
            auth=(args.neo4j_user, args.neo4j_password),
        )

        try:
            # Test connection
            with driver.session() as session:
                session.run("RETURN 1")
            logger.info("   Connected to Neo4j")

            neo4j_ingestion = Neo4jIngestion(driver)

            # Create schema
            neo4j_ingestion.create_constraints_and_indexes()

            # Ingest data
            neo4j_ingestion.ingest_genres(genres)
            neo4j_ingestion.ingest_movies(movies_df)
            neo4j_ingestion.ingest_movie_genres(movies_df)
            neo4j_ingestion.ingest_persons(persons_df)
            neo4j_ingestion.ingest_principals(principals_df)

            # Get stats
            stats = neo4j_ingestion.get_stats()
            logger.info("\n   Neo4j Statistics:")
            for node_type, count in stats["nodes"].items():
                logger.info(f"     {node_type}: {count:,} nodes")
            for rel_type, count in stats["relationships"].items():
                logger.info(f"     {rel_type}: {count:,} relationships")

        finally:
            driver.close()
    else:
        logger.info("\n2. Skipping Neo4j ingestion")

    # Vector ingestion
    if not args.skip_vectors:
        logger.info("\n3. Generating vector embeddings...")

        # Check for OpenAI API key
        openai_key = os.getenv("OPENAI_API_KEY")
        if not openai_key:
            logger.error("OPENAI_API_KEY not set. Skipping vector ingestion.")
        else:
            try:
                chroma_client = chromadb.HttpClient(
                    host=args.chroma_host,
                    port=args.chroma_port,
                )
                chroma_client.heartbeat()
                logger.info("   Connected to ChromaDB")

                embeddings = OpenAIEmbeddings(
                    model="text-embedding-3-small",
                    openai_api_key=openai_key,
                )

                vector_ingestion = VectorIngestion(
                    chroma_client=chroma_client,
                    embeddings=embeddings,
                )

                # Ingest movies (limit for demo)
                # For full ingestion, remove the head() call
                vector_ingestion.ingest_movies(movies_df.head(50000))

                # Ingest persons
                vector_ingestion.ingest_persons(persons_df)

                # Get stats
                stats = vector_ingestion.get_stats()
                logger.info("\n   Vector Store Statistics:")
                logger.info(f"     Movie embeddings: {stats['movie_embeddings']:,}")
                logger.info(f"     Person embeddings: {stats['person_embeddings']:,}")

            except Exception as e:
                logger.error(f"Vector ingestion failed: {e}")
    else:
        logger.info("\n3. Skipping vector ingestion")

    logger.info("\n" + "=" * 60)
    logger.info("Ingestion complete!")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
