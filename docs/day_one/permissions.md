---
date: "2025-11-21 16:34"
title: Understanding Your Linux Permissions
description: "Check your privilege level on a Linux server before you change anything: read file permissions, find your groups, see what sudo allows, and ask for access."
---

# Understanding Your Permissions

!!! tip "Part of Day One"
    This is the third article in the [Day One: Getting Started](overview.md) series. You should have already completed [Getting Access](getting_access.md) and [Orientation](orientation.md).

Every account on a Linux server has a privilege level, and that level decides how much damage a mistake can do. On company servers, access is deliberately tight: one wrong command run with administrator rights can take down a production service. Knowing your level before you start also explains most of the "Permission denied" errors you'll meet.

This article works through three questions in order: how Linux decides who may touch a file, which level of access your own account has, and what to do when the answer is "not enough".

---

## Understanding Linux Permission Hierarchy

Linux accounts sit on three steps, from least to most powerful:

<figure markdown>
![Three steps of increasing power. A regular user, with a $ prompt, can touch only their own files: the safest default. A regular user with sudo becomes root for one command, after authenticating. root, uid 0, with a # prompt, has no restrictions and can change or break anything. Power and risk rise together.](../images/permissions/levels.svg){ width="900" }
<figcaption>Power and risk rise together: most work belongs on the lowest step that can do it.</figcaption>
</figure>

The middle step isn't a separate kind of account. You're always logged in as either a regular user or root; `sudo` (short for "superuser do") lets a regular user run a single command as root, after confirming their own password. That one-command-at-a-time elevation is what "escalating privileges" means, and it's why `sudo` is the step to treat with the most care.

---

## The Three Permission Levels

The same three levels, with what each can do and who usually has it:

| Level | What You Can Do | Typical Users |
|-------|----------------|---------------|
| **Regular User** | Only your own files, limited system access | Developers, on most company servers |
| **Sudo User** | Run individual commands as root | Administrators, and developers who own a service |
| **Root** | Everything. No limits. | Administrators only, and rarely logged in directly |

Which one you are depends on how Linux controls access to files, so that comes first.

---

## Understanding File Permissions (rwx)

Every file and directory on Linux carries permissions that say who may read it, change it, or run it. Almost every "Permission denied" you'll see comes from these few letters.

### Why This Matters

File permissions explain:

- Why you can read some files but not others
- Why `cd /root` fails but `cd /home` works
- Why some scripts won't run even though you can read them (they lack the execute permission)
- Why you need `sudo` to edit system files

Three system locations show the idea. The output differs slightly between the two distribution families, so pick yours:

=== "RHEL / Fedora"

    ``` bash title="✅ Safe: Check Permissions on Common Locations" linenums="1"
    ls -ld /root  # (1)!
    # dr-xr-x---. 14 root root 4096 Jan 15 10:00 /root

    ls -ld /home
    # drwxr-xr-x. 5 root root 4096 Jan 15 10:00 /home

    ls -l /etc/shadow  # (2)!
    # ----------. 1 root root 1664 Jan 15 10:00 /etc/shadow
    ```

    1. `-d` lists the directory entry itself rather than its contents. Without it, `ls` would try to read what's *inside* `/root`, which fails with "Permission denied" for a regular user and tells you nothing about why.
    2. `/etc/shadow` holds every account's password hash. On the RHEL family it has no permissions at all, for anyone: only root can read it, because root ignores file permissions entirely.

    The `.` after each permission string means the file also carries an SELinux label. SELinux (Security-Enhanced Linux) is a second layer of access control that RHEL-family systems enable by default; for reading permissions, you can ignore the dot.

=== "Debian / Ubuntu"

    ``` bash title="✅ Safe: Check Permissions on Common Locations" linenums="1"
    ls -ld /root  # (1)!
    # drwx------ 5 root root 4096 Jan 15 10:00 /root

    ls -ld /home
    # drwxr-xr-x 5 root root 4096 Jan 15 10:00 /home

    ls -l /etc/shadow  # (2)!
    # -rw-r----- 1 root shadow 1234 Jan 15 10:00 /etc/shadow
    ```

    1. `-d` lists the directory entry itself rather than its contents. Without it, `ls` would try to read what's *inside* `/root`, which fails with "Permission denied" for a regular user and tells you nothing about why.
    2. `/etc/shadow` holds every account's password hash. Debian and Ubuntu let the `shadow` group read it, so that a few system tools can check passwords without running as root. Nobody else can.

In both families, only root can look inside `/root`; anyone can list `/home`, but only root can create new directories in it; and ordinary accounts can't read password hashes.

**For Day One:** you don't need every detail below. What matters is that those letter codes (`rwxr-xr-x`) decide who can do what. The tabs are there when you want the details.

### The Details (Optional for Day One)

Four short tabs cover the format, the three permission types, the patterns you'll see most, and the order Linux checks them in:

=== ":material-information: The Basics"

    Every file has three pieces of permission information:

    1. **Owner**: the user who owns the file
    2. **Group**: the group that owns the file
    3. **Permissions**: what the owner, the group, and everyone else (others) can do

    `ls -l` shows all three:

    ``` bash title="✅ Safe: View File Permissions" linenums="1"
    ls -l /etc/hosts
    # -rw-r--r-- 1 root root 220 Jan 15 10:00 /etc/hosts
    ```

    Decoded, position by position:

    ``` text title="Reading an ls -l Line"
    -rw-r--r-- 1 root root 220 Jan 15 10:00 /etc/hosts
    │└┬┘└┬┘└┬┘   └─┬┘ └─┬─┘
    │ │  │  │      │    └── Group owner: root
    │ │  │  │      └─────── File owner: root
    │ │  │  └────────────── Others: read only (r--)
    │ │  └───────────────── Group: read only (r--)
    │ └──────────────────── Owner: read+write (rw-)
    └────────────────────── File type: regular file (-)
    ```

=== ":material-key: Permission Types"

    Each position holds one of three permissions, or a dash for none, and they mean slightly different things for files and directories:

    | Permission | Symbol | For Files | For Directories |
    |------------|--------|-----------|-----------------|
    | **Read** | `r` | View file contents | List directory contents |
    | **Write** | `w` | Modify file | Create/delete files inside |
    | **Execute** | `x` | Run as program/script | Enter the directory (`cd` into it) |
    | **None** | `-` | No access | No access |

    Permissions are shown in groups of three: **owner**, **group**, **others**

    ``` text title="The Three Groups of Three"
    rwxr-xr--
    │││││││││
    │││└┬┘└┬┘
    │││ │  └─── Others: read only (r--)
    │││ └────── Group: read + execute (r-x)
    │└┴──────── Owner: read + write + execute (rwx)
    └────────── File type (d=directory, -=file, l=link)
    ```

=== ":material-file-code: Common Patterns"

    A handful of combinations cover most of what you'll see. The number in brackets is the same permission written in octal, the form you'll see in documentation and in commands like `chmod 644`.

    **Files:**

    ``` text title="Common File Permissions"
    -rw-r--r--  (644)  # Config files - owner writes, others read
    -rw-------  (600)  # Private files like SSH keys
    -rwxr-xr-x  (755)  # Executable scripts
    ```

    **Directories:**

    ``` text title="Common Directory Permissions"
    drwxr-xr-x  (755)  # Standard directory
    drwx------  (700)  # Private directory, such as a home directory
    drwxrwxr-x  (775)  # Shared directory
    ```

    !!! warning "Avoid 777 Permissions in Enterprise"
        Files with `-rwxrwxrwx` (777) permissions mean **anyone can read, write, and execute**. This is a major security risk.

        **In enterprise environments:**

        - Security scanning tools flag 777 files
        - Compliance audits require them to be fixed
        - You may be asked to fix them immediately

        **Never set 777 permissions on production systems.** If you see them, treat them as a misconfiguration to report, not a pattern to copy.

=== ":material-check-circle: How Linux Checks"

    **Critical concept:** Linux checks in order and stops at the first match.

    1. **Are you root?** → Access allowed; root bypasses ordinary file permissions
    2. **Are you the owner?** → Use owner permissions (stop checking)
    3. **Are you in the file's group?** → Use group permissions (stop checking)
    4. **Else** → Use "others" permissions

    **Example:**

    ``` text title="One File, Three Users"
    -rw-r----- 1 alice developers 1024 Jan 15 10:00 report.txt
    ```

    - **alice** (owner): can read and write (`rw-`)
    - **bob** (in the developers group): can only read (`r--`)
    - **charlie** (not owner, not in group): no access (`---`)

    **Important:** even if alice is *also* in the developers group, she gets owner permissions (`rw-`), not group permissions. First match wins.

    !!! warning "Gotcha: the Admin Group ≠ File Access"
        Being in the `wheel` group (RHEL family) or the `sudo` group (Debian and Ubuntu) does **not** let you read files you couldn't read before. Those groups only allow you to *run commands as root* through `sudo`; they don't change the permission check on the file itself.

        - `cat /etc/sudoers` → **Permission denied** (the file is `-r--r-----`, owned by root)
        - `sudo cat /etc/sudoers` → **Works**, because `sudo` runs `cat` as root

        The file's permissions didn't change. You borrowed root's identity for one command, and root bypasses them. This is one of the most common points of confusion on day one.

---

## How to Check Your Permission Level

With file permissions in hand, the next question is which level your own account has. Two tabs cover the two checks, your groups and your `sudo` rules:

=== ":material-account-group: Check Your Groups"

    Your group memberships determine a lot about what you can do:

    ``` bash title="✅ Safe: List Your Groups" linenums="1"
    groups
    # jsmith wheel developers
    ```

    Or with more detail:

    ``` bash title="✅ Safe: Full Group Information" linenums="1"
    id
    # uid=1001(jsmith) gid=1001(jsmith) groups=1001(jsmith),10(wheel),1002(developers)
    ```

    **Key groups to look for** (several have different names in the two families):

    | RHEL / Fedora | Debian / Ubuntu | What It Means |
    |---------------|-----------------|---------------|
    | `wheel` | `sudo` | You can run commands as root with `sudo` |
    | `docker` | `docker` | You can run Docker commands without `sudo`, which is equivalent to root (see the warning below) |
    | `apache` or `nginx` | `www-data` | The web server's own group: access to its files |
    | `adm` | `adm` | On Debian and Ubuntu, read access to most files under `/var/log`; on the RHEL family, those files stay root-only |
    | `systemd-journal` | `systemd-journal` | Can read the full system journal with `journalctl` |
    | Custom groups | Custom groups | Team-specific access (ask your team what they mean) |

    !!! danger "The `docker` group is root access"
        Anyone in the `docker` group can start a container that mounts the server's whole filesystem and edit any file on it, `/etc/shadow` included, without ever typing `sudo`. Treat membership as full root access: request it only when your work needs it, and expect it to be audited. Podman, a Docker-compatible tool that can run containers without root, avoids this by design.

    If you don't see `wheel` or `sudo` in your groups, you're a regular user without root access. That's normal for many developer accounts; it's a security control, not a judgement of your skills.

=== ":material-shield-account: Check Sudo Access"

    Being in the admin group usually means you can run anything as root, but `sudo` can also be limited to specific commands. `sudo -l` lists exactly what your account is allowed:

    ``` bash title="✅ Safe: Check Sudo Permissions" linenums="1"
    sudo -l
    ```

    You might see:

    ``` text title="Full sudo Access"
    User jsmith may run the following commands on prod-web-01:
        (ALL : ALL) ALL
    ```

    This means you can run **any command** as root. Full power, and full responsibility.

    Or something more restrictive:

    ``` text title="Limited sudo Access"
    User jsmith may run the following commands on prod-web-01:
        (root) /usr/bin/systemctl restart nginx
        (root) /usr/bin/systemctl reload nginx
    ```

    This means you can restart or reload `nginx` (a web server) as root, and nothing else.

    **Or you might see:**

    ``` text title="No sudo Access"
    Sorry, user jsmith may not run sudo on prod-web-01.
    ```

    No `sudo` for you. You're working with regular user permissions only.

---

## What "Permission Denied" Actually Means

Sooner or later, a command stops with this error:

``` text title="The Error"
cat: /etc/sudoers: Permission denied
```

**This isn't a bug; it's Linux protecting the system.**

The file permissions from earlier explain it. Check them:

``` bash title="✅ Safe: Check File Permissions" linenums="1"
ls -l /etc/sudoers
# -r--r----- 1 root root 4375 Jan 10 15:30 /etc/sudoers
```

Reading the permission string, `-r--r-----`:

- **Owner (root):** read only (`r--`), and root ignores the limit anyway
- **Group (root):** read only (`r--`)
- **Others (you):** no access (`---`)

You're not root and not in the root group, so Linux checked the permissions and blocked you. (`/etc/sudoers` is the file that defines who may use `sudo`, which is exactly why ordinary accounts can't read it.)

