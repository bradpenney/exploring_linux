---
date: "2025-11-21 16:34"
title: Finding Documentation on a Linux Server
description: "Find documentation on an unfamiliar Linux server: man pages, the login message, service unit files, READMEs, package docs, Git history and config files."
---

# Finding Documentation

!!! tip "Part of Day One"
    This is the sixth article in the [Day One: Getting Started](overview.md) series. You should have already completed [Getting Access](getting_access.md), [Orientation](orientation.md), [Understanding Your Permissions](permissions.md), [Safe Exploration](safe_exploration.md), and [Reading Logs](reading_logs.md).

Being handed access to a server running an application nobody has explained is a common first day. It's clearly running. Config files sit in `/etc/` and something is deployed in `/opt/`, but what it does, how it's put together, and what the team intended are not obvious at first.

Before asking anyone, ask the server. Linux carries a manual for nearly every installed command and file format, systemd records exactly how each service is started, and application teams leave a trail in READMEs, deployment scripts, Git history and config comments. This article works outward through those sources, from the system's built-in manual to the application's own history.

---

## The Built-in Manual System

The first source is the one most often skipped: Linux ships a manual for installed commands and file formats. It's always there, it works offline, and it describes the exact version installed on this server, which online documentation may not.

### man — The Manual

`man` followed by a command's name opens its manual page:

``` bash title="✅ Safe: Read the Manual" linenums="1"
man systemctl
man find
man sshd_config
```

The page opens in a pager, the same kind of viewer as `less`. Every page follows the same layout, here for `systemctl`:

``` text title="The Top of a Man Page"
SYSTEMCTL(1)                     systemctl                     SYSTEMCTL(1)

NAME
       systemctl - Control the systemd system and service manager

SYNOPSIS
       systemctl [OPTIONS...] COMMAND [UNIT...]

DESCRIPTION
       systemctl may be used to introspect and control the state of the
       "systemd" system and service manager...
```

**Navigating man pages:**

| Key | Action |
|-----|--------|
| `Space` | Page down |
| `b` | Page up |
| `/pattern` | Search forward |
| `n` | Next match |
| `N` | Previous match |
| `q` | Quit |

**Key insight:** jump straight to a section by searching for its heading. Type `/^OPTIONS` (the `^` means "at the start of a line") and press Enter, instead of reading from the top.

### Man Page Sections — The Hidden Power

Man pages are organized into numbered sections, and the number in a page's heading, like the `(1)` in `SYSTEMCTL(1)`, says which. Three matter most on a server:

| Section | What It Contains |
|---------|-----------------|
| 1 | User commands (`man ls`, `man grep`) |
| 5 | **Config file formats**: what every setting in a config file means |
| 8 | System administration commands (`man sshd`) |

`man` searches the sections in order and opens the first page it finds, so `man sshd_config` works without a number. The number matters when one name exists in two sections. `crontab` is both a command and a file format, and `man crontab` opens the command; ask for section 5 to get the format:

``` bash title="✅ Safe: Read Config File Formats" linenums="1"
man 5 crontab         # (1)!
man 5 sshd_config     # (2)!
man 5 fstab           # (3)!
man 5 sudoers         # (4)!
```

1. The cron schedule file format. `man crontab` alone gives `crontab(1)`, the command that edits it.
2. Every setting in the SSH server's config file, `/etc/ssh/sshd_config`.
3. The filesystem table, `/etc/fstab`: which disks are mounted where at boot.
4. The `sudo` rules file covered in [Understanding Your Permissions](permissions.md).

**Key insight:** when you meet a config file you don't understand, try `man 5` followed by the file's name. When it exists, it explains every option the file can contain.

??? tip "What if there's no man page?"
    Some software doesn't ship a section-5 page, and minimal installs and containers often leave man pages out entirely. nginx, for example, has only `nginx(8)`, for the command; its configuration is documented online. When `man` prints "No manual entry", try:

    ``` bash title="✅ Safe: Fallback When the Man Page Isn't There" linenums="1"
    less /etc/nginx/nginx.conf   # (1)!

    find /usr/share/doc -maxdepth 1 -name "*nginx*"   # (2)!

    # Or the project's own documentation, usually the most complete:
    # nginx: https://nginx.org/en/docs/
    ```

    1. The config file itself, which is often heavily commented.
    2. Any documentation the package installed.

    For production services, the project's official documentation is often more complete than the man page anyway. Check that it matches the installed version (`nginx -v`).

### --help — Quick Reference

For a fast summary without opening a pager, most commands accept `--help` (some, like nginx, use `-h`):

