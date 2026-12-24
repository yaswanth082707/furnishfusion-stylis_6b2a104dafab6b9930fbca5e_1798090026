"""Task 3: Create and seed DynamoDB tables for FurnishFusion."""
import os, boto3
from botocore.exceptions import ClientError

REGION = os.getenv("AWS_REGION", "ap-south-1")
ddb = boto3.client("dynamodb", region_name=REGION)

TABLES = {
    "FurnishFusionUsers": "user_id",
    "FurnishFusionProducts": "product_id",
    "FurnishFusionOrders": "order_id",
    "FurnishFusionCustomers": "customer_id",
}

def create_table(table_name, key_name):
    try:
        ddb.describe_table(TableName=table_name)
        print(f"{table_name}: already exists")
        return
    except ddb.exceptions.ResourceNotFoundException:
        pass
    ddb.create_table(
        TableName=table_name,
        AttributeDefinitions=[{"AttributeName": key_name, "AttributeType": "S"}],
        KeySchema=[{"AttributeName": key_name, "KeyType": "HASH"}],
        BillingMode="PAY_PER_REQUEST"
    )
    ddb.get_waiter("table_exists").wait(TableName=table_name)
    print(f"{table_name}: created")

def seed_products():
    table = boto3.resource("dynamodb", region_name=REGION).Table("FurnishFusionProducts")
    products = [
        {"product_id":"P101","name":"Modern Sofa","category":"Living Room","price":24999,"description":"Comfortable modern sofa"},
        {"product_id":"P102","name":"Queen Bed","category":"Bedroom","price":31999,"description":"Elegant queen bed"},
        {"product_id":"P103","name":"Dining Table","category":"Dining","price":18999,"description":"Four-seater dining table"}
    ]
    for product in products:
        table.put_item(Item=product)
    print("Demo products inserted")

if __name__ == "__main__":
    for name, key in TABLES.items():
        create_table(name, key)
    seed_products()
