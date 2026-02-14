#!/usr/bin/env python
import argparse
import sys
import os
import subprocess
import boto3



def regenerate_bruteforce_tests():
    """Regenerate bruteforce_tests.py from boto3"""
    print("=" * 70)
    print("Regenerating bruteforce_tests.py from boto3...")
    print("=" * 70)
    print()
    
    # Get the path to generate_from_boto3.py
    script_dir = os.path.dirname(os.path.abspath(__file__))
    generator_path = os.path.join(script_dir, 'enumerate_iam', 'generate_from_boto3.py')
    
    if not os.path.exists(generator_path):
        print(f"Error: Generator not found at {generator_path}")
        sys.exit(1)
    
    # Run the generator
    try:
        result = subprocess.run(
            [sys.executable, generator_path],
            cwd=os.path.join(script_dir, 'enumerate_iam'),
            capture_output=True,
            text=True,
            check=True
        )
        
        # Print the output
        print(result.stdout)
        
        if result.stderr:
            print("Warnings:", result.stderr)
        
        print()
        print("=" * 70)
        print("✓ bruteforce_tests.py regenerated successfully")
        print("=" * 70)
        print()
        
    except subprocess.CalledProcessError as e:
        print(f"Error regenerating bruteforce_tests.py:")
        print(e.stdout)
        print(e.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description='Enumerate IAM permissions')

    # Profile-based authentication
    parser.add_argument('--profile', help='AWS profile name from ~/.aws/credentials')
    
    # Manual credential authentication
    parser.add_argument('--access-key', help='AWS access key')
    parser.add_argument('--secret-key', help='AWS secret key')
    parser.add_argument('--session-token', help='STS session token')
    
    # Common arguments
    parser.add_argument('--region', help='AWS region to send API requests to (overrides profile region)', default=None)
    parser.add_argument('--update', action='store_true', help='Regenerate bruteforce_tests.py from boto3 before enumeration')

    args = parser.parse_args()

    # Regenerate bruteforce_tests.py if --update is specified
    if args.update:
        regenerate_bruteforce_tests()

    # Validate authentication method
    if args.profile:
        # Using AWS profile
        if args.access_key or args.secret_key:
            print("Error: Cannot use --profile with --access-key or --secret-key")
            sys.exit(1)
        
        # Get credentials and region from profile
        try:
            session = boto3.Session(profile_name=args.profile)
            credentials = session.get_credentials()
            
            if credentials is None:
                print(f"Error: Could not find credentials for profile '{args.profile}'")
                sys.exit(1)
            
            access_key = credentials.access_key
            secret_key = credentials.secret_key
            session_token = credentials.token
            
            # Get region from profile if not explicitly provided
            if args.region is None:
                region = session.region_name
                if region is None:
                    print("Warning: No region configured in profile, using us-east-1")
                    region = 'us-east-1'
                else:
                    print(f"Using region from profile: {region}")
            else:
                region = args.region
                print(f"Using explicitly provided region: {region}")
            
        except Exception as e:
            print(f"Error loading profile '{args.profile}': {e}")
            sys.exit(1)
    else:
        # Using manual credentials
        if not args.access_key or not args.secret_key:
            print("Error: --access-key and --secret-key are required when not using --profile")
            sys.exit(1)
        
        access_key = args.access_key
        secret_key = args.secret_key
        session_token = args.session_token
        
        # Use provided region or default to us-east-1
        region = args.region if args.region else 'us-east-1'

    # Import enumerate_iam after potential regeneration
    from enumerate_iam.main import enumerate_iam

    enumerate_iam(access_key,
                  secret_key,
                  session_token,
                  region)


if __name__ == '__main__':
    main()
