Version: 3.5 | Effective: 2026-07-15

Document ID: CLD-001
Title: AWS Access Policy
Owner: Cloud Platform
Publisher: Harborline Systems IT Knowledge Base (synthetic).
This document is invented for a university assignment. It is not an operational policy of any real company.

PURPOSE
Harborline uses Amazon Web Services for selected production and non-production workloads. This policy tells every employee how access is granted. Console passwords are not shared, and root credentials are not a daily login.

ACCOUNTS AND LOGIN
Access uses IAM Identity Center. The production account ID is 100000000001. Staging is 100000000002. Development is 100000000003. The log-archive account is 100000000004. Employees start at the Identity Center portal, not at a long-lived access key pasted into a laptop profile. Allowed regions are eu-west-1 and us-east-1 only. A resource in any other region is treated as unauthorized and is shut down by the cloud admin.

PRODUCTION WRITE
Developers receive ReadOnly access in production by default. Write access uses the permission set Prod-Write, which lasts 4 hours and then expires. There is no standing production write role for an individual. Root-account multi-factor authentication is a hardware key stored in the HQ safe. The root account is not used for deployments. CloudTrail logs are retained for 365 days in the log-archive account.

KEYS AND LAPTOPS
Long-lived access keys are not created for people. A service that needs a key uses a workload role. An access key found in source code is revoked the same day and the secret is rotated. The commit is removed from the default branch with security present. Local AWS configuration files must not contain production keys. IT support can help delete a bad profile but cannot mint a new permanent key.

REVISION
Version 3.5, effective 2026-07-15, set the Prod-Write lifetime at 4 hours. Version 3.4 allowed 12 hours. Questions go to cloud-platform@harborline.example. Account IDs in this policy are synthetic.
