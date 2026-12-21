
# NYC Yellow Taxi Data Dictionary

## 1. Overview

DataPulse uses NYC Yellow Taxi Trip Records to demonstrate automated data quality monitoring.

Each row represents one taxi trip. The dataset contains information about pickup and drop-off times, locations, passenger counts, distances, fares and payment methods.

Source: NYC Taxi and Limousine Commission (TLC).
Official documentation: https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page

## 2. Column Definitions

### VendorID
Identifies the technology provider that supplied the trip record.

### tpep_pickup_datetime
Date and time when the taxi meter was engaged.

### tpep_dropoff_datetime
Date and time when the taxi meter was disengaged.

### passenger_count
Number of passengers in the vehicle.

### trip_distance
Trip distance in miles, as reported by the taximeter.

### RatecodeID
Identifies the rate code applied to the trip.

### store_and_fwd_flag
Indicates whether the trip record was temporarily stored in vehicle memory before being sent to the provider.

### PULocationID
TLC Taxi Zone where the meter was engaged.

### DOLocationID
TLC Taxi Zone where the meter was disengaged.

### payment_type
Numeric code indicating how the passenger paid.

### fare_amount
Time-and-distance fare calculated by the meter.

### extra
Miscellaneous extras and surcharges.

### mta_tax
Tax automatically triggered based on the metered rate.

### tip_amount
Credit card tip amount. Cash tips are not included.

### tolls_amount
Total tolls paid during the trip.

### improvement_surcharge
Improvement surcharge assessed on the trip.

### total_amount
Total amount charged to the passenger, excluding cash tips.

### congestion_surcharge
Amount collected for the congestion surcharge.

### Airport_fee
Airport fee applicable to pickups at LaGuardia and JFK airports.

### cbd_congestion_fee
Per-trip charge associated with the Congestion Relief Zone, introduced in January 2025.

## 3. Important Data Quality Considerations

DataPulse checks the following conditions:

1. Pickup and drop-off timestamps must not be missing.
2. Drop-off time must be equal to or later than pickup time.
3. Fare amount must not be negative.
4. Trip distance must not be negative.
5. Important financial and timestamp fields should not be missing.
6. Duplicate trip records should be identified.
7. Dataset schema changes should be detected.

## 4. Data Quality Context

Incorrect timestamps can affect trip duration calculations.

Negative fares can affect revenue reporting.

Negative distances can affect distance-based analytics.

Missing pickup or drop-off information can make trip records incomplete.

Duplicate records can inflate trip counts and revenue calculations.

## 5. Important Note

NYC TLC states that trip records are collected and submitted by technology providers. TLC does not guarantee the accuracy of the submitted records.

DataPulse therefore performs independent data quality checks before the records are used for analytics.

## 6. Source

NYC Taxi and Limousine Commission:
https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page

Yellow Taxi Trip Records Data Dictionary:
https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_yellow.pdf