``` bash title="✅ Safe: Quick Help" linenums="1"
nginx -h
systemctl --help
find --help
```

The output is compact: the flags, a one-line description of each, and nothing more. It's the right tool when you remember a flag exists but not exactly how it's spelled:

``` text title="nginx -h Output"
Usage: nginx [-?hvVtTq] [-s signal] [-p prefix]
             [-e filename] [-c filename] [-g directives]

Options:
  -?,-h         : this help
  -v            : show version and exit
  -V            : show version and configure options then exit
  -t            : test configuration and exit
  -c filename   : set configuration file (default: /etc/nginx/nginx.conf)
  -s signal     : send signal to a master process: stop, quit, reopen, reload
```

**Key insight:** `--help` is faster than `man` for looking up a flag. Use `man` when you need to understand *how* an option behaves.

### info — Extended Documentation

GNU tools, including `bash`, the core file commands (`coreutils`) and `find`, keep their fullest documentation in `info` rather than in their man pages:

``` bash title="✅ Safe: Extended Documentation" linenums="1"
info bash
info coreutils
info find
```

Press `q` to quit. If a GNU tool's man page feels thin, `info` usually has the complete reference.

---

## What the Server Tells You About Itself

Before any application's documentation, let the server say what it is: what its administrators wanted you to know, which services it runs, and how each one starts.

### The Login Message

The message of the day (MOTD) is the text shown at login, written by whoever manages the server. On a well-run system it tells new users exactly what they need to know:

``` bash title="✅ Safe: Read the Login Message" linenums="1"
cat /etc/motd
```

A useful MOTD might look like:

``` text title="A Useful MOTD"
=========================================
  prod-web-01 - API Server (Production)
  Application: orders-api v2.4
  Owner: orders-team@example.com
  Runbook: https://wiki.example.com/orders-api
  DO NOT restart services without a change ticket
=========================================
```

Some systems assemble the message from several files (`/etc/motd.d/` on the RHEL family, `/run/motd.dynamic` on Ubuntu), so if `/etc/motd` is empty, scroll back to what you saw when you logged in. An empty or generic message is information too: the server may be new, or nobody has set one up.

### What's Running Here

`systemctl` lists every service systemd is running, which says what the server is for:

``` bash title="✅ Safe: List Running Services" linenums="1"
systemctl list-units --type=service --state=running
```

The output describes the server's purpose without a single document:

``` text title="Running Services"
UNIT                     LOAD   ACTIVE SUB     DESCRIPTION
chronyd.service          loaded active running NTP client/server
nginx.service            loaded active running The nginx HTTP and reverse proxy server
node_exporter.service    loaded active running Prometheus Node Exporter
orders-api.service       loaded active running Orders API Application
sshd.service             loaded active running OpenSSH server daemon

LOAD   = Reflects whether the unit definition was properly loaded.
ACTIVE = The high-level unit activation state.
```

Read it from the bottom of the stack up: `chronyd` keeps the clock right and `sshd` lets you in (both standard on any server), `node_exporter` reports metrics to a monitoring system, `nginx` receives web traffic, and `orders-api` is the custom application it serves. That's this server's job, before reading a single config file. (On Debian and Ubuntu, the clock and SSH services are named `chrony` and `ssh`.)

### Read the Service File

Once you know a service's name, `systemctl cat` shows its full unit file: how it starts, which user it runs as, what environment it needs, and what it depends on:

``` bash title="✅ Safe: Read a Service Unit File" linenums="1"
systemctl cat nginx
systemctl cat orders-api
```

A unit file says a great deal in a few lines:

