#!/usr/bin/env python3
"""
Generate bruteforce_tests.py directly from boto3

This script generates the BRUTEFORCE_TESTS dictionary by introspecting
boto3 directly, ensuring all services and methods actually exist.
"""
import boto3
import json
import botocore.loaders
import botocore.exceptions

OUTPUT_FILE = 'bruteforce_tests.py'
OUTPUT_FMT = 'BRUTEFORCE_TESTS = %s'

# Only include operations that start with these prefixes
SAFE_PREFIXES = ['list_', 'describe_', 'get_']

# Blacklist of operations that are problematic
BLACKLIST_OPERATIONS = {
    'get_paginator',
    'get_waiter',
    'can_paginate',
    'generate_presigned_url',
    'generate_presigned_post',
}


def get_service_operations(service_name):
    """Get all safe operations for a service that don't require parameters"""
    try:
        # Create a client for the service
        client = boto3.client(service_name, region_name='us-east-1')
        
        # Get the service model
        service_model = client._service_model
        
        operations = []
        
        # Iterate through all operations
        for operation_name in service_model.operation_names:
            # Convert to snake_case
            snake_case_name = to_snake_case(operation_name)
            
            # Skip if in blacklist
            if snake_case_name in BLACKLIST_OPERATIONS:
                continue
            
            # Check if it starts with a safe prefix
            if not any(snake_case_name.startswith(prefix) for prefix in SAFE_PREFIXES):
                continue
            
            # Get operation model
            try:
                operation_model = service_model.operation_model(operation_name)
                
                # Check if it requires parameters
                input_shape = operation_model.input_shape
                
                if input_shape is None:
                    # No input required
                    operations.append(snake_case_name)
                    continue
                
                # Check if all parameters are optional
                required_members = input_shape.required_members
                
                if not required_members:
                    # No required parameters
                    operations.append(snake_case_name)
                    
            except Exception as e:
                # Skip operations that cause errors
                print(f"  Warning: Skipping {service_name}.{snake_case_name}: {e}")
                continue
        
        return sorted(operations)
        
    except botocore.exceptions.UnknownServiceError:
        print(f"  Warning: Unknown service '{service_name}'")
        return []
    except Exception as e:
        print(f"  Warning: Error processing service '{service_name}': {e}")
        return []


def to_snake_case(name):
    """Convert CamelCase to snake_case"""
    import re
    s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
    return re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1).lower()


def main():
    print("=" * 70)
    print("Generating bruteforce_tests.py from boto3")
    print("=" * 70)
    print()
    
    # Get all available services in boto3
    session = boto3.Session()
    available_services = session.get_available_services()
    
    print(f"Found {len(available_services)} services in boto3")
    print()
    
    bruteforce_tests = {}
    
    for service_name in sorted(available_services):
        print(f"Processing: {service_name}")
        
        operations = get_service_operations(service_name)
        
        if operations:
            bruteforce_tests[service_name] = operations
            print(f"  ✓ Added {len(operations)} operations")
        else:
            print(f"  ✗ No safe operations found")
    
    print()
    print("=" * 70)
    print(f"Total services with operations: {len(bruteforce_tests)}")
    total_operations = sum(len(ops) for ops in bruteforce_tests.values())
    print(f"Total operations: {total_operations}")
    print("=" * 70)
    print()
    
    # Write to file
    output = OUTPUT_FMT % json.dumps(bruteforce_tests, indent=4, sort_keys=True)
    
    with open(OUTPUT_FILE, 'w') as f:
        f.write(output)
    
    print(f"✓ Successfully wrote {OUTPUT_FILE}")
    print()
    
    # Show some statistics
    print("Top 10 services by operation count:")
    sorted_services = sorted(bruteforce_tests.items(), key=lambda x: len(x[1]), reverse=True)
    for service, ops in sorted_services[:10]:
        print(f"  {service}: {len(ops)} operations")


if __name__ == '__main__':
    main()
