"""IMDB TSV file parser and loader."""

import gzip
import logging
from pathlib import Path
from typing import Iterator

import pandas as pd

logger = logging.getLogger(__name__)


class IMDBLoader:
    """Load and parse IMDB TSV files."""

    def __init__(self, data_dir: str = "./data/raw"):
        self.data_dir = Path(data_dir)

    def load_titles(
        self,
        min_votes: int = 100,
        title_types: list[str] | None = None,
    ) -> pd.DataFrame:
        """Load title.basics.tsv with optional filtering.

        Args:
            min_votes: Minimum number of votes to include
            title_types: Filter by title types (movie, tvSeries, etc.)

        Returns:
            DataFrame with title information
        """
        if title_types is None:
            title_types = ["movie", "tvMovie", "tvSeries", "tvMiniSeries"]

        logger.info("Loading title.basics.tsv.gz...")

        # Load titles
        titles_path = self.data_dir / "title.basics.tsv.gz"
        titles_df = pd.read_csv(
            titles_path,
            sep="\t",
            dtype={
                "tconst": str,
                "titleType": str,
                "primaryTitle": str,
                "originalTitle": str,
                "isAdult": str,
                "startYear": str,
                "endYear": str,
                "runtimeMinutes": str,
                "genres": str,
            },
            na_values=["\\N"],
            low_memory=False,
        )

        logger.info(f"Loaded {len(titles_df)} titles")

        # Filter by title type
        titles_df = titles_df[titles_df["titleType"].isin(title_types)]
        logger.info(f"After type filter: {len(titles_df)} titles")

        # Load ratings
        ratings_path = self.data_dir / "title.ratings.tsv.gz"
        ratings_df = pd.read_csv(
            ratings_path,
            sep="\t",
            dtype={"tconst": str, "averageRating": float, "numVotes": int},
        )

        # Merge with ratings
        titles_df = titles_df.merge(ratings_df, on="tconst", how="inner")
        logger.info(f"After ratings merge: {len(titles_df)} titles")

        # Filter by minimum votes
        titles_df = titles_df[titles_df["numVotes"] >= min_votes]
        logger.info(f"After vote filter (>={min_votes}): {len(titles_df)} titles")

        # Clean up data types
        titles_df["startYear"] = pd.to_numeric(titles_df["startYear"], errors="coerce")
        titles_df["runtimeMinutes"] = pd.to_numeric(
            titles_df["runtimeMinutes"], errors="coerce"
        )

        # Rename columns for clarity
        titles_df = titles_df.rename(
            columns={
                "tconst": "id",
                "primaryTitle": "title",
                "startYear": "year",
                "runtimeMinutes": "runtime",
                "averageRating": "rating",
                "numVotes": "votes",
                "titleType": "type",
            }
        )

        return titles_df[
            ["id", "title", "originalTitle", "year", "runtime", "rating", "votes", "type", "genres"]
        ]

    def load_persons(self, title_ids: set[str] | None = None) -> pd.DataFrame:
        """Load name.basics.tsv, optionally filtered by titles.

        Args:
            title_ids: If provided, only load persons who worked on these titles

        Returns:
            DataFrame with person information
        """
        persons_path = self.data_dir / "name.basics.tsv.gz"

        # If filtering by titles, get relevant person IDs FIRST to avoid loading 15M rows
        relevant_person_ids: set[str] | None = None
        if title_ids:
            logger.info("Loading principals to identify relevant persons...")
            principals_path = self.data_dir / "title.principals.tsv.gz"

            # Read principals in chunks to get relevant person IDs
            relevant_person_ids = set()
            for chunk in pd.read_csv(
                principals_path,
                sep="\t",
                usecols=["tconst", "nconst"],
                dtype={"tconst": str, "nconst": str},
                chunksize=500000,
            ):
                filtered = chunk[chunk["tconst"].isin(title_ids)]
                relevant_person_ids.update(filtered["nconst"].unique())

            logger.info(f"Found {len(relevant_person_ids)} relevant person IDs")

        # Now read persons file in chunks, filtering as we go
        logger.info("Loading name.basics.tsv.gz in chunks...")
        chunks = []
        total_read = 0

        for chunk in pd.read_csv(
            persons_path,
            sep="\t",
            dtype={
                "nconst": str,
                "primaryName": str,
                "birthYear": str,
                "deathYear": str,
                "primaryProfession": str,
                "knownForTitles": str,
            },
            na_values=["\\N"],
            chunksize=500000,
        ):
            total_read += len(chunk)

            if relevant_person_ids is not None:
                chunk = chunk[chunk["nconst"].isin(relevant_person_ids)]

            if len(chunk) > 0:
                chunks.append(chunk)

            # Log progress every 5M rows
            if total_read % 5000000 == 0:
                logger.info(f"  Processed {total_read:,} rows...")

        persons_df = pd.concat(chunks, ignore_index=True) if chunks else pd.DataFrame()
        logger.info(f"Loaded {len(persons_df)} persons (from {total_read:,} total)")

        # Clean up data types
        persons_df["birthYear"] = pd.to_numeric(persons_df["birthYear"], errors="coerce")
        persons_df["deathYear"] = pd.to_numeric(persons_df["deathYear"], errors="coerce")

        # Rename columns
        persons_df = persons_df.rename(
            columns={
                "nconst": "id",
                "primaryName": "name",
                "primaryProfession": "professions",
                "knownForTitles": "known_for",
            }
        )

        return persons_df[["id", "name", "birthYear", "deathYear", "professions"]]

    def load_principals(self, title_ids: set[str] | None = None) -> pd.DataFrame:
        """Load title.principals.tsv (cast/crew relationships).

        Args:
            title_ids: If provided, only load principals for these titles

        Returns:
            DataFrame with principal (cast/crew) information
        """
        logger.info("Loading title.principals.tsv.gz in chunks...")

        principals_path = self.data_dir / "title.principals.tsv.gz"
        chunks = []
        total_read = 0

        for chunk in pd.read_csv(
            principals_path,
            sep="\t",
            dtype={
                "tconst": str,
                "ordering": int,
                "nconst": str,
                "category": str,
                "job": str,
                "characters": str,
            },
            na_values=["\\N"],
            chunksize=500000,
        ):
            total_read += len(chunk)

            if title_ids:
                chunk = chunk[chunk["tconst"].isin(title_ids)]

            if len(chunk) > 0:
                chunks.append(chunk)

            if total_read % 5000000 == 0:
                logger.info(f"  Processed {total_read:,} rows...")

        principals_df = pd.concat(chunks, ignore_index=True) if chunks else pd.DataFrame()
        logger.info(f"Loaded {len(principals_df)} principals (from {total_read:,} total)")

        # Rename columns
        principals_df = principals_df.rename(
            columns={
                "tconst": "title_id",
                "nconst": "person_id",
            }
        )

        return principals_df

    def get_genres(self, titles_df: pd.DataFrame) -> set[str]:
        """Extract unique genres from titles DataFrame."""
        all_genres = set()
        for genres in titles_df["genres"].dropna():
            for genre in genres.split(","):
                all_genres.add(genre.strip())
        all_genres.discard("")
        return all_genres

    def iter_chunks(
        self,
        df: pd.DataFrame,
        chunk_size: int = 10000,
    ) -> Iterator[pd.DataFrame]:
        """Iterate over DataFrame in chunks."""
        for i in range(0, len(df), chunk_size):
            yield df.iloc[i : i + chunk_size]
