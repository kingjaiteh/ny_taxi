# NYC Yellow Taxi Data Pipeline

A data engineering project that loads NYC Yellow Taxi trip data into PostgreSQL for analysis.

## Overview

This project provides a data pipeline to:
- Load Yellow Taxi trip data from Parquet files into PostgreSQL
- Use Docker to run PostgreSQL and pgAdmin locally
- Enable analysis of taxi trip patterns, fares, and locations

## Quick Start

1. Clone the repository
2. Create `.env` file from `.env.example`
3. Start PostgreSQL and pgAdmin:
```bash
docker-compose up -d
```
4. Run the ingestion script:
```bash
# Install dependencies
pip install -r requirements.txt

# Load the data (uses default credentials from .env)
python ingest_taxi_data.py yellow_tripdata_2021-01.parquet
```
5. Access pgAdmin at http://localhost:8080 to query the data

## Project Structure

- `ingest_taxi_data.py` - Main script to load Parquet data into PostgreSQL
- `docker-compose.yaml` - Defines PostgreSQL and pgAdmin services
- `requirements.txt` - Python dependencies
- `example.ipynb` - Jupyter notebook with example queries and analysis
- `.env.example` - Template for database credentials
- `tests/` - Test files and sample data

## Data Description

The dataset contains NYC Yellow Taxi trip records for January 2021 with fields including:
- Pickup/dropoff timestamps
- Passenger count
- Trip distance
- Fare details (amount, tips, taxes, surcharges)
- Payment type
- Location IDs

## Development

### Requirements
- Python 3.8+
- Docker and Docker Compose
- Required Python packages in `requirements.txt`

### Running Tests
```bash
# Run unit tests
python -m pytest tests/

# Run ingestion test with sample data
python tests/test_ingest.py --sample-rows 1000
```

### Environment Variables
Copy `.env.example` to `.env` and adjust as needed:
```
POSTGRES_USER=root
POSTGRES_PASSWORD=root
POSTGRES_DB=ny_taxi
PGADMIN_DEFAULT_EMAIL=admin@admin.com
PGADMIN_DEFAULT_PASSWORD=root
```

## License

MIT License - See LICENSE file

## Example Queries

Here are some useful SQL queries to analyze the taxi data:

```sql
-- Trip statistics by hour
SELECT 
    EXTRACT(HOUR FROM tpep_pickup_datetime) as hour,
    COUNT(*) as trips,
    AVG(trip_distance) as avg_distance,
    AVG(total_amount) as avg_fare
FROM yellow_taxi_data
GROUP BY 1
ORDER BY 1;

-- Top 10 pickup locations by revenue
SELECT 
    PULocationID,
    COUNT(*) as trips,
    AVG(trip_distance) as avg_distance,
    SUM(total_amount) as total_revenue
FROM yellow_taxi_data
GROUP BY 1
ORDER BY total_revenue DESC
LIMIT 10;

-- Payment type distribution
SELECT 
    CASE payment_type
        WHEN 1 THEN 'Credit card'
        WHEN 2 THEN 'Cash'
        WHEN 3 THEN 'No charge'
        WHEN 4 THEN 'Dispute'
        WHEN 5 THEN 'Unknown'
        WHEN 6 THEN 'Voided trip'
    END as payment_type_desc,
    COUNT(*) as count,
    AVG(total_amount) as avg_amount
FROM yellow_taxi_data
GROUP BY 1
ORDER BY count DESC;
```

See `examples/analyze_taxi_data.ipynb` for more analysis examples and visualizations.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit changes
4. Push to the branch
5. Create a Pull Request