``` ini title="A Service Unit File"
# /etc/systemd/system/orders-api.service
[Unit]
Description=Orders API Application
Wants=network-online.target
After=network-online.target

[Service]
Type=simple
User=orders
WorkingDirectory=/opt/orders-api
ExecStart=/opt/orders-api/bin/orders-api --config /etc/orders-api/config.yml
EnvironmentFile=/etc/orders-api/environment
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

From this one file you know the application's binary is `/opt/orders-api/bin/orders-api`, its config is `/etc/orders-api/config.yml`, it runs as the `orders` user, it waits for the network before starting, and systemd restarts it five seconds after any crash.

!!! warning "Environment files often hold secrets"
    `EnvironmentFile=` names a file of settings passed to the application at startup, and it's a common place for passwords and API keys. `systemctl cat` shows only its path, which is safe. If you can read the file itself, don't copy its contents into a chat, a ticket or a terminal recording.

**Key insight:** `systemctl cat` is often the best single command for learning how an application is actually deployed on *this* server, whatever its generic documentation says.

---

## Application Documentation

The server's own records say how the application runs; the application's files say what it is and how it's meant to be operated. Three kinds are worth finding.

### README Files

Developers almost always include a README. It's the first place to look for application-level context: what it does, how it's configured, and what it needs to run:

``` bash title="✅ Safe: Find README Files" linenums="1"
find /var/www /opt /home -name "README*" 2>/dev/null  # (1)!
find /var/www /opt /home -maxdepth 4 -name "*.md" 2>/dev/null | head -20  # (2)!
```

1. `2>/dev/null` discards error messages from directories you can't read. Without it, `find` prints a "Permission denied" line for every restricted directory, burying the results.
2. `-maxdepth 4` stops `find` four levels down, which keeps the search quick. It goes before tests like `-name` because it applies to the whole search.

You might find:

``` text title="README Files Found"
/opt/orders-api/README.md
/opt/orders-api/docs/DEPLOYMENT.md
/opt/orders-api/docs/CONFIGURATION.md
/var/www/frontend/README.md
```

Read them with `less` so you can scroll and search:

``` bash title="✅ Safe: Read a README" linenums="1"
less /opt/orders-api/README.md
```

### Deployment Scripts

Deployment scripts are documentation in executable form. They record how the application is built, configured, tested and deployed, often in more practical detail than any prose document:

``` bash title="✅ Safe: Find Deployment Scripts" linenums="1"
find /var /opt /home /usr/local -name "deploy*" -type f 2>/dev/null | head -20
find /var /opt /home /usr/local -name "*.sh" -path "*/scripts/*" 2>/dev/null | head -20
find /opt -name "Makefile" 2>/dev/null
```

Read them; don't run them:

``` bash title="✅ Safe: Read Deployment Scripts" linenums="1"
less /opt/orders-api/scripts/deploy.sh
less /opt/orders-api/Makefile
```

A deploy script shows which commands start the application, which environment variables it needs, and what the rollback procedure is. That kind of knowledge often lives nowhere else.

!!! warning "Scope Your Searches"
    Searching from `/` can take minutes on a busy server, and it reads through every mounted filesystem, network shares included. Always scope searches to specific directories such as `/var`, `/opt`, `/home` and `/usr/local`, and use `2>/dev/null` to hide errors from directories you can't read.

---

## Package Documentation

Software installed through the system's package manager usually brings documentation with it, in `/usr/share/doc/`. (Minimal installs and container images often leave it out to save space.) The most useful part is often the package's changelog, which records what the distribution changed in the upstream software, including security fixes backported to an older version:

=== "RHEL / Fedora"

    ``` bash title="✅ Safe: Explore Package Documentation" linenums="1"
    rpm -qd nginx                       # (1)!
    rpm -q --changelog nginx | head -20 # (2)!
    ```

    1. Lists every documentation file the `nginx` package installed.
    2. The distribution's changelog for the package, newest entry first: version updates, patches, and the CVE (Common Vulnerabilities and Exposures) numbers of security fixes.

=== "Debian / Ubuntu"

    ``` bash title="✅ Safe: Explore Package Documentation" linenums="1"
    ls /usr/share/doc/nginx/                           # (1)!
    zless /usr/share/doc/nginx/changelog.Debian.gz     # (2)!
    ```

    1. The package's documentation directory. A `README.Debian` file here, when there is one, explains how Debian's packaging differs from the upstream software.
    2. The distribution's changelog for the package. `zless` reads compressed files directly.

**Key insight:** distribution packages don't always behave like the upstream project's documentation describes. Distributions change default paths, split configuration into extra files, and backport security fixes without changing the version number, so a server running "nginx 1.20" may well have fixes from much later. The package's own documentation and changelog explain the differences.

---

## Git History on the Server

When application code is deployed as a Git repository, its history is a record of what the team changed and why. Find the repositories first:

``` bash title="✅ Safe: Find Git Repos on the Server" linenums="1"
find /var /opt /home -name ".git" -type d 2>/dev/null | head -10
```

Once you've found one, read its recent history:

``` bash title="✅ Safe: Understand Recent Changes" linenums="1"
git -C /opt/orders-api log --oneline -20  # (1)!
```

1. `-C /opt/orders-api` runs `git` as if you had `cd`'d into that directory first. `--oneline` condenses each commit to one line: its short ID and summary.

``` text title="Recent Commits"
a3f2c19 Fix connection pool exhaustion under load
b891de4 Increase payment provider timeout to 30s
c7d4a11 Add retry logic for failed payment webhooks
d523ef2 Update config for new payment provider API endpoint
e094bc3 Emergency fix: revert webhook rate limiting (causing timeouts)
```

Five commits, and you know this application has had connection pool problems, timeout trouble with an external provider, and an emergency rollback recently. A README won't tell you that.

!!! tip "Detected dubious ownership"
    If `git` refuses with `fatal: detected dubious ownership in repository`, the repository belongs to another user, typically the account that deploys the application. Since Git 2.35.2, `git` refuses to work in other people's repositories by default, because a repository's own settings can make `git` run commands. To read the history of one repository you trust, allow it for that single command:

    ``` bash title="✅ Safe: Read a Repository Owned by Another User" linenums="1"
    git -c safe.directory=/opt/orders-api -C /opt/orders-api log --oneline -20
    ```

    `-c` sets the option for this one command only, and changes no configuration.

To see the history of a single file, and who last changed each of its lines:

``` bash title="✅ Safe: Understand a Specific File" linenums="1"
git -C /opt/orders-api log --oneline -- config/app.yml    # (1)!
git -C /opt/orders-api blame config/app.yml | head -20     # (2)!
```

1. `--` separates `git`'s options from the file path, so a path that happens to match a branch name isn't mistaken for one.
2. `blame` shows who last changed each line of the file, and in which commit.

`git blame` shows each line's commit ID, author, date and content:

``` text title="git blame Output"
a3f2c19 (Jane Smith    2024-01-10 14:23:11) pool_size: 20
b891de4 (Bob Johnson   2024-01-08 09:15:44) provider_timeout: 30
d523ef2 (Jane Smith    2024-01-05 16:30:02) provider_url: https://api.provider.example
```

**Key insight:** the authors in the history are the people who know this code. Their names tell you who to ask; the commit messages tell you which questions are worth asking.

---

## Config Files as Documentation

Config files are the ground truth of how a service is actually running. Documentation describes the defaults and the options; the config file shows what was chosen, and, when it's commented, why. nginx keeps its configuration in a slightly different layout on each family:

=== "RHEL / Fedora"

    ``` bash title="✅ Safe: Find Config Files" linenums="1"
    ls /etc/nginx/
    ls /etc/nginx/conf.d/          # (1)!
    find /etc -maxdepth 2 -name "*.conf" 2>/dev/null
    ```

    1. Each site's configuration is a `.conf` file here, loaded by the main `nginx.conf`.

=== "Debian / Ubuntu"

    ``` bash title="✅ Safe: Find Config Files" linenums="1"
    ls /etc/nginx/
    ls /etc/nginx/sites-enabled/   # (1)!
    find /etc -maxdepth 2 -name "*.conf" 2>/dev/null
    ```

    1. The sites nginx actually serves. Each entry is usually a link to a file in `sites-available/`, so a site can be switched off by removing the link without deleting its configuration.

Read the main configuration with `less`:

``` bash title="✅ Safe: Read Active Configuration" linenums="1"
less /etc/nginx/nginx.conf
```

Well-maintained config files carry comments explaining the decisions that weren't obvious:

``` nginx title="A Well-Commented Config"
# Raised from the default 512 to handle payment webhook bursts
# See: https://jira.example.com/ORDERS-1234
worker_connections 1024;

