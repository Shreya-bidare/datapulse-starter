
# DataPulse Quality Rules Guide

## 1. Purpose

DataPulse uses automated data quality rules to identify errors and inconsistencies in datasets before they are used for analytics.

Rules are defined in YAML and evaluated against incoming data.

Each rule has:
- A unique rule name.
- A validation condition.
- A severity level.
- A result indicating PASS or FAIL.
- A count of failed records.

## 2. Current Quality Rules

### Rule 1: null_pickup

Purpose: Checks whether pickup timestamps are missing.

Condition: tpep_pickup_datetime must not be NULL.

Severity: Critical.

Impact: Missing pickup timestamps make it difficult to determine when a trip started.

### Rule 2: null_dropoff

Purpose: Checks whether drop-off timestamps are missing.

Condition: tpep_dropoff_datetime must not be NULL.

Severity: Critical.

Impact: Missing drop-off timestamps prevent reliable trip duration calculations.

### Rule 3: null_fare

Purpose: Checks whether fare amounts are missing.

Condition: fare_amount must not be NULL.

Severity: High.

Impact: Missing fare values can affect revenue calculations and financial reports.

### Rule 4: null_distance

Purpose: Checks whether trip distances are missing.

Condition: trip_distance must not be NULL.

Severity: High.

Impact: Missing distances can affect trip analysis and distance-based reporting.

### Rule 5: negative_fares

Purpose: Detects negative fare amounts.

Condition: fare_amount must be greater than or equal to zero.

Severity: Critical.

Impact: Negative fares may indicate refunds, adjustments or invalid records. They should be investigated rather than automatically assumed to be errors.

### Rule 6: negative_distances

Purpose: Detects negative trip distances.

Condition: trip_distance must be greater than or equal to zero.

Severity: Critical.

Impact: Negative distances can distort transportation analytics.

### Rule 7: invalid_timestamps

Purpose: Checks chronological consistency between pickup and drop-off times.

Condition: tpep_dropoff_datetime must be greater than or equal to tpep_pickup_datetime.

Severity: Critical.

Impact: Incorrect timestamp ordering can produce invalid trip durations.

### Rule 8: duplicate_records

Purpose: Identifies duplicate trip records.

Condition: Records should be unique according to the configured uniqueness check.

Severity: High.

Impact: Duplicate records can inflate trip counts and revenue totals.

## 3. Rule Result Interpretation

PASS:
The dataset satisfies the configured validation condition.

FAIL:
One or more records violate the configured validation condition.

Failed Records:
The number of records that violate a rule.

Severity:
Indicates the potential business impact of a rule failure.

## 4. Severity Levels

Critical:
Issues that may significantly affect data reliability and should receive urgent investigation.

High:
Issues that can affect reporting or analysis and should be investigated.

Medium:
Issues that may affect specific use cases but have a lower overall impact.

Low:
Minor issues that should be monitored.

## 5. Quality Score

DataPulse currently calculates its quality score as:

Quality Score = (Number of Passed Rules / Total Number of Rules) × 100

Important:
This score represents the percentage of rules that passed. It is not the percentage of individual records that are valid.

## 6. Incident Handling

When a quality rule fails, DataPulse can create an incident for investigation.

An incident may include:
- The affected dataset and load.
- The failed quality rule.
- The number of affected records.
- The severity.
- An investigation and recommendation.

The system must support human approval before a dataset is quarantined or otherwise subjected to a consequential action.

## 7. Important Note

A failed rule identifies a condition requiring investigation. It does not automatically prove that every affected record is unusable.
