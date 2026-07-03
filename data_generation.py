# Importing Libraries
import argparse
import random
import csv
import io
import boto3
from datetime import datetime, timedelta

# MinIO Connection Configuration (Local Cloud)
MINIO_URL = "http://host.docker.internal:9000"
ACCESS_KEY = "minioadmin"
SECRET_KEY = "minioadmin"
BUCKET_NAME = "egy-shipping"


# Define targeted Egyptian governorates with biological business weights
govs = ["Cairo", "Giza", "Alexandria", "Tanta", "Asyut", "Luxor"]
gov_weights = [0.45, 0.25, 0.15, 0.08, 0.05, 0.02]

# Fixed shipping fees structure based on distance from central hubs
shipping_fees = {"Cairo": 45, "Giza": 45, "Alexandria": 60, "Tanta": 55, "Asyut": 85, "Luxor": 95}

# Define Clients with biological business weights
clients = ["Amazon EG", "Jumia", "B.TECH", "Local_Boutique"]
client_weights = [0.50, 0.30, 0.15, 0.05]

# Drivers list with skewed performance weights
drivers = [f"DRV_{i}" for i in range(101, 126)]
driver_weights = random_numbers_list = [0.06, 0.01, 0.08, 0.01, 0.04, 0.07, 0.03, 0.05, 0.01, 0.09, 0.04, 0.01, 0.07, 0.05, 0.02, 0.08, 0.01, 0.05, 0.03, 0.01, 0.07, 0.02, 0.04, 0.03, 0.02]


# Define function to generate the fake data
def generate_daily_data(target_date_str, num_orders=random.randint(100,400)):
    """Generator function to simulate realistic delivery data for a single specific day."""

    target_date = datetime.strptime(target_date_str, "%Y-%m-%d") # Convert string to date
    for i in range(num_orders):
        order_id = f"ORD_{target_date.strftime('%Y-%m-%d')}_{1000+i}" # Generate a unique order ID
        client = random.choices(clients, weights=client_weights, k=1)[0]
        gov = random.choices(govs, weights=gov_weights, k=1)[0]
        driver = random.choices(drivers, weights=driver_weights, k=1)[0]
        fee = shipping_fees[gov]
        order_time = target_date + timedelta(hours=random.randint(0, 23), minutes=random.randint(0, 59), seconds=random.randint(0, 59)) # Generate random order time
        pickup_time = order_time + timedelta(hours=random.randint(2, 6))

        # Business Logic: Upper Egypt (Asyut/Luxor) has higher failure/return rates due to logistics gaps
        if gov in ["Asyut", "Luxor"]:
            status = random.choices(["Delivered", "Returned", "Canceled"], weights=[50, 40, 10], k=1)[0]
        else:
            status = random.choices(["Delivered", "Returned", "Canceled"], weights=[85, 10, 5], k=1)[0]
        
        # Delivery or Return processing duration logic based on destination geography
        if status == "Delivered":
            delivery_time = pickup_time + timedelta(hours=random.randint(6, 24))
            if gov in ["Asyut", "Luxor"]:
                delivery_time += timedelta(hours=random.randint(24, 48))
        elif status == "Returned":
            delivery_time = pickup_time + timedelta(hours=random.randint(24, 72))
        else:
            delivery_time = None
        
        cod_amount = random.randint(150, 5000)

        yield [
            order_id,
            client,
            gov,
            order_time,
            pickup_time,
            delivery_time if delivery_time else "",
            driver,
            status,
            fee,
            cod_amount
        ]

if __name__ == "__main__":
    # Setup Argument Parser to allow Airflow to pass the execution date dynamically via CLI
    parser = argparse.ArgumentParser(
        description="Generate skewed batch shipping data for a specific date."
    )
    parser.add_argument(
        "--date",
        type=str,
        required=True,
        help="Target date in YYYY-MM-DD format",
    )
    args = parser.parse_args()

    # Dynamic filename routing based on the operational date execution context
    filename = f"shipping_data_{args.date}.csv"

    # Open an In-Memory text stream instead of writing to local disk
    csv_buffer = io.StringIO()
    writer = csv.writer(csv_buffer)
    
    # Write Schema Headers
    writer.writerow([
        "order_id", "client_name", "customer_governorate", "order_date", 
        "pickup_date", "delivery_date", "driver_id", "order_status", 
        "shipping_fees", "cod_amount"
    ])

    # Consume the generator and stream rows directly into RAM buffer
    for row in generate_daily_data(args.date):
        writer.writerow(row)

    # Initialize boto3 S3 client targeted at our local MinIO container
    s3_client = boto3.client(
        "s3",
        endpoint_url=MINIO_URL,
        aws_access_key_id=ACCESS_KEY,
        aws_secret_access_key=SECRET_KEY
    )

    # Upload the full string value from RAM straight into the cloud bucket
    s3_client.put_object(
        Bucket=BUCKET_NAME,
        Key=filename,
        Body=csv_buffer.getvalue(),
        ContentType="text/csv"
    )

    print(f"✅ Success! In-memory data streamed directly to MinIO as: {filename}")