# Upstream timeout set above the payment provider's 10s response target
proxy_read_timeout 15s;
```

When config files aren't commented, search them for the settings that matter:

``` bash title="✅ Safe: Search Config Files" linenums="1"
grep -rE "listen|server_name|root" /etc/nginx/   # (1)!
grep -rE "timeout|pool" /etc/orders-api/
```

1. `-r` searches every file under the directory; `-E` lets `|` mean "or", so one search finds all three settings.

---

## Quick Reference

Every command from this article, grouped by source:

``` bash title="✅ Safe: Documentation Hunt" linenums="1"
# Built-in command help
man systemctl
man 5 sshd_config          # (1)!
systemctl --help

# System state
cat /etc/motd
systemctl list-units --type=service --state=running
systemctl cat servicename

# Application docs
find /var/www /opt /home -name "README*" 2>/dev/null
find /var /opt /home /usr/local -name "deploy*" -type f 2>/dev/null | head -20

# Package docs
rpm -qd packagename                 # RHEL family
ls /usr/share/doc/packagename/      # Debian / Ubuntu

# Git history
find /var /opt /home -name ".git" -type d 2>/dev/null | head -10
git -C /path/to/repo log --oneline -20
git -C /path/to/repo log --oneline -- path/to/file
git -C /path/to/repo blame path/to/file | head -30

