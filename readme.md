# B9CY110 CA1 — Endpoint Security & Automated Remediation
**Dublin Business School | MSc Cybersecurity | March 2026**

> Larkspur Retail Group breach simulation — Wazuh SIEM pipeline, MITRE ATT&CK detections, and Docker AI remediation stack.

---

## Lab Architecture

```
VMware NAT Network: 192.168.146.0/24
┌─────────────────────────────────────┐
│  wazuh-lab (192.168.146.135)        │
│  Ubuntu 22.04                       │
│  ├── Wazuh Manager 4.7.5            │
│  ├── Wazuh Indexer (OpenSearch)     │
│  ├── Wazuh Dashboard                │
│  └── Docker Host                    │
│       ├── ollama-llm (tinyllama)    │
│       ├── remediation-engine        │
│       └── linux-endpoint (agent)    │
└─────────────────────────────────────┘
┌─────────────────────────────────────┐
│  DESKTOP-TSU4L8G (192.168.146.134)  │
│  Windows 10                         │
│  └── Wazuh Agent 4.7.5             │
└─────────────────────────────────────┘
```

---

## Repository Structure

```
├── README.md
├── report/
│   └── CA1_Report_Larkspur_Retail.docx
├── ai-security-stack/
│   ├── docker-compose.yml
│   └── remediation/
│       ├── Dockerfile
│       └── app.py
└── screenshots/
    ├── wazuh_agents.png
    ├── security_events.png
    └── ai_remediation.png
```

---

## MITRE ATT&CK Detection Coverage

| # | Technique | ID | Tactic | Log Source | Severity |
|---|-----------|-----|--------|------------|----------|
| 1 | Encoded PowerShell | T1059.001 | Execution | Sysmon EID 1 | High (12) |
| 2 | Account Enumeration | T1087.001 | Discovery | Security EID 4798 | Medium (8) |
| 3 | Sudo Privilege Escalation | T1548.003 | Privilege Escalation | auditd | High (10) |
| 4 | Scheduled Task Persistence | T1053.005 | Persistence | Security EID 4698 | High (10) |
| 5 | Cron + /tmp Execution | T1053.003 | Persistence | auditd | Medium (11) |

---

## AI Security Stack

The Docker Compose stack provides automated alert triage and remediation:

- **ollama-llm** — Runs TinyLlama locally for alert summarisation (no cloud dependency)
- **remediation-engine** — Flask API receiving Wazuh webhooks, executing allowlisted remediation actions

### Remediation Actions

| Action | Trigger | Command |
|--------|---------|---------|
| `disable_account` | Privilege escalation alert | Disables the offending user account |
| `block_ip` | Suspicious network connection | Adds iptables DROP rule for source IP |

### Example API Call

```bash
curl -X POST http://localhost:5000/remediate \
  -H "Content-Type: application/json" \
  -d '{
    "action": "disable_account",
    "params": {"user": "labuser"},
    "alert_id": "WZH-001",
    "alert_text": "Privilege escalation detected on linux-endpoint via sudo"
  }'
```

### Example Response

```json
{
  "exit_code": 0,
  "status": "executed",
  "summary": "A privilege escalation was detected on the Linux endpoint via sudo. Immediate action is recommended to mitigate the breach."
}
```

### Audit Log

All remediation actions are logged to `logs/audit.log`:

```json
{"ts": "2026-03-09T12:29:15.704776", "action": "disable_account", "result": 0, "alert_id": "WZH-001"}
{"ts": "2026-03-09T12:29:23.022744", "action": "block_ip", "result": 0, "alert_id": "WZH-002"}
```

---

## How to Reproduce

### 1. Deploy Wazuh
```bash
curl -sO https://packages.wazuh.com/4.7/wazuh-install.sh
sudo bash wazuh-install.sh -a
```

### 2. Enroll Windows Agent
```powershell
msiexec.exe /i wazuh-agent.msi /q WAZUH_MANAGER='<MANAGER_IP>' WAZUH_AGENT_NAME='windows-endpoint'
NET START WazuhSvc
```

### 3. Enroll Linux Agent (Docker)
```bash
sudo docker run -d --name linux-endpoint --hostname linux-endpoint ubuntu:22.04 sleep infinity
sudo docker exec linux-endpoint bash -c "
  apt install -y gnupg curl &&
  curl -s https://packages.wazuh.com/key/GPG-KEY-WAZUH | gpg --dearmor -o /usr/share/keyrings/wazuh.gpg &&
  echo 'deb [signed-by=/usr/share/keyrings/wazuh.gpg] https://packages.wazuh.com/4.x/apt/ stable main' > /etc/apt/sources.list.d/wazuh.list &&
  apt update && WAZUH_MANAGER='<MANAGER_IP>' apt install wazuh-agent=4.7.5-1 -y &&
  sed -i 's/MANAGER_IP/<MANAGER_IP>/' /var/ossec/etc/ossec.conf &&
  /var/ossec/bin/agent-auth -m <MANAGER_IP> &&
  /var/ossec/bin/wazuh-control start"
```

### 4. Launch AI Stack
```bash
cd ai-security-stack
sudo apt install docker-compose -y
sudo docker-compose up -d --build
sudo docker exec ollama-llm ollama pull tinyllama
sudo chmod 777 logs
```

### 5. Run Attack Simulations

**Windows (PowerShell Admin):**
```powershell
# T1059.001 - Encoded PowerShell
$encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes('Write-Output BREACH'))
powershell.exe -EncodedCommand $encoded

# T1087.001 - Account Enumeration
net user
net localgroup administrators

# T1053.005 - Scheduled Task
Register-ScheduledTask -TaskName 'WindowsUpdateHelper' `
  -Action (New-ScheduledTaskAction -Execute 'powershell.exe') `
  -Trigger (New-ScheduledTaskTrigger -AtStartup) -RunLevel Highest
```

**Linux (Docker container):**
```bash
sudo docker exec linux-endpoint bash -c "
  useradd -m labuser && echo 'labuser:password123' | chpasswd &&
  echo 'labuser ALL=(ALL) NOPASSWD:ALL' >> /etc/sudoers &&
  su - labuser -c 'sudo id'"
```

---

## References

- MITRE ATT&CK: https://attack.mitre.org
- Wazuh Documentation: https://documentation.wazuh.com
- CIS Controls v8: https://www.cisecurity.org/controls/v8
- NIST SP 800-61 Rev 2: https://csrc.nist.gov/publications/detail/sp/800-61/rev-2/final
- Sysmon: https://learn.microsoft.com/en-us/sysinternals/downloads/sysmon

---

*MSc Cybersecurity | B9CY110 Communication and Network Security | Dublin Business School*

