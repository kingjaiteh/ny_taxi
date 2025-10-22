"""Tests for the NYC Yellow Taxi data ingestion script."""
import os
import tempfile
from pathlib import Path
import pytest
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from sqlalchemy import create_engine, text

# Import the main script
from ingest_taxi_data import load_data

@pytest.fixture
def sample_parquet():
    """Create a small sample Parquet file for testing."""
    # Create sample data
    data = {
        'VendorID': [1, 2, 1],
        'tpep_pickup_datetime': pd.date_range('2021-01-01', periods=3),
        'tpep_dropoff_datetime': pd.date_range('2021-01-01 00:30:00', periods=3),
        'passenger_count': [1, 2, 3],
        'trip_distance': [2.5, 3.0, 1.5],
        'fare_amount': [10.0, 15.0, 8.0]
    }
    df = pd.DataFrame(data)
    
    # Save to temporary parquet file
    with tempfile.NamedTemporaryFile(suffix='.parquet', delete=False) as f:
        df.to_parquet(f.name)
        return Path(f.name)

@pytest.fixture
def test_db():
    """Create a temporary SQLite database for testing."""
    db_path = tempfile.mktemp(suffix='.db')
    engine = create_engine(f'sqlite:///{db_path}')
    yield engine
    os.unlink(db_path)

def test_load_data(sample_parquet, test_db):
    """Test loading data from Parquet to SQLite."""
    # Create args namespace
    class Args:
        parquet_path = str(sample_parquet)
        table = 'test_taxi'
        grantee = 'test_user'
        db_user = 'test'
        db_pass = 'test'
        db_host = 'localhost'
        db_port = '5432'
        db_name = 'test'
        chunk_size = 1000
        dry_run = False
    
    args = Args()
    
    # Load data
    load_data(args)
    
    # Verify data was loaded correctly
    with test_db.connect() as conn:
        result = conn.execute(text('SELECT COUNT(*) FROM test_taxi')).scalar()
        assert result == 3  # Number of test rows
        
        # Check schema
        df = pd.read_sql('SELECT * FROM test_taxi LIMIT 1', conn)
        expected_columns = {
            'VendorID', 'tpep_pickup_datetime', 'tpep_dropoff_datetime',
            'passenger_count', 'trip_distance', 'fare_amount'
        }
        assert set(df.columns) == expected_columns

def test_dry_run(sample_parquet, capsys):
    """Test dry run mode prints schema without loading data."""
    class Args:
        parquet_path = str(sample_parquet)
        table = 'test_taxi'
        grantee = 'test_user'
        db_user = 'test'
        db_pass = 'test'
        db_host = 'localhost'
        db_port = '5432'
        db_name = 'test'
        chunk_size = 1000
        dry_run = True
    
    args = Args()
    
    # Run in dry-run mode
    load_data(args)
    
    # Check output contains schema
    captured = capsys.readouterr()
    assert 'Parquet Schema' in captured.out
    assert 'VendorID' in captured.out