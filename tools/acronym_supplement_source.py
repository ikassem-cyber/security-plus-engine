"""Source for the acronym remediation supplement (study notes + applied scenario MCQs).

Run: python tools/acronym_supplement_source.py
Writes src/security_plus_engine/data/acronym_notes.json and
src/security_plus_engine/data/questions/domain_{1,3,4}_acronym_supplement.json.
Content is original, agent-written (Claude Code, 2026-11-07). Source citations name the standard a
claim rests on; "agent_knowledge" means the document was not fetched in this session.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "src" / "security_plus_engine" / "data"
REVIEW = {"batch": "acronym-supplement-v1", "status": "independent_agent_reviewed", "independently_verified": False}
# Added after the independent review in response to its finding that AN-07 had no assessment; not yet reviewed.
DRAFT = {"batch": "acronym-supplement-v1b", "status": "agent_draft", "independently_verified": False}
UNREVIEWED = set()  # Q2229 passed all seven checks on independent re-review (docs/reviews/2026-11-07/verify_review.json)
SRC = "Original Security+ SY0-701 practice question"


def src(citation, basis="agent_knowledge"):
    return {"citation": citation, "basis": basis}


NOTES = [
 {"note_id": "AN-01", "title": "RADIUS, TACACS+ and legacy authentication protocols",
  "objective_ids": ["4.1"], "concept_ids": ["4.1-C25", "4.1-C27"],
  "acronym_ids": ["ACR-218", "ACR-280", "ACR-190", "ACR-035", "ACR-157", "ACR-001", "ACR-073"],
  "explanation": "RADIUS (Remote Authentication Dial-in User Service) is the usual AAA protocol for network access: 802.1X Wi-Fi and wired authentication and VPN logins. It runs over UDP (1812 authentication, 1813 accounting), combines authentication and authorization in one reply, and hides only password-type attributes (such as User-Password) with the shared secret; usernames, NAS and VLAN attributes travel in the clear. In 802.1X the credential itself is carried inside EAP, often in a TLS tunnel. RADIUS over TLS (RadSec) protects the whole exchange. TACACS+ (Terminal Access Controller Access-Control System Plus) is used mainly for administering network devices. It runs over TCP 49, keeps authentication, authorization and accounting separate (so each command an administrator types can be authorized and logged), and obfuscates the whole packet body rather than only the password. RFC 8907 notes that this obfuscation is weak by modern standards; RFC 9887 (December 2025) adds TACACS+ over TLS 1.3 on TCP port 300, which makes the obfuscation unnecessary. Without TLS, both protocols should run over a protected management path. PAP sends the password itself to the authenticator in clear text. CHAP uses a challenge-response: the server sends a random challenge, and the client returns a hash of the challenge and the shared secret, so the password is not sent and the server can re-challenge during the session. MS-CHAPv2 is Microsoft's variant; captured exchanges can be cracked offline, so it should appear only inside a protected TLS tunnel such as PEAP, and certificate-based EAP-TLS is stronger.",
  "when_to_use": "RADIUS for network access (802.1X, VPN); TACACS+ for device administration that needs per-command authorization; neither PAP nor bare MS-CHAPv2 on untrusted links.",
  "distinctions": ["RADIUS: UDP, combined authN/authZ, only the password hidden.", "TACACS+: TCP 49, separate A/A/A, whole body obfuscated, per-command authorization.", "PAP: clear-text password. CHAP: challenge-response hash, no password sent. MS-CHAPv2: crackable if captured."],
  "misconceptions": ["\"RADIUS encrypts the whole packet.\" Only password-type attributes are hidden.", "\"CHAP is safe because it hashes.\" It still depends on a shared secret the server must store, and MD5-based challenge-response is weak against captured exchanges."],
  "sources": [src("RFC 2865 (RADIUS): User-Password hiding and UDP 1812", "fetched 2026-11-07"), src("RFC 2866 (RADIUS accounting)"), src("RFC 6614 (RADIUS over TLS)"), src("RFC 8907 (TACACS+ protocol)", "fetched 2026-11-07"), src("RFC 9887 (TACACS+ over TLS 1.3)", "fetched 2026-11-07"), src("RFC 1334 (PAP and CHAP), RFC 1994 (CHAP)"), src("RFC 2759 (MS-CHAPv2)")]},
 {"note_id": "AN-02", "title": "Kerberos tickets and NTLM",
  "objective_ids": ["4.6"], "concept_ids": ["4.6-C05"],
  "acronym_ids": ["ACR-133", "ACR-283", "ACR-173"],
  "explanation": "Kerberos is the ticket-based authentication protocol behind single sign-on in Active Directory domains. A trusted third party, the Key Distribution Center (KDC), has two parts: the authentication service and the ticket-granting service. After the user proves their identity, the KDC issues a ticket-granting ticket (TGT), encrypted with the key of the KDC's own krbtgt account. The client presents the TGT to obtain service tickets for individual servers, which validate the ticket without ever seeing the user's password. Tickets carry timestamps, so clocks must be synchronized (Active Directory allows five minutes of skew by default); NTP is therefore a dependency of authentication. Kerberos uses port 88. Attacks to recognize: pass-the-ticket (reusing a stolen ticket), golden ticket (forging TGTs after stealing the krbtgt key) and Kerberoasting (requesting service tickets and cracking service-account passwords offline). NTLM is the older Windows challenge-response protocol. It is vulnerable to relay and pass-the-hash attacks, Microsoft has announced its deprecation, and it should be restricted in favour of Kerberos.",
  "when_to_use": "Kerberos for domain SSO; keep time synchronized; restrict or audit NTLM.",
  "distinctions": ["KDC: issues tickets. TGT: the user's ticket for obtaining service tickets. Service ticket: access to one service.", "Kerberos: tickets and mutual authentication. NTLM: challenge-response, relayable, legacy."],
  "misconceptions": ["\"Resetting all users' passwords removes golden tickets.\" Forged TGTs are signed with the krbtgt key, so the krbtgt password must be reset twice, because the previous key is also accepted. Microsoft advises waiting at least the maximum ticket lifetime (10 hours by default) between the resets so that legitimate tickets are not broken."],
  "sources": [src("RFC 4120 (Kerberos V5): KDC = AS + TGS; TGT", "fetched 2026-11-07"), src("Microsoft Learn: Kerberos maximum tolerance for computer clock synchronization (default 5 minutes) and krbtgt reset guidance (two resets, 10-hour wait)", "fetched 2026-11-07")]},
 {"note_id": "AN-03", "title": "IPsec: AH, ESP, IKE, tunnel and transport mode",
  "objective_ids": ["3.2"], "concept_ids": ["3.2-C26", "3.2-C24"],
  "acronym_ids": ["ACR-005", "ACR-082", "ACR-118", "ACR-125", "ACR-135", "ACR-096"],
  "explanation": "IPsec protects IP traffic between hosts or gateways. IKE (Internet Key Exchange, IKEv2 in RFC 7296) authenticates the peers (with certificates or a pre-shared key), negotiates the algorithms and derives the keys using Diffie-Hellman, normally over UDP 500, or UDP 4500 when NAT traversal is needed. Two protocols then protect the traffic. AH (Authentication Header, IP protocol 51) provides integrity, data-origin authentication and anti-replay over the packet, including the unchanging fields of the IP header, but no confidentiality; because it covers addresses, it does not survive NAT. ESP (Encapsulating Security Payload, IP protocol 50) provides confidentiality and also integrity and authentication of its payload. In transport mode the original IP header is kept and only the payload is protected, which suits host-to-host links. In tunnel mode the whole original packet is wrapped inside a new IP header, which (with ESP encryption) hides internal addresses and suits gateway-to-gateway (site-to-site) VPNs. GRE and L2TP are tunnelling protocols with no encryption of their own, so they are commonly run inside IPsec (GRE over IPsec, L2TP/IPsec).",
  "when_to_use": "ESP tunnel mode for site-to-site VPNs; ESP transport mode for encrypted host-to-host links; AH only when integrity of the IP header is required and confidentiality is not.",
  "distinctions": ["AH: integrity and authentication, including the IP header; no encryption; breaks with NAT.", "ESP: encryption plus integrity of the payload.", "Transport: original header kept. Tunnel: whole packet encapsulated."],
  "misconceptions": ["\"AH encrypts traffic.\" It does not; only ESP provides confidentiality.", "\"GRE is a secure VPN.\" GRE only encapsulates."],
  "sources": [src("RFC 4301 (IPsec architecture)"), src("RFC 4302 (AH, protocol 51) and RFC 4303 (ESP, protocol 50)", "fetched 2026-11-07"), src("RFC 7296 (IKEv2: UDP 500 and 4500)", "fetched 2026-11-07")]},
 {"note_id": "AN-04", "title": "Block cipher modes and initialization vectors",
  "objective_ids": ["1.4"], "concept_ids": ["1.4-C14"],
  "acronym_ids": ["ACR-074", "ACR-030", "ACR-034", "ACR-050", "ACR-090", "ACR-132"],
  "explanation": "A block cipher such as AES encrypts one fixed-size block (128 bits for AES). A mode of operation defines how longer data is processed. ECB (Electronic Codebook) encrypts each block independently, so identical plaintext blocks produce identical ciphertext blocks and patterns in the data remain visible; it should not be used for data. CBC (Cipher Block Chaining) XORs each plaintext block with the previous ciphertext block and needs an unpredictable initialization vector (IV); it provides confidentiality only. CFB (Cipher Feedback) and counter mode (CTR) turn the block cipher into a stream of keystream; CFB, like CBC, needs an unpredictable IV (SP 800-38A Appendix C); in CTR the counter/nonce must never repeat under the same key. GCM (Galois/Counter Mode) combines counter-mode encryption with an authentication tag, so it provides confidentiality and integrity together (authenticated encryption). It is used by TLS 1.3 cipher suites and, as GCMP-256, by WPA3-Enterprise 192-bit mode. An IV or nonce is a non-secret value that makes each encryption unique; reusing one with the same key can expose data, and with GCM it can also allow forgery.",
  "when_to_use": "Prefer an authenticated mode such as GCM with a unique nonce per message; never ECB for real data; CBC only with a separate integrity check.",
  "distinctions": ["ECB: patterns leak. CBC: chaining, IV, no integrity. CTR: keystream, nonce must be unique. GCM: CTR plus authentication tag (AEAD)."],
  "misconceptions": ["\"A longer AES key fixes ECB.\" The pattern leak is caused by the mode, not the key length.", "\"An IV must be secret.\" It must be unique (and for CBC unpredictable), not secret."],
  "sources": [src("NIST SP 800-38A (ECB, CBC, CFB, OFB and CTR; Appendix C IV requirements; OFB is not covered in this note)", "fetched 2026-11-07 (by batch reviewer)"), src("NIST SP 800-38D (GCM): IV/nonce reuse and tag forgery", "fetched 2026-11-07")]},
 {"note_id": "AN-05", "title": "Forward secrecy with ephemeral Diffie-Hellman",
  "objective_ids": ["1.4"], "concept_ids": ["1.4-C13"],
  "acronym_ids": ["ACR-200", "ACR-061", "ACR-076"],
  "explanation": "Perfect forward secrecy (PFS) means that stealing a server's long-term private key later does not let an attacker decrypt sessions recorded earlier. It comes from ephemeral key exchange: in DHE (Diffie-Hellman Ephemeral) and ECDHE (Elliptic Curve Diffie-Hellman Ephemeral) both sides generate fresh key pairs for each session, derive the session key and then discard them, while the long-term certificate key only signs the exchange. With the older RSA key transport used in some TLS 1.2 suites, the client encrypts the session secret with the server's RSA public key, so anyone who later obtains the private key can decrypt every recorded session. TLS 1.3 removed static RSA key exchange, so every TLS 1.3 full handshake uses (EC)DHE; only PSK-only session resumption and 0-RTT early data lack forward secrecy.",
  "when_to_use": "Require ECDHE (or DHE) cipher suites, or TLS 1.3, wherever recorded traffic could be valuable later.",
  "distinctions": ["Forward secrecy protects past sessions after key theft; it does not stop an attacker who already has the key from impersonating the server in new sessions until the certificate is revoked."],
  "misconceptions": ["\"A longer RSA key gives forward secrecy.\" Key length does not change the RSA key-transport design."],
  "sources": [src("RFC 9846 (TLS 1.3, July 2026, obsoletes RFC 8446 with the same removal of static RSA and Diffie-Hellman suites); PSK-only resumption and 0-RTT forward-secrecy limits", "fetched 2026-11-07"), src("NIST SP 800-52 Rev. 2 (TLS guidelines: ephemeral key exchange)")]},
 {"note_id": "AN-07", "title": "RAID levels: capacity, fault tolerance and limits",
  "objective_ids": ["3.4"], "concept_ids": ["3.4-C25", "3.4-C20"],
  "acronym_ids": ["ACR-219"],
  "explanation": "RAID combines several disks so that the array keeps working when a disk fails, or so that it runs faster. The official appendix expands RAID as Redundant Array of Inexpensive Disks; 'Independent' is the more common modern wording. RAID 0 stripes data across disks for speed and full capacity, but one failure loses everything. RAID 1 mirrors identical copies, giving half the raw capacity with two disks and surviving the loss of either. RAID 5 stripes data with distributed parity, needs at least three disks, keeps the capacity of all but one disk and survives one failure. RAID 6 uses double parity, needs at least four disks, keeps all but two disks' capacity and survives any two failures. RAID 10 stripes across mirrored pairs, needs at least four disks, keeps half the capacity and survives one failure in each mirror pair. Rebuilding after a failure takes time and stresses the remaining disks, which is one reason large arrays favour double parity. RAID is not a backup: deletion, corruption and ransomware encryption are written to every copy at once.",
  "when_to_use": "RAID for availability of a single system's storage; backups (ideally offline or immutable) for recovery from deletion, corruption or ransomware.",
  "distinctions": ["RAID 0: speed, no redundancy. RAID 1: mirror. RAID 5: single parity, n-1 capacity. RAID 6: double parity, n-2 capacity. RAID 10: striped mirrors, n/2 capacity."],
  "misconceptions": ["\"RAID means we do not need backups.\" RAID replicates mistakes and malware instantly."],
  "sources": [src("Patterson, Gibson and Katz (1988), 'A Case for Redundant Arrays of Inexpensive Disks (RAID)', ACM SIGMOD: original name and RAID 1-5 only"), src("RAID 0, 6 and 10 descriptions: no fetched source (e.g. SNIA Common RAID Disk Data Format specification not consulted)")]},
 {"note_id": "AN-06", "title": "Placing network, host and wireless intrusion detection and prevention",
  "objective_ids": ["3.2"], "concept_ids": ["3.2-C13", "3.2-C10"],
  "acronym_ids": ["ACR-169", "ACR-170", "ACR-099", "ACR-100", "ACR-317", "ACR-318"],
  "explanation": "A network-based IDS (NIDS) watches a copy of traffic from a SPAN port or TAP and alerts; being passive, it cannot reliably block (some can send TCP resets as an active response) and does not slow or break traffic if it fails. A network-based IPS (NIPS) sits inline and can drop malicious traffic, so its failure mode (fail-open or fail-closed) and latency matter. Both see only what is visible on the wire, so encrypted traffic limits them unless TLS is inspected. A host-based IDS or IPS (HIDS/HIPS) runs on the endpoint or server, sees decrypted application activity, files, processes and logs, and a HIPS can stop the action locally. A wireless IDS/IPS (WIDS/WIPS) monitors the radio spectrum for rogue access points, evil twins, deauthentication floods and misconfigured clients; a WIPS can also contain them automatically, but containment must be limited to the organization's own SSIDs and devices, because disrupting third-party networks is legally risky.",
  "when_to_use": "NIDS for broad visibility without risk to traffic; NIPS where blocking is worth the inline risk; HIDS/HIPS where traffic is encrypted or host activity matters; WIDS/WIPS for RF threats that never touch the wired network.",
  "distinctions": ["Detection (IDS) alerts; prevention (IPS) blocks inline.", "Network sensors see packets; host sensors see decrypted local activity; wireless sensors see the air."],
  "misconceptions": ["\"Moving the NIDS from a SPAN port to a TAP lets it read TLS.\" Both give the same encrypted copy."],
  "sources": [src("NIST SP 800-94 (Guide to Intrusion Detection and Prevention Systems)")]},
]


def q(qid, domain, objective, concept, difficulty, prompt, options, answer, explanation, reasons, selection=None):
    record = {"question_id": qid, "domain": domain, "objective_id": objective, "concept_id": concept,
              "difficulty": difficulty, "question_type": "scenario", "prompt": prompt, "options": options,
              "correct_answer": answer, "explanation": explanation, "source": SRC, "option_explanations": reasons,
              "purpose": "assessment", "content_review": DRAFT if qid in UNREVIEWED else REVIEW}
    if selection:
        record["selection_explanation"] = selection
    return record


QUESTIONS = {
 "domain_4_acronym_supplement.json": [
  q("Q2217", "4.0", "4.1", "4.1-C25", "hard",
    "A packet capture between a wireless controller and its 802.1X authentication server shows usernames, NAS addresses and VLAN assignment attributes in readable form, but no passwords. The capture was taken on an ordinary user VLAN. What is the BEST interpretation and response?",
    ["TACACS+ is in use; enable per-command authorization to hide the attributes",
     "RADIUS is behaving normally; move the traffic to a protected management path or RADIUS over TLS",
     "RADIUS is misconfigured; switch the controller to PAP so the password is hashed",
     "Kerberos is in use; lengthen the ticket lifetime so fewer exchanges are captured"],
    2, "RADIUS hides only password-type attributes; usernames, NAS and VLAN attributes are readable, so the transport path must be protected. (In 802.1X the credential travels inside EAP.)",
    ["TACACS+ obfuscates the whole body, but the readable attributes and the 802.1X context point to RADIUS; per-command authorization is for device administration.",
     "Correct. Readable usernames, NAS and VLAN attributes are normal RADIUS behaviour. The fix is to keep AAA traffic on a protected management network or wrap it in TLS (RadSec).",
     "PAP sends the password in clear text to the authenticator, which makes things worse, not better.",
     "Kerberos is not the 802.1X back-end protocol, and ticket lifetime has nothing to do with what this capture exposes."],
    "BEST: the answer must both identify the protocol correctly and give a response that addresses the exposure."),
  q("Q2218", "4.0", "4.1", "4.1-C27", "medium",
    "A remote-access server offers four authentication methods for contractors connecting over the internet: PAP, CHAP, MS-CHAPv2 without a tunnel, and EAP-TLS. Contractors already have company-issued device certificates. Which method should be required?",
    ["CHAP, because the password is never sent across the link",
     "MS-CHAPv2, because it is newer than CHAP and supports mutual authentication",
     "EAP-TLS, using the existing certificates for mutual authentication",
     "PAP, because the VPN will encrypt the password afterwards anyway"],
    3, "EAP-TLS uses certificates on both sides and resists the offline cracking that affects password-based methods.",
    ["CHAP avoids sending the password, but its MD5 challenge-response can be attacked offline from a capture and needs a stored shared secret.",
     "Captured MS-CHAPv2 exchanges can be cracked offline; it should only be used inside a protected tunnel such as PEAP.",
     "Correct. Certificate-based mutual authentication is the strongest option and the certificates already exist.",
     "PAP exposes the clear-text password on any segment not already protected and relies entirely on another layer; it is the weakest choice."],
    "The stem says certificates already exist, which removes the deployment-cost argument against EAP-TLS."),
  q("Q2219", "4.0", "4.6", "4.6-C05", "medium",
    "Users can no longer open shares on three virtual file servers hosted on one virtualization host, although their passwords work everywhere else. The file servers' event logs show Kerberos errors, and their system clocks read 09:51 while the domain controllers, which act as the Kerberos KDCs, read 10:00. What should the administrator do FIRST?",
    ["Reset the krbtgt account password twice",
     "Raise the maximum ticket-granting ticket lifetime",
     "Re-synchronize the servers' clocks with the domain's NTP source",
     "Enable NTLM fallback for the file servers"],
    3, "Kerberos tickets are time-stamped; outside the allowed clock skew (five minutes by default in Active Directory) they are rejected.",
    ["Resetting krbtgt is a golden-ticket response; nothing here suggests ticket forgery.",
     "Ticket lifetime does not affect clock-skew validation.",
     "Correct. Fixing time synchronization restores Kerberos validation without weakening security.",
     "Falling back to NTLM would hide the symptom by using a weaker, relayable protocol."],
    "FIRST: fix the root cause that is directly indicated (time) before considering any change to authentication policy."),
  q("Q2220", "4.0", "4.6", "4.6-C05", "medium",
    "After an attacker's access to a domain controller was removed, investigators find the attacker still authenticating as arbitrary accounts using forged ticket-granting tickets (TGTs). Forcing every user to change their password had no effect. Which step MOST directly invalidates the forged tickets?",
    ["Reset the krbtgt account password twice, waiting between the resets",
     "Rebuild the domain controller from a known-good image",
     "Disable NTLM authentication throughout the domain",
     "Lower the account lockout threshold to three attempts"],
    1, "Forged TGTs that survive user password changes indicate a stolen krbtgt key (golden ticket); changing that key twice, because the previous key is also honoured, invalidates them.",
    ["Correct. Two resets retire both the current and previous krbtgt keys, so forged TGTs stop validating.",
     "Rebuilding removes the attacker's foothold but restores the same krbtgt key from the directory, so forged TGTs keep working.",
     "The attack uses Kerberos tickets, so disabling NTLM does not affect it.",
     "Forged tickets involve no password guessing, so lockout settings are irrelevant."],
    "MOST directly: several steps belong in recovery, but only the krbtgt reset defeats the forged tickets themselves."),
 ],
 "domain_3_acronym_supplement.json": [
  q("Q2221", "3.0", "3.2", "3.2-C26", "medium",
    "Two branch offices will link their networks through their edge routers across the internet. An auditor requires that someone capturing packets on the internet path can learn neither the data nor which internal servers are communicating. Internal hosts cannot run VPN software. Which configuration fits BEST?",
    ["AH in tunnel mode between the two gateways",
     "ESP in transport mode on each internal host",
     "GRE tunnels between the gateways without IPsec",
     "ESP in tunnel mode between the two gateways"],
    4, "Site-to-site VPNs use ESP tunnel mode: ESP encrypts, and tunnel mode wraps the original packet, hiding internal addresses.",
    ["AH authenticates but does not encrypt.",
     "Transport mode keeps the original IP header, and it would need IPsec on every host.",
     "GRE encapsulates traffic but provides no encryption.",
     "Correct. Encryption (ESP) plus full encapsulation of the original packet (tunnel mode) between gateways."],
    "BEST: hiding which internal servers communicate means hiding the inner IP headers, and hosts cannot do IPsec themselves."),
  q("Q2222", "3.0", "3.2", "3.2-C26", "hard",
    "Two servers on an internal segment with no NAT must prove that each packet, including its source and destination address fields, came from the other server and was not altered. Payloads must stay readable to an inline monitoring tool. Which IPsec choice meets these requirements?",
    ["ESP in tunnel mode with AES encryption",
     "AH in transport mode",
     "IKE alone, without AH or ESP",
     "L2TP without IPsec"],
    2, "AH authenticates the packet including the immutable IP header fields and leaves the payload unencrypted.",
    ["ESP tunnel mode encrypts the payload, which the monitoring requirement forbids.",
     "Correct. AH gives integrity and origin authentication that covers the address fields, without confidentiality, and the lack of NAT removes its main drawback.",
     "IKE negotiates keys and security associations; it does not protect traffic by itself.",
     "L2TP is a tunnelling protocol with no integrity protection of its own."]),
  q("Q2223", "3.0", "3.2", "3.2-C13", "medium",
    "An internal web application uses TLS 1.3 end to end. The NIDS on a SPAN port shows only encrypted sessions and has missed several exploit attempts later found in the application's own logs. The team must detect such attempts without breaking the encryption. What is the BEST addition?",
    ["Move the NIDS from the SPAN port to a network TAP",
     "Replace the NIDS with a NIPS at the internet edge",
     "Deploy a WIDS covering the server room",
     "Install a host-based IDS on the application servers"],
    4, "A HIDS on the server sees the decrypted requests and local activity that a network sensor cannot.",
    ["A TAP delivers the same encrypted copy as a SPAN port.",
     "An inline NIPS at the edge would also see only encrypted traffic, and the traffic is internal.",
     "A WIDS monitors radio traffic, not the wired application sessions.",
     "Correct. Host-based detection observes the application after decryption."],
    "BEST: the constraint 'without breaking the encryption' rules out TLS inspection, leaving host-based visibility."),
  q("Q2224", "3.0", "3.2", "3.2-C13", "medium",
    "Staff report a network broadcasting the corporate SSID in the car park, and a second unknown access point appeared last month in a meeting room. Neither device need be connected to the wired network. Security wants these detected and automatically contained. Which control fits BEST?",
    ["A WIPS with sensors covering the building and grounds",
     "802.1X port authentication on each wall jack",
     "A NIDS monitoring the core switch",
     "HIPS agents on all corporate laptops"],
    1, "A wireless IPS monitors the air for rogue access points and evil twins and can contain them.",
    ["Correct. Rogue and evil-twin access points are radio threats; a WIPS detects and contains them wherever they are.",
     "Port authentication stops unauthorized wired connections but cannot see an evil twin in the car park.",
     "A NIDS on the core sees wired traffic, not a rogue access point that is not connected.",
     "HIPS protects each laptop's own activity but does not detect or contain rogue access points."],
    "BEST: the key detail is that the devices need not touch the wired network."),
  q("Q2229", "3.0", "3.4", "3.4-C25", "medium",
    "Ransomware encrypted every share on a file server. The server's eight disks are in RAID 6 and no disk has failed. The administrator says the data is safe because RAID 6 tolerates two disk failures. What is the BEST response?",
    ["Rebuild the RAID 6 array from parity to recover the original files",
     "Restore from last week's tape copy, vaulted off-site before the attack",
     "Fail over to the hot site copy kept current by synchronous replication",
     "Restore from the nightly backup files kept on another share on that server"],
    2, "RAID and replication protect availability against hardware or site failure, not against changes to the data; the encrypted files are already on every disk, in the parity and in any synchronously replicated copy. Recovery needs a copy the ransomware could not reach.",
    ["Parity is recalculated as data is written, so it describes the encrypted files, not the originals.",
     "Correct. A copy that was isolated from the server before the infection still holds the pre-encryption data.",
     "Synchronous replication copies every write to the hot site as it happens, so the replica holds the same encrypted files.",
     "The stem says every share on the server was encrypted, so backup files stored on that server are encrypted too."],
    "BEST: the administrator confuses availability of disks with recoverability of data. Parity, live replicas and backups stored on the same compromised server all reflect the encryption; only an isolated copy from before the infection does not."),
 ],
 "domain_1_acronym_supplement.json": [
  q("Q2225", "1.0", "1.4", "1.4-C14", "medium",
    "An analyst views an encrypted medical image and can still make out the outline of the scan, even though it was encrypted with AES-256. What is the MOST likely cause and fix?",
    ["The 256-bit key is too short; move to a 512-bit AES key",
     "CBC mode was used with one fixed IV; switch to a random IV per file",
     "ECB mode was used; re-encrypt with an authenticated mode such as GCM and unique nonces",
     "Symmetric ciphers leak structure; encrypt the image with RSA instead"],
    3, "ECB encrypts identical blocks identically, so large uniform areas keep their shape in the ciphertext.",
    ["AES has no 512-bit key size, and key length does not cause pattern leakage.",
     "A fixed CBC IV only reveals when two files start with identical blocks; chaining still hides patterns inside one image, so it cannot produce an outline.",
     "Correct. The visible pattern is the classic ECB weakness; GCM with a unique nonce removes it and adds integrity.",
     "Symmetric ciphers in a proper mode do not leak structure, and RSA is unsuitable for bulk data."],
    "MOST likely: the visible outline is the signature of ECB, not of a weak key."),
  q("Q2226", "1.0", "1.4", "1.4-C14", "medium",
    "A messaging service must make sure any modification of an encrypted message is detected on receipt, and it wants a single primitive instead of combining encryption with a separate MAC. Which choice fits?",
    ["AES in CBC mode with a random IV",
     "AES in GCM mode with a unique nonce",
     "AES in CTR mode with a counter",
     "AES in ECB mode with a strong key"],
    2, "GCM is authenticated encryption: it encrypts and produces an authentication tag that detects tampering.",
    ["CBC provides confidentiality only; tampering needs a separate integrity check.",
     "Correct. GCM provides confidentiality and integrity in one operation, provided nonces never repeat under one key.",
     "CTR provides confidentiality only, and bit-flipping in the ciphertext changes the plaintext undetected.",
     "ECB provides no integrity and leaks patterns."]),
  q("Q2227", "1.0", "1.4", "1.4-C13", "medium",
    "An attacker recorded a company's TLS 1.2 web traffic for a year, then stole the web server's RSA private key. Which server configuration would have kept the recorded sessions confidential?",
    ["A 4096-bit RSA key instead of a 2048-bit key",
     "Cipher suites using ECDHE key exchange",
     "OCSP stapling for the server certificate",
     "Certificate pinning in the company's mobile app"],
    2, "Ephemeral (EC)DHE key exchange provides forward secrecy: session keys cannot be recovered from the long-term key.",
    ["A longer key is harder to factor, but with RSA key transport the stolen key still decrypts every recorded session.",
     "Correct. With ECDHE each session key comes from ephemeral keys that were discarded, so the stolen private key does not reveal past sessions.",
     "Stapling speeds up revocation checks; it has nothing to do with decrypting recorded traffic.",
     "Pinning stops clients from trusting a misissued certificate; it does not protect past sessions after key theft."]),
  q("Q2228", "1.0", "1.4", "1.4-C13", "medium",
    "A legacy appliance supports only TLS 1.2 and offers two cipher suites: TLS_RSA_WITH_AES_128_GCM_SHA256 and TLS_DHE_RSA_WITH_AES_128_GCM_SHA256. Which suite should be preferred, and why?",
    ["The DHE suite (with a 2048-bit or larger group), for forward secrecy",
     "The RSA suite, because RSA keys are longer than DHE keys",
     "Either suite, because both use AES-GCM and are equally secure",
     "The RSA suite, because DHE suites cannot authenticate the server"],
    1, "DHE provides forward secrecy; the RSA key-transport suite does not.",
    ["Correct. The DHE suite derives each session key from ephemeral values, so a later key theft does not expose past sessions.",
     "Key length is not the deciding factor; the RSA suite's design lacks forward secrecy.",
     "The bulk cipher is the same, but the key exchange differs and that is what determines forward secrecy.",
     "DHE_RSA authenticates the server with its RSA certificate by signing the exchange."]),
 ],
}


def main():
    notes = {"schema_version": 1,
             "basis": "Original agent-written study notes (Claude Code, 2026-11-07) remediating acronym-coverage gaps. "
                      "Sources name the standard each note relies on; 'agent_knowledge' means the document was not fetched "
                      "in this session. Not SME-verified.",
             "independently_verified": False, "notes": []}
    for note in sorted(NOTES, key=lambda n: n["note_id"]):
        ids = [r["question_id"] for recs in QUESTIONS.values() for r in recs if r["concept_id"] in note["concept_ids"]]
        notes["notes"].append({**note, "assessment_ids": ids, "content_review": REVIEW})
    written = sum(map(len, QUESTIONS.values()))
    # Batches drafted, validated (tools/integrate_acronym_batch.py) and reviewed later live as source files.
    batch_dir = ROOT / "tools" / "acronym_supplement_batches"
    for old in (DATA / "questions").glob("domain_*_acronym_batch_*.json"):
        old.unlink()
    for path in sorted(batch_dir.glob("*.json")) if batch_dir.is_dir() else []:
        batch = json.loads(path.read_text(encoding="utf-8"))
        review = {"batch": f"acronym-batch-{batch['batch']}", "status": batch["review_status"], "independently_verified": False}
        by_domain = {}
        for bq in batch["questions"]:
            record = {k: v for k, v in bq.items() if k not in {"targets", "draft_id"}}
            record.update({"question_type": "scenario", "source": SRC, "purpose": "assessment", "content_review": review})
            by_domain.setdefault(bq["domain"][0], []).append(record)
        for domain, records in by_domain.items():
            name = f"domain_{domain}_acronym_batch_{batch['batch']}.json"
            (DATA / "questions" / name).write_text(json.dumps(records, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
            written += len(records)
        for note in batch["notes"]:
            ids = [q["question_id"] for q in batch["questions"] if set(q["targets"]) & set(note["acronym_ids"])]
            notes["notes"].append({k: v for k, v in note.items() if k != "draft_note_id"} | {"assessment_ids": ids, "content_review": review})
    # Explicit, reviewed acronym targets of batch questions (sense-confirmed evidence for the coverage gate).
    targets = {}
    for path in sorted(batch_dir.glob("*.json")) if batch_dir.is_dir() else []:
        for bq in json.loads(path.read_text(encoding="utf-8"))["questions"]:
            targets[bq["question_id"]] = bq["targets"]
    notes["question_targets"] = targets
    (DATA / "acronym_notes.json").write_text(json.dumps(notes, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for name, records in QUESTIONS.items():
        (DATA / "questions" / name).write_text(json.dumps(records, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote", len(notes["notes"]), "notes and", written, "questions")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    from security_plus_engine.content_versions import DATA_ROOT, retired_tool_guard  # refactor V1 (MODES13-01)
    retired_tool_guard(Path(__file__).stem, [DATA_ROOT])
    main()
