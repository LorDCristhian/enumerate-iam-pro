# 🔐 enumerate-iam PRO

> AWS IAM Permission Enumeration Tool - Professional Edition

A powerful tool for enumerating AWS IAM permissions through brute-force testing of AWS API calls. This enhanced version includes automatic region detection, boto3-based test generation, and improved error handling.

[![Python Version](https://img.shields.io/badge/python-3.6%2B-blue)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-GPLv2-green)](LICENSE)

---

## 🚀 Features

### ✨ PRO Features (This Fork)

- **🌍 Automatic Region Detection**: Reads AWS region directly from your profile configuration
- **🔄 boto3-based Generation**: Generate bruteforce tests directly from your installed boto3 version
- **📊 Clean Logging**: INFO level by default with DEBUG available for troubleshooting
- **🛡️ Safe Operations Only**: Tests only read-only operations (`list_*`, `describe_*`, `get_*`)
- **⚡ Auto-update**: Regenerate test definitions with `--update` flag
- **🔧 Fixed Service Mapping**: Correctly maps services like SSO/SSO-Admin

### 🎯 Core Features

- Enumerate IAM permissions without requiring admin access
- Test 2,387+ safe AWS API operations
- Multi-threaded execution for faster enumeration
- Colored output for better readability
- JSON export support
- No resource creation or modification

---

## 📦 Installation

### Prerequisites

- Python 3.6 or higher
- AWS credentials (Access Key + Secret Key or AWS Profile)
- boto3 library

### Quick Install

```bash
# Clone the repository
git clone https://github.com/LorDCristhian/enumerate-iam-pro.git
cd enumerate-iam-pro

# Install dependencies
pip install -r requirements.txt

# Generate bruteforce tests from boto3
python enumerate-iam.py --profile your-profile --update
```

---

## 🎯 Usage

### Basic Usage

#### Using AWS Profile (Recommended)

```bash
# Enumerate permissions using AWS profile
python enumerate-iam.py --profile your-profile-name
```

The script will automatically:
- ✅ Read credentials from `~/.aws/credentials`
- ✅ Detect region from profile configuration
- ✅ Display which region is being used

#### Using Access Keys

```bash
# Enumerate using explicit credentials
python enumerate-iam.py \
  --access-key AKIAIOSFODNN7EXAMPLE \
  --secret-key wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
```

### Advanced Usage

#### Update Bruteforce Tests

Regenerate test definitions from your current boto3 installation:

```bash
# Regenerate and run enumeration
python enumerate-iam.py --profile your-profile --update
```

This is useful when:
- 🔄 You've updated boto3 to a newer version
- 🆕 AWS has released new services
- 🔧 You want to ensure maximum coverage

#### Override Region

```bash
# Use a specific region instead of profile default
python enumerate-iam.py --profile your-profile --region us-west-2
```

#### Session Token (STS)

```bash
# Use temporary credentials with session token
python enumerate-iam.py \
  --access-key AKIAIOSFODNN7EXAMPLE \
  --secret-key wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY \
  --session-token IQoJb3JpZ2luX2VjEH...
```

---

## 📊 Output Example

```
Using region from profile: eu-north-1
2026-02-13 19:13:58 - [INFO] Starting permission enumeration for access-key-id "AKIA..."
2026-02-13 19:13:58 - [INFO] -- Account ARN : arn:aws:iam::123456789012:user/test-user
2026-02-13 19:13:58 - [INFO] -- Account Id  : 123456789012
2026-02-13 19:13:58 - [INFO] -- Account Path: user/test-user
2026-02-13 19:13:58 - [INFO] Total API calls to test: 2387

Testing permissions: 100%|████████████████████| 2387/2387

═══════════════════════════════════════════════════════════════════════════════
PERMISSIONS SUMMARY
═══════════════════════════════════════════════════════════════════════════════

Total permissions found: 15
Total services: 5

▸ DYNAMODB (1)
  ✓ describe_endpoints

▸ LAMBDA (2)
  ✓ list_functions
  ✓ list_layers

▸ S3 (3)
  ✓ list_buckets
  ✓ get_bucket_location
  ✓ get_bucket_versioning

▸ SQS (2)
  ✓ list_queues
  ✓ get_queue_attributes

▸ STS (2)
  ✓ get_caller_identity
  ✓ get_session_token

═══════════════════════════════════════════════════════════════════════════════
Total: 15 permissions across 5 services
═══════════════════════════════════════════════════════════════════════════════
```

---

## 🔧 Command Reference

```bash
python enumerate-iam.py [OPTIONS]

Authentication (choose one):
  --profile PROFILE          AWS profile name from ~/.aws/credentials
  --access-key KEY           AWS access key ID
  --secret-key KEY           AWS secret access key

Optional:
  --session-token TOKEN      STS session token (for temporary credentials)
  --region REGION            AWS region (overrides profile region)
  --update                   Regenerate bruteforce_tests.py from boto3

Examples:
  # Using profile with auto-detected region
  python enumerate-iam.py --profile production

  # Using profile with specific region
  python enumerate-iam.py --profile production --region us-east-1

  # Update tests and enumerate
  python enumerate-iam.py --profile production --update

  # Using access keys
  python enumerate-iam.py --access-key AKIA... --secret-key ...
```

---

## 🛡️ Security Considerations

### Safe Operations Only

This tool **ONLY** tests read-only operations:
- ✅ `list_*` - List resources
- ✅ `describe_*` - Describe resources
- ✅ `get_*` - Get information

It **NEVER** tests operations that could:
- ❌ Create resources (`create_*`)
- ❌ Delete resources (`delete_*`)
- ❌ Modify resources (`update_*`, `put_*`)
- ❌ Attach policies (`attach_*`)
- ❌ Generate costs

### CloudTrail Logs

**Important**: This tool generates **2,387 API calls** which will be logged in CloudTrail. Consider:
- 🔍 High volume of API calls may trigger security alerts
- 📊 CloudTrail logs will show all tested operations
- ⚠️ Use responsibly and only on accounts you have permission to test

### Best Practices

1. **Authorization**: Only use on AWS accounts you're authorized to test
2. **Notification**: Inform security teams before running in production
3. **Rate Limiting**: The tool respects AWS rate limits but generates high volume
4. **Credentials**: Never commit AWS credentials to version control

---

## 🔄 How It Works

1. **Authentication**: Validates AWS credentials
2. **Region Detection**: Automatically detects region from profile or uses specified region
3. **Test Loading**: Loads 2,387+ safe API operations from `bruteforce_tests.py`
4. **Enumeration**: Tests each operation in parallel (multi-threaded)
5. **Result Collection**: Collects successful operations
6. **Summary Display**: Shows organized summary by service

### Test Generation

The tool includes two generators:

#### `generate_from_boto3.py` (Recommended)
- ✅ Reads directly from your installed boto3
- ✅ Always in sync with your boto3 version
- ✅ Correctly maps all service names
- ✅ Filters operations that require parameters

#### `generate_bruteforce_tests.py` (Original)
- Reads from AWS SDK for JavaScript
- May have service name mismatches
- Requires cloning aws-sdk-js repository

---

## 📁 Project Structure

```
enumerate-iam-pro/
├── enumerate-iam.py              # Main entry point
├── requirements.txt              # Python dependencies
├── README.md                     # This file
├── LICENSE                       # GPLv2 License
├── CHANGELOG.md                  # Version history
└── enumerate_iam/
    ├── main.py                   # Core enumeration logic
    ├── bruteforce_tests.py       # API operation definitions
    ├── generate_from_boto3.py    # boto3-based generator (NEW)
    ├── generate_bruteforce_tests.py  # Original JS SDK generator
    ├── progress_tracker.py       # Progress display
    └── utils/
        ├── json_utils.py         # JSON utilities
        └── remove_metadata.py    # Metadata removal
```

---

## 🐛 Troubleshooting

### "ModuleNotFoundError: No module named 'enumerate_iam.bruteforce_tests'"

**Solution**: Generate the bruteforce tests file:
```bash
python enumerate-iam.py --profile your-profile --update
```

### "No region configured in profile"

**Solution**: Either:
1. Configure region in your AWS profile:
   ```bash
   aws configure set region us-east-1 --profile your-profile
   ```
2. Specify region explicitly:
   ```bash
   python enumerate-iam.py --profile your-profile --region us-east-1
   ```

### "ERROR: Remove sso.list_instances action"

This is normal. Some operations in the test file may not exist in your boto3 version. These are automatically skipped and logged at DEBUG level.

### Slow Execution

The tool tests 2,387 operations. Execution time depends on:
- Network latency to AWS
- Number of permissions you have
- AWS API rate limits

Typical execution time: 30-90 seconds

---

## 🆕 What's New in This Fork

### Version 2.0 (PRO Edition)

- ✅ **Automatic region detection** from AWS profiles
- ✅ **boto3-based test generation** for accurate service mapping
- ✅ **Fixed SSO/SSO-Admin** service detection
- ✅ **Improved error handling** with DEBUG logging
- ✅ **Lazy imports** to support `--update` flag
- ✅ **Clean output** with INFO-level logging by default

### Improvements Over Original

| Feature | Original | PRO |
|---------|----------|----------|
| Region Detection | Manual only | Auto from profile ✅ |
| Test Generation | AWS SDK JS | boto3 ✅ |
| SSO-Admin Support | ❌ | ✅ |
| Error Messages | ERROR level | DEBUG level ✅ |
| Update Flag | ❌ | ✅ |
| Service Mapping | Sometimes incorrect | Always correct ✅ |

---

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the GNU General Public License v2.0 - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Credits

### Original Project
- **Author**: [Andrés Riancho](https://github.com/andresriancho)
- **Repository**: [enumerate-iam](https://github.com/andresriancho/enumerate-iam)

### PRO Enhancements
This fork includes significant enhancements for better usability, accuracy, and maintainability.

---

## ⚠️ Disclaimer

This tool is for authorized security testing and educational purposes only. Users are responsible for:
- Obtaining proper authorization before testing
- Complying with AWS Terms of Service
- Following applicable laws and regulations
- Any consequences of misuse

The authors assume no liability for misuse or damage caused by this tool.

---

## 📞 Support

- **Issues**: [GitHub Issues](https://github.com/LorDCristhian/enumerate-iam-pro/issues)
- **Discussions**: [GitHub Discussions](https://github.com/LorDCristhian/enumerate-iam-pro/discussions)

---

**Made with ❤️ for the security community**
