import json, sys
# Refactor V1 (advisory ADV-04): RETIRED stale generator (CLAUDE.md: never re-run). It would overwrite live PBQs with
# stale definitions and write no content-version rows, so it refuses to run at all.
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from security_plus_engine.content_versions import DATA_ROOT, retired_tool_guard  # noqa: E402
retired_tool_guard(Path(__file__).stem, [DATA_ROOT])
REVIEW = {"batch": "pbq-prototypes-v1", "status": "independent_agent_reviewed", "independently_verified": False}
SRC = "Original Security+ SY0-701 practice PBQ (Claude Code, 2026-11-07); not a CompTIA item"
def C(i, label): return {"id": i, "label": label}

hosts = ["any", "internet", "web_server", "mail_relay", "user_lan", "mgmt_lan", "mail_server", "db_server"]
services = ["any", "https", "http", "smtp", "ssh", "sql", "rdp", "dns"]
def flow(i, s, d, svc, exp, why): return {"id": i, "source": s, "destination": d, "service": svc, "expected": exp, "explanation": why}
def rule(a, s, d, svc): return {"action": a, "source": s, "destination": d, "service": svc}

pbq1 = {
 "pbq_id": "PBQ-0001", "title": "Screened subnet firewall rule base",
 "objective_ids": ["4.5", "3.2"], "concept_ids": ["4.5-C29", "4.5-C02", "4.5-C03", "4.5-C04", "4.5-C05", "3.2-C02"],
 "acronym_ids": ["ACR-002", "ACR-105", "ACR-106", "ACR-261", "ACR-275", "ACR-271"],
 "difficulty": "hard", "estimated_minutes": 8, "source": SRC,
 "scenario": "A retailer is rebuilding the rule base on the firewall that separates the internet, a screened subnet (web_server, mail_relay) and the internal network (user_lan, mgmt_lan, mail_server, db_server). Each internal subnet and server sits on its own firewall interface, so traffic between any two of them also passes through this firewall. The firewall is stateful: return traffic for permitted connections is allowed automatically, and rules are evaluated top to bottom with the first match applied. Anything that matches no rule is denied.",
 "constraints": [
   "Internet users must reach the public web site on web_server using HTTPS only.",
   "Inbound internet mail must be delivered to mail_relay, which forwards it to the internal mail_server. The internet must never reach mail_server directly.",
   "Employees on user_lan may browse internet web sites over HTTPS.",
   "Administrators on mgmt_lan, and only they, manage web_server and mail_relay over SSH. Internal servers are managed through a separate out-of-band network.",
   "Outbound internet mail is sent by a cloud email service and is out of scope for this firewall.",
   "Name resolution is provided by a resolver outside this firewall's scope, so no DNS rule is needed.",
   "web_server reads order data from db_server using its SQL database service.",
   "No other connection is required. Apply least privilege: anything not required must be blocked."],
 "exhibits": [
   {"title": "Current rule base (under review)", "type": "table", "columns": ["#", "Action", "Source", "Destination", "Service"],
    "rows": [["R1", "allow", "any", "web_server", "any"], ["R2", "allow", "internet", "mail_relay", "smtp"],
             ["R3", "allow", "user_lan", "any", "any"], ["R4", "deny", "internet", "any", "any"],
             ["R5", "allow", "mgmt_lan", "mail_relay", "ssh"]]}],
 "tasks": [
  {"task_id": "T1", "kind": "multi_select", "points": 2, "select_count": 2,
   "prompt": "Review the current rule base. Select the TWO rules that most clearly violate the stated requirements by allowing far more than is needed.",
   "choices": [C("R1", "R1 allow any -> web_server any"), C("R2", "R2 allow internet -> mail_relay smtp"),
               C("R3", "R3 allow user_lan -> any any"), C("R4", "R4 deny internet -> any any"),
               C("R5", "R5 allow mgmt_lan -> mail_relay ssh")],
   "solution": ["R1", "R3"],
   "explanations": {
     "R1": "Violates least privilege: any source, including the internet, can reach every service on web_server (SSH, HTTP, RDP), not just HTTPS.",
     "R2": "Matches a requirement: inbound mail is delivered to the relay only.",
     "R3": "Violates least privilege: employees can reach every internal server and every internet service on any port, not just HTTPS browsing.",
     "R4": "A broad deny for internet sources is consistent with default-deny; it does not grant access. (It is redundant with the implicit deny but not a violation.)",
     "R5": "Matches a requirement: SSH management of the relay from the management subnet."}},
  {"task_id": "T2", "kind": "rule_table", "points": 8, "max_rules": 8, "default_action": "deny",
   "prompt": "Build a replacement rule base (up to 8 rules, evaluated top to bottom) that meets every requirement. Use 'any' only where it does not open more than is needed. Unmatched traffic is denied.",
   "columns": {"action": ["allow", "deny"], "source": hosts, "destination": hosts, "service": services},
   "reference_solution": [rule("allow", "internet", "web_server", "https"), rule("allow", "internet", "mail_relay", "smtp"),
                          rule("allow", "mail_relay", "mail_server", "smtp"), rule("allow", "user_lan", "internet", "https"),
                          rule("allow", "mgmt_lan", "web_server", "ssh"), rule("allow", "mgmt_lan", "mail_relay", "ssh"),
                          rule("allow", "web_server", "db_server", "sql")],
   "test_flows": [
     flow("F01", "internet", "web_server", "https", "allow", "Required: public HTTPS to the web site."),
     flow("F02", "internet", "mail_relay", "smtp", "allow", "Required: inbound mail goes to the relay in the screened subnet."),
     flow("F03", "mail_relay", "mail_server", "smtp", "allow", "Required: the relay forwards mail inward."),
     flow("F04", "user_lan", "internet", "https", "allow", "Required: employee HTTPS browsing."),
     flow("F05", "mgmt_lan", "web_server", "ssh", "allow", "Required: administrators manage the web server."),
     flow("F06", "mgmt_lan", "mail_relay", "ssh", "allow", "Required: administrators manage the relay."),
     flow("F07", "web_server", "db_server", "sql", "allow", "Required: the web tier reads order data."),
     flow("F08", "internet", "web_server", "http", "deny", "HTTPS only: cleartext HTTP to the web site is not required."),
     flow("F09", "internet", "web_server", "ssh", "deny", "Management from the internet is not allowed; only mgmt_lan uses SSH."),
     flow("F10", "internet", "mail_server", "smtp", "deny", "The internet must never reach the internal mail server directly."),
     flow("F11", "internet", "db_server", "sql", "deny", "The database is reachable only from the web tier."),
     flow("F12", "user_lan", "web_server", "ssh", "deny", "Only administrators on mgmt_lan may use SSH to screened-subnet hosts."),
     flow("F13", "user_lan", "db_server", "sql", "deny", "Employees have no requirement to query the database directly."),
     flow("F14", "user_lan", "internet", "rdp", "deny", "Browsing is HTTPS only; outbound RDP is not required."),
     flow("F15", "web_server", "user_lan", "rdp", "deny", "A screened-subnet host must not initiate connections into the user network."),
     flow("F16", "mail_relay", "db_server", "sql", "deny", "Only the web server needs the database."),
     flow("F17", "web_server", "internet", "https", "deny", "Outbound connections from the web server are not required, so least privilege blocks them."),
     flow("F18", "mgmt_lan", "db_server", "rdp", "deny", "Management access was required only for the screened-subnet hosts, over SSH."),
     flow("F19", "internet", "mail_relay", "https", "deny", "The relay offers only SMTP to the internet; HTTPS is for the web server alone."),
     flow("F20", "internet", "mail_relay", "ssh", "deny", "SSH management of the relay is allowed only from mgmt_lan."),
     flow("F21", "mail_relay", "internet", "smtp", "deny", "Outbound mail is out of scope (handled by a cloud service), so the relay needs no outbound SMTP."),
     flow("F22", "mail_relay", "mail_server", "ssh", "deny", "The relay may only hand mail to the internal server, not open management sessions."),
     flow("F23", "user_lan", "mgmt_lan", "https", "deny", "Employees' HTTPS is for internet sites, not lateral access to the management network."),
     flow("F24", "mgmt_lan", "db_server", "ssh", "deny", "SSH management was required only for the screened-subnet hosts."),
     flow("F25", "mgmt_lan", "web_server", "rdp", "deny", "Management uses SSH only."),
     flow("F26", "mgmt_lan", "mail_relay", "rdp", "deny", "Management uses SSH only."),
     flow("F27", "web_server", "mail_server", "sql", "deny", "The web tier needs the database server only."),
     flow("F28", "web_server", "db_server", "ssh", "deny", "The web tier needs only the database service, not shell access to the database host."),
     flow("F29", "user_lan", "db_server", "https", "deny", "Employee HTTPS is for internet sites; it must not reach internal servers."),
     flow("F30", "user_lan", "mail_server", "https", "deny", "Employee HTTPS is for internet sites; it must not reach internal servers."),
     flow("F31", "user_lan", "internet", "http", "deny", "Browsing is HTTPS only."),
     flow("F32", "mail_server", "mail_relay", "smtp", "deny", "Outbound mail is out of scope, so the internal server does not send to the relay."),
     flow("F33", "mgmt_lan", "internet", "https", "deny", "Only user_lan was granted internet browsing."),
     flow("F34", "db_server", "web_server", "sql", "deny", "The web server initiates database connections; replies are handled statefully, so the reverse direction is not needed."),
     flow("F35", "user_lan", "mail_server", "smtp", "deny", "No requirement gives employees direct SMTP to the mail server; only the relay delivers inbound mail to it.")],
   "permitted_generalizations": [{"rule": 1, "field": "source"}, {"rule": 2, "field": "source"}],
   "permitted_generalizations_rationale": "Allowing any source (including internal users) to reach the public web site over HTTPS, or to submit mail to the relay, exposes nothing beyond the public service itself, so those generalizations are not graded as errors."}],
 "debrief": "A sound design places only the exposed services in the screened subnet and writes one narrow allow rule per requirement (source, destination and service all specific), relying on default deny for everything else. Stateful inspection means you do not write rules for return traffic. Common mistakes: 'any' as the service on the web server (exposes management ports), letting the internet reach the internal mail server instead of the relay, and broad user rules that allow lateral access to servers. Grading simulates hidden test connections, so any rule set that behaves correctly earns credit.",
 "content_review": REVIEW}

