# Task 3: Server Configuration as Code

This repository contains a focused configuration-drift check for three synthetic
server snapshots: `api-01`, `api-02` and `web-01`. It reads local snapshot files
only; it does not connect to or modify real servers.

## Run the checks

From the repository root, run:

```bash
python tools/check_servers.py
```

The current result is `RESULT: DIFFERENT (26/30 checks OK)`. The reported
differences are the SSH access settings on `api-01`, the departed user's account
on `api-01` and `api-02`, and `net.ipv4.tcp_syncookies` on `web-01`.

`DIFFERENT` is the expected finding for the supplied snapshots. The script uses
the first active SSH setting, as required by the baseline.

## Investigation and proposed repairs

See [TASK-3-RESULT.md](TASK-3-RESULT.md) for the ten controls, full command
output, review of the operations notes, proposed repairs and explanation.

The repository includes the baseline and operations notes, plus only the
snapshot files required to run the checks. No environment files or secrets are
included. Proposed repairs are documentation only and have not been run on
servers.
