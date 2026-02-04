"""ChromaDB vector embedding ingestion for IMDB data."""

import logging
from typing import Iterator

import chromadb
from langchain_openai import OpenAIEmbeddings
import pandas as pd

logger = logging.getLogger(__name__)


def clean_metadata_value(v):
    """Convert value to ChromaDB-compatible type or return None.

    ChromaDB only accepts str, int, float, bool in metadata.
    """
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    if pd.isna(v):
        return None
    if isinstance(v, (str, int, bool)):
        return v if v != "" else None
    if isinstance(v, float):
        return v
    if isinstance(v, (list, tuple)):
        # Convert lists to comma-separated string
        return ", ".join(str(x) for x in v) if v else None
    # Convert anything else to string
    return str(v) if v else None


class VectorIngestion:
    """Ingest IMDB data as vector embeddings into ChromaDB."""

    def __init__(
        self,
        chroma_client: chromadb.HttpClient,
        embeddings: OpenAIEmbeddings,
        collection_name: str = "movie_summaries",
    ):
        self.chroma_client = chroma_client
        self.embeddings = embeddings
        self.collection_name = collection_name
        self._collection = None

    @property
    def collection(self):
        """Lazy-load the collection."""
        if self._collection is None:
            self._collection = self.chroma_client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"},
            )
        return self._collection

    def generate_movie_summary(self, movie: dict, persons_df: pd.DataFrame = None) -> str:
        """Generate a text summary for a movie.

        Args:
            movie: Movie data dictionary
            persons_df: Optional DataFrame with person info for enrichment

        Returns:
            Text summary suitable for embedding
        """
        parts = []

        # Title and year
        title = movie.get("title", "Unknown")
        year = movie.get("year")
        if pd.notna(year):
            parts.append(f"{title} ({int(year)})")
        else:
            parts.append(title)

        # Type
        movie_type = movie.get("type", "")
        if movie_type and movie_type != "movie":
            parts.append(f"Type: {movie_type}")

        # Rating
        rating = movie.get("rating")
        votes = movie.get("votes")
        if pd.notna(rating) and pd.notna(votes):
            parts.append(f"Rating: {rating}/10 ({int(votes):,} votes)")

        # Runtime
        runtime = movie.get("runtime")
        if pd.notna(runtime):
            parts.append(f"Runtime: {int(runtime)} minutes")

        # Genres
        genres = movie.get("genres")
        if pd.notna(genres):
            parts.append(f"Genres: {genres}")

        return ". ".join(parts)

    def generate_person_summary(self, person: dict) -> str:
        """Generate a text summary for a person.

        Args:
            person: Person data dictionary

        Returns:
            Text summary suitable for embedding
        """
        parts = []

        name = person.get("name", "Unknown")
        parts.append(name)

        # Professions
        professions = person.get("professions")
        if pd.notna(professions):
            parts.append(f"Known for: {professions}")

        # Birth/death years
        birth = person.get("birthYear")
        death = person.get("deathYear")
        if pd.notna(birth):
            if pd.notna(death):
                parts.append(f"Lived: {int(birth)} - {int(death)}")
            else:
                parts.append(f"Born: {int(birth)}")

        return ". ".join(parts)

    def ingest_movies(
        self,
        movies_df: pd.DataFrame,
        batch_size: int = 100,
    ):
        """Ingest movie embeddings into ChromaDB.

        Args:
            movies_df: DataFrame with movie data
            batch_size: Number of movies to embed at once
        """
        total = len(movies_df)
        logger.info(f"Ingesting {total} movies into vector store...")

        for i in range(0, total, batch_size):
            batch = movies_df.iloc[i : i + batch_size]

            ids = []
            documents = []
            metadatas = []

            for _, movie in batch.iterrows():
                movie_dict = movie.to_dict()

                # Generate summary text
                summary = self.generate_movie_summary(movie_dict)

                # Clean metadata using module-level helper
                year_val = movie_dict.get("year")
                rating_val = movie_dict.get("rating")
                metadata = {
                    "movie_id": clean_metadata_value(movie_dict["id"]),
                    "title": clean_metadata_value(movie_dict.get("title")),
                    "year": int(year_val) if pd.notna(year_val) else None,
                    "rating": float(rating_val) if pd.notna(rating_val) else None,
                    "type": clean_metadata_value(movie_dict.get("type")),
                    "genres": clean_metadata_value(movie_dict.get("genres")),
                }
                # Remove None values
                metadata = {k: v for k, v in metadata.items() if v is not None}

                ids.append(movie_dict["id"])
                documents.append(summary)
                metadatas.append(metadata)

            # Generate embeddings and add to collection
            embeddings = self.embeddings.embed_documents(documents)

            self.collection.add(
                ids=ids,
                documents=documents,
                embeddings=embeddings,
                metadatas=metadatas,
            )

            logger.info(f"Ingested movies {i + 1} to {min(i + batch_size, total)}")

    def ingest_persons(
        self,
        persons_df: pd.DataFrame,
        batch_size: int = 100,
        collection_name: str = "person_bios",
    ):
        """Ingest person embeddings into ChromaDB.

        Args:
            persons_df: DataFrame with person data
            batch_size: Number of persons to embed at once
            collection_name: Name of the collection for persons
        """
        # Get or create persons collection
        collection = self.chroma_client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

        total = len(persons_df)
        logger.info(f"Ingesting {total} persons into vector store...")

        for i in range(0, total, batch_size):
            batch = persons_df.iloc[i : i + batch_size]

            ids = []
            documents = []
            metadatas = []

            for _, person in batch.iterrows():
                person_dict = person.to_dict()

                # Generate summary text
                summary = self.generate_person_summary(person_dict)

                # Clean metadata using module-level helper
                metadata = {
                    "person_id": clean_metadata_value(person_dict["id"]),
                    "name": clean_metadata_value(person_dict.get("name")),
                    "professions": clean_metadata_value(person_dict.get("professions")),
                }
                # Remove None values
                metadata = {k: v for k, v in metadata.items() if v is not None}

                ids.append(person_dict["id"])
                documents.append(summary)
                metadatas.append(metadata)

            # Generate embeddings and add to collection
            embeddings = self.embeddings.embed_documents(documents)

            collection.add(
                ids=ids,
                documents=documents,
                embeddings=embeddings,
                metadatas=metadatas,
            )

            logger.info(f"Ingested persons {i + 1} to {min(i + batch_size, total)}")

    def get_stats(self) -> dict:
        """Get statistics about the ingested vectors."""
        movie_count = self.collection.count()

        try:
            person_collection = self.chroma_client.get_collection("person_bios")
            person_count = person_collection.count()
        except Exception:
            person_count = 0

        return {
            "movie_embeddings": movie_count,
            "person_embeddings": person_count,
        }
