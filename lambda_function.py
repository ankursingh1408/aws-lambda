import boto3
from PIL import Image
import io

# AWS clients
s3 = boto3.client('s3')
sns = boto3.client('sns')

# Buckets
DEST_BUCKET = "image-resize-result45"
BACKUP_BUCKET = "image-resize-backup45"

# ✅ SNS TOPIC ARN (ONLY TOPIC ARN, no subscription id)
SNS_TOPIC_ARN = "arn:aws:sns:ap-south-1:077657726828:image-resize-notification2"

def lambda_handler(event, context):
    # Get bucket & object key from S3 event
    bucket = event['Records'][0]['s3']['bucket']['name']
    key = event['Records'][0]['s3']['object']['key']

    # Read image from S3
    response = s3.get_object(Bucket=bucket, Key=key)
    image_bytes = response['Body'].read()
    content_type = response.get("ContentType", "image/jpeg")

    # Backup original image
    s3.put_object(
        Bucket=BACKUP_BUCKET,
        Key=key,
        Body=image_bytes,
        ContentType=content_type
    )

    # Open & resize image
    img = Image.open(io.BytesIO(image_bytes))
    img = img.resize((300, 300))

    buffer = io.BytesIO()

    # Safe format handling
    if content_type == "image/png":
        img.save(buffer, format="PNG")
    else:
        img.save(buffer, format="JPEG")

    buffer.seek(0)

    # Upload resized image
    s3.put_object(
        Bucket=DEST_BUCKET,
        Key=key,
        Body=buffer,
        ContentType=content_type
    )

    # Send SNS notification
    sns.publish(
        TopicArn=SNS_TOPIC_ARN,
        Subject="Image Resized",
        Message=f"Image {key} resized successfully"
    )

    return {
        "status": "success",
        "file": key
    }
