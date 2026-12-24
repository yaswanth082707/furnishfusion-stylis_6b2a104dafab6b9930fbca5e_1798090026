import boto3
import json
import time
import os

# AWS Configuration
REGION = "ap-south-1"
ROLE_NAME = "FurnishFusionEC2Role"
PROFILE_NAME = "FurnishFusionEC2Profile"

iam = boto3.client("iam", region_name=REGION)
ec2 = boto3.client("ec2", region_name=REGION)
sts = boto3.client("sts", region_name=REGION)

# Replace these with your AWS resource details
SUBNET_ID = "subnet-xxxxxxxx"
SECURITY_GROUP_ID = "sg-xxxxxxxx"
AMI_ID = "ami-xxxxxxxx"
KEY_NAME = "your-key-pair"
BUCKET_NAME = "your-furnishfusion-bucket"

ACCOUNT_ID = sts.get_caller_identity()["Account"]


# Step 1: Create IAM Role
def create_iam_role():
    trust_policy = {
        "Version": "2012-10-17",
        "Statement": [{
            "Effect": "Allow",
            "Principal": {"Service": "ec2.amazonaws.com"},
            "Action": "sts:AssumeRole"
        }]
    }

    try:
        iam.create_role(
            RoleName=ROLE_NAME,
            AssumeRolePolicyDocument=json.dumps(trust_policy),
            Description="FurnishFusion EC2 application role"
        )
        print("IAM Role created successfully")

    except iam.exceptions.EntityAlreadyExistsException:
        print("IAM Role already exists")


# Step 2: Create Least Privilege Policy
def attach_policy():
    policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Action": [
                    "dynamodb:GetItem",
                    "dynamodb:PutItem",
                    "dynamodb:UpdateItem",
                    "dynamodb:Scan",
                    "dynamodb:Query"
                ],
                "Resource": [
                    f"arn:aws:dynamodb:{REGION}:{ACCOUNT_ID}:table/FurnishFusionProducts",
                    f"arn:aws:dynamodb:{REGION}:{ACCOUNT_ID}:table/FurnishFusionOrders",
                    f"arn:aws:dynamodb:{REGION}:{ACCOUNT_ID}:table/FurnishFusionUsers",
                    f"arn:aws:dynamodb:{REGION}:{ACCOUNT_ID}:table/FurnishFusionCustomers"
                ]
            },
            {
                "Effect": "Allow",
                "Action": ["s3:GetObject", "s3:PutObject"],
                "Resource": f"arn:aws:s3:::{BUCKET_NAME}/*"
            },
            {
                "Effect": "Allow",
                "Action": ["lambda:InvokeFunction"],
                "Resource": (
                    f"arn:aws:lambda:{REGION}:{ACCOUNT_ID}:"
                    "function:FurnishFusionOrderNotification"
                )
            }
        ]
    }

    iam.put_role_policy(
        RoleName=ROLE_NAME,
        PolicyName="FurnishFusionPolicy",
        PolicyDocument=json.dumps(policy)
    )

    print("IAM permissions attached successfully")


# Step 3: Create Instance Profile
def create_instance_profile():
    try:
        iam.create_instance_profile(
            InstanceProfileName=PROFILE_NAME
        )
        print("Instance Profile created")

    except iam.exceptions.EntityAlreadyExistsException:
        print("Instance Profile already exists")

    profile = iam.get_instance_profile(
        InstanceProfileName=PROFILE_NAME
    )["InstanceProfile"]

    roles = [r["RoleName"] for r in profile.get("Roles", [])]

    if ROLE_NAME not in roles:
        iam.add_role_to_instance_profile(
            InstanceProfileName=PROFILE_NAME,
            RoleName=ROLE_NAME
        )
        print("IAM Role added to Instance Profile")

    time.sleep(15)


# Step 4: Launch EC2 Instance
def launch_ec2_instance():
    response = ec2.run_instances(
        ImageId=AMI_ID,
        InstanceType="t3.micro",
        KeyName=KEY_NAME,
        MinCount=1,
        MaxCount=1,
        IamInstanceProfile={
            "Name": PROFILE_NAME
        },
        NetworkInterfaces=[{
            "DeviceIndex": 0,
            "SubnetId": SUBNET_ID,
            "Groups": [SECURITY_GROUP_ID],
            "AssociatePublicIpAddress": True
        }],
        TagSpecifications=[{
            "ResourceType": "instance",
            "Tags": [
                {
                    "Key": "Name",
                    "Value": "FurnishFusion-EC2"
                }
            ]
        }]
    )

    instance_id = response["Instances"][0]["InstanceId"]

    print("EC2 Instance launched successfully")
    print("Instance ID:", instance_id)


# Main Program
if __name__ == "__main__":

    create_iam_role()

    attach_policy()

    create_instance_profile()

    launch_ec2_instance()

    print("FurnishFusion AWS Deployment Completed!")