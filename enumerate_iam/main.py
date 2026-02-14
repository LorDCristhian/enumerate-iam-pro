"""
IAM Account Enumerator

This code provides a mechanism to attempt to validate the permissions assigned
to a given set of AWS tokens.

Initial code from:

    https://gist.github.com/darkarnium/1df59865f503355ef30672168063da4e

Improvements:
    * Complete refactoring
    * Results returned in a programmatic way
    * Threads
    * Improved logging
    * Increased API call coverage
    * Export as a library
"""
import re
import json
import logging
import boto3
import botocore
import random

from botocore.client import Config
from botocore.endpoint import MAX_POOL_CONNECTIONS
from multiprocessing.dummy import Pool as ThreadPool

from enumerate_iam.utils.remove_metadata import remove_metadata
from enumerate_iam.utils.json_utils import json_encoder
from enumerate_iam.bruteforce_tests import BRUTEFORCE_TESTS
from enumerate_iam.progress_tracker import ProgressTracker

MAX_THREADS = 25
CLIENT_POOL = {}
PROGRESS_TRACKER = None


def report_arn(candidate):
    """
    Attempt to extract and slice up an ARN from the input string
    """
    logger = logging.getLogger()

    arn_search = re.search(r'.*(arn:aws:.*?) .*', candidate)

    if arn_search:
        arn = arn_search.group(1)

        arn_id = arn.split(':')[4]
        arn_path = arn.split(':')[5]

        logger.info('-- Account ARN : %s', arn)
        logger.info('-- Account Id  : %s', arn.split(':')[4])
        logger.info('-- Account Path: %s', arn.split(':')[5])

        return arn, arn_id, arn_path

    return None, None, None


def enumerate_using_bruteforce(access_key, secret_key, session_token, region):
    """
    Attempt to brute-force common describe calls.
    """
    global PROGRESS_TRACKER
    output = dict()

    logger = logging.getLogger()
    logger.info('Attempting common-service describe / list brute force.')
    
    # Calculate total tests
    total_tests = sum(len(actions) for actions in BRUTEFORCE_TESTS.values())
    logger.info('Total API calls to test: %d' % total_tests)
    
    # Initialize progress tracker
    PROGRESS_TRACKER = ProgressTracker(total_tests)

    pool = ThreadPool(MAX_THREADS)
    args_generator = generate_args(access_key, secret_key, session_token, region)

    try:
        results = pool.map(check_one_permission, args_generator)
    except KeyboardInterrupt:
        print('')

        results = []

        logger.info('Ctrl+C received, stopping all threads.')
        logger.info('Hit Ctrl+C again to force exit.')

        try:
            pool.close()
            pool.join()
        except KeyboardInterrupt:
            print('')
            return output

    for thread_result in results:
        if thread_result is None:
            continue

        key, action_result = thread_result
        output[key] = action_result

    pool.close()
    pool.join()
    
    # Show final stats
    stats = PROGRESS_TRACKER.get_stats()
    logger.info('Enumeration complete: %d/%d tests completed, %d successful' % 
                (stats['completed'], stats['total'], stats['successful']))

    return output


def generate_args(access_key, secret_key, session_token, region):

    service_names = list(BRUTEFORCE_TESTS.keys())

    random.shuffle(service_names)

    for service_name in service_names:
        actions = list(BRUTEFORCE_TESTS[service_name])
        random.shuffle(actions)

        for action in actions:
            yield access_key, secret_key, session_token, region, service_name, action


def get_client(access_key, secret_key, session_token, service_name, region):
    key = '%s-%s-%s-%s-%s' % (access_key, secret_key, session_token, service_name, region)

    client = CLIENT_POOL.get(key, None)
    if client is not None:
        return client

    logger = logging.getLogger()
    logger.debug('Getting client for %s in region %s' % (service_name, region))

    config = Config(connect_timeout=5,
                    read_timeout=5,
                    retries={'max_attempts': 2},
                    max_pool_connections=MAX_POOL_CONNECTIONS * 2)

    try:
        client = boto3.client(
            service_name,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            aws_session_token=session_token,
            region_name=region,
            verify=False,
            config=config,
        )
    except:
        # The service might not be available in this region
        return

    CLIENT_POOL[key] = client

    return client