### The Directory Execute Bit — A Common Gotcha

One version of "Permission denied" is especially confusing: the file you want is readable, but a directory on the way to it isn't open to you. Linux has to let you pass through every directory in a path before it reaches the file, and passing through a directory takes its `x` (execute) bit. On a directory, `x` doesn't mean "run it"; it means **"you may enter this directory"**.

``` bash title="✅ Safe: The Confusing Case" linenums="1"
cat /var/app/config/settings.yml
# cat: /var/app/config/settings.yml: Permission denied

ls -l /var/app/config/settings.yml
# ls: cannot access '/var/app/config/settings.yml': Permission denied
```

Even `ls` can't see the file, which is the clue that the problem is a directory, not the file. `namei -l` walks the path one step at a time and shows the permissions of each directory, so you can see where you're stopped:

``` bash title="✅ Safe: Find the Blocking Directory" linenums="1"
namei -l /var/app/config/settings.yml  # (1)!
# f: /var/app/config/settings.yml
# dr-xr-xr-x root    root    /
# drwxr-xr-x root    root    var
# drwxr-xr-x root    root    app
# drwx------ appuser appuser config
#                            settings.yml - Permission denied
```

1. `namei` is installed on both families as part of the standard `util-linux` tools. `-l` prints each path component in `ls -l` style.

