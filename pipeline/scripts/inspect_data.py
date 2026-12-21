
import duckdb
import pyarrow.parquet as pq

FILE_PATH = "pipeline/data/bronze/yellow_tripdata_2025-01.parquet"

parquet_file = pq.ParquetFile(FILE_PATH)

print("\n========== DATASET OVERVIEW ==========")
print("Number of rows:", parquet_file.metadata.num_rows)
print("Number of columns:", parquet_file.metadata.num_columns)
print("Number of row groups:", parquet_file.metadata.num_row_groups)

print("\n========== COLUMN NAMES ==========")
print(parquet_file.schema.names)

connection = duckdb.connect()

print("\n========== SAMPLE RECORDS ==========")
rows = connection.execute(
    f"SELECT * FROM read_parquet('{FILE_PATH}') LIMIT 5"
).fetchall()

for row in rows:
    print(row)

print("\n========== COLUMN DATA TYPES ==========")
columns = connection.execute(
    f"DESCRIBE SELECT * FROM read_parquet('{FILE_PATH}')"
).fetchall()

for column in columns:
    print(column)
