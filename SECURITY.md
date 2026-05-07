# Security Policy

## Supported Versions

We release patches for security vulnerabilities for the following versions:

| Version | Supported          |
| ------- | ------------------ |
| 1.0.x   | :white_check_mark: |
| < 1.0   | :x:                |

## Reporting a Vulnerability

We take the security of this project seriously. If you discover a security vulnerability, please follow these steps:

### 1. Do Not Disclose Publicly

Please do not open a public GitHub issue for security vulnerabilities. This could put users at risk.

### 2. Report Privately

Send an email to the project maintainers with:
- A description of the vulnerability
- Steps to reproduce the issue
- Potential impact
- Any suggested fixes (if available)

### 3. Response Timeline

- **Initial Response**: Within 48 hours
- **Status Update**: Within 7 days
- **Fix Timeline**: Depends on severity
  - Critical: Within 7 days
  - High: Within 30 days
  - Medium: Within 90 days
  - Low: Next scheduled release

## Security Best Practices

### Secrets Management

1. **Never commit secrets** to the repository
   - Use `.env` files for local development (already in `.gitignore`)
   - Use environment variables for production
   - Use AWS Secrets Manager or similar for production secrets

2. **Rotate credentials regularly**
   - API keys
   - Database passwords
   - AWS access keys
   - Snowflake credentials

3. **Use Airflow Connections and Variables**
   - Store sensitive data in Airflow's encrypted backend
   - Never hardcode credentials in DAG files

### AWS Security

1. **Use IAM roles** instead of access keys when possible
2. **Follow principle of least privilege** for IAM policies
3. **Enable MFA** for AWS accounts
4. **Use S3 bucket policies** to restrict access
5. **Enable S3 encryption** at rest and in transit

### Snowflake Security

1. **Use role-based access control** (RBAC)
2. **Enable network policies** to restrict access
3. **Use key pair authentication** instead of passwords when possible
4. **Enable MFA** for Snowflake accounts

### Docker Security

1. **Use official base images** from trusted sources
2. **Scan images** for vulnerabilities regularly
3. **Run containers as non-root** user
4. **Keep images updated** with latest security patches

### Network Security

1. **Use security groups** to restrict EC2 access
2. **Use VPC** for network isolation
3. **Enable HTTPS** for all web interfaces
4. **Use SSH key pairs** instead of passwords

### Airflow Security

1. **Enable authentication** for Airflow webserver
2. **Use RBAC** for access control
3. **Enable encryption** for Fernet key
4. **Secure the metadata database**
5. **Use secrets backend** for sensitive data

## Known Security Considerations

### Environment Variables

This project uses environment variables for configuration. Ensure:
- `.env` files are never committed (already in `.gitignore`)
- Environment variables are properly secured in production
- Use `.env.example` as a template (contains no real secrets)

### API Keys

The project requires several API keys:
- **FMP API Key**: Store in Airflow Variables
- **AWS Credentials**: Use IAM roles or store in Airflow Connections
- **Snowflake Credentials**: Store in Airflow Connections

### Data Security

- **Data in Transit**: Use HTTPS/TLS for all API calls
- **Data at Rest**: Enable S3 encryption and Snowflake encryption
- **Data Access**: Implement proper access controls

## Security Checklist for Deployment

Before deploying to production:

- [ ] All secrets are stored securely (not in code)
- [ ] `.env` file is not committed to Git
- [ ] AWS IAM roles follow least privilege principle
- [ ] S3 bucket has proper access policies
- [ ] Snowflake uses RBAC for access control
- [ ] EC2 security groups restrict unnecessary access
- [ ] Airflow webserver has authentication enabled
- [ ] All credentials are rotated from defaults
- [ ] Docker images are scanned for vulnerabilities
- [ ] HTTPS is enabled for web interfaces
- [ ] Monitoring and alerting are configured
- [ ] Backup and recovery procedures are documented

## Vulnerability Disclosure Policy

We follow responsible disclosure practices:

1. Security researchers should report vulnerabilities privately
2. We will acknowledge receipt within 48 hours
3. We will provide regular updates on fix progress
4. We will credit researchers (if desired) in release notes
5. We will coordinate public disclosure after fix is available

## Security Updates

Security updates will be:
- Released as soon as possible after discovery
- Documented in CHANGELOG.md
- Announced via GitHub releases
- Tagged with severity level (Critical, High, Medium, Low)

## Additional Resources

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [AWS Security Best Practices](https://aws.amazon.com/security/best-practices/)
- [Airflow Security Documentation](https://airflow.apache.org/docs/apache-airflow/stable/security/)
- [Docker Security Best Practices](https://docs.docker.com/develop/security-best-practices/)

## Contact

For security concerns, please contact the project maintainers through GitHub.

---

**Last Updated**: 2026-05-07
