"""
NYC Yellow Taxi Data Ingestion Script
Loads Parquet data into PostgreSQL with chunked processing and progress tracking.
"""
import os
import sys
import argparse
from pathlib import Path
from datetime import datetime
import logging

import pandas as pd
import pyarrow.parquet as pq
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
from tqdm import tqdm

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def get_db_url(args):
    """Create database URL from arguments or environment variables."""
    return (
        f"postgresql+psycopg2://{args.db_user}:{args.db_pass}"
        f"@{args.db_host}:{args.db_port}/{args.db_name}"
    )

def validate_parquet(parquet_path):
    """Validate Parquet file exists and is readable."""
    p = Path(parquet_path)
    if not p.exists():
        raise FileNotFoundError(f"Parquet file not found: {p}")
    
    try:
        pf = pq.ParquetFile(p)
        return pf
    except Exception as e:
        raise ValueError(f"Invalid Parquet file: {e}")

def ensure_role_exists(engine, role_name):
    """Create role if it doesn't exist."""
    with engine.connect() as conn:
        # Check if role exists
        result = conn.execute(text(
            "SELECT 1 FROM pg_roles WHERE rolname = :role"
        ), {"role": role_name})
        exists = result.scalar() is not None
        
        if not exists:
            logger.info(f"Creating role: {role_name}")
            conn.execute(text(f"CREATE ROLE {role_name}"))
            conn.commit()

def load_data(args):
    """Load Parquet data into PostgreSQL with chunked processing."""
    logger.info(f"Loading data from {args.parquet_path} into table {args.table}")
    
    # Validate Parquet
    pf = validate_parquet(args.parquet_path)
    total_rows = pf.metadata.num_rows
    logger.info(f"Found {total_rows:,} rows in Parquet file")
    
    if args.dry_run:
        logger.info("Dry run - schema preview:")
        print("\nParquet Schema:")
        print(pf.schema_arrow)
        return
    
    # Create database connection
    engine = create_engine(get_db_url(args))
    
    try:
        # Ensure role exists
        ensure_role_exists(engine, args.grantee)
        
        # Create table (if needed) using first row group
        logger.info(f"Creating table {args.table} if not exists")
        first_chunk = next(pf.iter_batches()).to_pandas()
        first_chunk.head(0).to_sql(
            args.table,
            con=engine,
            if_exists="replace",
            index=False
        )
        
        # Process row groups 
        rows_inserted = 0
        with tqdm(total=total_rows, desc="Loading data") as pbar:
            for batch in pf.iter_batches():
                df = batch.to_pandas()
                rows = len(df)
                
                df.to_sql(
                    args.table,
                    con=engine,
                    if_exists="append",
                    index=False,
                    method="multi",
                    chunksize=args.chunk_size
                )
                
                rows_inserted += rows
                pbar.update(rows)
        
        # Grant access
        with engine.connect() as conn:
            conn.execute(text(f"GRANT SELECT ON TABLE {args.table} TO {args.grantee}"))
            conn.commit()
        
        # Verify row count
        with engine.connect() as conn:
            db_count = conn.execute(text(
                f"SELECT COUNT(*) FROM {args.table}"
            )).scalar()
        
        logger.info(
            f"Loaded {rows_inserted:,} rows into '{args.table}' "
            f"and granted SELECT to '{args.grantee}'"
        )
        logger.info(f"Database row count: {db_count:,}")
        
        if db_count != total_rows:
            logger.warning(
                f"Row count mismatch! Expected {total_rows:,} but found {db_count:,}"
            )
    
    except Exception as e:
        logger.error(f"Error loading data: {e}")
        raise

def main():
    """Main entry point with argument parsing."""
    # Load environment variables
    load_dotenv()
    
    parser = argparse.ArgumentParser(
        description="Load Parquet data into PostgreSQL with chunked processing."
    )
    
    parser.add_argument(
        "parquet_path",
        help="Path to the Parquet file"
    )
    parser.add_argument(
        "--table",
        default=os.getenv("DEFAULT_TABLE_NAME", "yellow_taxi_data"),
        help="Target table name"
    )
    parser.add_argument(
        "--grantee",
        default=os.getenv("DEFAULT_GRANTEE", "ny_taxi_user"),
        help="Role to grant SELECT access to"
    )
    
    # Database connection args (env vars as defaults)
    parser.add_argument(
        "--db_user",
        default=os.getenv("POSTGRES_USER", "root"),
        help="Database user"
    )
    parser.add_argument(
        "--db_pass",
        default=os.getenv("POSTGRES_PASSWORD", "root"),
        help="Database password"
    )
    parser.add_argument(
        "--db_host",
        default=os.getenv("POSTGRES_HOST", "localhost"),
        help="Database host"
    )
    parser.add_argument(
        "--db_port",
        default=os.getenv("POSTGRES_PORT", "5432"),
        help="Database port"
    )
    parser.add_argument(
        "--db_name",
        default=os.getenv("POSTGRES_DB", "ny_taxi"),
        help="Database name"
    )
    
    # Processing options
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=int(os.getenv("DEFAULT_CHUNK_SIZE", "10000")),
        help="Rows per chunk for SQL insertion"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview schema without loading data"
    )
    
    args = parser.parse_args()
    load_data(args)

if __name__ == "__main__":
    main()