`config` is `drwx------`: only its owner, `appuser`, can enter it. The file inside may well be readable, but you can't reach it.

**The fix:** you need execute permission on every directory in the path to the file, not just on the file itself. That's why the usual answer is being added to the application's group, rather than having one file's permissions changed.

### Your Options When Blocked

Which option fits depends on what you were trying to do:

1. **You need to read it:** ask to be added to the right group, or use `sudo` if your rules allow it
2. **You need to edit it:** you almost certainly need `sudo`, or the change belongs to someone else
3. **You were just exploring:** move on to files you *can* read

---

## When to Ask for More Access

Sometimes your work needs access you don't have. The request that gets approved quickly is specific and small:

**DO:**

- Explain what you're trying to accomplish
- Request the minimum access that does it
- Accept "no" gracefully; there may be good reasons you can't see

**DON'T:**

- Try to work around permission limits
- Ask for root access when you need to read one log file
- Take a refusal personally; permissions protect the system, and you

**Example request:**

> "I need to read the nginx error log, `/var/log/nginx/error.log`, to debug the API timeout. Could I get read access through a group, or is there a log tool I should use instead?"

That gets a faster yes than "I need root access."

### Enterprise Access Processes

In larger organizations, and in regulated industries especially, elevated access follows a formal process. What to expect differs by environment:

=== ":material-server: Standard Environments"

    **Typical `sudo` access for development and staging servers:**

    | Aspect | What to Expect |
    |--------|---------------|
    | **Scope** | Specific servers or server groups (not blanket access) |
    | **Approval** | Manager or team lead approval required |
    | **Duration** | Time-limited, renewed periodically (quarterly or annually) |
    | **Auditing** | Every `sudo` command logged and reviewable |

    **Bottom line:** reasonable access, but controlled and monitored.

=== ":material-shield-lock: Production Environments"

    **Stricter controls for production systems:**

    | Feature | How It Works |
    |---------|-------------|
    | **Account checkout** | Privileged accounts are borrowed from a secured vault for a session, instead of granted permanently |
    | **Justification** | A ticket number or business reason is required |
    | **Time-Boxed** | Access expires after hours, not days |
    | **Multiple Approvers** | May need both a manager and the security team |
    | **Auto-Revocation** | Access is removed automatically when the time runs out |

    **Bottom line:** production access is heavily restricted. Plan ahead.

=== ":material-clipboard-check: Example Workflow"

    **Typical enterprise access request:**

    ![The enterprise access process in six steps: submit a request in a ticketing system such as ServiceNow or Jira; justify it with a business reason and server list; your manager approves; the security team validates; access is granted, limited in scope and time; and every action is logged and auditable. Slow on purpose: two approvals before access, an audit trail after.](../images/permissions/access_request.svg){ width="900" }

    *Two approvals before access, an audit trail after.*

    **Timeline:** it varies by organization, but where two approvals are involved, expect days rather than hours, and longer for production.

    !!! tip "Plan Ahead"
        Don't wait until you urgently need access. Request it early in your project timeline, especially for production systems.

