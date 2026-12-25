#!/usr/bin/env python3
"""Check ten baseline controls for api-01, api-02 and web-01 snapshots."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOTS = ROOT / "snapshots"

COMMON_PACKAGES = {
    "openssh-server": "1:8.9p1-3ubuntu0.11",
    "openssl": "3.0.2-0ubuntu1.19",
    "chrony": "4.2-2ubuntu2",
    "unattended-upgrades": "2.8ubuntu1",
    "prometheus-node-exporter": "1.3.1-1ubuntu0.22.04.2",
    "rsyslog": "8.2112.0-2ubuntu2.2",
    "curl": "7.81.0-1ubuntu1.20",
}
ROLE_PACKAGES = {
    "api": {
        "nginx": "1.18.0-6ubuntu14.5",
        "python3.10": "3.10.12-1~22.04.7",
    },
    "web": {"nginx": "1.18.0-6ubuntu14.5"},
}
COMMON_SERVICES = (
    "ssh",
    "cron",
    "rsyslog",
    "chrony",
    "unattended-upgrades",
    "prometheus-node-exporter",
)
ROLE_SERVICES = {
    "api": ("nginx", "kathavan-api"),
    "web": ("nginx",),
}
EXPECTED_USERS = {
    "ubuntu": (1000, ("adm", "sudo", "ubuntu"), "/bin/bash"),
    "deploy": (1001, ("deploy",), "/bin/bash"),
    "nodeexp": (998, ("nodeexp",), "/usr/sbin/nologin"),
    "debasish": (1101, ("adm", "sudo"), "/bin/bash"),
    "lipsa": (1102, ("adm",), "/bin/bash"),
    "farhan": (1103, ("adm", "sudo"), "/bin/bash"),
}
API_USER = {
    "kathavan": (1100, ("kathavan",), "/usr/sbin/nologin"),
}
SSH_AUTH = {
    "permitrootlogin": "no",
    "passwordauthentication": "no",
    "pubkeyauthentication": "yes",
}
SSH_ACCESS = {
    "x11forwarding": "no",
    "maxauthtries": "3",
    "allowtcpforwarding": "no",
}
SSH_KEEPALIVE = {
    "clientaliveinterval": "300",
    "clientalivecountmax": "2",
}
SYSCTL = {
    "net.ipv4.tcp_syncookies": "1",
    "kernel.randomize_va_space": "2",
    "fs.file-max": "2097152",
    "net.ipv4.conf.all.accept_redirects": "0",
}
HOST_ROLES = {"api-01": "api", "api-02": "api", "web-01": "web"}


def read_lines(path):
    return path.read_text(encoding="utf-8").splitlines()


def read_packages(path):
    packages = {}
    for line in read_lines(path):
        fields = line.split(None, 1)
        if len(fields) == 2 and not fields[0].startswith("#"):
            packages[fields[0]] = fields[1].strip()
    return packages


def read_services(path):
    services = {}
    for line in read_lines(path):
        fields = line.split()
        if len(fields) == 2:
            services[fields[0]] = fields[1].lower()
    return services


def read_sshd(path):
    settings = {}
    for line in read_lines(path):
        fields = line.split()
        if fields and not fields[0].startswith("#") and len(fields) >= 2:
            settings.setdefault(fields[0].lower(), fields[1].lower())
    return settings


def read_sysctl(path):
    settings = {}
    for line in read_lines(path):
        line = line.split("#", 1)[0].strip()
        if "=" in line:
            key, value = line.split("=", 1)
            settings[key.strip()] = " ".join(value.split())
    return settings


def read_users(path):
    users = {}
    for line in read_lines(path):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        name, uid, groups, shell = line.split(":", 3)
        users[name] = (int(uid), tuple(sorted(groups.split(","))), shell)
    return users


def differences(expected, actual, label):
    problems = []
    for key, value in expected.items():
        if actual.get(key) != value:
            problems.append(f"{label} {key}: expected {value!r}, got {actual.get(key)!r}")
    return problems


def check(host, number, name, problems):
    status = "OK" if not problems else "DIFFERENT"
    detail = "" if not problems else " - " + "; ".join(problems)
    print(f"{host} | {number:02d} {name} | {status}{detail}")
    return not problems


def check_host(host, role):
    folder = SNAPSHOTS / host
    packages = read_packages(folder / "packages.txt")
    services = read_services(folder / "services.txt")
    sshd = read_sshd(folder / "sshd_config")
    sysctl = read_sysctl(folder / "sysctl.conf")
    users = read_users(folder / "users.txt")
    facts = json.loads((folder / "facts.json").read_text(encoding="utf-8"))

    results = []
    results.append(check(host, 1, "timezone", [] if facts.get("timezone") == "Etc/UTC"
                         else [f"expected 'Etc/UTC', got {facts.get('timezone')!r}"]))

    expected_packages = dict(COMMON_PACKAGES)
    expected_packages.update(ROLE_PACKAGES[role])
    results.append(check(host, 2, "required package versions",
                         differences(expected_packages, packages, "package")))

    forbidden = [name for name in ("telnetd", "rsh-server") if name in packages]
    results.append(check(host, 3, "forbidden packages absent",
                         [f"forbidden package {name} is installed" for name in forbidden]))

    expected_services = COMMON_SERVICES + ROLE_SERVICES[role]
    missing_services = [name for name in expected_services if services.get(name) != "running"]
    results.append(check(host, 4, "required services running",
                         [f"{name}: expected 'running', got {services.get(name)!r}"
                          for name in missing_services]))

    results.append(check(host, 5, "SSH authentication",
                         differences(SSH_AUTH, sshd, "sshd")))
    results.append(check(host, 6, "SSH access controls",
                         differences(SSH_ACCESS, sshd, "sshd")))
    results.append(check(host, 7, "SSH keepalive",
                         differences(SSH_KEEPALIVE, sshd, "sshd")))
    results.append(check(host, 8, "kernel settings",
                         differences(SYSCTL, sysctl, "sysctl")))

    expected_users = dict(EXPECTED_USERS)
    if role == "api":
        expected_users.update(API_USER)
    results.append(check(host, 9, "required account attributes",
                         differences(expected_users, users, "user")))

    unexpected = sorted(name for name, (uid, _, _) in users.items()
                        if uid >= 998 and name not in expected_users)
    results.append(check(host, 10, "no unapproved high-UID accounts",
                         [f"unexpected account {name}" for name in unexpected]))
    return results


def main():
    passed = 0
    total = 0
    for host, role in HOST_ROLES.items():
        results = check_host(host, role)
        passed += sum(results)
        total += len(results)
    status = "OK" if passed == total else "DIFFERENT"
    print(f"RESULT: {status} ({passed}/{total} checks OK)")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
