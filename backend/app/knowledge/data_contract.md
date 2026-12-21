
# DataPulse Data Contract

## 1. Purpose

This data contract defines the expected structure, format and quality requirements for NYC Yellow Taxi trip data processed by DataPulse.

It helps ensure that incoming datasets follow consistent standards before they are used for analytics.

## 2. Dataset Information

Dataset Name: NYC Yellow Taxi Trip Records

Provider: NYC Taxi and Limousine Commission (TLC)

Format: Apache Parquet

Expected Frequency: Monthly

Processing Architecture:
- Bronze: Raw ingested data.
- Silver: Cleaned and standardized data.
- Gold: Quality reports and monitoring results.

## 3. Required Columns

The following columns are expected in the dataset:

| Column | Expected Type | Requirement |
|---|---|---|
| VendorID | Integer | Optional |
| tpep_pickup_datetime | Timestamp | Required |
| tpep_dropoff_datetime | Timestamp | Required |
| passenger_count | Numeric | Optional |
| trip_distance | Numeric | Required |
| RatecodeID | Integer | Optional |
| store_and_fwd_flag | String | Optional |
| PULocationID | Integer | Optional |
| DOLocationID | Integer | Optional |
| payment_type | Integer | Optional |
| fare_amount | Numeric | Required |
| extra | Numeric | Optional |
| mta_tax | Numeric | Optional |
| tip_amount | Numeric | Optional |
| tolls_amount | Numeric | Optional |
| improvement_surcharge | Numeric | Optional |
| total_amount | Numeric | Optional |
| congestion_surcharge | Numeric | Optional |
| Airport_fee | Numeric | Optional |
| cbd_congestion_fee | Numeric | Optional |

## 4. Data Validation Requirements

### Completeness
Required columns must not contain missing values:
- tpep_pickup_datetime
- tpep_dropoff_datetime
- trip_distance
- fare_amount

### Validity
- Fare amounts must be greater than or equal to zero.
- Trip distances must be greater than or equal to zero.
- Pickup timestamps must not be later than drop-off timestamps.

### Uniqueness
Duplicate trip records must be identified and reported.

### Schema Consistency
Incoming datasets must contain the expected columns and compatible data types.

Unexpected schema changes must be reported.

### Freshness
Monthly data should be ingested and checked according to the expected monthly delivery schedule.

### Volume Monitoring
Monthly record counts should be compared with previous months.

A change greater than 30% should trigger an investigation.

## 5. Data Handling

Raw data must be preserved in the Bronze layer.

Cleaned records should be stored in the Silver layer.

Quality metrics and validation results should be stored in the Gold layer.

Invalid records should be identified and reported so that they can be investigated.

## 6. Incident Management

When contract requirements are violated:
1. DataPulse records the failed validation.
2. The system creates or drafts an incident.
3. The issue is investigated.
4. A recommendation is generated.
5. An authorized human reviews and approves or rejects the recommendation.

No consequential quarantine decision should happen automatically without human approval.

## 7. Contract Ownership

Data Provider: NYC Taxi and Limousine Commission.

Monitoring Platform: DataPulse.

Purpose: Maintain reliable, consistent and trustworthy taxi trip data for analytics.
