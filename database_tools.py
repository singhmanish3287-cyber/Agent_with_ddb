import boto3
from langchain_core.tools import tool
from boto3.dynamodb.conditions import Key
import datetime

# Initialize DynamoDB
dynamodb = boto3.resource('dynamodb', region_name='us-west-2')
table = dynamodb.Table('BarberBookings')

@tool
def book_appointment_prod(appointment_time: str, customer_name: str, barber_id: str = "Marco") -> str:
    """
    Checks if a slot is available and books it. 
    appointment_time must be in ISO format (e.g., '2026-11-07T11:00:00').
    """
    
    # 1. CHECK: Is this slot already taken?
    response = table.query(
        KeyConditionExpression=Key('barber_id').eq(barber_id) & 
                               Key('appointment_time').eq(appointment_time)
    )
    
    if response.get('Items'):
        return f"Sorry, {barber_id} is already booked at {appointment_time}. Please pick another time."

    # 2. WRITE: If free, save the booking
    table.put_item(Item={
        'barber_id': barber_id,
        'appointment_time': appointment_time,
        'customer_name': customer_name,
        'status': 'confirmed',
        'created_at': str(datetime.datetime.now())
    })
    
    return f"Confirmed! {customer_name} is booked with {barber_id} at {appointment_time}."