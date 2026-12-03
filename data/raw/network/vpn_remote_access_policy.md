Version: 3.2 | Effective: 2026-04-01

Document ID: NET-001
Title: Remote Access VPN Policy
Owner: Network Engineering
Publisher: Harborline Systems IT Knowledge Base (synthetic).
This document is invented for a university assignment. It is not an operational policy of any real company.

PURPOSE
This policy tells Harborline Systems employees how to reach the corporate network from outside the office. It applies to laptops, contractor devices that have been enrolled, and IT support jump hosts. A home router, a hotel network, or a phone hotspot is not trusted. The VPN is the only approved path into internal systems.

STANDARD
The supported client is Cisco Secure Client 5.1. Users connect to the gateway vpn.harborline.example. Split tunneling is prohibited. Every remote session must be a full tunnel so that internet traffic and internal traffic both pass through Harborline inspection. Duo multi-factor authentication must succeed before the tunnel is established. An idle session disconnects after 30 minutes. The absolute session lifetime is 8 hours, after which the user must authenticate again. Each user may hold at most 2 concurrent VPN sessions.

HOW TO CONNECT
Install Cisco Secure Client 5.1 only from Company Portal. Do not download the client from a public website. Select the profile Harborline-Full-Tunnel. Approve the Duo prompt on the enrolled phone or FIDO2 key. When the client shows Connected, open an internal site such as https://intranet.harborline.example to confirm name resolution. If the prompt never arrives, confirm the phone clock is within 60 seconds of real time and then contact the service desk. Disconnect before handing a laptop to another person. Shared VPN credentials are not issued.

FAILURES AND EXCEPTIONS
IT support may issue a one-time 4-hour break-glass profile when Duo is unavailable for a Sev-1 incident. The profile is named VPN-BG and is logged to ticket type NET-VPN. It cannot be renewed by the same operator. An admin must review the session recording the next business day. Travel to a country on the denied list blocks the gateway entirely. There is no local-account fallback. Personal VPN products, including consumer Tailscale and private WireGuard tunnels, are not approved for company data.

RECORDS
Connection logs are kept for 180 days in the network logging cluster. They include username, source IP, assigned tunnel IP, and disconnect reason. Questions about this policy go to network-engineering@harborline.example. The previous edition, version 3.1, allowed a 12-hour absolute timeout. Version 3.2 reduced that timeout to 8 hours effective 2026-04-01.