lines = [
 ("L00", "01:00:00 auth backup: Login SUCCESS user=svc_backup src=10.0.5.20 (scheduled job)"),
 ("L01", "02:01:12 auth sshd: Failed password for invalid user admin from 203.0.113.45"),
 ("L02", "02:01:15 auth vpn: Login FAILED user=akhan src=203.0.113.45 reason=bad_password"),
 ("L03", "02:01:19 auth vpn: Login FAILED user=bsmith src=203.0.113.45 reason=bad_password"),
 ("L04", "02:01:22 auth vpn: Login FAILED user=cnguyen src=203.0.113.45 reason=bad_password"),
 ("L05", "02:01:26 auth vpn: Login FAILED user=dpatel src=203.0.113.45 reason=bad_password"),
 ("L06", "02:01:31 auth vpn: Login SUCCESS user=jlee src=203.0.113.45 mfa=not_enrolled"),
 ("L07", "02:03:40 auth vpn: Session jlee src=203.0.113.45 accessed \\\\files\\finance\\payroll"),
 ("L08", "07:58:02 auth vpn: Login FAILED user=mgarcia src=198.51.100.7 reason=bad_password"),
 ("L09", "07:58:20 auth vpn: Login SUCCESS user=mgarcia src=198.51.100.7 mfa=push_approved"),
]
pbq2 = {
 "pbq_id": "PBQ-0002", "title": "VPN authentication log investigation",
 "objective_ids": ["4.9", "2.4", "4.8"], "concept_ids": ["4.9-C04", "2.4-C30", "2.4-C31", "4.8-C03", "4.8-C04", "4.8-C05", "4.8-C06", "4.8-C07"],
 "acronym_ids": ["ACR-121", "ACR-148", "ACR-256", "ACR-312", "ACR-126"],
 "difficulty": "medium", "estimated_minutes": 7, "source": SRC,
 "scenario": "A SIEM alert fired overnight for the company VPN. You are the on-call analyst and have the authentication excerpt below. Company passwords expire every 90 days; the help desk says a seasonal password pattern such as 'Spring2026!' is common. jlee is a finance clerk who normally works 08:00-17:00 from 198.51.100.0/24 and was due to enroll in MFA last week. mgarcia's normal address is 198.51.100.7. svc_backup runs a nightly job from the backup server at 10.0.5.20.",
 "constraints": ["Times are UTC on the same day.", "Treat the excerpt as complete for this time window."],
 "exhibits": [{"title": "Authentication log excerpt", "type": "log", "lines": [{"id": i, "text": t} for i, t in lines]}],
 "tasks": [
  {"task_id": "T1", "kind": "multi_select", "points": 4,
   "prompt": "Select EVERY log line that is evidence of the malicious activity.",
   "choices": [C(i, f"{i}: {t}") for i, t in lines],
   "solution": ["L01", "L02", "L03", "L04", "L05", "L06", "L07"],
   "explanations": {
     "L01": "Same source address, seconds before the VPN attempts, guessing a generic account name: part of the attacker's sweep.",
     "L02": "One failed attempt for this user from the attacking address, seconds after the others: spraying pattern.",
     "L03": "Another different user, one attempt, same source: spraying pattern.",
     "L04": "Another different user, one attempt, same source: spraying pattern.",
     "L05": "Another different user, one attempt, same source: spraying pattern.",
     "L06": "A success from the attacking address, at 02:01 for a user who works days, on an account with no MFA: very likely a compromised account.",
     "L07": "Post-compromise activity: the attacker's session immediately reaches sensitive finance data.",
     "L08": "A single failure from the user's normal address at the start of the working day, followed by an MFA-approved success: a typo, not an attack.",
     "L09": "Normal login from the user's usual address with MFA approval.",
     "L00": "Expected scheduled service activity from the known backup server."}},
  {"task_id": "T2", "kind": "match", "points": 3,
   "prompt": "Classify each activity.",
   "items": [C("A1", "Lines L01-L05 from 203.0.113.45"), C("A2", "Lines L06-L07 for jlee"), C("A3", "Lines L08-L09 for mgarcia")],
   "choices": [C("spray", "Password spraying"), C("brute", "Brute force against a single account"),
               C("compromise", "Likely compromised account"), C("benign", "Benign / no action needed"),
               C("travel", "Impossible travel")],
   "solution": {"A1": "spray", "A2": "compromise", "A3": "benign"},
   "explanations": {
     "A1": "One or two guesses per account across many accounts from one source avoids lockout thresholds: that is password spraying, not brute force (many guesses against one account).",
     "A2": "The successful login comes from the spraying source, off-hours, without MFA, followed by access to payroll data. Impossible travel needs two distant logins too close in time; here the issue is the source itself.",
     "A3": "One failure then an MFA-approved success from the usual address is ordinary user error."}},
  {"task_id": "T3", "kind": "order", "points": 3,
   "prompt": "Put the response actions in the order they should occur.",
   "items": [C("S1", "Confirm the alert is a true positive and identify the affected account and attacking source"),
             C("S2", "Disable jlee's account, revoke active VPN sessions and block 203.0.113.45"),
             C("S3", "Remove anything the attacker created (mail forwarding rules, new tokens) and reset the credential"),
             C("S4", "Restore jlee's access with MFA enforced and monitor the account closely"),
             C("S5", "Hold a review: require MFA for every VPN user and add a spraying detection rule")],
   "solution": ["S1", "S2", "S3", "S4", "S5"],
   "explanation": "Analysis (confirm it is real and identify the account and source), then containment (stop the active session and source), eradication (remove attacker artifacts and the compromised credential), recovery (return to service safely), and lessons learned (fix the root cause: missing MFA). In a live incident a quick containment step may overlap analysis, but you need enough analysis to scope what to contain."}],
 "debrief": "Password spraying tries one common password against many accounts to stay under lockout limits; the giveaway is many different usernames from one source with one attempt each. The critical line is the success from the same source on an account without MFA, followed by access to sensitive data. Do not over-read single failures from a user's normal location. The response follows the incident response sequence, and the lessons-learned fix is MFA plus detection of many-user failures from one source.",
 "content_review": REVIEW}
json.dump([pbq1, pbq2], open(sys.argv[1], "w"), indent=1)