---

## The Permissions Cheat Sheet

The checks from this article, by task:

| Task | Check With | What You Need |
|------|-----------|---------------|
| Read a file | `ls -l filename` | Read (`r`) permission, or `sudo` |
| Edit a file | `ls -l filename` | Write (`w`) permission, or `sudo` |
| Run a script | `ls -l script.sh` | Execute (`x`) permission |
| Enter a directory | `ls -ld dirname` | Execute (`x`) on the directory |
| Find which directory blocks you | `namei -l /path/to/file` | Execute (`x`) on every directory in the path |
| Restart a service | `sudo -l` | A `sudo` rule for that service |
| Read protected logs | `id`, then `sudo -l` | Membership of `systemd-journal` (or `adm` on Debian/Ubuntu), or `sudo` |

---

## Practice Problems

Both problems use only read-only commands, so they're safe to run on any server you've been given access to.

??? question "Problem 1: Check Your Access Level"
    Run the commands to determine your permission level on the server. Find out:

    1. What is your username?
    2. What groups are you in?
    3. Can you use `sudo`? If so, what can you `sudo`?

    **Hint:** Use `whoami`, `groups`, `id`, and `sudo -l`.

    ??? tip "Answer"
        ``` bash title="✅ Safe: Check Your Identity and Access" linenums="1"
        whoami    # (1)!
        groups    # (2)!
        id        # (3)!
        sudo -l   # (4)!
        ```

        1. Your username.
        2. Your groups, by name.
        3. The same groups with their numeric IDs, plus your user ID.
        4. Your `sudo` rules, if any.

        **What to note:**

        - Your username from `whoami`
        - Whether `wheel` or `sudo` appears in your groups, and whether `docker` does
        - What `sudo -l` shows: full access, limited access, or none