# Config files
ls /etc/servicename/
grep -r "keyword" /etc/servicename/
```

1. A config file format (section 5).

---

## Practice Problems

Both problems are read-only: you investigate without running the application, its scripts, or anything that changes the server.

??? question "Problem 1: Understand an Installed Service"
    You find nginx running on an unfamiliar server. Using only what's on the server, find out which version it is, where its config is, how it's started, and what the distribution changed in its package.

    ??? tip "Answer"
        ``` bash title="✅ Safe: Investigate nginx" linenums="1"
        nginx -v                       # (1)!
        man nginx                      # (2)!
        systemctl cat nginx            # (3)!
        ls /etc/nginx/                 # (4)!
        less /etc/nginx/nginx.conf     # (5)!
        rpm -q --changelog nginx | head -20   # (6)!
        ```

        1. The version.
        2. The command's manual.
        3. The service unit file: how it's started, and the config file it's given.
        4. The config directory's layout.
        5. The main config.
        6. The distribution's changelog. On Debian and Ubuntu: `zless /usr/share/doc/nginx/changelog.Debian.gz`.

        Start with `systemctl cat nginx`: it gives the binary's path, the user it runs as, and where its config lives, and everything else follows from there. The changelog explains why this installation may behave differently from the project's own documentation.

??? question "Problem 2: Understand a Deployed Application"
    You find a directory at `/opt/webapp`. Piece together what it is, what it does, and what the team has been working on recently, without running anything or asking anyone.

    ??? tip "Answer"
        ``` bash title="✅ Safe: Understand a Deployed Application" linenums="1"
        ls -la /opt/webapp/                                         # (1)!
        less /opt/webapp/README.md                                  # (2)!
        find /opt/webapp -type d -name "docs" 2>/dev/null           # (3)!
        find /opt/webapp -name "deploy*" -o -name "Makefile" 2>/dev/null  # (4)!
        systemctl list-units --type=service | grep webapp           # (5)!
        systemctl cat webapp                                        # (6)!
        git -C /opt/webapp log --oneline -15                        # (7)!
        ```

        1. What's here.
        2. What it's for.
        3. Any docs directory.
        4. Deploy scripts and build files.
        5. Is it a service?
        6. How it runs.
        7. Recent changes. If `git` reports dubious ownership, add `-c safe.directory=/opt/webapp`.

        The README gives the intent, the deploy scripts the operational reality, and `git log` what the team has changed recently, which often points at active problems or work in progress. Between them you can build a solid picture of an application without talking to anyone.

---

## Key Takeaways

| Source | Commands | What It Tells You |
|--------|----------|-------------------|
| Built-in help | `man cmd`, `man 5 config`, `cmd --help` | How commands and config files work |
| System state | `systemctl list-units`, `systemctl cat svc` | What's running and how it's deployed |
| Login message | `cat /etc/motd` | What the team wants you to know |
| README files | `find ... -name "README*"` | Application purpose and setup |
| Deploy scripts | `find ... -name "deploy*"` | How it's actually built and deployed |
| Package docs | `rpm -qd pkg`, `/usr/share/doc/pkg/` | What the distribution changed |
| Git history | `git log`, `git blame` | What changed, when, and who decided it |
| Config files | `ls /etc/svc/`, `grep -r "key" /etc/svc/` | How the service is actually configured |

## What's Next?

Before making any change, read [The "Don't Do This" Guide](safety_guide.md): the commands and habits behind most avoidable production incidents.

---

## Further Reading

### Command References

- `man man` — sections, searching, and choosing between pages that share a name
- `man find` — every `find` option; `-maxdepth` limits the depth, `-type f` restricts it to files
- `man systemd.unit` and `man systemd.service` — every setting a unit file can contain
- `man git-log` — history options including `--since`, `--author`, `--follow`, and output formats
- `man git-blame` — who last changed each line; `-L` limits it to a range of lines

### Official Documentation

- [The Linux Documentation Project](https://tldp.org/) — long-standing guides and HOWTOs; check the date on any page before relying on it
- [GNU Coreutils Manual](https://www.gnu.org/software/coreutils/manual/) — the core file and text commands, in more depth than their man pages
- [systemd Documentation](https://systemd.io/) — the systemd project's own documentation
- [nginx documentation](https://nginx.org/en/docs/) — every directive, for the configuration examples above

### Related Articles

- [Orientation](orientation.md) — identifying what's running and what resources the server has
- [Reading Logs](reading_logs.md) — once you understand what's running, logs tell you how it's behaving