def check_one_permission(arg_tuple):
    global PROGRESS_TRACKER
    access_key, secret_key, session_token, region, service_name, operation_name = arg_tuple
    logger = logging.getLogger()

    service_client = get_client(access_key, secret_key, session_token, service_name, region)
    if service_client is None:
        if PROGRESS_TRACKER:
            PROGRESS_TRACKER.increment(success=False)
        return

    try:
        action_function = getattr(service_client, operation_name)
    except AttributeError:
        # The service might not have this action (SDK mismatch between JS and Python)
        logger.debug('Skipping %s.%s - not available in boto3' % (service_name, operation_name))
        if PROGRESS_TRACKER:
            PROGRESS_TRACKER.increment(success=False)
        return

    logger.debug('Testing %s.%s() in region %s' % (service_name, operation_name, region))

    try:
        action_response = action_function()
    except (botocore.exceptions.ClientError,
            botocore.exceptions.EndpointConnectionError,
            botocore.exceptions.ConnectTimeoutError,
            botocore.exceptions.ReadTimeoutError):
        if PROGRESS_TRACKER:
            PROGRESS_TRACKER.increment(success=False)
        return
    except botocore.exceptions.ParamValidationError:
        logger.debug('Skipping %s.%s - requires parameters' % (service_name, operation_name))
        if PROGRESS_TRACKER:
            PROGRESS_TRACKER.increment(success=False)
        return
    except Exception as e:
        # Catch any other exception to prevent thread hangs
        logger.debug('Unexpected error testing %s.%s: %s' % (service_name, operation_name, str(e)))
        if PROGRESS_TRACKER:
            PROGRESS_TRACKER.increment(success=False)
        return

    msg = '-- %s.%s() worked!'
    args = (service_name, operation_name)
    logger.info(msg % args)
    
    if PROGRESS_TRACKER:
        PROGRESS_TRACKER.increment(success=True)

    key = '%s.%s' % (service_name, operation_name)

    return key, remove_metadata(action_response)


class ColoredFormatter(logging.Formatter):
    """Custom formatter to add colors to log output"""
    
    # ANSI color codes
    COLORS = {
        'RESET': '\033[0m',
        'RED': '\033[91m',
        'GREEN': '\033[92m',
        'YELLOW': '\033[93m',
        'BLUE': '\033[94m',
        'MAGENTA': '\033[95m',
        'CYAN': '\033[96m',
        'WHITE': '\033[97m',
        'BOLD': '\033[1m',
        'DIM': '\033[2m',
    }
    
    def format(self, record):
        # Save original message
        original_msg = record.msg
        
        # Color based on log level
        if record.levelname == 'ERROR':
            color = self.COLORS['RED'] + self.COLORS['BOLD']
            level_color = self.COLORS['RED']
        elif record.levelname == 'WARNING':
            color = self.COLORS['YELLOW']
            level_color = self.COLORS['YELLOW']
        elif record.levelname == 'INFO':
            # Check for specific patterns in the message
            if 'worked!' in str(original_msg):
                color = self.COLORS['GREEN'] + self.COLORS['BOLD']
                level_color = self.COLORS['GREEN']
            elif 'Progress:' in str(original_msg):
                color = self.COLORS['CYAN']
                level_color = self.COLORS['CYAN']
            elif 'successful' in str(original_msg):
                color = self.COLORS['GREEN']
                level_color = self.COLORS['GREEN']
            else:
                color = self.COLORS['BLUE']
                level_color = self.COLORS['BLUE']
        elif record.levelname == 'DEBUG':
            color = self.COLORS['DIM']
            level_color = self.COLORS['DIM']
        else:
            color = self.COLORS['RESET']
            level_color = self.COLORS['RESET']
        
        # Format the level name with color
        record.levelname = f"{level_color}{record.levelname}{self.COLORS['RESET']}"
        
        # Format the message with color
        if isinstance(record.msg, str):
            record.msg = f"{color}{record.msg}{self.COLORS['RESET']}"
        
        # Call parent formatter
        result = super().format(record)
        
        # Restore original message
        record.msg = original_msg
        
        return result


def configure_logging():
    # Create console handler with colored formatter
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    
    # Use colored formatter
    colored_formatter = ColoredFormatter(
        '%(asctime)s - %(process)d - [%(levelname)s] %(message)s'
    )
    console_handler.setFormatter(colored_formatter)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.addHandler(console_handler)

    # Suppress boto INFO.
    logging.getLogger('boto3').setLevel(logging.WARNING)
    logging.getLogger('botocore').setLevel(logging.WARNING)
    logging.getLogger('nose').setLevel(logging.WARNING)

    logging.getLogger("requests").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)

    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    # import botocore.vendored.requests.packages.urllib3 as urllib3
    urllib3.disable_warnings(botocore.vendored.requests.packages.urllib3.exceptions.InsecureRequestWarning)


