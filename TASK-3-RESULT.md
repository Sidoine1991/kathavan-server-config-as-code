# Task 3: Server Configuration as Code

## Ten baseline checks

`python tools/check_servers.py` checks these controls for `api-01`, `api-02` and `web-01`:

1. The server time zone is `Etc/UTC`.
2. Required common and role-specific packages have their exact baseline versions.
3. The forbidden packages `telnetd` and `rsh-server` are absent.
4. All common and role-specific required services are running.
5. SSH authentication settings match the baseline.
6. SSH access-control settings match the baseline.
7. SSH keepalive settings match the baseline.
8. The four common kernel settings match the baseline.
9. Required accounts have the expected UIDs, groups and shells.
10. No unapproved account with UID 998 or above is present.

The SSH parser uses the first active occurrence of each keyword, matching the behavior specified in `BASELINE.md`.

## Check result

Run from the Task 3 repository root:

```text
python tools/check_servers.py
```

The script reports 26 of 30 checks as `OK`; four checks report `DIFFERENT`:

```text
api-01 | 01 timezone | OK
api-01 | 02 required package versions | OK
api-01 | 03 forbidden packages absent | OK
api-01 | 04 required services running | OK
api-01 | 05 SSH authentication | OK
api-01 | 06 SSH access controls | DIFFERENT - sshd x11forwarding: expected 'no', got 'yes'; sshd maxauthtries: expected '3', got '6'
api-01 | 07 SSH keepalive | OK
api-01 | 08 kernel settings | OK
api-01 | 09 required account attributes | OK
api-01 | 10 no unapproved high-UID accounts | DIFFERENT - unexpected account sanjib
api-02 | 01 timezone | OK
api-02 | 02 required package versions | OK
api-02 | 03 forbidden packages absent | OK
api-02 | 04 required services running | OK
api-02 | 05 SSH authentication | OK
api-02 | 06 SSH access controls | OK
api-02 | 07 SSH keepalive | OK
api-02 | 08 kernel settings | OK
api-02 | 09 required account attributes | OK
api-02 | 10 no unapproved high-UID accounts | DIFFERENT - unexpected account sanjib
web-01 | 01 timezone | OK
web-01 | 02 required package versions | OK
web-01 | 03 forbidden packages absent | OK
web-01 | 04 required services running | OK
web-01 | 05 SSH authentication | OK
web-01 | 06 SSH access controls | OK
web-01 | 07 SSH keepalive | OK
web-01 | 08 kernel settings | DIFFERENT - sysctl net.ipv4.tcp_syncookies: expected '1', got '0'
web-01 | 09 required account attributes | OK
web-01 | 10 no unapproved high-UID accounts | OK
RESULT: DIFFERENT (26/30 checks OK)
```

## Difference review

All differences found by these ten checks must be repaired:

| Host | Difference | Decision and evidence |
| --- | --- | --- |
| `api-01` | `MaxAuthTries 6`; baseline requires `3`. | Must repair. No approved exception appears in `OPS-NOTES.md`. |
| `api-01` | `X11Forwarding yes`; baseline requires `no`. | Must repair. No approved exception appears in `OPS-NOTES.md`. |
| `api-01`, `api-02` | Former employee `sanjib` remains with UID 1104 and `sudo`. | Must remove. `OPS-NOTES.md` says Sanjib's last day was 31 October and that account removal was still outstanding on the remaining servers. |
| `web-01` | `net.ipv4.tcp_syncookies=0`; baseline requires `1`. | Must repair. No approved exception appears in `OPS-NOTES.md`. |

The approved TLS change for web servers in `OPS-NOTES.md` is not one of these findings and is not checked by this script.

## Proposed repairs

These are proposed commands only. They were not run on any real server.

On `api-01`, back up the SSH configuration, correct the two active settings, validate the file, then reload SSH:

```bash
sudo cp -a /etc/ssh/sshd_config "/etc/ssh/sshd_config.bak.$(date +%Y%m%d%H%M%S)"
sudo sed -i -E \
  -e 's/^[[:space:]]*MaxAuthTries[[:space:]]+.*/MaxAuthTries 3/' \
  -e 's/^[[:space:]]*X11Forwarding[[:space:]]+.*/X11Forwarding no/' \
  /etc/ssh/sshd_config
sudo sshd -t && sudo systemctl reload ssh
```

On both `api-01` and `api-02`, after confirming no active process or ownership dependency requires the departed user's account, remove the account without deleting its home directory:

```bash
sudo userdel sanjib
```

## Explanation

The most dangerous drift is Sanjib's leftover account because it retains `sudo` access after his last working day. The operations notes show that account removal was performed on some servers but left outstanding on others. The SSH drift on `api-01` also weakens the approved access policy by allowing X11 forwarding and more authentication attempts than permitted. `web-01` has an incorrect TCP SYN cookie setting, which should also be brought back to the baseline. A script is safer than checking by hand because it applies the same expectations to every selected snapshot. It makes missing, incorrect and unauthorized settings visible in a repeatable result. The check can be rerun after a repair to confirm the affected controls now report `OK`.
