import boto3
from botocore.exceptions import NoCredentialsError, PartialCredentialsError

def test_connection():
    # 1. Initialize the resource
    # Make sure your 'region_name' matches your AWS console (e.g., 'us-west-2')
    db = boto3.resource('dynamodb', region_name='us-west-2')
    table = db.Table('BarberBookings')

    print("--- Starting AWS Connection Test ---")

    try:
        # 2. Try to 'Put' a test item
        print("Attempting to write test data...")
        table.put_item(
            Item={
                'barber_id': 'test_barber_001',
                'appointment_time': '2026-01-01T10:00:00',
                'customer_name': 'Test User',
                'status': 'testing'
            }
        )
        print("✅ Success: Data written to DynamoDB!")

        # 3. Try to 'Get' that item back
        print("Attempting to read test data back...")
        response = table.get_item(
            Key={
                'barber_id': 'test_barber_001',
                'appointment_time': '2026-01-01T10:00:00'
            }
        )
        
        if 'Item' in response:
            print(f"✅ Success: Retrieved '{response['Item']['customer_name']}' from the table!")
        else:
            print("❌ Error: Could not find the test item.")

    except (NoCredentialsError, PartialCredentialsError):
        print("❌ Error: AWS Credentials not found. Did you run 'aws configure'?")
    except Exception as e:
        print(f"❌ An unexpected error occurred: {e}")

if __name__ == "__main__":
    test_connection()