def print_permissions_summary(output):
    """Print a clean summary of all permissions found with colors."""
    
    # ANSI color codes
    CYAN = '\033[96m'
    CYAN_BOLD = '\033[96m\033[1m'
    MAGENTA_BOLD = '\033[95m\033[1m'
    GREEN = '\033[92m'
    GREEN_BOLD = '\033[92m\033[1m'
    DIM = '\033[2m'
    RESET = '\033[0m'
    
    # Collect all successful permissions (using set to avoid duplicates)
    permissions = set()
    
    # From IAM enumeration
    if 'iam' in output:
        for key in output['iam'].keys():
            if key.startswith('iam.'):
                permissions.add(key)
    
    # From bruteforce enumeration
    if 'bruteforce' in output:
        for key in output['bruteforce'].keys():
            permissions.add(key)
    
    if not permissions:
        print(f'\n{CYAN}{"═"*79}{RESET}')
        print(f'{CYAN_BOLD}PERMISSIONS SUMMARY{RESET}')
        print(f'{CYAN}{"═"*79}{RESET}')
        print('No permissions found.')
        print(f'{CYAN}{"═"*79}{RESET}\n')
        return
    
    # Convert to sorted list
    permissions = sorted(list(permissions))
    
    # Group by service
    services = {}
    for perm in permissions:
        service = perm.split('.')[0]
        if service not in services:
            services[service] = []
        services[service].append(perm)
    
    # Print summary header
    print(f'\n{CYAN}{"═"*79}{RESET}')
    print(f'{CYAN_BOLD}PERMISSIONS SUMMARY{RESET}')
    print(f'{CYAN}{"═"*79}{RESET}')
    print(f'\n{DIM}Total permissions found:{RESET} {GREEN_BOLD}{len(permissions)}{RESET}')
    print(f'{DIM}Total services:{RESET} {GREEN_BOLD}{len(services)}{RESET}\n')
    
    # Print services and permissions
    for service in sorted(services.keys()):
        service_count = len(services[service])
        print(f'{MAGENTA_BOLD}▸ {service.upper()}{RESET} {DIM}({service_count}){RESET}')
        for perm in services[service]:
            action = perm.split('.', 1)[1] if '.' in perm else perm
            print(f'  {GREEN}✓{RESET} {action}')
        print()  # Empty line between services
    
    # Print footer
    print(f'{CYAN}{"═"*79}{RESET}')
    print(f'{GREEN_BOLD}Total: {len(permissions)} permissions across {len(services)} services{RESET}')
    print(f'{CYAN}{"═"*79}{RESET}\n')


def enumerate_iam(access_key, secret_key, session_token, region):
    """IAM Account Enumerator.

    This code provides a mechanism to attempt to validate the permissions assigned
    to a given set of AWS tokens.
    """
    output = dict()
    configure_logging()

    output['iam'] = enumerate_using_iam(access_key, secret_key, session_token, region)
    output['bruteforce'] = enumerate_using_bruteforce(access_key, secret_key, session_token, region)

    # Print permissions summary
    print_permissions_summary(output)

    return output


def enumerate_using_iam(access_key, secret_key, session_token, region):
    output = dict()
    logger = logging.getLogger()

    # Connect to the IAM API and start testing.
    logger.info('Starting permission enumeration for access-key-id "%s"', access_key)
    iam_client = boto3.client(
        'iam',
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        aws_session_token=session_token
    )

    # Try for the kitchen sink.
    try:
        everything = iam_client.get_account_authorization_details()
    except (botocore.exceptions.ClientError,
            botocore.exceptions.EndpointConnectionError,
            botocore.exceptions.ReadTimeoutError):
        pass
    else:
        logger.info('Run for the hills, get_account_authorization_details worked!')
        logger.info('-- %s', json.dumps(everything, indent=4, default=json_encoder))

        output['iam.get_account_authorization_details'] = remove_metadata(everything)

    enumerate_user(iam_client, output)
    enumerate_role(iam_client, output)

    return output


