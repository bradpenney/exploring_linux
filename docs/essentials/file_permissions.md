---
date: "2025-08-25 13:01"
title: "File Permissions in Linux: chmod, chown, and umask"
description: "Change Linux file permissions with chmod, ownership with chown, and defaults with umask, plus the setuid, setgid and sticky bits and when each one is the right tool."
---

# File Permissions

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive:</span> [Users & Access](file_permissions.md){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards" markdown>

    -   :material-account-key: __Users & Access__ — step 1 of 2

        ---

        ← *(first step)* · **you are here** · [Users and Groups](users_and_groups.md) →

        [Start the deep dive →](file_permissions.md)

    </div>
<!-- PATHWAY_ROADMAP:END -->

!!! tip "Prerequisites"
    This article is about *managing* permissions. If you need to understand the permission system (how to read `rwxr-xr-x`, why you get "Permission denied," or what the permission check order is), start with [Understanding Your Permissions](../day_one/permissions.md) in Day One.

Inheriting a web application with broken permissions is a common first encounter: files the web server should read owned by the wrong user, a deployment script missing its execute bit, a shared directory letting users delete each other's work.

Each of those is a different kind of fix: the permission bits, the ownership, the defaults that new files get, and three special bits that change how files and directories behave. This article covers the four in that order, then puts them together in the scenarios that come up most.

---

## Where You Might Have Seen This

NTFS permissions on Windows (Read, Write, Read & Execute, Modify, Full Control) cover the same ground with more parts. A standard Linux permission set has three entries instead of a list of access control entries (ACL entries), and `ls -l` shows all of it as one string instead of behind a Security tab. Linux has full ACLs too, through `getfacl` and `setfacl`, for when three entries aren't enough.

| Windows | Linux Equivalent |
|---------|-----------------|
| Read (R) | `r` (read) |
| Write (W) | `w` (write) |
| Execute (X) | `x` (execute) |
| Full Control | `rwx`, plus being the owner: only the owner (or root) can change a file's permissions, whatever its bits say |
| Users and groups | Users and groups (same concept) |
| Owner | Owner (`u`) |
| Everyone | Other (`o`) |

The set-user-ID and set-group-ID bits have no clean Windows equivalent. They let a program run with its owner's or group's rights instead of the caller's, and [Special Permission Bits](#special-permission-bits) covers them.

---

## The Tools at a Glance

Each permission tool changes one kind of thing, so the first question is what needs to change:

<figure markdown>
![A decision fan for wrong access to a file: what needs to change? The rwx bits: chmod, which changes the file mode bits. The owner or group: chown or chgrp. The defaults for new files: umask, the default permission mask. Special behavior: chmod with the SUID, SGID or sticky bit.](../images/file_permissions/tools.svg){ width="900" }
<figcaption>Four tools, four kinds of change.</figcaption>
</figure>

The permission bits themselves change most often, so `chmod` comes first.

---

## chmod — Changing Permissions

`chmod` (change file mode) has two notations: **symbolic**, for adding or removing particular bits, and **octal**, for setting all of them at once. Only the file's owner or root can run it on a file.

### Symbolic Notation

Symbolic notation describes what to change: who, what operation, and which permissions.

``` bash title="Symbolic chmod Syntax"
chmod [who][operator][permissions] file
#      u/g/o/a  +/-/=    r/w/x
```

| Who | Meaning |
|-----|---------|
| `u` | User (owner) |
| `g` | Group |
| `o` | Other |
| `a` | All (user + group + other) |

| Operator | Meaning |
|----------|---------|
| `+` | Add permission |
| `-` | Remove permission |
| `=` | Set exactly (overwrite existing) |

``` bash title="Symbolic chmod Examples"
chmod u+x script.sh         # (1)!
chmod g-w config.conf       # (2)!
chmod o= sensitive.key      # (3)!
chmod a+r shared.txt        # (4)!
chmod u+x,g-w,o= deploy.sh  # (5)!
chmod +x deploy.sh          # (6)!
```

1. Add execute for the owner.
2. Remove write from the group.
3. Remove all permissions from others.
4. Add read for everyone.
5. Combine multiple changes in one command.
6. Make a script executable. With no "who", `+x` adds execute for everyone, except where your `umask` (covered [below](#umask-default-permissions)) masks it out.

**When to use symbolic:** when you want to change particular bits and leave the rest alone. `chmod +x` on a new script is the most common use; [Your First Bash Script](bash_first_script.md) shows where it fits.

### Octal Notation

Octal gives each permission a value, and each digit is the sum of the values for one class of user:

| Permission | Value |
|------------|-------|
| Read (`r`) | 4 |
| Write (`w`) | 2 |
| Execute (`x`) | 1 |
| None (`-`) | 0 |

Three digits cover owner, group, and other:

``` bash title="Octal chmod Examples"
chmod 644 config.conf       # (1)!
chmod 755 deploy.sh         # (2)!
chmod 600 ~/.ssh/id_ed25519 # (3)!
chmod 700 ~/.ssh/           # (4)!
chmod 775 /var/www/html/    # (5)!
```

1. `rw-r--r--` — owner read/write, group read, other read.
2. `rwxr-xr-x` — owner full, group and other read/execute.
3. `rw-------` — owner read/write, nobody else.
4. `rwx------` — owner full, nobody else.
5. `rwxrwxr-x` — owner and group full, other read/execute.

**Calculating octal:** add the values for each set of three.

``` text title="Adding Up Octal Digits"
rwx = 4+2+1 = 7
rw- = 4+2+0 = 6
r-x = 4+0+1 = 5
r-- = 4+0+0 = 4
--- = 0+0+0 = 0
```

So `rwxr-xr--` = `7` `5` `4` = `754`.

**When to use octal:** when you know the complete result you want. It's the usual form in scripts and documentation, because it states the final permissions rather than a change to whatever was there.

### Common Permission Patterns

A handful of combinations cover most real files and directories:

| Pattern | Octal | Who It's For | Typical Use |
|---------|-------|-------------|-------------|
| `rw-r--r--` | 644 | Owner rw, everyone r | Config files, web content |
| `rw-------` | 600 | Owner only | SSH private keys, secrets |
| `rwxr-xr-x` | 755 | Owner rwx, everyone rx | Executables, directories |
| `rwx------` | 700 | Owner only | Private directories |
| `rwxrwsr-x` | 2775 | Owner+group rwx, others rx, setgid | Shared team directories (see [SGID](#sgid-set-group-id)) |
| `rw-rw-r--` | 664 | Owner+group rw, others r | Shared files |

### Recursive chmod

`chmod -R` changes a directory and everything under it:

``` bash title="Recursive chmod"
chmod -R 755 /var/www/html/
```

!!! warning "chmod -R gives files and directories the same bits"
    Directories need execute (`x`) so they can be entered; ordinary files usually shouldn't have it. `chmod -R 755` makes every file executable, and `chmod -R 644` locks everyone out of the subdirectories. Two ways set them differently:

    ``` bash title="Different Permissions for Directories and Files"
    chmod -R u=rwX,go=rX /var/www/html/                # (1)!

    find /var/www/html -type d -exec chmod 755 {} +    # (2)!
    find /var/www/html -type f -exec chmod 644 {} +
    ```

    1. Capital `X` adds execute only to directories, and to files that already have execute for someone. One command gives directories `755` and plain files `644`.
    2. The explicit form with [`find`](finding_files.md#-exec-run-a-command-on-each-result), which also removes execute from files that had it by mistake.

`chmod` changes only the permission bits. *Who* the file belongs to, which decides whose bits are whose, is a separate command.

---

## chown — Changing Ownership

`chown` changes who owns a file and which group it belongs to. Only root can change a file's owner, even if you own the file: otherwise anyone could hand files to another user and dodge disk quotas or plant files in their name. The owner can change the group, but only to a group they belong to.

``` bash title="chown Syntax and Examples"
sudo chown jsmith file.txt                  # (1)!
sudo chown jsmith:developers file.txt       # (2)!
chown :developers file.txt                  # (3)!
sudo chown -R deploy:webdev /srv/myapp/     # (4)!
ls -l file.txt                              # (5)!
```

1. Change the owner only.
2. Change owner and group together.
3. Change the group only: note the leading colon. No `sudo` needed if you own the file and belong to `developers`; this is the same as `chgrp developers file.txt`.
4. Recursive: everything under the directory.
5. Check the result.

### chgrp — Changing Group Only

`chgrp` is a dedicated command for changing only the group:

``` bash title="chgrp Examples"
chgrp developers project-files/
sudo chgrp -R webdev /srv/myapp/
```

`chown :group` and `chgrp group` do the same thing; many people use `chown` for both, since it can also change the owner in the same command.

### Common Ownership Patterns

Most ownership fixes follow one of a few patterns. The most important one is for anything a service reads: the service should be able to read its files but not change them.

``` bash title="Typical Ownership Operations"
sudo chown -R deploy:nginx /var/www/myapp/      # (1)!
sudo chown root:root /etc/nginx/nginx.conf      # (2)!
ls -l /etc/nginx/                               # (3)!
```

1. Web content: owned by the account that deploys it, with the web server's group so it can read. The group is `nginx` (or `apache`) on the RHEL family and `www-data` on Debian and Ubuntu.
2. Configuration copied from another system keeps the copier's ownership; system configuration belongs to root.
3. Check who owns everything in a directory.

!!! warning "Don't let a service own its own files"
    `chown -R www-data:www-data /var/www/myapp` is a common fix for "the web server can't read the files", and it works, but it also lets the web server *rewrite* the application. A flaw in the application then becomes a way to change its code or plant files that it serves. Make the deploying account the owner and give the service group read access, as above; [Common Scenarios](#common-scenarios) shows the full pattern.

---

## umask — Default Permissions

New files and directories get their permissions from a starting point and a mask. Programs normally ask for `0666` (`rw-rw-rw-`) for a new file and `0777` (`rwxrwxrwx`) for a new directory, and every bit set in the process's `umask` (user file-creation mask) is then removed:

``` bash title="Checking and Setting umask"
umask           # (1)!
# 0022
```

1. `0022` masks out write for group and others, so new files get `644` (`rw-r--r--`) and new directories `755` (`rwxr-xr-x`). Some distributions give ordinary users `0002` instead, when each user has a private group of their own.

The mask *removes* bits; it doesn't subtract numbers. For the usual values the two give the same answer, but not always: with a umask of `033`, files get `644`, not the `633` that subtraction suggests, because files never had execute bits to remove.

**Common umask values:**

| umask | File Default | Directory Default | Use Case |
|-------|-------------|-------------------|----------|
| `022` | 644 | 755 | Standard — others can read, not write |
| `027` | 640 | 750 | Secure — group can read, others nothing |
| `077` | 600 | 700 | Very private — owner only |
| `002` | 664 | 775 | Collaborative — group can write too |

Setting the mask changes it for the current shell and everything started from it; a line in a startup file makes it stick:

``` bash title="Setting umask"
umask 027                       # (1)!
echo "umask 027" >> ~/.bashrc   # (2)!
```

1. This shell only, from now on.
2. Every new interactive shell. `~/.profile` (or `~/.bash_profile`) covers login shells that don't read `~/.bashrc`.

??? tip "umask in Production"
    Security baselines such as the CIS Benchmarks call for a system-wide `umask` of `027`, set in `/etc/profile.d/` or `/etc/login.defs`, so that new files are never readable by everyone. Two consequences catch people out. Files you create for a web server to read may need an explicit `chmod` or group afterwards. And services started by systemd don't read any shell startup file: their mask comes from the `UMask=` setting in the unit file, which defaults to `0022`.

---

## Special Permission Bits

Beyond `rwx`, each file has three more bits, which change how a program runs or how a directory behaves. All three appear on every Linux system.

### SUID — Set User ID

The **set-user-ID bit** (SUID) makes a program run as the file's *owner* rather than as the user who started it. It's how ordinary users can do the few things that need root without `sudo`, such as changing their own password:

``` bash title="SUID in Action"
ls -l /usr/bin/passwd     # (1)!
# -rwsr-xr-x. 1 root root 32712 Feb  7 12:00 /usr/bin/passwd
#    ^
#    's' in the owner execute position = SUID set
```

1. Any user can run `passwd`, and it runs as root, because root owns the file. `passwd` itself then makes sure an ordinary user can change only their own password.

A lowercase `s` means both SUID and the owner's execute bit are set. An uppercase `S` means SUID is set without execute, which does nothing and is almost always a mistake.

``` bash title="Setting SUID"
sudo chmod u+s /usr/local/bin/mytool   # (1)!
sudo chmod 4755 /usr/local/bin/mytool  # (2)!
```

1. Symbolic.
2. Octal: the leading `4` sets SUID.

!!! danger "Don't add SUID to your own programs"
    A root-owned SUID program runs with full root privileges for whoever starts it, so any flaw in it is a way for any user to become root. Linux ignores the bit on scripts (files that start with `#!`), so it doesn't even work for those. To let users run one privileged task, a narrow `sudo` rule is the right tool, and [Linux Capabilities](../efficiency/capabilities.md) shows how to grant a program one specific privilege instead of all of root. Auditing the SUID programs already on a system is routine hardening:

    ``` bash title="Find All SUID Files"
    sudo find / -xdev -perm -4000 -type f
    ```

    The list should be short and made of known system tools (`passwd`, `sudo`, `su`, `mount` and a few more). Anything else deserves a look.

### SGID — Set Group ID

The **set-group-ID bit** (SGID) on a **program** makes it run with the file's group, as SUID does with the owner. On a **directory**, it does something more useful day to day: new files and subdirectories created inside get the directory's group instead of their creator's primary group.

``` bash title="SGID on Directories"
sudo mkdir /opt/project              # (1)!
sudo chown root:developers /opt/project
sudo chmod 2775 /opt/project         # (2)!

ls -la /opt/
# drwxrwsr-x  2 root developers 4096 Mar 10 09:00 project
#        ^
#        's' in group execute position = SGID set

touch /opt/project/README.md    # (3)!
ls -la /opt/project/README.md
# -rw-rw-r-- 1 jsmith developers 0 Mar 10 09:01 README.md
#                      ^^^^^^^^^^
#                      inherited from directory, not jsmith's primary group
```

1. Create a shared project directory, owned by the `developers` group.
2. `775` lets the group write, and the leading `2` sets SGID: anything created inside now gets the `developers` group, whatever the creator's primary group is.
3. Create a file to prove it. The group's `rw` comes from the creator's umask of `0002`; with `0022`, the group could read the file but not change it, so shared directories need both the bit and a suitable umask.

``` bash title="Setting SGID"
chmod g+s /opt/project       # (1)!
chmod 2775 /opt/project      # (2)!
```

1. Symbolic.
2. Octal — the `2` prefix sets SGID.

**When to use SGID on directories:** any directory where several people create files that all of them need to use. Without it, each file gets its creator's primary group, and the rest of the team can't change it. New subdirectories inherit the SGID bit too, so the whole tree stays consistent.

One gap: SGID applies to files *created* in the directory. A file moved in with `mv` keeps the group it already had, so files moved from a home directory still need a `chgrp`.

### Sticky Bit

The **sticky bit** on a **directory** means that a file inside can be deleted or renamed only by its owner, the directory's owner or root, even though other users can write to the directory:

``` bash title="The Sticky Bit"
ls -la /tmp     # (1)!
# drwxrwxrwt  18 root root 420 Mar 10 09:35 /tmp
#           ^
#           't' in other execute position = sticky bit set
```

1. `/tmp` is writable by everyone, but you can only delete your own files.

That's what makes a shared `/tmp` workable: everyone can create files there, but nobody can delete or replace someone else's. (Predictable file names in `/tmp` are still unsafe, because another user can create the file first; scripts should use `mktemp`.)

``` bash title="Setting the Sticky Bit"
sudo chmod +t /srv/dropbox/        # (1)!
sudo chmod 1770 /srv/dropbox/      # (2)!
```

1. Symbolic.
2. Octal: the leading `1` sets the sticky bit. `770` limits the directory to its owner and group; everyone-writable (`1777`) is for `/tmp` and very little else.

**When to use the sticky bit:** any directory where several users write files and shouldn't be able to delete each other's, such as a shared drop directory.

---

## Common Scenarios

=== "Fix a Broken Deployment"

    A new application was deployed, and the web server can't read the files. They're owned by `deploy:deploy` with mode `700`; the web server runs as `nginx` (RHEL family) or `www-data` (Debian/Ubuntu).

    ``` bash title="Fix Deployment Permissions"
    namei -l /var/www/myapp/index.html                    # (1)!
    sudo chgrp -R nginx /var/www/myapp/                   # (2)!
    sudo chmod -R u=rwX,g=rX,o= /var/www/myapp/           # (3)!
    ```

    1. Diagnose: the permissions on every directory along the path, as well as the file itself.
    2. Give the web server's group to the content (`www-data` on Debian and Ubuntu). `deploy` stays the owner, so the web server can read the files but not change them.
    3. Owner reads and writes, the group reads (and enters directories), everyone else gets nothing.

    !!! tip "Still 403 on the RHEL family? Check SELinux"
        On the RHEL family, SELinux adds a second check on top of the permission bits: the web server may read only files labeled as web content. Files *moved* into `/var/www` with `mv` keep the label from where they came from, so the bits look right and nginx still gets "Permission denied". `ls -Z` shows the labels, and `sudo restorecon -Rv /var/www/myapp` resets them to the defaults for that location.

=== "Set Up a Shared Team Directory"

    Several developers need to write to `/opt/project/`, and new files should automatically be usable by the whole team.

    ``` bash title="Set Up Shared Directory"
    sudo mkdir /opt/project                  # (1)!
    sudo chown root:developers /opt/project
    sudo chmod 2770 /opt/project             # (2)!
    ls -ld /opt/project                      # (3)!
    # drwxrws---. 2 root developers 4096 Mar 10 09:00 /opt/project
    ```

    1. Create the directory and give it to the team's group.
    2. The team can read, write and enter it; nobody else can. The leading `2` sets SGID, so new files get the `developers` group.
    3. Verify: the `s` in the group's execute position is SGID.

    Team members also need a umask of `0002` while working there, or their new files will be group-readable but not group-writable.

=== "Secure Sensitive Files"

    Private keys, credentials, and sensitive configuration need restrictive permissions to pass security audits.

    ``` bash title="Secure Sensitive Files"
    chmod 600 ~/.ssh/id_ed25519                          # (1)!
    chmod 700 ~/.ssh/
    sudo chown root:myapp /etc/myapp/secrets.env         # (2)!
    sudo chmod 640 /etc/myapp/secrets.env
    sudo find /etc/myapp -type f -perm /o=r              # (3)!
    ```

    1. SSH private key: the owner can read and write it, nobody else can do anything. `ssh` refuses to use a private key that others can read.
    2. Application secrets: root owns the file and the application's group can read it, so the application can use the secrets but not change them.
    3. Lists any file under `/etc/myapp` that everyone can read. `-perm /o=r` matches if that bit is set; any output needs a look.

=== "Audit Permissions"

    Something is behaving unexpectedly and you suspect permissions. Work from the specific file outward:

    ``` bash title="Permissions Audit"
    ls -l /path/to/target                             # (1)!
    namei -l /path/to/target/file                     # (2)!
    sudo find /var/www -xdev -type f -perm -0002      # (3)!
    sudo find / -xdev -type f -perm -4000             # (4)!
    sudo find /opt -nouser                            # (5)!
    ```

    1. Check the file or directory in question.
    2. Check every directory on the path: one without execute for you blocks everything below it.
    3. Files anyone can write to: a security problem in web content.
    4. SUID programs: a known, short list.
    5. Files whose owner account no longer exists.

---

## Quick Reference

### chmod Cheat Sheet

| Goal | Symbolic | Octal |
|------|----------|-------|
| Owner can read and write | `chmod u=rw file` | `chmod 600 file` |
| Owner rwx, others r-x | `chmod u=rwx,go=rx file` | `chmod 755 file` |
| Owner rw, group r, others nothing | `chmod u=rw,g=r,o= file` | `chmod 640 file` |
| Add execute for everyone | `chmod a+x file` | — |
| Remove write from group and other | `chmod go-w file` | — |
| Directories 755 only | `find . -type d -exec chmod 755 {} +` | — |
| Set SUID | `chmod u+s file` | `chmod 4755 file` |
| Set SGID on directory | `chmod g+s dir/` | `chmod 2775 dir/` |
| Set sticky bit | `chmod +t dir/` | `chmod 1770 dir/` |
| Directories `x`, files not, in one pass | `chmod -R u=rwX,go=rX dir/` | — |

### Special Bits in ls Output

The special bits borrow the execute positions in `ls -l`, and the letter's case says whether execute is also set:

| ls Shows | What It Means |
|----------|--------------|
| `rws` in owner position | SUID set (file runs as owner) |
| `rwS` in owner position | SUID set but execute bit missing (likely a problem) |
| `rws` in group position | SGID set (program runs with the group / directory passes on its group) |
| `rwS` in group position | SGID set without group execute |
| `rwt` in other position | Sticky bit set (only the owner can delete) |
| `rwT` in other position | Sticky bit set without others' execute (still works on directories others can't enter) |

---

## Practice Exercises

??? question "Exercise 1: Octal to Symbolic"
    Without running any commands, translate these octal permissions to the `rwx` notation:

    1. `chmod 644`
    2. `chmod 755`
    3. `chmod 600`
    4. `chmod 4755`

    ??? tip "Solution"
        1. `644` → `rw-r--r--` (owner: rw, group: r, other: r)
        2. `755` → `rwxr-xr-x` (owner: rwx, group: rx, other: rx)
        3. `600` → `rw-------` (owner: rw, nobody else)
        4. `4755` → `rwsr-xr-x` (755 + SUID = `s` in owner position)

        To verify: `stat -c "%A" /etc/hosts` shows symbolic permissions; `stat -c "%a" /etc/hosts` shows octal.

??? question "Exercise 2: Fix Web Server Permissions"
    A web application is deployed to `/var/www/myapp/`. The web server runs as `www-data` (Debian/Ubuntu; substitute `nginx` on the RHEL family). The files are owned by `deploy:deploy` with permissions `700`.

    Write the commands to fix this so:

    - The web server can read all files
    - The web server cannot write any files (security requirement)
    - The `deploy` user can still read and write

    ??? tip "Solution"
        ``` bash title="Fix Web Server Permissions"
        sudo chown -R deploy:www-data /var/www/myapp/            # (1)!
        sudo find /var/www/myapp -type d -exec chmod 750 {} +   # (2)!
        sudo find /var/www/myapp -type f -exec chmod 640 {} +   # (3)!
        ```

        1. `deploy` stays the owner, and `www-data` becomes the group.
        2. Directories `750` (`rwxr-x---`): `deploy` can change them, `www-data` can enter and list them, others get nothing.
        3. Files `640` (`rw-r-----`): `deploy` can write, `www-data` can read, others get nothing.

        `sudo chmod -R u=rwX,g=rX,o= /var/www/myapp/` does steps 2 and 3 in one command.

        This setup: `deploy` (owner) can write files during deployment. `www-data` (group) can read files during serving. Others have no access.

??? question "Exercise 3: Shared Directory Setup"
    Your team uses `/opt/shared/` for shared project files. Files created by one developer should automatically be accessible to the whole `devteam` group. Set this up correctly.

    ??? tip "Solution"
        ``` bash title="Shared Directory Setup"
        sudo chown root:devteam /opt/shared/    # (1)!
        sudo chmod 2775 /opt/shared/            # (2)!
        ls -ld /opt/shared/                     # (3)!
        # drwxrwsr-x. 2 root devteam 4096 Mar 10 09:00 /opt/shared/
        #       ^
        #       's' confirms SGID is set
        ```

        1. Give the directory to the `devteam` group.
        2. `775` (`rwxrwxr-x`): team members can read and write, others can read and enter. The leading `2` sets SGID, so new files get the `devteam` group.
        3. Verify.

        For files to be group-*writable* as well as group-owned, team members need a umask of `0002`; with `0022`, the rest of the team can read each other's files but not change them.

---

## Quick Recap

- **`chmod`** — change permissions; symbolic (`u+x`) to change particular bits, octal (`755`) to set them all; capital `X` for "directories only"
- **`chown`** — change owner and/or group: `chown user:group file`; only root can change the owner
- **`umask`** — removes bits from new files' permissions: `022` gives files 644, directories 755; systemd services use `UMask=`
- **SUID** (`u+s` / `4xxx`) — program runs as its owner; audit the list, never add it to your own programs
- **SGID** (`g+s` / `2xxx`) — program runs with its group; on directories, new files get the directory's group
- **Sticky bit** (`+t` / `1xxx`) — on directories, only a file's owner can delete or rename it
- **Service content pattern:** the deploying account owns the files, the service's group can read them (`chown -R deploy:nginx`, `chmod -R u=rwX,g=rX,o=`); never let a service own what it serves

## What's Next?

[Users and Groups](users_and_groups.md) is next: creating the accounts and groups these permissions refer to, and the `/etc/passwd` and `/etc/group` files that define them.

---

## Further Reading

### Command References

- `man chmod` — complete chmod documentation including special bits
- `man chown` — ownership change options
- `man chgrp` — group change command
- `help umask` — the Bash builtin that sets the mask
- `man systemd.exec` — `UMask=` and the other settings a service runs with
- `man namei` — follow a pathname and show permissions at each level
- `man getfacl` — Access Control Lists (when standard permissions aren't enough)
- `man setfacl` — set fine-grained ACL permissions

### Deep Dives

- [Red Hat: Linux file permissions explained](https://www.redhat.com/en/blog/linux-file-permissions-explained) — an overview with worked examples
- [Linux File Permissions and Attributes](https://wiki.archlinux.org/title/File_permissions_and_attributes) — Arch Wiki deep dive on permissions and ACLs
- [Red Hat: Linux permissions: SUID, SGID, and sticky bit](https://www.redhat.com/en/blog/suid-sgid-sticky-bit) — the special bits in more depth

### Official Documentation

- [GNU Coreutils: chmod](https://www.gnu.org/software/coreutils/manual/html_node/chmod-invocation.html) — authoritative chmod reference
- [CIS Benchmarks](https://www.cisecurity.org/cis-benchmarks) — published security baselines for each distribution, including the permission and `umask` settings auditors check