??? question "Problem 2: Investigate a Permission Denied Error"
    Try to read a protected file. This is safe; the worst that happens is a "no":

    ``` bash title="✅ Safe: Try Reading a Protected File" linenums="1"
    cat /etc/shadow
    ```

    You'll get "Permission denied." Now investigate why:

    1. Check the file's permissions with `ls -l /etc/shadow`
    2. Who owns the file?
    3. What permissions does the owner have?
    4. What permissions do you, as "others", have?

    **Challenge:** on a RHEL-family server, the owner has no permissions either. How does anything ever read this file?

    ??? tip "Answer"
        ``` bash title="✅ Safe: Investigate the Permissions" linenums="1"
        cat /etc/shadow   # (1)!
        # cat: /etc/shadow: Permission denied

        ls -l /etc/shadow   # (2)!
        # ----------. 1 root root 1664 Jan 15 10:00 /etc/shadow      (RHEL / Fedora)
        # -rw-r----- 1 root shadow 1234 Jan 15 10:00 /etc/shadow     (Debian / Ubuntu)
        ```

        1. Try to read it (this fails).
        2. Check why.

        **Analysis:**

        - Owner: `root`, with no permissions on the RHEL family, or read and write on Debian and Ubuntu
        - Group: `root` with no permissions (RHEL family), or `shadow` with read only (Debian family)
        - Others: no permissions (`---`) on both
        - You're not root, and not in the `shadow` group, so you're blocked

        **The challenge:** root bypasses ordinary file permissions, so a `----------` file is still readable by root and by programs running as root, such as the login service. The permissions only stop everyone else.

        Don't prove it with `sudo cat /etc/shadow`, even if your `sudo` rules allow it. The file holds every account's password hash, and on a company server, reading it is logged and will need a justification.

---

## Quick Recap

| Scenario | What to Do | Commands |
|----------|-----------|----------|
| **First time on server** | Find your access level | `groups`: what groups am I in?<br/>`sudo -l`: what can I `sudo`?<br/>`id`: full identity information |
| **Permission denied error** | Investigate why | `ls -l filename`: check ownership<br/>`namei -l path`: find a blocking directory<br/>Ask for access if needed |
| **Using `sudo`** | Use carefully | Run the minimum command needed<br/>Double-check before Enter<br/>Never run commands you don't understand |
| **In the `docker` group** | Treat it as root | Same care as `sudo` |
| **Need more access** | Follow the process | Explain what you need it for<br/>Request the minimum required |

---

## What's Next?

[Safe Exploration](safe_exploration.md) puts this to work: the read-only techniques for looking around a server without changing anything.

---

## Further Reading

### Command References

- `man sudo` - Running commands as another user, and every option
- `man sudoers` - The rules file that decides what each account may run with `sudo`
- `man id` - Display user and group identity information
- `man groups` - Show group memberships
- `man namei` - Follow a path and show each component's permissions
- `man chmod` - Change file permissions (covered in depth in the Essentials track)
- `man chown` - Change file ownership
- `man ls` - List directory contents (the `-l` flag shows permissions)

### Deep Dives

- [Sudo Manual](https://www.sudo.ws/about/intro/) - Official `sudo` project documentation
- [Understanding Linux File Permissions](https://www.redhat.com/en/blog/linux-file-permissions-explained) - Red Hat's guide to permission strings and octal notation
- [Principle of Least Privilege](https://en.wikipedia.org/wiki/Principle_of_least_privilege) - Why systems limit access by default
- [CIS Benchmarks](https://www.cisecurity.org/cis-benchmarks) - Widely used security configuration baselines, including `sudo` hardening
- [NIST: Least Privilege](https://csrc.nist.gov/glossary/term/least_privilege) - The formal definition, with its source standards

### Official Documentation

- [Ubuntu Server: User management](https://ubuntu.com/server/docs/how-to/security/user-management/) - `sudo`, users, groups and home directory permissions on Ubuntu
- [Red Hat Enterprise Linux documentation](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/) - Red Hat's administration guides, including `sudo` configuration