def enumerate_role(iam_client, output):
    logger = logging.getLogger()

    # This is the closest thing we have to a role ARN
    user_or_role_arn = output.get('arn', None)

    if user_or_role_arn is None:
        # The checks which follow all required the user name to run, if we were
        # unable to get that piece of information just return
        return

    # Attempt to get role to start.
    try:
        role = iam_client.get_role(RoleName=user_or_role_arn)
    except botocore.exceptions.ClientError as err:
        arn, arn_id, arn_path = report_arn(str(err))

        if arn is not None:
            output['arn'] = arn
            output['arn_id'] = arn_id
            output['arn_path'] = arn_path

        if 'role' not in user_or_role_arn:
            # We did out best, but we got nothing from iam
            return
        else:
            role_name = user_or_role_arn

    else:
        output['iam.get_role'] = remove_metadata(role)
        role_name = role['Role']['RoleName']

    # Attempt to get policies attached to this user.
    try:
        role_policies = iam_client.list_attached_role_policies(RoleName=role_name)
    except botocore.exceptions.ClientError as err:
        pass
    else:
        output['iam.list_attached_role_policies'] = remove_metadata(role_policies)

        logger.info(
            'Role "%s" has %0d attached policies',
            role['Role']['RoleName'],
            len(role_policies['AttachedPolicies'])
        )

        # List all policies, if present.
        for policy in role_policies['AttachedPolicies']:
            logger.info('-- Policy "%s" (%s)', policy['PolicyName'], policy['PolicyArn'])

    # Attempt to get inline policies for this user.
    try:
        role_policies = iam_client.list_role_policies(RoleName=role_name)
    except botocore.exceptions.ClientError as err:
        pass
    else:
        output['iam.list_role_policies'] = remove_metadata(role_policies)

        logger.info(
            'User "%s" has %0d inline policies',
            role['Role']['RoleName'],
            len(role_policies['PolicyNames'])
        )

        # List all policies, if present.
        for policy in role_policies['PolicyNames']:
            logger.info('-- Policy "%s"', policy)

    return output


def enumerate_user(iam_client, output):
    logger = logging.getLogger()
    output['root_account'] = False

    # Attempt to get user to start.
    try:
        user = iam_client.get_user()
    except botocore.exceptions.ClientError as err:
        arn, arn_id, arn_path = report_arn(str(err))

        output['arn'] = arn
        output['arn_id'] = arn_id
        output['arn_path'] = arn_path

        # The checks which follow all required the user name to run, if we were
        # unable to get that piece of information just return
        return
    else:
        output['iam.get_user'] = remove_metadata(user)

    if 'UserName' not in user['User']:
        if user['User']['Arn'].endswith(':root'):
            # OMG
            logger.warn('Found root credentials!')
            output['root_account'] = True
            return
        else:
            logger.error('Unexpected iam.get_user() response: %s' % user)
            return
    else:
        user_name = user['User']['UserName']

    # Attempt to get policies attached to this user.
    try:
        user_policies = iam_client.list_attached_user_policies(UserName=user_name)
    except botocore.exceptions.ClientError as err:
        pass
    else:
        output['iam.list_attached_user_policies'] = remove_metadata(user_policies)

        logger.info(
            'User "%s" has %0d attached policies',
            user_name,
            len(user_policies['AttachedPolicies'])
        )

        # List all policies, if present.
        for policy in user_policies['AttachedPolicies']:
            logger.info('-- Policy "%s" (%s)', policy['PolicyName'], policy['PolicyArn'])

    # Attempt to get inline policies for this user.
    try:
        user_policies = iam_client.list_user_policies(UserName=user_name)
    except botocore.exceptions.ClientError as err:
        pass
    else:
        output['iam.list_user_policies'] = remove_metadata(user_policies)

        logger.info(
            'User "%s" has %0d inline policies',
            user_name,
            len(user_policies['PolicyNames'])
        )

        # List all policies, if present.
        for policy in user_policies['PolicyNames']:
            logger.info('-- Policy "%s"', policy)

    # Attempt to get the groups attached to this user.
    user_groups = dict()
    user_groups['Groups'] = []

    try:
        user_groups = iam_client.list_groups_for_user(UserName=user_name)
    except botocore.exceptions.ClientError as err:
        pass
    else:
        output['iam.list_groups_for_user'] = remove_metadata(user_groups)

        logger.info(
            'User "%s" has %0d groups associated',
            user_name,
            len(user_groups['Groups'])
        )

    # Attempt to get the group policies
    output['iam.list_group_policies'] = dict()

    for group in user_groups['Groups']:
        try:
            group_policy = iam_client.list_group_policies(GroupName=group['GroupName'])

            output['iam.list_group_policies'][group['GroupName']] = remove_metadata(group_policy)

            logger.info(
                '-- Group "%s" has %0d inline policies',
                group['GroupName'],
                len(group_policy['PolicyNames'])
            )

            # List all group policy names.
            for policy in group_policy['PolicyNames']:
                logger.info('---- Policy "%s"', policy)
        except botocore.exceptions.ClientError as err:
            pass

    return output

