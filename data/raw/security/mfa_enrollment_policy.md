Version: 5.1 | Effective: 2026-06-01

Document ID: SEC-001
Title: Workforce MFA Enrollment Policy
Owner: Security Operations
Publisher: Harborline Systems IT Knowledge Base (synthetic).
This document is invented for a university assignment. It is not an operational policy of any real company.

PURPOSE
Every Harborline workforce account requires multi-factor authentication. Passwords alone are not accepted for email, VPN, cloud consoles, or the service desk. This policy tells employees how to enroll and tells IT support how to reset a lost factor without weakening the account.

ALLOWED FACTORS
The preferred factors are a Microsoft Authenticator push approval and a FIDO2 security key. SMS one-time codes are allowed only for contractors and only for 14 days after the contract start date. After those 14 days the contractor account is disabled until a stronger factor is enrolled. At enrollment the service desk issues 10 single-use backup codes. Each code works once. Store the codes in the company password vault, not in email.

LOST AUTHENTICATOR
A lost or replaced phone is reset only after the employee presents a company photo ID and the service desk completes a manager callback. The reset SLA is 1 business hour during 08:00-18:00 local desk hours. After hours, the on-call IT support analyst performs the same two checks. The analyst may not skip the callback because the caller sounds familiar. Reset actions are ticketed as SEC-MFA-RESET and kept for 1 year.

REFUSAL AND SHARED FACTORS
An account that refuses MFA enrollment is disabled at the end of the start day. There is no executive exception in this version. Factors are not shared. An assistant may not approve pushes for a manager. Shared mailboxes use a FIDO2 key stored in the team safe, not a personal phone. Re-enrollment is required when a laptop is rebuilt or when security confirms the authenticator secret may have been copied.

REVISION
Version 5.0 allowed SMS for all new hires during the first week. Version 5.1, effective 2026-06-01, limited SMS to contractors and capped it at 14 days. Contact security-ops@harborline.example for enrollment clinic hours. The weekly clinic is Wednesday at 11:00 in HQ room 2A.
