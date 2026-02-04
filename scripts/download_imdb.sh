#!/bin/bash
# Download IMDB datasets

set -e

DATA_DIR="${1:-./data/raw}"
mkdir -p "$DATA_DIR"

echo "Downloading IMDB datasets to $DATA_DIR..."

BASE_URL="https://datasets.imdbws.com"

# Required files for our graph
FILES=(
    "name.basics.tsv.gz"
    "title.basics.tsv.gz"
    "title.principals.tsv.gz"
    "title.ratings.tsv.gz"
)

for file in "${FILES[@]}"; do
    if [ -f "$DATA_DIR/$file" ]; then
        echo "✓ $file already exists, skipping..."
    else
        echo "Downloading $file..."
        curl -L -o "$DATA_DIR/$file" "$BASE_URL/$file"
        echo "✓ Downloaded $file"
    fi
done

echo ""
echo "Download complete! Files in $DATA_DIR:"
ls -lh "$DATA_DIR"

echo ""
echo "Next steps:"
echo "1. Run the data pipeline: python scripts/run_ingestion.py"
