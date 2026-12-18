---
date: "2026-06-03 21:58"
title: "Your First Bash Script: From Shebang to Executable"
description: "Write and run a first Bash script: what the shebang line does and which one to use, making a script executable, checking it with ShellCheck, and where to install it."
---

# Your First Bash Script

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive:</span> [Bash Scripting](bash_first_script.md){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards" markdown>

    -   :material-script-text: __Bash Scripting__ — step 1 of 6

        ---

        ← *(first step)* · **you are here** · [Variables and Quoting](bash_variables.md) →

        [Start the deep dive →](bash_first_script.md)

    </div>
<!-- PATHWAY_ROADMAP:END -->

!!! tip "Prerequisites"
    If you need a refresher on the terminal, start with [Command Line Fundamentals](command_line_fundamentals.md).

A sequence of commands typed by hand more than twice is usually worth saving as a script. A Bash script is that sequence in a file: it runs the same way every time, and anyone else, or any scheduler, can run it too.

This article writes a first script, then covers the three things that decide how it runs: the shebang line, the executable bit, and the directory it's installed in. The rest of the series builds on it: variables, arguments, conditions, loops and functions.

---

## Where You Might Have Seen This

A Bash script plays the same role as a Windows `.bat` file: commands saved in a file, run top to bottom. The one shift to make early is that Bash decides "true" and "false" by a command's exit code, 0 for success, rather than by comparing values, and every `if` in later articles builds on that.

---

## A First Script

This script prints a short summary of the machine it runs on. Save it as `system-info.sh`:

``` bash title="system-info.sh" linenums="1"
#!/usr/bin/env bash

echo "=== System Information ==="
echo "User:     $(whoami)"
echo "Host:     $(hostname)"
echo "Date:     $(date)"
echo "Uptime:   $(uptime -p)"
echo "Disk:     $(df -h / | awk 'NR==2 {print $3 " used of " $2}')"
echo "Memory:   $(free -h | awk '/^Mem:/ {print $3 " used of " $2}')"
```

Run it with `bash system-info.sh`, and it prints something like this:

``` text title="Output"
=== System Information ===
User:     jsmith
Host:     web-01
Date:     Fri Dec 18 03:53:17 PM AST 2026
Uptime:   up 12 hours, 29 minutes
Disk:     40G used of 95G
Memory:   2.1Gi used of 7.7Gi
```

Three things to notice:

- `$(...)` runs a command and puts its output in place, inside the string; [Variables and Quoting](bash_variables.md) covers it in depth.
- Everything that works at the prompt works in a script: pipes, `awk`, [redirection](pipes_and_redirection.md).
- There's no `main()` function. Bash runs the file from top to bottom, one command at a time.

---

## The Shebang Line

The first line, `#!/usr/bin/env bash`, is the *shebang* (from "hash-bang", the `#!` characters). When a script is run as a program, the kernel reads that line and starts the named interpreter with the script's path as its argument. To Bash itself the line is just a comment. The four common choices behave differently:

=== "#!/usr/bin/env bash"

    Runs `env`, which finds `bash` by searching `PATH`. That matters where `bash` isn't at `/bin/bash`: the BSDs install it under `/usr/local/bin`, NixOS has no `/bin/bash` at all, and on macOS `/bin/bash` is the old version 3.2, so `env` picks up a newer one installed with Homebrew. The cost is that the interpreter depends on the caller's `PATH`. The usual choice for scripts that might run anywhere.

    ``` bash title="Portable Shebang" linenums="1"
    #!/usr/bin/env bash
    ```

=== "#!/bin/bash"

    The fixed path to `bash`, which exists on every mainstream Linux distribution. It doesn't depend on `PATH`, which makes it the safer choice for scripts run as root or by system services, where a different `bash` earlier in `PATH` shouldn't be able to take over.

    ``` bash title="Direct Path Shebang" linenums="1"
    #!/bin/bash
    ```

=== "#!/bin/sh"

    The POSIX shell, which isn't necessarily Bash: on the RHEL family `/bin/sh` is Bash in POSIX mode, but on Debian and Ubuntu it's `dash`, a smaller and faster shell. Bash features such as `[[ ]]`, arrays and process substitution fail under `dash`. Use `#!/bin/sh` only for scripts written, and tested, as strict POSIX shell.

    ``` bash title="POSIX Shell Shebang" linenums="1"
    #!/bin/sh
    ```

=== "No shebang"

    What happens depends on who starts the script. Bash runs it with Bash. `zsh`, and programs that use the C library's `execvp()` to start commands, run it with `/bin/sh`: `dash`, on Debian and Ubuntu. Programs that call the kernel directly get an error: Python's `subprocess` reports `Exec format error`, and so does systemd. The same file can work at your prompt and fail everywhere else.

**The rule of thumb:** always include a shebang. Use `#!/usr/bin/env bash` for scripts you share, and `#!/bin/bash` for scripts that run as root or from a system service.

---

## Making It Executable

New files are created without execute permission, so running a script directly takes two steps:

``` bash title="Make a Script Executable" linenums="1"
chmod +x system-info.sh
./system-info.sh
```

`chmod +x` adds execute permission; [File Permissions](file_permissions.md) explains the permission bits and why new files start without it. The `./` matters because the shell searches `PATH` only for command names without a slash. `./system-info.sh` contains one, so the shell runs that exact file, from the current directory. Plain `system-info.sh` would be searched for in `PATH`, and the current directory isn't in it, so it wouldn't be found.

!!! warning "Read Scripts Before Running Them"
    Installation instructions often say to download a script, `chmod +x` it and run it, or pipe it straight from `curl` into `bash`. The script runs with all of your permissions, or root's under `sudo`. Read it first.

### Running Without chmod +x

You can also run a script by passing it directly to `bash`:

``` bash title="Run Without Executable Bit" linenums="1"
bash system-info.sh
```

This works without the executable bit, and it ignores the shebang line: the script runs with Bash whatever its first line says. That's useful for a quick test, but scripts you install or share should be executable, so they run with the interpreter they name.

### Checking a Script Before It Runs

Two checks catch most mistakes before a script runs. `bash -n` parses the script without running it and reports syntax errors. ShellCheck goes much further: it flags unquoted variables, commands whose failures go unnoticed, and many other common bugs, each with an explanation and a link to its wiki page.

=== "RHEL / Fedora"

    ``` bash title="Check a Script" linenums="1"
    bash -n system-info.sh
    sudo dnf install ShellCheck
    shellcheck system-info.sh
    ```

=== "Debian / Ubuntu"

    ``` bash title="Check a Script" linenums="1"
    bash -n system-info.sh
    sudo apt install shellcheck
    shellcheck system-info.sh
    ```

On RHEL, ShellCheck comes from EPEL. Run it on every script in this series; many of its warnings are about quoting, which the next article explains.

---

## Where to Store Scripts

Where a script lives determines who can run it and how easily:

<figure markdown>
![A decision for where to store a finished script, by who needs to run it. Just you: ~/.local/bin/, already on PATH on most distributions. Every user on this box: /usr/local/bin/, which survives package updates. Your whole team: /opt/company/bin/, added to PATH via /etc/profile.d/.](../images/bash_first_script/where_to_store.svg){ width="900" }
<figcaption>The audience decides the directory.</figcaption>
</figure>

=== "Personal Scripts"

    For scripts only you need to run, use `~/.local/bin`, the standard per-user directory for programs (`man file-hierarchy` describes it):

    ``` bash title="User-Scoped Scripts in ~/.local/bin" linenums="1"
    mkdir -p ~/.local/bin
    install -m 755 system-info.sh ~/.local/bin/system-info
    ```

    `install` copies the file and sets its mode in one step; dropping the `.sh` lets you run it as `system-info`. Fedora's default `~/.bashrc` puts `~/.local/bin` (and `~/bin`) on `PATH`, and Debian's and Ubuntu's default `~/.profile` does the same at login if the directory exists, so you may need to log in again after creating it. Check with `echo "$PATH"`, and if it's missing, add this to `~/.bashrc`:

    ``` bash title="Add ~/.local/bin to PATH" linenums="1"
    export PATH="$HOME/.local/bin:$PATH"
    ```

    Now `system-info` runs from any directory, without `./`.

=== "System-Wide Scripts"

    For scripts that all users on the system should access:

    ``` bash title="System-Wide Installation" linenums="1"
    sudo install -m 755 system-info.sh /usr/local/bin/system-info
    ```

    `/usr/local/bin/` is on every user's `PATH`, and the package manager never writes to `/usr/local`, so nothing there is overwritten by an update. `/usr/bin/` belongs to the package manager: a file you put there can be overwritten, or can block a package from installing.

=== "Team Scripts"

    For shared tooling in a team environment:

    ``` bash title="Company Script Directory" linenums="1"
    sudo install -d -m 755 /opt/company/bin
    sudo install -m 755 system-info.sh /opt/company/bin/system-info
    echo 'PATH="$PATH:/opt/company/bin"' | sudo tee /etc/profile.d/company.sh
    ```

    `/opt/<name>/` is where the Filesystem Hierarchy Standard puts add-on software, which keeps team tooling separate from the system's own. The last line adds the directory to every user's `PATH` at their next login. It adds it at the *end*, so a team script can never take the place of a system command with the same name. Scripts in `/etc/profile.d/` apply to login shells only, so cron jobs and services need the full path. Across more than a handful of machines, team scripts are better packaged (as an RPM or `.deb`) or deployed by configuration management, so every machine gets the same version.

---

## Practice Exercises

??? question "Exercise 1: Write a Health Check Script"
    Write a script called `health-check.sh` that prints the following in a formatted block. The last item needs an `if`; the solution shows the form, and [Conditionals](bash_conditionals.md) explains it:

    - Current user and hostname
    - Load average (use `uptime`)
    - Disk usage on `/` (use `df -h`)
    - Whether a specific process is running (use `pgrep -x sshd`)

    ??? tip "Solution"
        ``` bash title="health-check.sh" linenums="1"
        #!/usr/bin/env bash

        echo "=== Health Check: $(hostname) ==="
        echo "User:    $(whoami)"
        echo "Load:    $(uptime | awk -F'load average:' '{print $2}')"
        echo "Disk:    $(df -h / | awk 'NR==2 {print $5 " used (" $3 "/" $2 ")"}')"

        if pgrep -x sshd > /dev/null; then
            echo "sshd:    running"
        else
            echo "sshd:    NOT RUNNING"
        fi
        ```

        `if` runs `pgrep` and checks its exit code: 0 if it found a process named exactly `sshd`, 1 if not. Its output, the PIDs, isn't needed, so it goes to `/dev/null`.

??? question "Exercise 2: Script Location Practice"
    Create a script called `whoami-full.sh` that prints your username, your primary group, and your home directory. Install it as a personal tool so you can run `whoami-full` from any directory without `./`.

    ??? tip "Solution"
        ``` bash title="whoami-full.sh" linenums="1"
        #!/usr/bin/env bash

        echo "User:  $(whoami)"
        echo "Group: $(id -gn)"
        echo "Home:  ${HOME}"
        ```

        Install it:

        ``` bash title="Install to ~/.local/bin" linenums="1"
        mkdir -p ~/.local/bin
        install -m 755 whoami-full.sh ~/.local/bin/whoami-full
        whoami-full            # (1)!
        ```

        1. This works by name only if `~/.local/bin` is on your `PATH`. If it isn't, add `export PATH="$HOME/.local/bin:$PATH"` to `~/.bashrc` and open a new shell first.

---

## Quick Recap

- The shebang line tells the kernel which interpreter runs the script; always include one. `#!/usr/bin/env bash` to share, `#!/bin/bash` for root and services, and never `#!/bin/sh` for Bash code
- `chmod +x script.sh` makes the file executable; `./script.sh` runs it from the current directory
- `bash script.sh` runs a script without the executable bit, ignoring its shebang; useful for a quick test
- `bash -n` checks syntax; `shellcheck` catches the common bugs
- `~/.local/bin/` for personal scripts, `/usr/local/bin/` for every user, `/opt/company/bin/` for team tooling; install with `install -m 755`

## What's Next?

[Variables and Quoting](bash_variables.md) is next: storing values, capturing command output, and why every variable should be quoted.

---

## Further Reading

### Command References

- `man bash` — the full Bash reference; the "INVOCATION" section covers how scripts are started
- `man chmod` — file permission bit reference
- `man install` — copying files and setting mode and owner in one step
- `man file-hierarchy` — systemd's description of the file system layout, including `~/.local/bin`

### Deep Dives

- [Google Shell Style Guide](https://google.github.io/styleguide/shellguide.html) — a widely used style guide for Bash scripts, including when *not* to write one
- [ShellCheck wiki](https://www.shellcheck.net/wiki/) — one page per warning, each explaining the bug and the fix
- [The Art of Command Line](https://github.com/jlevy/the-art-of-command-line) — a dense collection of command-line and scripting practice

### Official Documentation

- [GNU Bash Manual](https://www.gnu.org/software/bash/manual/bash.html) — the authoritative Bash reference
- [Filesystem Hierarchy Standard](https://refspecs.linuxfoundation.org/FHS_3.0/fhs/index.html) — the specification behind `/usr/local` and `/opt`

### Exploring Python

- [Why Python (Not Just Bash)](https://python.bradpenney.io/day_one/why_python/) — the signs that a script has outgrown Bash

