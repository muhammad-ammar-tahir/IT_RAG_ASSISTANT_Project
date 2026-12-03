"""Generate 25 synthetic Enterprise IT Helpdesk and Infrastructure documents.

The corpus is fictional Harborline Systems material. It contains no confidential
data and does not reuse the classroom Orbit Labs dataset.

Formats: Markdown, plain text, CSV, DOCX, and PDF.
Each file starts with "Version: X.Y | Effective: YYYY-MM-DD".
"""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_ROOT = ROOT / "data" / "raw"
META_PATH = ROOT / "data" / "metadata.csv"

META_COLUMNS = [
    "doc_id",
    "category",
    "title",
    "filename",
    "source",
    "version",
    "effective_date",
    "allowed_roles",
    "owner",
]


def version_line(version: str, effective: str) -> str:
    return f"Version: {version} | Effective: {effective}"


def build_prose(
    version: str,
    effective: str,
    doc_id: str,
    title: str,
    owner: str,
    sections: list[tuple[str, str]],
) -> str:
    parts = [
        version_line(version, effective),
        "",
        f"Document ID: {doc_id}",
        f"Title: {title}",
        f"Owner: {owner}",
        "Publisher: Harborline Systems IT Knowledge Base (synthetic).",
        "This document is invented for a university assignment. It is not an operational policy of any real company.",
        "",
    ]
    for heading, body in sections:
        parts.append(heading)
        parts.append(body.strip())
        parts.append("")
    return "\n".join(parts).rstrip() + "\n"


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_csv(path: Path, version: str, effective: str, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        handle.write(version_line(version, effective) + "\n")
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_docx(path: Path, title: str, text: str) -> None:
    from docx import Document

    path.parent.mkdir(parents=True, exist_ok=True)
    document = Document()
    document.core_properties.title = title
    document.core_properties.author = "Harborline Systems IT (synthetic)"
    document.core_properties.subject = "Synthetic IT knowledge base"
    for line in text.split("\n"):
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.isupper() and len(stripped) < 80:
            document.add_heading(stripped, level=2)
        else:
            document.add_paragraph(stripped)
    document.save(path)


def write_pdf(path: Path, title: str, text: str) -> None:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfbase.pdfmetrics import stringWidth
    from reportlab.pdfgen import canvas

    path.parent.mkdir(parents=True, exist_ok=True)
    page_width, page_height = A4
    margin = 48
    font_name = "Helvetica"
    font_size = 10
    leading = 13
    max_width = page_width - (2 * margin)

    pdf = canvas.Canvas(str(path), pagesize=A4, pageCompression=0)
    pdf.setTitle(title)
    pdf.setAuthor("Harborline Systems IT (synthetic)")
    pdf.setFont(font_name, font_size)
    y_pos = page_height - margin

    def new_page() -> None:
        nonlocal y_pos
        pdf.showPage()
        pdf.setFont(font_name, font_size)
        y_pos = page_height - margin

    def draw_line(line: str) -> None:
        nonlocal y_pos
        if y_pos < margin:
            new_page()
        pdf.drawString(margin, y_pos, line)
        y_pos -= leading

    for paragraph in text.split("\n"):
        if paragraph == "":
            y_pos -= leading / 2
            continue
        current = ""
        for word in paragraph.split(" "):
            candidate = word if current == "" else f"{current} {word}"
            if stringWidth(candidate, font_name, font_size) <= max_width:
                current = candidate
                continue
            if current:
                draw_line(current)
            current = word
        if current:
            draw_line(current)
    pdf.save()


def prose_record(
    doc_id: str,
    category: str,
    title: str,
    filename: str,
    version: str,
    effective: str,
    allowed_roles: str,
    owner: str,
    sections: list[tuple[str, str]],
) -> dict:
    return {
        "doc_id": doc_id,
        "category": category,
        "title": title,
        "filename": filename,
        "source": f"synthetic://harborline-itkb/{category}/{doc_id}",
        "version": version,
        "effective_date": effective,
        "allowed_roles": allowed_roles,
        "owner": owner,
        "kind": "prose",
        "body": build_prose(version, effective, doc_id, title, owner, sections),
    }


def csv_record(
    doc_id: str,
    category: str,
    title: str,
    filename: str,
    version: str,
    effective: str,
    allowed_roles: str,
    owner: str,
    fieldnames: list[str],
    rows: list[dict[str, str]],
) -> dict:
    return {
        "doc_id": doc_id,
        "category": category,
        "title": title,
        "filename": filename,
        "source": f"synthetic://harborline-itkb/{category}/{doc_id}",
        "version": version,
        "effective_date": effective,
        "allowed_roles": allowed_roles,
        "owner": owner,
        "kind": "csv",
        "fieldnames": fieldnames,
        "rows": rows,
    }


PUBLIC = "employee|it_support|admin"
OPERATORS = "it_support|admin"
ADMINS = "admin"


def documents() -> list[dict]:
    return [
        prose_record(
            "NET-001",
            "network",
            "Remote Access VPN Policy",
            "vpn_remote_access_policy.md",
            "3.2",
            "2026-04-01",
            PUBLIC,
            "Network Engineering",
            [
                (
                    "PURPOSE",
                    "This policy tells Harborline Systems employees how to reach the corporate network from outside the office. "
                    "It applies to laptops, contractor devices that have been enrolled, and IT support jump hosts. "
                    "A home router, a hotel network, or a phone hotspot is not trusted. The VPN is the only approved path into internal systems.",
                ),
                (
                    "STANDARD",
                    "The supported client is Cisco Secure Client 5.1. Users connect to the gateway vpn.harborline.example. "
                    "Split tunneling is prohibited. Every remote session must be a full tunnel so that internet traffic and internal traffic both pass through Harborline inspection. "
                    "Duo multi-factor authentication must succeed before the tunnel is established. An idle session disconnects after 30 minutes. "
                    "The absolute session lifetime is 8 hours, after which the user must authenticate again. Each user may hold at most 2 concurrent VPN sessions.",
                ),
                (
                    "HOW TO CONNECT",
                    "Install Cisco Secure Client 5.1 only from Company Portal. Do not download the client from a public website. "
                    "Select the profile Harborline-Full-Tunnel. Approve the Duo prompt on the enrolled phone or FIDO2 key. "
                    "When the client shows Connected, open an internal site such as https://intranet.harborline.example to confirm name resolution. "
                    "If the prompt never arrives, confirm the phone clock is within 60 seconds of real time and then contact the service desk. "
                    "Disconnect before handing a laptop to another person. Shared VPN credentials are not issued.",
                ),
                (
                    "FAILURES AND EXCEPTIONS",
                    "IT support may issue a one-time 4-hour break-glass profile when Duo is unavailable for a Sev-1 incident. "
                    "The profile is named VPN-BG and is logged to ticket type NET-VPN. It cannot be renewed by the same operator. "
                    "An admin must review the session recording the next business day. Travel to a country on the denied list blocks the gateway entirely. "
                    "There is no local-account fallback. Personal VPN products, including consumer Tailscale and private WireGuard tunnels, are not approved for company data.",
                ),
                (
                    "RECORDS",
                    "Connection logs are kept for 180 days in the network logging cluster. They include username, source IP, assigned tunnel IP, and disconnect reason. "
                    "Questions about this policy go to network-engineering@harborline.example. The previous edition, version 3.1, allowed a 12-hour absolute timeout. "
                    "Version 3.2 reduced that timeout to 8 hours effective 2026-04-01.",
                ),
            ],
        ),
        prose_record(
            "NET-002",
            "network",
            "Wireless SSID Standards",
            "wifi_ssid_standards.txt",
            "2.4",
            "2026-02-15",
            PUBLIC,
            "Network Engineering",
            [
                (
                    "PURPOSE",
                    "Harborline operates three wireless networks. Employees must join the correct SSID so that laptops, guests, and building devices stay on separate virtual LANs. "
                    "This standard is public so that staff can recognize a rogue access point. An SSID that is not listed here is not a Harborline network.",
                ),
                (
                    "CORPORATE NETWORK",
                    "The corporate SSID is HELPDESK-CORP. It uses WPA3-Enterprise with 802.1X and EAP-TLS certificates issued by the Harborline device authority. "
                    "Clients land on VLAN 20. Pre-shared keys are not used on this SSID. A device that fails certificate check is placed in the remediation VLAN and can reach only the enrollment portal. "
                    "Minimum signal for support is -67 dBm in the seating area. IT support replaces an access point when the daily retry rate exceeds 8 percent.",
                ),
                (
                    "GUEST AND IOT NETWORKS",
                    "The guest SSID is HELPDESK-GUEST. It uses a captive portal, places clients on VLAN 40, and allows no routes to the intranet. "
                    "A guest session lasts 8 hours and is then dropped. Guest bandwidth is capped at 10 Mbps down and 2 Mbps up. "
                    "The building-device SSID is HELPDESK-IOT on VLAN 50. Its pre-shared key is rotated every 90 days by IT support. "
                    "The key is stored in the network vault entry WIFI-IOT-PSK and is not printed on badges or whiteboards.",
                ),
                (
                    "ROGUE WIRELESS",
                    "Employees must not plug a personal access point or travel router into a Harborline jack. The switch port is shut automatically when it sees a second DHCP server. "
                    "Report an unexpected SSID that uses the HELPDESK name to network-engineering@harborline.example within one hour. "
                    "IT support hunts the device with the floor survey kit and files ticket type NET-ROGUE. Visitors receive guest credentials from reception, not from a teammate's phone.",
                ),
                (
                    "CHANGE CONTROL",
                    "Renaming an SSID or changing its VLAN requires an admin approval because laptops cache profiles. "
                    "Version 2.4 retired the legacy SSID HELPDESK-PSK on 2026-02-15. Clients that still show that name should forget the network and join HELPDESK-CORP.",
                ),
            ],
        ),
        csv_record(
            "NET-003",
            "network",
            "DNS Change Windows and Records",
            "dns_change_windows.csv",
            "1.6",
            "2026-01-20",
            OPERATORS,
            "Network Engineering",
            ["record_id", "item", "value", "detail"],
            [
                {
                    "record_id": "DNS-01",
                    "item": "primary_resolver",
                    "value": "dns1.harborline.example",
                    "detail": "Primary authoritative resolver address is 10.20.1.10. IT support uses this host for internal zone edits during an approved window.",
                },
                {
                    "record_id": "DNS-02",
                    "item": "secondary_resolver",
                    "value": "dns2.harborline.example",
                    "detail": "Secondary authoritative resolver address is 10.20.1.11. It must match the primary before the change window is closed.",
                },
                {
                    "record_id": "DNS-03",
                    "item": "internal_zone",
                    "value": "harborline.example",
                    "detail": "The only internal forward zone managed by this runbook is harborline.example. Reverse zones for 10.20.0.0/16 are edited with the same approval.",
                },
                {
                    "record_id": "DNS-04",
                    "item": "standard_window",
                    "value": "Tuesday and Thursday 02:00-04:00 UTC",
                    "detail": "Standard DNS changes run only on Tuesday and Thursday between 02:00 and 04:00 UTC. Other times require an emergency ticket.",
                },
                {
                    "record_id": "DNS-05",
                    "item": "production_ttl",
                    "value": "300",
                    "detail": "Production A and CNAME records use a TTL of 300 seconds. Do not raise production TTL above 300 unless an admin accepts the slower rollback.",
                },
                {
                    "record_id": "DNS-06",
                    "item": "emergency_ticket",
                    "value": "NET-EMERGENCY",
                    "detail": "Emergency DNS edits use ticket type NET-EMERGENCY and need admin approval before the record is saved. IT support cannot self-approve an emergency edit.",
                },
                {
                    "record_id": "DNS-07",
                    "item": "external_dns",
                    "value": "not in this runbook",
                    "detail": "Public registrar changes for harborline.example are out of scope. They are handled by the admin-only registrar vault and are never made on dns1.",
                },
                {
                    "record_id": "DNS-08",
                    "item": "validation",
                    "value": "dig against both resolvers",
                    "detail": "After an edit, query both 10.20.1.10 and 10.20.1.11. The change window stays open until the answers and TTLs match.",
                },
                {
                    "record_id": "DNS-09",
                    "item": "rollback",
                    "value": "15 minutes",
                    "detail": "Keep the previous zone file for 15 minutes after publication. If clients still resolve the old address after one TTL, restore the previous file and page the on-call admin.",
                },
                {
                    "record_id": "DNS-10",
                    "item": "logging",
                    "value": "400 days",
                    "detail": "DNS change logs and zone diffs are retained for 400 days. The operator, ticket number, and serial of the zone must appear in the change note.",
                },
            ],
        ),
        prose_record(
            "NET-004",
            "network",
            "Firewall Rule Request Runbook",
            "firewall_rule_request.docx",
            "2.1",
            "2026-03-10",
            OPERATORS,
            "Network Engineering",
            [
                (
                    "PURPOSE",
                    "IT support uses this runbook to request a firewall change. Employees do not open ports themselves. "
                    "The edge firewall is default deny for inbound traffic. A missing rule means the flow is blocked, which is the intended state until a ticket is approved.",
                ),
                (
                    "PERMANENT BLOCKS",
                    "Three destinations stay blocked from the internet and cannot be opened by a standard request. "
                    "TCP port 23 (Telnet), TCP port 445 (SMB), and TCP port 3389 (Remote Desktop) are on the permanent deny list. "
                    "An engineer who needs remote administration uses the VPN full tunnel and then the internal jump host jumphost.harborline.example. "
                    "A request that names one of those three ports as an internet exposure is rejected without review.",
                ),
                (
                    "REQUEST CONTENTS",
                    "Every request uses change ID prefix FW- followed by six digits. The ticket must name the source, destination, port, protocol, business owner, and expiry date. "
                    "New outbound allow rules expire after 90 days unless the business owner files a renewal before the expiry. "
                    "IT support builds the rule in a disabled state. An admin enables it during the network window. "
                    "Rules without an expiry are not saved. Any-any rules are not permitted on the edge or between the server VLAN and the user VLAN.",
                ),
                (
                    "BUILD AND TEST",
                    "Duplicate the nearest existing rule, then replace addresses. Do not edit a production rule in place. "
                    "Attach a packet-tracer result or a connection test from a lab host to the ticket before asking for enablement. "
                    "After enablement, watch the hit counter for 30 minutes. A rule with a zero hit count after 7 days is a candidate for removal at the next window. "
                    "Log the rule name, the operator, and the enabling admin in the firewall audit trail, which is retained for 2 years.",
                ),
                (
                    "ESCALATION",
                    "If a blocked flow is tied to a Sev-1 incident, IT support pages the network admin and uses ticket type NET-EMERGENCY. "
                    "The emergency rule still needs an expiry, and the maximum emergency lifetime is 72 hours. "
                    "Version 2.1, effective 2026-03-10, shortened the standard outbound expiry from 180 days to 90 days.",
                ),
            ],
        ),
        prose_record(
            "NET-005",
            "network",
            "Network Change Approval Matrix",
            "network_change_approval_matrix.pdf",
            "4.0",
            "2026-05-01",
            ADMINS,
            "Network Engineering",
            [
                (
                    "PURPOSE",
                    "This matrix is restricted to admins. It states who may approve a change to Harborline routing, core switching, and edge policy. "
                    "IT support prepares the plan. Admins approve it. A change executed without the approvals below is rolled back and recorded as an unauthorized change.",
                ),
                (
                    "APPROVAL LEVELS",
                    "Core routing changes, including BGP policy and the core OSPF area, require two admin approvals. "
                    "Access-layer switch changes, such as an access VLAN or a port description on a floor switch, require one IT support implementer and one admin approver. "
                    "Wireless controller changes follow the access-layer rule. Firewall permanent-deny edits require two admin approvals even when the request came from security. "
                    "A single admin cannot approve a change that the same admin will execute. The implementer and the final approver must be different people.",
                ),
                (
                    "FREEZE WINDOWS",
                    "Core switch changes are frozen for 48 hours before the last business day of the month. "
                    "Separately, the month-end freeze covers the last 3 business days of the month. During that freeze only Sev-1 break-fix work is allowed, and it still needs two admin approvals. "
                    "Standard changes inside the freeze are deferred to the first business day after month-end. The freeze calendar is published in the admin change channel.",
                ),
                (
                    "EVIDENCE",
                    "The ticket must include a rollback plan that can finish in under 30 minutes, a maintenance message, and the names of both approvers before the window opens. "
                    "Approvals in chat do not count unless the admin also records them on the change ticket. "
                    "Version 4.0, effective 2026-05-01, added the 48-hour core-switch freeze. Version 3.9 had only the 3-day month-end freeze.",
                ),
                (
                    "RETENTION",
                    "Approval records and device diffs are kept for 3 years. The network admin lead reviews unauthorized changes every Friday. "
                    "Questions about this matrix go to the admin on-call alias network-admins@harborline.example. Do not forward this document to employee mailboxes.",
                ),
            ],
        ),
        prose_record(
            "SEC-001",
            "security",
            "Workforce MFA Enrollment Policy",
            "mfa_enrollment_policy.md",
            "5.1",
            "2026-06-01",
            PUBLIC,
            "Security Operations",
            [
                (
                    "PURPOSE",
                    "Every Harborline workforce account requires multi-factor authentication. Passwords alone are not accepted for email, VPN, cloud consoles, or the service desk. "
                    "This policy tells employees how to enroll and tells IT support how to reset a lost factor without weakening the account.",
                ),
                (
                    "ALLOWED FACTORS",
                    "The preferred factors are a Microsoft Authenticator push approval and a FIDO2 security key. "
                    "SMS one-time codes are allowed only for contractors and only for 14 days after the contract start date. "
                    "After those 14 days the contractor account is disabled until a stronger factor is enrolled. "
                    "At enrollment the service desk issues 10 single-use backup codes. Each code works once. Store the codes in the company password vault, not in email.",
                ),
                (
                    "LOST AUTHENTICATOR",
                    "A lost or replaced phone is reset only after the employee presents a company photo ID and the service desk completes a manager callback. "
                    "The reset SLA is 1 business hour during 08:00-18:00 local desk hours. After hours, the on-call IT support analyst performs the same two checks. "
                    "The analyst may not skip the callback because the caller sounds familiar. Reset actions are ticketed as SEC-MFA-RESET and kept for 1 year.",
                ),
                (
                    "REFUSAL AND SHARED FACTORS",
                    "An account that refuses MFA enrollment is disabled at the end of the start day. There is no executive exception in this version. "
                    "Factors are not shared. An assistant may not approve pushes for a manager. Shared mailboxes use a FIDO2 key stored in the team safe, not a personal phone. "
                    "Re-enrollment is required when a laptop is rebuilt or when security confirms the authenticator secret may have been copied.",
                ),
                (
                    "REVISION",
                    "Version 5.0 allowed SMS for all new hires during the first week. Version 5.1, effective 2026-06-01, limited SMS to contractors and capped it at 14 days. "
                    "Contact security-ops@harborline.example for enrollment clinic hours. The weekly clinic is Wednesday at 11:00 in HQ room 2A.",
                ),
            ],
        ),
        prose_record(
            "SEC-002",
            "security",
            "Phishing Report and Containment Procedure",
            "phishing_response_procedure.txt",
            "3.0",
            "2026-03-18",
            OPERATORS,
            "Security Operations",
            [
                (
                    "PURPOSE",
                    "IT support follows this procedure when an employee reports a suspicious message or when a mail gateway alert fires. "
                    "The goal is to preserve the sample, protect the mailbox, and avoid spreading the lure by forwarding it.",
                ),
                (
                    "REPORTING",
                    "A suspected phish must be reported to security@harborline.example within 15 minutes of discovery. "
                    "The reporter uses the Report Phish button in Outlook. Do not forward the message to a colleague or to the security alias, because forwarding can replay links and attachments. "
                    "The button sends the original headers to the security mailbox and files ticket type SEC-PHISH. "
                    "If the button is missing, the employee unplugs the laptop from the network and calls the service desk. The analyst then collects the message from the server side.",
                ),
                (
                    "CREDENTIAL ENTRY",
                    "If the user entered a password or approved a push on a page reached from the message, IT support isolates the mailbox within 30 minutes and resets the password. "
                    "Isolation means the mailbox cannot send mail and existing sessions are revoked. The password reset follows the MFA policy, including a new factor if the push was approved on the lure. "
                    "The same 30-minute clock starts when a teammate reports the entry, even if the user is offline. Active sessions are revoked from the identity console before the password is changed.",
                ),
                (
                    "CAMPAIGNS AND METRICS",
                    "Security runs simulated phishing once per quarter. The click-rate target is under 4 percent of recipients. "
                    "A quarter that finishes at or above 4 percent triggers an extra training assignment for the clicked population within 10 business days. "
                    "Repeat clickers, defined as two simulations in a rolling year, attend a live clinic. Results are stored without naming people in the all-hands report.",
                ),
                (
                    "EVIDENCE",
                    "Keep the original message, header export, and gateway verdict for 1 year. Do not delete the sample after the user is reassured. "
                    "Version 3.0, effective 2026-03-18, added the 30-minute mailbox isolation clock. Version 2.9 required isolation only by the end of the business day. "
                    "Escalation path: IT support, then security on-call, then the admin incident commander if mail transport must be stopped.",
                ),
            ],
        ),
        csv_record(
            "SEC-003",
            "security",
            "Password and Lockout Standard",
            "password_standard.csv",
            "2.8",
            "2026-01-05",
            PUBLIC,
            "Security Operations",
            ["control_id", "audience", "control", "value", "detail"],
            [
                {
                    "control_id": "PW-01",
                    "audience": "standard_user",
                    "control": "minimum_length",
                    "value": "14",
                    "detail": "Standard workforce passwords must be at least 14 characters. Version 2.7 allowed 12 characters. Version 2.8 raised the minimum to 14 effective 2026-01-05.",
                },
                {
                    "control_id": "PW-02",
                    "audience": "standard_user",
                    "control": "maximum_age_days",
                    "value": "365",
                    "detail": "Standard user passwords expire every 365 days. Users receive a reminder at 14 days and 3 days before expiry.",
                },
                {
                    "control_id": "PW-03",
                    "audience": "standard_user",
                    "control": "history",
                    "value": "12",
                    "detail": "The directory remembers the last 12 passwords. A user cannot reuse any of those 12 values.",
                },
                {
                    "control_id": "PW-04",
                    "audience": "privileged",
                    "control": "minimum_length",
                    "value": "16",
                    "detail": "Privileged accounts, including server administrators and cloud write roles, use a minimum of 16 characters.",
                },
                {
                    "control_id": "PW-05",
                    "audience": "privileged",
                    "control": "maximum_age_days",
                    "value": "180",
                    "detail": "Privileged passwords expire every 180 days. SMS recovery is not available for privileged accounts.",
                },
                {
                    "control_id": "PW-06",
                    "audience": "all",
                    "control": "complexity",
                    "value": "3 of 4 classes",
                    "detail": "Passwords must include at least 3 of these 4 classes: lowercase, uppercase, digits, and symbols.",
                },
                {
                    "control_id": "PW-07",
                    "audience": "all",
                    "control": "lockout",
                    "value": "5 failures then 15 minutes",
                    "detail": "An account locks for 15 minutes after 5 failed passwords. IT support does not clear the lockout early unless the user has passed MFA reset identity checks.",
                },
                {
                    "control_id": "PW-08",
                    "audience": "service_account",
                    "control": "expiry",
                    "value": "exempt with 90-day review",
                    "detail": "Service accounts are exempt from password expiry. The named owner must review the password every 90 days and record the review on ticket type SEC-SVC-REVIEW.",
                },
                {
                    "control_id": "PW-09",
                    "audience": "all",
                    "control": "storage",
                    "value": "approved vault only",
                    "detail": "Passwords are stored in the Harborline vault. Spreadsheets, tickets, and chat are not approved stores. A password found in chat is rotated the same day.",
                },
            ],
        ),
        prose_record(
            "SEC-004",
            "security",
            "Security Incident Severity Runbook",
            "incident_severity_runbook.docx",
            "3.3",
            "2026-07-01",
            OPERATORS,
            "Security Operations",
            [
                (
                    "PURPOSE",
                    "This runbook sets the severity of a security incident and the response clock that goes with it. "
                    "IT support makes the first call. The security on-call analyst confirms or upgrades the severity within 15 minutes of joining. "
                    "Downgrades require the incident commander. Customer-visible symptoms do not automatically set the severity. Data exposure and active attacker control do.",
                ),
                (
                    "SEVERITY DEFINITIONS",
                    "Sev-1 is ransomware, active credential theft, or exposure of customer data. Open a bridge within 15 minutes and notify an executive within 30 minutes. "
                    "Sev-2 is a single production service that is down without confirmed data theft. Respond within 30 minutes. "
                    "Sev-3 is a degraded feature or a contained malware detection on one workstation. Respond within 4 business hours. "
                    "Sev-4 is a security request, such as a log pull or a policy question. Respond within 2 business days.",
                ),
                (
                    "BRIDGE AND CHANNEL",
                    "The war-room channel is #sec-incident. Sev-1 and Sev-2 conversations happen there and on the voice bridge listed in the on-call page. "
                    "Do not debug a Sev-1 incident only in direct messages. Post the severity, the incident commander, and the next update time in the channel. "
                    "Updates for Sev-1 are every 30 minutes until containment. Updates for Sev-2 are every 60 minutes. The status page is updated only by the incident commander.",
                ),
                (
                    "CONTAINMENT BASICS",
                    "Isolate a suspected host from the network before collecting a full disk image, unless security directs a live capture. "
                    "Reset involved passwords and revoke sessions using the MFA and password standards. Preserve mail samples using the phishing procedure rather than forwarding them. "
                    "A ransomware note is Sev-1 even if only one file share is encrypted. Paying a ransom is not an IT support decision.",
                ),
                (
                    "CLOSEOUT",
                    "A Sev-1 or Sev-2 ticket stays open until a short timeline, the containment actions, and the evidence location are attached. "
                    "Lessons-learned meetings for Sev-1 occur within 5 business days. Version 3.3, effective 2026-07-01, set the executive notification clock at 30 minutes. "
                    "Contact security-ops@harborline.example to dispute a severity. The incident commander decision stands during the live event.",
                ),
            ],
        ),
        prose_record(
            "SEC-005",
            "security",
            "Privileged Access Approval Standard",
            "privileged_access_approval.pdf",
            "4.2",
            "2026-08-12",
            ADMINS,
            "Security Operations",
            [
                (
                    "PURPOSE",
                    "This standard is admin-only. It governs membership in highly privileged groups, including Domain Admins, the cloud root-equivalent roles, and the firewall admin role. "
                    "Standing privilege is treated as an incident waiting to happen. Access is granted just in time, recorded, and removed automatically.",
                ),
                (
                    "JUST IN TIME",
                    "Standing membership in Domain Admins is prohibited. Elevation uses privileged identity management. "
                    "The maximum elevation is 8 hours. A request longer than 8 hours is split or denied. "
                    "Domain admin elevation also requires change-advisory-board approval before the window starts, except during a declared Sev-1 where the incident commander may approve verbally and record it within 4 hours. "
                    "The same person cannot be both the requester and the only approver.",
                ),
                (
                    "BREAK GLASS",
                    "Two break-glass accounts exist: BG-01 and BG-02. Their passwords are sealed in the physical safe in HQ room 4B. "
                    "Retrieval requires two-person integrity. Both people sign the safe log. "
                    "The password is rotated after every use and also every 30 days if unused. A break-glass login pages the security admin immediately. "
                    "Using a break-glass account for routine work is a policy violation and is reviewed the next business day.",
                ),
                (
                    "REVIEWS",
                    "Admins recertify the privileged role catalog on the first Monday of each quarter. Roles with no owner are disabled. "
                    "Session recordings for firewall admin and domain admin elevations are retained for 1 year. "
                    "Version 4.2, effective 2026-08-12, removed the 24-hour elevation option that version 4.1 still allowed for project work. The cap is now 8 hours for every group covered by this standard.",
                ),
            ],
        ),
        prose_record(
            "HW-001",
            "hardware",
            "Laptop Refresh Policy",
            "laptop_refresh_policy.md",
            "2.0",
            "2026-02-01",
            PUBLIC,
            "Workplace Technology",
            [
                (
                    "PURPOSE",
                    "Harborline refreshes laptops on a fixed cycle so that employees are not left on unsupported hardware. "
                    "This policy names the standard models, the minimum specification, and the clock for reporting a stolen device.",
                ),
                (
                    "REFRESH CYCLE AND MODELS",
                    "The standard laptop refresh cycle is 36 months from the asset received date. "
                    "The approved models are the Dell Latitude 5450 and the Lenovo ThinkPad T14 Gen 5. "
                    "Both are imaged with Windows 11 23H2. The minimum specification is 16 GB of RAM and a 512 GB SSD. "
                    "A request for a different model is an exception and follows the hardware exception path, which needs admin approval. Employees do not buy their own laptop and expense it.",
                ),
                (
                    "THEFT AND LOSS",
                    "A stolen or lost laptop must be reported within 4 hours to it-assets@harborline.example. "
                    "IT support files a remote wipe as soon as the report is received and disables the VPN certificate. "
                    "The HQ loaner pool holds 12 units. A loaner is issued for up to 15 business days while a replacement is prepared. "
                    "Theft replacement of a company asset requires a police report number before the new laptop is assigned as a permanent asset.",
                ),
                (
                    "RETURN",
                    "On the last day of employment the laptop, power supply, and dock are returned to workplace technology. "
                    "A device that is more than 30 days overdue is treated as lost. Managers see the overdue list every Monday. "
                    "Personal data should not be stored on the laptop. The refresh image does not migrate local folders that sit outside the company sync client.",
                ),
                (
                    "REVISION",
                    "Version 1.9 listed a 48-month cycle and a 256 GB minimum disk. Version 2.0, effective 2026-02-01, set the cycle at 36 months and the disk minimum at 512 GB. "
                    "Questions go to workplace-tech@harborline.example.",
                ),
            ],
        ),
        prose_record(
            "HW-002",
            "hardware",
            "Peripheral and Docking Standards",
            "peripheral_standards.txt",
            "1.9",
            "2025-11-01",
            PUBLIC,
            "Workplace Technology",
            [
                (
                    "PURPOSE",
                    "Employees may request the peripherals on this list through the service desk. Devices that are not listed are not connected to a Harborline laptop. "
                    "The standard exists so that docks, monitors, and headsets work with the managed image and so that removable storage cannot bypass data controls.",
                ),
                (
                    "APPROVED DEVICES",
                    "Approved monitors are the Dell U2723QE, a 27-inch display, and the LG 27UP850. "
                    "The approved docking station is the Dell WD22TB4. The approved headset is the Jabra Evolve2 65. "
                    "One dock and one headset are issued per employee every 24 months. A second monitor is available for roles that the manager marks as design or finance analysis. "
                    "Keyboards and mice from the same catalog are replaced when they fail and are not on the 24-month clock.",
                ),
                (
                    "REMOVABLE STORAGE",
                    "Personal USB mass storage is blocked by device-control policy USB-BLOCK-01. "
                    "That policy blocks USB storage, SD cards, and portable hard disks. Keyboards, mice, and the approved headset are allowed. "
                    "IT support does not hand out a local administrator exception to copy files onto a thumb drive. File transfer uses the company sync client or an approved ticket attachment.",
                ),
                (
                    "SETUP",
                    "Connect the Dell WD22TB4 to power before connecting it to the laptop. Use the supplied USB-C cable, not a charge-only phone cable. "
                    "If the Dell U2723QE or LG 27UP850 stays dark, reseat the cable and then start ticket type HW-DOCK. Include the laptop asset tag and the dock service tag. "
                    "Firmware for the dock is pushed by the endpoint team on the same ring as workstation patches.",
                ),
                (
                    "REVISION",
                    "Version 1.9, effective 2025-11-01, replaced the previous WD19 dock with the Dell WD22TB4. Existing WD19 units are retired at the next laptop refresh and are not reissued. "
                    "Contact workplace-tech@harborline.example for a failed peripheral.",
                ),
            ],
        ),
        csv_record(
            "HW-003",
            "hardware",
            "Asset Tag and Inventory Rules",
            "asset_tag_register.csv",
            "1.4",
            "2026-04-15",
            OPERATORS,
            "Workplace Technology",
            ["rule_id", "topic", "value", "detail"],
            [
                {
                    "rule_id": "AST-R1",
                    "topic": "tag_format",
                    "value": "AST-######",
                    "detail": "Physical asset tags use the prefix AST- followed by exactly 6 digits. Example shape: AST-104428. Handwritten numbers are not valid tags.",
                },
                {
                    "rule_id": "AST-R2",
                    "topic": "system_of_record",
                    "value": "ServiceNow alm_hardware",
                    "detail": "Register the asset in ServiceNow table alm_hardware within 1 business day of receipt. The tag, serial, model, and assigned user are required fields.",
                },
                {
                    "rule_id": "AST-R3",
                    "topic": "theft_replacement",
                    "value": "police report number required",
                    "detail": "A theft replacement is not shipped until the ticket contains a police report number. The report number is stored on the asset record, not only in email.",
                },
                {
                    "rule_id": "AST-R4",
                    "topic": "annual_audit",
                    "value": "October",
                    "detail": "The physical asset audit runs every October. Custodians confirm or dispute each assigned asset during that month.",
                },
                {
                    "rule_id": "AST-R5",
                    "topic": "missing_asset",
                    "value": "10 business days",
                    "detail": "An asset that cannot be located is marked lost after 10 business days. The manager and workplace technology both sign the lost-asset note.",
                },
                {
                    "rule_id": "AST-R6",
                    "topic": "spare_pool",
                    "value": "HQ cage",
                    "detail": "Unassigned laptops stay in the HQ cage. Removing a spare without an assignment update in alm_hardware is an audit finding.",
                },
                {
                    "rule_id": "AST-R7",
                    "topic": "label_damage",
                    "value": "reprint within 2 business days",
                    "detail": "A damaged or missing label is reprinted within 2 business days. Do not invent a new number. Reuse the existing AST tag.",
                },
                {
                    "rule_id": "AST-R8",
                    "topic": "transfer",
                    "value": "same-day record update",
                    "detail": "When a laptop moves between employees, IT support updates alm_hardware the same day. The previous user remains the custodian until that update is saved.",
                },
            ],
        ),
        prose_record(
            "HW-004",
            "hardware",
            "Follow-Me Printing Runbook",
            "follow_me_printing.docx",
            "2.2",
            "2026-05-20",
            OPERATORS,
            "Workplace Technology",
            [
                (
                    "PURPOSE",
                    "Harborline uses follow-me printing so that jobs are released only when the employee is at the device. "
                    "IT support uses this runbook to enroll a printer, clear a stuck queue, and explain color approval. Direct IP printing to a floor printer is not offered.",
                ),
                (
                    "QUEUE AND SERVER",
                    "The default queue is SECURE-PRINT-01. The print server is PRN-HQ-01 at address 10.30.8.20. "
                    "Users print to that queue from the managed image. The job stays on the server until a badge tap at a floor device releases it. "
                    "Unreleased jobs purge after 24 hours. IT support does not extend the purge time for a single user. "
                    "The default release format is duplex black and white.",
                ),
                (
                    "COLOR AND BADGES",
                    "Color printing requires a manager approval code. The code is entered at the device after the badge tap. "
                    "Codes expire after 30 days and are issued by workplace technology, not by the helpdesk contractor. "
                    "A badge that fails twice is sent to the identity team. IT support does not keep a master badge. Guest badges cannot release prints.",
                ),
                (
                    "REPAIR",
                    "When a device jams or shows offline, IT support checks the queue on PRN-HQ-01 before replacing hardware. "
                    "A printer that has been offline for more than one business day is marked degraded in the floor list. "
                    "Toner is stocked as black, cyan, magenta, and yellow for the HQ fleet. Branch offices keep black only and file HW-PRINT for color supplies. "
                    "Version 2.2, effective 2026-05-20, moved the queue name from PRINT-HQ to SECURE-PRINT-01.",
                ),
                (
                    "PRIVACY",
                    "Abandoned pages are placed in the shred bin beside the device, not in the recycling bin. "
                    "IT support must not open a held job to read its contents while troubleshooting. Use the job ID and the owner display name only. "
                    "Questions about this runbook go to workplace-tech@harborline.example.",
                ),
            ],
        ),
        prose_record(
            "HW-005",
            "hardware",
            "Media Disposal and Destruction Standard",
            "media_disposal_standard.pdf",
            "3.1",
            "2026-06-30",
            ADMINS,
            "Workplace Technology",
            [
                (
                    "PURPOSE",
                    "This standard is admin-only. It covers disks and other media that leave Harborline custody, whether for reuse, return-to-vendor, or destruction. "
                    "IT support may collect the media. Only an admin in the Hardware Admin role may sign the disposal ticket.",
                ),
                (
                    "WIPING",
                    "Drives that will be reused are wiped to NIST SP 800-88 Clear before they are returned to the spare pool. "
                    "A drive that fails the wipe, or that held data from a Sev-1 incident, is not reused. It is sent for physical destruction. "
                    "Clear is the method named in this standard. A quick format does not meet NIST SP 800-88 Clear and is rejected.",
                ),
                (
                    "DESTRUCTION AND RECORDS",
                    "The destruction vendor is GreenShred Synthetic Ltd. Pickup is scheduled on the second Friday of each month. "
                    "Certificates of destruction are retained for 7 years in the GRC vault. The certificate must list the asset tag or the drive serial. "
                    "A pickup without a certificate is treated as an open disposal until the vendor supplies the document. The Hardware Admin chases the certificate within 10 business days.",
                ),
                (
                    "ROLES",
                    "IT support may pull a disk and store it in the locked cage. IT support may not sign the disposal ticket and may not hand media to the vendor. "
                    "The Hardware Admin signs, watches the chain of custody, and uploads the certificate. Two people attend the pickup. "
                    "Version 3.1, effective 2026-06-30, added the rule that Sev-1 media is always destroyed rather than wiped and reused.",
                ),
            ],
        ),
        prose_record(
            "SW-001",
            "software",
            "Approved Software Catalog",
            "approved_software_catalog.md",
            "6.0",
            "2026-09-01",
            PUBLIC,
            "Software Asset Management",
            [
                (
                    "PURPOSE",
                    "This catalog lists software employees may install on a Harborline laptop. Anything not listed is unapproved until an exception exists. "
                    "Installation is done from Company Portal. A setup executable from a website or a chat attachment is not an approved install path.",
                ),
                (
                    "STANDARD APPLICATIONS",
                    "Approved browsers are Microsoft Edge and Google Chrome on the enterprise channel. "
                    "The standard meeting client is Zoom Workplace. Microsoft 365 E3 is the collaboration suite. Slack is not approved. "
                    "Visual Studio Code is allowed. JetBrains products require a license-pool request and are not self-installed from the vendor site. "
                    "Unlisted software is blocked by AppLocker policy APPLOCK-STD.",
                ),
                (
                    "REMOTE ACCESS TOOLS",
                    "AnyDesk and personal TeamViewer are prohibited. They are blocked by APPLOCK-STD and by the firewall egress list. "
                    "Vendor support sessions use the approved remote-assist tool inside the service desk, which the employee starts. "
                    "An employee must not give a vendor a persistent unattended password. The session ends when the ticket is resolved.",
                ),
                (
                    "UPDATES",
                    "Browsers and Zoom follow the workstation patch ring. Employees do not disable updates to stay on an old plugin. "
                    "A browser extension must be on the extension allow list. The allow list currently contains the company password-vault extension and the single sign-on extension. "
                    "Other extensions are removed at the next compliance scan, which runs daily.",
                ),
                (
                    "REVISION",
                    "Version 6.0, effective 2026-09-01, removed Slack and added the explicit ban on AnyDesk and personal TeamViewer. "
                    "Version 5.4 had listed Slack as tolerated for external communities. That tolerance has ended. "
                    "Catalog questions go to software-asset@harborline.example.",
                ),
            ],
        ),
        prose_record(
            "SW-002",
            "software",
            "Software Request Procedure",
            "software_request_procedure.txt",
            "2.5",
            "2026-03-01",
            PUBLIC,
            "Software Asset Management",
            [
                (
                    "PURPOSE",
                    "Employees use this procedure to obtain software. Catalog items and non-catalog items follow different paths. "
                    "Buying a license on a personal card and expensing it does not make the software approved.",
                ),
                (
                    "CATALOG REQUESTS",
                    "Items already in the approved catalog are requested in Company Portal and are auto-approved. "
                    "The install begins on the next device check-in. Most catalog installs finish the same day. "
                    "If Company Portal shows a failure, the employee files a ticket and includes the application name and the time of the attempt. IT support does not email installers around the portal.",
                ),
                (
                    "NON-CATALOG REQUESTS",
                    "Software that is not in the catalog uses form SW-REQ. The manager approves first. IT support reviews the request second. "
                    "Standard fulfillment for an approved non-catalog request is 3 business days. "
                    "A request whose cost is over 500 US dollars per year also needs finance approval and admin approval before purchase. "
                    "Trial licenses last a maximum of 30 days. A trial that is still installed on day 31 is removed by the compliance scan.",
                ),
                (
                    "DENIALS",
                    "A request is denied when the same capability already exists in Microsoft 365 E3 or Zoom Workplace, when the vendor will not sign the company data terms, or when the tool is on the prohibited list. "
                    "The prohibited list includes AnyDesk, personal TeamViewer, and unlicensed remote-control tools. "
                    "Denied requests can be appealed once to software asset management within 10 business days.",
                ),
                (
                    "REVISION",
                    "Version 2.5, effective 2026-03-01, set the non-catalog fulfillment target at 3 business days and the trial cap at 30 days. "
                    "The previous target was 10 business days. Contact software-asset@harborline.example for form SW-REQ help.",
                ),
            ],
        ),
        csv_record(
            "SW-003",
            "software",
            "License Pool Inventory",
            "license_pool_inventory.csv",
            "1.7",
            "2026-10-01",
            OPERATORS,
            "Software Asset Management",
            ["pool_id", "product", "seats", "annual_internal_charge_usd", "reclaim_after_days", "detail"],
            [
                {
                    "pool_id": "LIC-ACROBAT",
                    "product": "Adobe Acrobat Pro",
                    "seats": "40",
                    "annual_internal_charge_usd": "180",
                    "reclaim_after_days": "45",
                    "detail": "The Adobe Acrobat Pro pool has 40 seats. The internal charge is 180 US dollars per seat per year. Unused seats are reclaimed after 45 days.",
                },
                {
                    "pool_id": "LIC-VISIO",
                    "product": "Microsoft Visio Plan 2",
                    "seats": "25",
                    "annual_internal_charge_usd": "120",
                    "reclaim_after_days": "45",
                    "detail": "The Microsoft Visio Plan 2 pool has 25 seats. The internal charge is 120 US dollars per seat per year. Waitlist order is first in, first out.",
                },
                {
                    "pool_id": "LIC-JB",
                    "product": "JetBrains All Products",
                    "seats": "30",
                    "annual_internal_charge_usd": "250",
                    "reclaim_after_days": "45",
                    "detail": "The JetBrains All Products pool has 30 seats. The internal charge is 250 US dollars per seat per year. A seat with no launch for 45 days returns to the pool.",
                },
                {
                    "pool_id": "LIC-RULE",
                    "product": "Waitlist policy",
                    "seats": "n/a",
                    "annual_internal_charge_usd": "0",
                    "reclaim_after_days": "45",
                    "detail": "When a pool is full, IT support adds the requester to a first-in-first-out waitlist. Positions are not traded. Managers cannot reserve a future seat.",
                },
                {
                    "pool_id": "LIC-OWNER",
                    "product": "Pool owner",
                    "seats": "n/a",
                    "annual_internal_charge_usd": "0",
                    "reclaim_after_days": "45",
                    "detail": "Software Asset Management owns every pool in this inventory. IT support assigns and reclaims seats. Admins approve a pool-size increase.",
                },
                {
                    "pool_id": "LIC-DATE",
                    "product": "Inventory effective point",
                    "seats": "n/a",
                    "annual_internal_charge_usd": "0",
                    "reclaim_after_days": "45",
                    "detail": "Seat counts in version 1.7 are the counts effective 2026-10-01. Do not quote an older spreadsheet. This CSV is the source of truth for the three pools above.",
                },
            ],
        ),
        prose_record(
            "SW-004",
            "software",
            "Patch Tuesday Workstation and Server Runbook",
            "patch_tuesday_runbook.docx",
            "4.4",
            "2026-08-01",
            OPERATORS,
            "Software Asset Management",
            [
                (
                    "PURPOSE",
                    "IT support follows this runbook for monthly operating-system and application patches. "
                    "The schedule is anchored to Patch Tuesday, which is the second Tuesday of the month. Employees should leave laptops online overnight during the reboot window.",
                ),
                (
                    "WORKSTATION RINGS",
                    "The pilot ring is 5 percent of workstations and receives patches on Patch Tuesday itself. "
                    "The broad ring deploys 7 days after Patch Tuesday. "
                    "A critical zero-day that security marks as actively exploited deploys to the broad ring within 48 hours, skipping the rest of the 7-day wait. "
                    "The workstation reboot window is 22:00 to 06:00 local time. A deferral may last at most 14 days and needs the manager's approval on the ticket.",
                ),
                (
                    "SERVERS",
                    "Servers are patched on the Saturday after Patch Tuesday between 01:00 and 05:00 UTC. "
                    "The server owner must confirm the maintenance message by Friday at 16:00 UTC or the server stays in the following week's catch-up group. "
                    "Database failover is tested in staging on the Thursday before that Saturday. Production failover during the window is performed only if the staging test passed.",
                ),
                (
                    "FAILURES",
                    "A workstation that fails three times is pulled into the manual queue. IT support contacts the user within 2 business days. "
                    "A failed server patch is rolled back before 05:00 UTC if the health check is red. The rollback is a Sev-2 if the service does not return. "
                    "Version 4.4, effective 2026-08-01, set the broad-ring delay at 7 days. Version 4.3 used a 14-day broad ring.",
                ),
                (
                    "REPORTING",
                    "Compliance is measured the Monday after the broad ring. The target is 95 percent of workstations at or above the current baseline. "
                    "The report goes to software asset management and to the admin patch channel. Individual names are included only for devices under 80 percent for two consecutive months.",
                ),
            ],
        ),
        prose_record(
            "SW-005",
            "software",
            "Software Exception Approval Matrix",
            "software_exception_matrix.pdf",
            "1.3",
            "2026-09-15",
            ADMINS,
            "Software Asset Management",
            [
                (
                    "PURPOSE",
                    "This matrix is admin-only. It authorizes a temporary departure from the approved software catalog. "
                    "An exception is not a silent standard. It has an owner, a compensating control, and a hard end date.",
                ),
                (
                    "LIMITS",
                    "An exception lasts at most 90 days. The ticket needs admin sign-off, a compensating control ID, and an expiry date before the software is allowed through AppLocker. "
                    "Exceptions are recorded in register EXC-SW. Silent renewal is prohibited. "
                    "An expired exception is removed within 2 business days. IT support runs that removal. The admin confirms the register row is closed.",
                ),
                (
                    "COMPENSATING CONTROLS",
                    "Every exception names a control such as a dedicated VLAN, a disabled outbound path, or extra logging. "
                    "A business reason without a control ID is incomplete and must not be approved. "
                    "Exceptions for AnyDesk, personal TeamViewer, or another unattended remote-access tool are not available under this matrix. Those tools stay prohibited.",
                ),
                (
                    "REVIEW",
                    "The admin reviews EXC-SW every Monday. Rows inside 14 days of expiry are either replaced with a catalog product or scheduled for removal. "
                    "Version 1.3, effective 2026-09-15, cut the maximum duration from 180 days to 90 days. Older exceptions that still show 180 days are corrected at the next Monday review.",
                ),
            ],
        ),
        prose_record(
            "CLD-001",
            "cloud_devops",
            "AWS Access Policy",
            "aws_access_policy.md",
            "3.5",
            "2026-07-15",
            PUBLIC,
            "Cloud Platform",
            [
                (
                    "PURPOSE",
                    "Harborline uses Amazon Web Services for selected production and non-production workloads. "
                    "This policy tells every employee how access is granted. Console passwords are not shared, and root credentials are not a daily login.",
                ),
                (
                    "ACCOUNTS AND LOGIN",
                    "Access uses IAM Identity Center. The production account ID is 100000000001. Staging is 100000000002. Development is 100000000003. "
                    "The log-archive account is 100000000004. Employees start at the Identity Center portal, not at a long-lived access key pasted into a laptop profile. "
                    "Allowed regions are eu-west-1 and us-east-1 only. A resource in any other region is treated as unauthorized and is shut down by the cloud admin.",
                ),
                (
                    "PRODUCTION WRITE",
                    "Developers receive ReadOnly access in production by default. "
                    "Write access uses the permission set Prod-Write, which lasts 4 hours and then expires. "
                    "There is no standing production write role for an individual. Root-account multi-factor authentication is a hardware key stored in the HQ safe. "
                    "The root account is not used for deployments. CloudTrail logs are retained for 365 days in the log-archive account.",
                ),
                (
                    "KEYS AND LAPTOPS",
                    "Long-lived access keys are not created for people. A service that needs a key uses a workload role. "
                    "An access key found in source code is revoked the same day and the secret is rotated. The commit is removed from the default branch with security present. "
                    "Local AWS configuration files must not contain production keys. IT support can help delete a bad profile but cannot mint a new permanent key.",
                ),
                (
                    "REVISION",
                    "Version 3.5, effective 2026-07-15, set the Prod-Write lifetime at 4 hours. Version 3.4 allowed 12 hours. "
                    "Questions go to cloud-platform@harborline.example. Account IDs in this policy are synthetic.",
                ),
            ],
        ),
        prose_record(
            "CLD-002",
            "cloud_devops",
            "CI/CD Branch and Release Standards",
            "cicd_branch_standards.txt",
            "2.6",
            "2026-04-20",
            PUBLIC,
            "Cloud Platform",
            [
                (
                    "PURPOSE",
                    "This standard describes how Harborline application code moves from a change to production. "
                    "It applies to repositories in the company source host. A personal repository is not a production path.",
                ),
                (
                    "BRANCH RULES",
                    "The default branch is main. Merging to main requires 2 approving reviews and a green pipeline. "
                    "Direct pushes to main are blocked. Force-push on main is blocked. "
                    "Reviews from the author do not count toward the 2 approvals. At least one approval must come from a person who is not on the same story, when a second reviewer exists on the team.",
                ),
                (
                    "PIPELINE GATES",
                    "The pipeline runs Semgrep for static analysis. A failed Semgrep check blocks the merge. "
                    "Dependency alerts must be triaged before release. A critical dependency advisory blocks the production tag. "
                    "The pipeline identity is a workload role. Developers do not paste cloud keys into pipeline variables. Secrets live in the pipeline secret store.",
                ),
                (
                    "PRODUCTION RELEASE",
                    "Production deploys only from tags that match vX.Y.Z, for example v2.4.0. A branch deploy to production is not allowed. "
                    "The production deploy window is weekdays from 10:00 to 16:00 UTC, except during the month-end freeze defined by the production change standard. "
                    "A rollback uses the previous immutable tag. Hotfixes still require the 2 reviews, unless a Sev-1 incident commander records an emergency override.",
                ),
                (
                    "REVISION",
                    "Version 2.6, effective 2026-04-20, raised the review count from 1 to 2 and named Semgrep as the required static-analysis check. "
                    "Contact cloud-platform@harborline.example when a repository cannot enable these controls. The repository stays out of production until it can.",
                ),
            ],
        ),
        csv_record(
            "CLD-003",
            "cloud_devops",
            "Production On-Call Rotation",
            "oncall_rotation.csv",
            "1.8",
            "2026-11-01",
            OPERATORS,
            "Cloud Platform",
            ["rota_id", "item", "value", "detail"],
            [
                {
                    "rota_id": "OC-01",
                    "item": "shift_length",
                    "value": "7 days",
                    "detail": "The primary on-call shift lasts 7 days and starts on Monday at 09:00 UTC. The secondary shift follows the same clock.",
                },
                {
                    "rota_id": "OC-02",
                    "item": "acknowledge_sla",
                    "value": "15 minutes",
                    "detail": "The primary must acknowledge a page within 15 minutes. If there is no acknowledgement, the page escalates to the admin on call.",
                },
                {
                    "rota_id": "OC-03",
                    "item": "paging_service",
                    "value": "IT-HELPDESK-PROD",
                    "detail": "Pages are sent by the PagerDuty service named IT-HELPDESK-PROD. Personal phone numbers are not a substitute for the service.",
                },
                {
                    "rota_id": "OC-04",
                    "item": "handover",
                    "value": "Sunday 16:00 UTC",
                    "detail": "The outgoing primary writes the handover note by Sunday 16:00 UTC. The note lists open incidents, fragile services, and expected changes.",
                },
                {
                    "rota_id": "OC-05",
                    "item": "compensation",
                    "value": "1 day off after a Sev-1 week",
                    "detail": "A primary who worked a week that included a Sev-1 page receives 1 compensatory day off, scheduled with the manager within 20 business days.",
                },
                {
                    "rota_id": "OC-06",
                    "item": "coverage_gap",
                    "value": "admin fills the gap",
                    "detail": "If the primary is unavailable for more than 2 hours, the secondary becomes primary and an admin is told. Leaving the rotation empty is not allowed.",
                },
                {
                    "rota_id": "OC-07",
                    "item": "effective",
                    "value": "2026-11-01",
                    "detail": "These rotation rules are version 1.8 effective 2026-11-01. The acknowledgement SLA in version 1.7 was 30 minutes. It is now 15 minutes.",
                },
            ],
        ),
        prose_record(
            "CLD-004",
            "cloud_devops",
            "Backup and Restore Runbook",
            "backup_and_restore.docx",
            "3.0",
            "2026-05-12",
            OPERATORS,
            "Cloud Platform",
            [
                (
                    "PURPOSE",
                    "IT support uses this runbook to check backups and to request a restore. "
                    "A backup that has not been restored in a test is not treated as proven. Production data is not copied to a laptop for convenience.",
                ),
                (
                    "DATABASE BACKUPS",
                    "Production databases are backed up every 6 hours to vault BKP-PROD-01. Retention is 35 days. "
                    "The recovery time objective is 4 hours. The recovery point objective is 6 hours. "
                    "Those two numbers are the commitment IT support quotes to a service owner. A tighter objective requires a design change approved by a cloud admin, not a promise in a ticket.",
                ),
                (
                    "FILES AND IMMUTABILITY",
                    "File shares are backed up daily. File-share retention is 90 days. "
                    "Backups in BKP-PROD-01 are locked immutable for 14 days so that a compromised admin account cannot delete the newest points. "
                    "After 14 days the normal retention schedule applies. A request to shorten the immutable lock is denied under this version.",
                ),
                (
                    "RESTORE TESTS AND LIVE RESTORES",
                    "A restore test runs on the first Wednesday of each month. The ticket prefix is RST-TEST. "
                    "The test restores a non-production copy and checks a documented query or file count. A failed test is a Sev-2 for the backup service. "
                    "A live production restore needs the service owner and an IT support operator. It is scheduled inside the RTO of 4 hours from the decision to restore. "
                    "Version 3.0, effective 2026-05-12, set database retention at 35 days. Version 2.9 used 14 days.",
                ),
                (
                    "REQUEST PATH",
                    "Open a ticket with the system name, the desired point in time, and the reason. "
                    "IT support confirms the point exists in BKP-PROD-01 before giving an arrival estimate. "
                    "Contact cloud-platform@harborline.example if the vault itself is unavailable. That condition is a Sev-1 for the backup service.",
                ),
            ],
        ),
        prose_record(
            "CLD-005",
            "cloud_devops",
            "Production Change Approval Standard",
            "production_change_approval.pdf",
            "5.0",
            "2026-10-15",
            ADMINS,
            "Cloud Platform",
            [
                (
                    "PURPOSE",
                    "This standard is admin-only. It covers changes to production cloud accounts, production pipelines, and customer-facing services. "
                    "IT support may draft the plan. An admin approves it. A production change without the approval recorded here is rolled back.",
                ),
                (
                    "STANDARD CHANGES",
                    "A standard production change needs one admin approval, a written rollback plan, and a lead time of 3 business days. "
                    "The change-advisory board meets on Wednesday at 15:00 UTC. Changes that miss that meeting wait for the next Wednesday unless they qualify as emergency. "
                    "Change IDs use the prefix CHG- followed by six digits. The implementer and the approving admin must be different people.",
                ),
                (
                    "FREEZE AND EMERGENCY",
                    "The month-end freeze covers the last 3 business days of the month. "
                    "Overriding the freeze requires two admin approvals and is limited to Sev-1 work. "
                    "An emergency change may start with verbal admin approval. The ticket must be written within 4 hours of that verbal approval. "
                    "An emergency change that has no ticket after 4 hours is recorded as unauthorized even if the technical result was good.",
                ),
                (
                    "EVIDENCE",
                    "The ticket contains the deployment tag, the rollback tag, the customer impact, and the verification step. "
                    "Chat approval is copied into the ticket by the admin before the window. Pipeline logs are kept with the change for 1 year. "
                    "Version 5.0, effective 2026-10-15, added the rule that freeze overrides need two admins and a Sev-1 declaration. Version 4.6 allowed a single admin to override the freeze.",
                ),
            ],
        ),
    ]


def write_document(record: dict) -> None:
    path = RAW_ROOT / record["category"] / record["filename"]
    if record["kind"] == "csv":
        write_csv(
            path,
            record["version"],
            record["effective_date"],
            record["fieldnames"],
            record["rows"],
        )
        return
    extension = Path(record["filename"]).suffix.lower()
    if extension in {".md", ".txt"}:
        write_text(path, record["body"])
    elif extension == ".docx":
        write_docx(path, record["title"], record["body"])
    elif extension == ".pdf":
        write_pdf(path, record["title"], record["body"])
    else:
        raise ValueError(f"Unsupported filename: {record['filename']}")


def write_metadata(records: list[dict]) -> None:
    META_PATH.parent.mkdir(parents=True, exist_ok=True)
    with META_PATH.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=META_COLUMNS, lineterminator="\n")
        writer.writeheader()
        for record in records:
            writer.writerow({column: record[column] for column in META_COLUMNS})


def main() -> None:
    records = documents()
    if len(records) != 25:
        raise SystemExit(f"Expected 25 documents, defined {len(records)}")
    for record in records:
        write_document(record)
    write_metadata(records)
    counts: dict[str, int] = {}
    extensions: dict[str, int] = {}
    for record in records:
        counts[record["category"]] = counts.get(record["category"], 0) + 1
        extension = Path(record["filename"]).suffix.lower()
        extensions[extension] = extensions.get(extension, 0) + 1
    print(f"Wrote {len(records)} documents")
    print(f"Metadata: {META_PATH}")
    for category in sorted(counts):
        print(f"  {category}: {counts[category]}")
    print(
        "Formats: "
        + ", ".join(f"{extension}={count}" for extension, count in sorted(extensions.items()))
    )


if __name__ == "__main__":
    main()
