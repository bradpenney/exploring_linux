---
date: "2026-04-04 18:47"
title: "Users and Groups in Linux: User Account Management"
description: "Manage Linux users and groups with useradd, usermod and groupadd: the /etc/passwd and /etc/group files, service accounts, onboarding, and locking an account properly."
---

# Users and Groups

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive:</span> [Users & Access](file_permissions.md){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards" markdown>

    -   :material-account-key: __Users & Access__ — step 2 of 2

        ---

        ← [File Permissions](file_permissions.md) · **you are here** · *(last step)* →

        [Start the deep dive →](file_permissions.md)

    </div>
<!-- PATHWAY_ROADMAP:END -->

!!! tip "Prerequisites"
    For understanding your own access level — checking your groups, `sudo -l`, and why you get "Permission denied" — see [Understanding Your Permissions](../day_one/permissions.md) in Day One.

A new team member starts Monday and needs to read the application logs but not its secrets. A monitoring agent needs to run as its own user, so that a flaw in it doesn't hand an attacker root. Someone leaves, and their access has to end today.

Each of those is a job for user and group management. It's routine work, with a few traps that fail silently: forgetting one flag removes a user from every group they had, and the obvious way to "lock" an account leaves SSH keys working. This article starts with how Linux identifies users and the files that define them, then covers managing users, groups and service accounts, and ends with the scenarios above.

---

## Where You Might Have Seen This

Active Directory (AD) has users, security groups and service accounts, and so does Linux. A standalone Linux server keeps them in local files rather than a directory service, and you manage them from the command line:

| Active Directory | Linux Equivalent |
|-----------------|-----------------|
| User account | User account (`/etc/passwd`) |
| Security group | Group (`/etc/group`) |
| Service account | System account (low UID, `nologin` shell) |
| Group membership | Secondary groups (`usermod -aG`) |
| Disable account | Lock and expire the account (`usermod -L -e 1`) |
| Password policy | Password aging (`chage`) |

Linux servers can also join an AD domain, usually through SSSD (the System Security Services Daemon) and `realm join`. Domain users then work like local ones, but they don't appear in `/etc/passwd`; `getent passwd username` looks a user up in every source the system uses, local files and the domain alike.

One difference from AD: every Linux user has exactly one primary group, set at creation, plus any number of secondary groups. Group membership decides which files a user can reach, which privileged tools they can use (`sudo`, for example), and which directories they can enter, so it's where most access problems end up.

!!! tip "useradd vs adduser"
    On Debian and Ubuntu, `adduser` is an interactive wrapper that prompts for details and applies the distribution's defaults. `useradd` is the lower-level command found on every distribution. On the RHEL family, `adduser` is just another name for `useradd`. Use `useradd` in scripts and anywhere the same commands must work on both families; on Debian and Ubuntu, `adduser` is the friendlier choice at the keyboard.

    The two families differ in one default: `useradd` creates a home directory automatically on the RHEL family, but not on Debian or Ubuntu. Passing `-m` makes it explicit on both.

---

## How Linux Identifies Users

The kernel doesn't know users by name. It tracks every user by a number, the **UID** (user ID), and every group by a **GID** (group ID); names are labels looked up when something needs to show them:

``` bash title="See the Numeric IDs Behind Usernames"
id jsmith
# uid=1001(jsmith) gid=1001(jsmith) groups=1001(jsmith),1002(developers),10(wheel)
```

`gid=1001(jsmith)` is a *user private group*: both families create a group with the same name as each new user, as that user's primary group. `wheel` is the RHEL family's administrators group; Debian and Ubuntu call it `sudo`.

### The UID Ranges

The numbers fall into ranges, set in `/etc/login.defs`:

| UID Range | Type | Examples |
|-----------|------|---------|
| `0` | Root | `root` — full system access |
| `1–999` | System accounts | `nginx`, `www-data`, `chrony`, `sshd` |
| `1000+` | Regular users | `jsmith`, `alice`, `bob` |
| `65534` | `nobody` | The "no one in particular" account, outside both ranges |

The exact split varies a little: the RHEL family hands out system UIDs from 201 up (the lower numbers are reserved for fixed assignments), and Debian from 100 up. Only UID `0` is special to the kernel; the ranges are conventions that tools such as `useradd -r` follow.

**System accounts** are created by packages for services to run under. They usually have no login shell and no home directory in `/home`. The point is isolation: if nginx is exploited, the attacker gets the `nginx` (or `www-data`) account's access, not root's.

---

## The Identity Files

Three files in `/etc/` define every local user and group, and a fourth, `/etc/gshadow`, holds the rarely used group passwords.

### /etc/passwd — User Accounts

Despite the name, `/etc/passwd` doesn't contain passwords; they moved to `/etc/shadow` decades ago, because `/etc/passwd` has to be readable by everyone. It defines every local account:

``` bash title="Viewing /etc/passwd"
grep -E '^(root|nginx|jsmith):' /etc/passwd
# root:x:0:0:root:/root:/bin/bash
# nginx:x:986:984:Nginx web server:/var/lib/nginx:/sbin/nologin
# jsmith:x:1001:1001:John Smith:/home/jsmith:/bin/bash
```

Each line has seven colon-separated fields:

``` text title="The Seven Fields"
username : password : UID : GID : comment : home_dir : shell
jsmith   :    x     : 1001: 1001: John Smith: /home/jsmith : /bin/bash
```

| Field | Meaning |
|-------|---------|
| `username` | Login name |
| `password` | `x` means password is in `/etc/shadow` |
| `UID` | User ID number |
| `GID` | Primary group ID |
| `comment` | Full name or description (GECOS field) |
| `home_dir` | Home directory path |
| `shell` | Login shell (`/bin/bash`, `/usr/sbin/nologin`, `/bin/false`) |

**The shell field** is how to spot a service account. `/usr/sbin/nologin` (or `/sbin/nologin`, the same program) means the account exists to own files and run processes, but nobody can log in to it interactively.

### /etc/group — Group Definitions

`/etc/group` lists every local group and its members:

``` bash title="Viewing /etc/group"
grep -E '^(wheel|developers):' /etc/group
# wheel:x:10:jsmith,alice
# developers:x:1002:jsmith,bob,carol
```

Each line is `group_name:password:GID:member_list`.

The member list holds only the users who have this as a *secondary* group. Users whose *primary* group it is aren't listed here, because the primary group is recorded in their `/etc/passwd` line; `getent group` and `id` are the reliable way to see everyone.

### /etc/shadow — Password Hashes

`/etc/shadow` holds the password hashes (one-way scrambles of the passwords) and the password-aging settings. Only root can read it:

``` bash title="Viewing /etc/shadow (requires root)"
sudo getent shadow jsmith
# jsmith:$y$j9T$...:20440:0:99999:7:::
```

The fields are `username:hash:last_changed:min_age:max_age:warn_days:inactive:expiry`, plus a reserved ninth. The `$y$` prefix names the hashing method, here yescrypt, the default on current Fedora, Debian and Ubuntu (RHEL 9 still uses SHA-512, shown as `$6$`). A hash starting with `!` belongs to a locked password. `last_changed` and `expiry` count days since 1 January 1970.

You rarely need to read the file itself. `passwd`, `chage` and `usermod` manage it, and `sudo chage -l jsmith` shows the aging settings in readable form.

---

## Managing Users

### Creating Users

All the commands in this section change system accounts, so they run with `sudo`:

``` bash title="⚠️ Caution (Modifies Accounts): useradd"
sudo useradd -m -s /bin/bash jsmith                                     # (1)!
sudo useradd -m -s /bin/bash -c "John Smith" -u 1050 jsmith             # (2)!
sudo useradd -r -s /usr/sbin/nologin -c "My Application Service" myapp  # (3)!
sudo passwd jsmith                                                      # (4)!
# New password:
# Retype new password:
```

1. A regular user with a home directory and Bash as the login shell.
2. The same, with a comment (the full name) and a chosen UID. Fixed UIDs matter when the same account must own files on several servers, such as on a shared network filesystem.
3. A service account: system UID range, no home directory, no login shell.
4. Set a password. For servers reached over SSH, users usually log in with keys, and the password matters only for `sudo`; the [Getting Access](../day_one/getting_access.md#password-or-key) article covers keys.

| Flag | Meaning |
|------|---------|
| `-m` | Create home directory at `/home/username` |
| `-s /bin/bash` | Set login shell |
| `-c "comment"` | Set comment/full name |
| `-u 1050` | Specify UID |
| `-g groupname` | Set primary group |
| `-G group1,group2` | Set supplementary groups |
| `-r` | Create a system account (UID in the system range, no home directory) |
| `-d /custom/home` | Set custom home directory |

### Modifying Users

`usermod` changes an existing account:

``` bash title="usermod — Modify an Existing User"
sudo usermod -aG developers jsmith           # (1)!
sudo usermod -aG developers,auditors jsmith  # (2)!
sudo usermod -s /bin/zsh jsmith              # (3)!
sudo usermod -d /opt/jsmith -m jsmith        # (4)!
sudo usermod -L -e 1 jsmith                  # (5)!
sudo usermod -U -e "" jsmith                 # (6)!
sudo usermod -e 2026-12-31 jsmith            # (7)!
```

1. Add the user to a secondary group. Without `-a` (append), `-G` *replaces* every secondary group with the list given; the warning below covers it.
2. Add to several groups at once.
3. Change the login shell.
4. Change the home directory (`-m` moves the existing files to it).
5. Lock the account, SSH keys included; [Deleting Users](#deleting-users) below explains why both flags are needed.
6. Unlock it: restore the password and clear the expiry date.
7. Set the account to expire on a date, for contractors and temporary access.

!!! warning "Never forget `-a` when adding to groups"
    `usermod -G developers jsmith` without `-a` removes `jsmith` from every other secondary group (`wheel` or `sudo`, and anything else) and leaves `developers` as the only one. Nothing warns you; the user finds out when something stops working. Always write `usermod -aG`, or use `gpasswd -a jsmith developers`, which can only add.

Group changes don't reach sessions that are already running: a process's groups are fixed when it starts. The user picks up a new group at their next login, which for SSH means a new connection.

### Deleting Users

Removing an account is usually the last step, after locking it and reviewing what it owns. Locking comes first, and it takes more than the obvious command. `usermod -L` (and `passwd -l`, which does the same) only disables the *password*: it puts `!` in front of the hash. A user with an SSH key can still log in. Setting the account's expiry date to day 1 (2 January 1970) blocks every kind of login, keys included:

``` bash title="Locking an Account"
sudo usermod -L -e 1 jsmith         # (1)!
sudo loginctl terminate-user jsmith # (2)!
```

1. Lock the password and expire the account; the `usermod` man page gives the same advice.
2. End any sessions and processes the user still has running.

``` bash title="🚨 DANGER (Destructive): userdel"
sudo find / -xdev -user jsmith | head -20   # (1)!
sudo userdel jsmith                         # (2)!
sudo userdel -r jsmith                      # (3)!
```

1. ✅ Safe (Read-Only): files the user owns outside their home directory. Run it *before* deleting, while the name still resolves.
2. Remove the account, keeping the home directory.
3. Remove the account **and** the home directory and mail spool. There's no undo.

After deletion, files the user owned elsewhere show a bare UID in `ls -l`, and a new account created later with the same UID inherits them. [Finding Files](finding_files.md#practice-exercises) shows how to find such files with `-nouser`.

---

## Managing Groups

Groups have their own small set of commands:

``` bash title="Group Management Commands"
sudo groupadd developers              # (1)!
sudo groupadd -g 1050 developers      # (2)!
sudo usermod -aG developers jsmith    # (3)!
sudo gpasswd -d jsmith developers     # (4)!
sudo groupdel developers              # (5)!
groups jsmith                         # (6)!
# jsmith : jsmith wheel developers

id jsmith                             # (7)!
# uid=1001(jsmith) gid=1001(jsmith) groups=1001(jsmith),10(wheel),1002(developers)
```

1. Create a new group.
2. Create with a specific GID.
3. Add a user to a group (same as `usermod -aG`).
4. Remove a user from a group.
5. Delete a group. It refuses while the group is any user's primary group.
6. Check group membership.
7. The fuller view — numeric IDs alongside every group.

---

## Switching Users

There are two ways to act as another user. `su` asks for the *target* user's password; `sudo` asks for *your own* and checks the sudo rules:

``` bash title="Switching User Context"
su - jsmith                                                   # (1)!
su - jsmith -c 'ls -l ~'                                      # (2)!
sudo -i                                                       # (3)!
sudo -u jsmith -i                                             # (4)!
sudo -u nginx test -r /var/www/myapp/index.html && echo ok    # (5)!
```

1. Become `jsmith`, which needs `jsmith`'s password. The hyphen starts a login shell, with `jsmith`'s environment and home directory.
2. Run one command as `jsmith`.
3. A root login shell through `sudo`, using your own password. `su -` alone would need *root's* password, and many systems, Ubuntu included, have no root password set at all.
4. A login shell as another user, through `sudo`: the usual way for an administrator to become a user without knowing their password.
5. Check whether the `nginx` account can read a file (`www-data` on Debian and Ubuntu). Testing as the service account is the quickest way to settle a "Permission denied" from a service.

**`su -` vs `su`:** use the hyphen. Without it, you change user but keep your current working directory and most of your environment, including variables like `PATH`, so commands may not behave as they would for that user.

---

## Service Accounts: A Critical Pattern

A service account is a user that no person logs in as, created so that one application runs with only the access it needs:

<figure markdown>
![A request reaches an nginx worker running as the service account www-data. Reading the web files in /var/www/html/index.html, root:www-data with mode 640, is allowed through its group, though it cannot change the file. Reading the app secrets in /etc/myapp/secrets, root:root with mode 600, is denied. Writing its own config, /etc/nginx/nginx.conf, root:root with mode 644, is denied: 644 lets it read the file but not write it. If nginx is compromised, the attacker inherits www-data, not root.](../images/users_and_groups/service_account.svg){ width="900" }
<figcaption>The service account bounds what a compromised daemon can reach.</figcaption>
</figure>

The web server reads its content through its group, and can't change that content, read other applications' secrets, or rewrite its own configuration. A compromise gives the attacker those limits, not root.

``` bash title="Creating a Service Account"
sudo useradd -r -s /usr/sbin/nologin -d /var/lib/myapp -c "My Application Service" myapp   # (1)!
sudo install -d -o myapp -g myapp -m 750 /var/lib/myapp                                      # (2)!
sudo su - myapp                                                                              # (3)!
# This account is currently not available.
```

1. `-r` makes a system account (system UID range, no home directory created), `-s` blocks interactive login, `-d` records `/var/lib/myapp`, the standard place for a service's state, as its home, and `-c` describes it.
2. `install -d` creates the directory with its owner, group and mode in one step.
3. Confirm that nobody can log in as the account, root included.

**Service account conventions:**

- Use `-r`, so the UID comes from the system range
- Set the shell to `/usr/sbin/nologin`
- Let the account write only its own state and logs; its code and configuration stay owned by root
- Name it after the application: `nginx`, `chrony`, `myapp`

For a service run by systemd, there's an option that needs no account at all: `DynamicUser=yes` in the unit file makes systemd create a throwaway UID each time the service starts. `man systemd.exec` describes it.

---

## Common Scenarios

=== "New Team Member Onboarding"

    A new developer needs to log in, belong to the team group, and read the system logs.

    ``` bash title="Onboard a New Developer"
    sudo useradd -m -s /bin/bash -c "Jane Developer" jdev   # (1)!
    sudo passwd jdev                                        # (2)!
    sudo chage -d 0 jdev                                    # (3)!
    sudo usermod -aG developers,systemd-journal jdev        # (4)!
    id jdev                                                 # (5)!
    # uid=1003(jdev) gid=1003(jdev) groups=1003(jdev),1002(developers),190(systemd-journal)
    ```

    1. Create the account.
    2. Set a temporary password, used for `sudo`; they log in with an SSH key.
    3. Force a password change at first use.
    4. Add the team group, and `systemd-journal`, which can read the whole system journal on both families. On Debian and Ubuntu, `adm` also reads the classic files in `/var/log`.
    5. Verify.

    !!! danger "Don't add developers to the `docker` group"
        Membership of the `docker` group is equivalent to root: anyone in it can start a container that mounts the host's root filesystem. [Understanding Your Permissions](../day_one/permissions.md) explains why. Rootless Podman lets developers run containers as themselves, with no group to grant.

=== "Offboarding a User"

    A developer is leaving: end their access now, review what they own, and remove the account later.

    ``` bash title="Offboard a Developer"
    sudo usermod -L -e 1 jsmith                         # (1)!
    sudo loginctl terminate-user jsmith                 # (2)!
    sudo crontab -l -u jsmith                           # (3)!
    sudo grep -rn jsmith /etc/sudoers /etc/sudoers.d/   # (4)!
    sudo find / -xdev -user jsmith | head -30           # (5)!
    sudo userdel -r jsmith                              # (6)!
    ```

    1. Lock the password *and* expire the account, so SSH keys stop working too.
    2. End any sessions and processes still running as the user.
    3. Scheduled jobs that would otherwise keep running under their name.
    4. Personal sudo rules, which outlive the account unless removed.
    5. Files they own outside their home directory: review these, and give anything still needed to a team account.
    6. After the review period, remove the account and home directory.

    On a server joined to a directory such as AD, disabling the account in the directory is the step that matters; the local commands above are for local accounts.

=== "Deploying an Application Service"

    A new application needs to run as its own user, reading its code and configuration and writing only its own state.

    ``` bash title="Set Up Application Service Account"
    sudo useradd -r -s /usr/sbin/nologin -d /var/lib/orders-api -c "Orders API" orders-api   # (1)!
    sudo install -d -o root -g root       -m 755 /opt/orders-api         # (2)!
    sudo install -d -o root -g orders-api -m 750 /etc/orders-api         # (3)!
    sudo install -d -o orders-api -g orders-api -m 750 /var/lib/orders-api   # (4)!
    sudo su - orders-api                                                 # (5)!
    # This account is currently not available.
    ```

    1. Create the service account.
    2. Application code: owned by root, so the service can run it but not change it.
    3. Configuration: owned by root, readable by the service's group, invisible to everyone else.
    4. State: the one place the service can write.
    5. Confirm nobody can log in as the account.

    The service's logs go to the systemd journal, so it needs no log directory of its own. The [File Permissions](file_permissions.md#common-ownership-patterns) article explains why a service shouldn't own its own code.

=== "Auditing User Access"

    For a security audit or an incident, find out who has access to what.

    ``` bash title="User Access Audit"
    awk -F: '$7 !~ /(nologin|false)$/ {print $1, $3, $7}' /etc/passwd   # (1)!

    getent group wheel sudo                                            # (2)!

    awk -F: '$3 == 0 {print $1}' /etc/passwd                           # (3)!

    sudo -l -U jsmith                                                  # (4)!

    sudo journalctl -u sshd --since "-7d" | grep Accepted             # (5)!

    sudo chage -l jsmith                                               # (6)!
    ```

    1. Accounts with a real login shell: name, UID and shell.
    2. Members of the administrators group (`wheel` on the RHEL family, `sudo` on Debian and Ubuntu).
    3. Every account with UID 0. Anything except `root` is root under another name, and a classic sign of compromise.
    4. Everything `jsmith` may run through `sudo`, from groups and individual rules alike.
    5. Successful SSH logins in the last week (the unit is `ssh` on Debian and Ubuntu).
    6. Password and account aging, including the expiry date.

---

## Quick Reference

### User Commands

| Command | What It Does |
|---------|-------------|
| `useradd -m -s /bin/bash username` | Create user with home dir and bash shell |
| `useradd -r -s /usr/sbin/nologin svcname` | Create service account |
| `sudo -u user -i` | Log in as another user through `sudo` |
| `passwd username` | Set or change password |
| `usermod -aG groupname username` | Add user to a group (don't forget -a!) |
| `usermod -L -e 1 username` | Lock the account, SSH keys included (`-L` alone locks only the password) |
| `usermod -U -e "" username` | Unlock it |
| `userdel -r username` | Delete user and home directory |
| `chage -l username` | Show password aging info |
| `id username` | Show UID, GID, and groups |
| `groups username` | Show group memberships |

### Group Commands

| Command | What It Does |
|---------|-------------|
| `groupadd groupname` | Create a new group |
| `gpasswd -a username groupname` | Add user to group |
| `gpasswd -d username groupname` | Remove user from group |
| `groupdel groupname` | Delete a group |
| `getent group groupname` | Show group members |

### Key Files

| File | Contents |
|------|---------|
| `/etc/passwd` | User accounts (7-field format) |
| `/etc/shadow` | Password hashes and aging (root only) |
| `/etc/group` | Group definitions and memberships |
| `/etc/gshadow` | Group passwords and admin (rare) |
| `/etc/skel/` | Template files copied to new home directories |

---

## Practice Exercises

??? question "Exercise 1: Create a Developer Account"
    Create a user account for `alice` with:

    - Full name: "Alice Developer"
    - Bash shell
    - Member of the `developers` group (create it if needed)
    - Forced password change on first login

    ??? tip "Solution"
        ``` bash title="Create Alice's Account"
        getent group developers || sudo groupadd developers       # (1)!
        sudo useradd -m -s /bin/bash -c "Alice Developer" alice    # (2)!
        sudo passwd alice                                          # (3)!
        sudo usermod -aG developers alice                          # (4)!
        sudo chage -d 0 alice                                      # (5)!
        id alice                                                   # (6)!
        ```

        1. Create the group only if it doesn't exist yet. (`useradd -G developers` would also work in step 2, once the group exists.)
        2. Create Alice's account.
        3. Set a temporary password.
        4. Add to the developers group.
        5. Force a password change on first login.
        6. Verify.

??? question "Exercise 2: Create a Service Account"
    Create a service account for an application called `webapp`:

    - No interactive login
    - Home directory at `/opt/webapp`
    - System account (UID under 1000)

    ??? tip "Solution"
        ``` bash title="Create webapp Service Account"
        sudo useradd -r -s /usr/sbin/nologin -d /opt/webapp -c "Web Application Service" webapp   # (1)!
        sudo install -d -o webapp -g webapp -m 750 /opt/webapp                                      # (2)!
        sudo su - webapp                                                                            # (3)!
        # This account is currently not available.
        getent passwd webapp                                                                        # (4)!
        # webapp:x:985:985:Web Application Service:/opt/webapp:/usr/sbin/nologin
        ```

        1. Create the system account: no login shell, home recorded as `/opt/webapp`.
        2. Create the home directory, which `useradd -r` doesn't do.
        3. Verify it can't log in.
        4. Check the entry in `/etc/passwd`.

??? question "Exercise 3: The usermod -aG Gotcha"
    User `bob` is in these groups: `bob`, `developers`, `auditors`.

    Someone runs `usermod -G wheel bob`.

    What groups is `bob` in now? What should they have run instead?

    ??? tip "Solution"
        After `usermod -G wheel bob` (without `-a`):

        - **`bob` is now in:** `bob` (his primary group, untouched) and `wheel`
        - **Removed from:** `developers`, `auditors`

        `-G` *replaces* the whole list of secondary groups. Without `-a`, it's destructive.

        What they should have run:

        ``` bash title="Correct: Add to wheel Without Removing Other Groups"
        sudo usermod -aG wheel bob
        # Now bob is in: bob, developers, auditors, wheel
        ```

        Either way, `bob` sees the change only after logging in again.

---

## Quick Recap

- **UIDs:** `0` = root, below 1000 = system accounts, `1000+` = regular users, `65534` = `nobody`
- **`/etc/passwd`** — 7-field file defining every account; shell field determines login ability
- **`useradd -m -s /bin/bash`** — create a regular user; `useradd -r -s /usr/sbin/nologin` for service accounts
- **`usermod -aG group user`** — the `-a` is mandatory; without it you remove all other groups; changes apply at next login
- **Service accounts** run applications in isolation: each service gets its own UID, writes only its own state, and never owns its code
- **Locking vs deleting** — `usermod -L -e 1` locks the password and expires the account, which also stops SSH keys; delete later, after review
- **`docker` group** — root-equivalent; don't hand it out

## What's Next?

[Pipes and Redirection](pipes_and_redirection.md) is next: connecting commands into pipelines and sending their output, and their errors, where you want.

---

## Further Reading

### Command References

- `man useradd` — user creation options and defaults
- `man usermod` — account modification reference
- `man passwd` — password management options
- `man chage` — password aging configuration
- `man su` — switching user context
- `man getent` — query the system databases (passwd, group, etc.)
- `man login.defs` — the UID ranges and account defaults
- `man sudo` — `-i`, `-u`, and `-l -U` for checking another user's rights

### Deep Dives

- [Red Hat: Linux user account management](https://www.redhat.com/en/blog/linux-user-account-management) — an overview of the account commands and files
- [Arch Wiki: Users and Groups](https://wiki.archlinux.org/title/Users_and_groups) — a thorough reference; check paths and defaults against your distribution
- [SSSD](https://sssd.io/) — the project that connects Linux to Active Directory and other directories

### Official Documentation

- [Ubuntu: User management](https://ubuntu.com/server/docs/how-to/security/user-management/) — Ubuntu Server's guide, including account locking

