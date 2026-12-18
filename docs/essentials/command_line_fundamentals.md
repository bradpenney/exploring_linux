---
date: "2025-08-13 21:28"
title: "Linux Command Line Fundamentals: Syntax, History, Chaining"
description: "How a Linux command is put together, then the Bash features that save the most typing: tab completion, history search and expansion, line editing, and chaining."
---

# Command Line Fundamentals

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive:</span> [The Command Line](command_line_fundamentals.md){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards" markdown>

    -   :material-console-line: __The Command Line__ — step 1 of 4

        ---

        ← *(first step)* · **you are here** · [Filesystem Hierarchy](filesystem_hierarchy.md) →

        [Start the deep dive →](command_line_fundamentals.md)

    </div>
<!-- PATHWAY_ROADMAP:END -->

!!! tip "Prerequisites"
    Assumes basic CLI familiarity — you've opened a terminal, run commands before, and know what a path is.

Every command shell works the same way at heart: type a command, get output. On Linux the shell is usually Bash, and most of its value lies in features that sit around the commands themselves: completion that finishes names for you, a searchable history of everything you've run, and operators that join commands into small programs.

Engineers who move quickly at a Linux prompt aren't faster typists; they lean on about a dozen of those features. This article starts with how a command line is put together, then covers the features in the order they pay off: completion, history, line editing, and chaining.

---

## Anatomy of a Command

Before you can get fast, you need to understand what you're actually typing. Most Linux commands follow this structure:

<figure markdown>
![The command line ls -l -h /var/log split into its three parts: the command, ls, is what to run; the options, -l -h, are how to run it, here long format with human-readable sizes; the argument, /var/log, is what to run it on. Together they produce the output. Options usually start with a dash; arguments usually name a thing.](../images/command_line_fundamentals/anatomy.svg){ width="900" }
<figcaption>Command, options, argument: the same shape for nearly every tool.</figcaption>
</figure>

``` bash title="Command Anatomy in Practice"
ls -lh /var/log
# ^  ^^ ^^^^^^^
# |  |  argument: the directory to list
# |  options: -l (long format) + -h (human-readable sizes)
# command: list directory contents
```

### Short Options vs Long Options

Most commands offer two forms for every option: a compact single-character form (prefixed with `-`) and a descriptive word form (prefixed with `--`). They do the same thing.

``` bash title="Short and Long Options Are Equivalent"
ls -l                               # (1)!
ls --format=long                    # (2)!

grep -r 'error' /var/log            # (3)!
grep --recursive 'error' /var/log   # (4)!
```

1. Short form.
2. Long form — same result.
3. Short form.
4. Long form — same result.

**Short options can be combined.** Long options cannot.

``` bash title="Combining Short Options"
ls -l -h -t         # (1)!
ls -lht             # (2)!
```

1. Works, but verbose.
2. Same thing — combined short options.

**When to use which:**

- **Short options** in commands you type interactively — faster
- **Long options** in scripts — self-documenting, much easier to read months later

### Arguments: What the Command Acts On

Arguments are the targets: files, directories, patterns, or other input. Some commands require them; most accept them.

``` bash title="Commands With and Without Arguments"
ls              # (1)!
ls /etc         # (2)!
ls /etc /var    # (3)!
```

1. Lists the current directory — no argument means default.
2. Lists `/etc` — an explicit argument.
3. Multiple arguments — lists both.

!!! warning "Order Matters"
    Options typically come before arguments. Some commands are strict about this. When in doubt, follow the pattern `command [options] [arguments]`.

---

## Where You Might Have Seen This

Tab completion in PowerShell is the same idea as in Bash: the shell, not the command, finishes names for you, and on Linux each tool can add its own completions (for `git` branches or `systemctl` service names) through a package called `bash-completion`.

`Ctrl+R` history search works in PowerShell too, through its `PSReadLine` module; Bash adds history *expansion* (`!!`, `!$`), which reuses parts of earlier commands without retyping them.

The chaining operators `&&` and `||` mean the same in a Windows `cmd.exe` batch file and in PowerShell 7 as in Bash: run the next command only if the previous one succeeded, or only if it failed.

---

## The Shell's Productivity Superpowers

Four features do most of the work of saving keystrokes. All four are built into Bash on every Linux system, with nothing to install:

<div class="grid cards" markdown>

-   :material-tab: **Tab Completion**

    ---

    **Why it matters:** completion saves more typing than any other feature. It prevents typos, finishes paths you half remember, and shows what's available.

    ``` bash title="Tab Completion in Action"
    ls /var/log/ng<TAB>
    # expands to: ls /var/log/nginx/

    systemctl status ngi<TAB>
    # expands to: systemctl status nginx.service
    ```

    **Key insight:** if nothing happens when you press Tab, there's either no match or more than one. Press Tab **twice** to list the possibilities.

    ``` bash title="Double Tab: See All Options"
    ls /etc/sys<TAB><TAB>
    # sysconfig/          sysctl.d/           system-release
    # sysctl.conf         systemd/            system-release-cpe
    # → type more to narrow it down
    ```

    That listing is from the RHEL family, where `/etc/sysconfig/` holds settings for many services. Debian and Ubuntu have no `sysconfig`; their equivalent files are in `/etc/default/`.

-   :material-history: **History Search (Ctrl+R)**

    ---

    **Why it matters:** the long commands are the ones worth not retyping. `Ctrl+R` finds any command you've run before from a few of its characters, without scrolling through history line by line.

    ``` bash title="Reverse History Search"
    # Press Ctrl+R, then start typing
    (reverse-i-search)`journal': journalctl -u nginx --since "1 hour ago" -p err
    # Press Ctrl+R again to cycle through older matches
    # Press Enter to run, or Right arrow to edit first
    ```

    **Key insight:** type a few characters that only the command you want contains: a hostname, a service name, an unusual flag.

-   :material-lightning-bolt: **History Expansion**

    ---

    **Why it matters:** often you want to re-run the last command with a small change, or reuse one of its arguments. History expansion does that in two or three keystrokes.

    ``` bash title="History Expansion Shortcuts"
    cat /etc/sudoers
    sudo !!                          # (1)!
    # → sudo cat /etc/sudoers

    mkdir ~/myapp/config
    cd !$                            # (2)!
    # → cd ~/myapp/config

    diff ~/hosts.backup /etc/hosts
    less !^                          # (3)!
    # → less ~/hosts.backup
    ```

    1. `!!` is the entire previous command, here run again with `sudo` in front.
    2. `!$` is the last argument of the previous command.
    3. `!^` is the first argument of the previous command.

    **Key insight:** `sudo !!` is the quickest fix for "Permission denied", and it runs the previous command as root the moment you press Enter. Bash prints the expanded command, but only as it runs it. Add `shopt -s histverify` to your `~/.bashrc` and Bash puts the expanded command back on the prompt for you to check, and press Enter again, first.

-   :material-keyboard: **Cursor Shortcuts**

    ---

    **Why it matters:** fixing a mistake in the middle of a long command shouldn't mean retyping it. These shortcuts move and edit within the line from the keyboard:

    ``` bash title="Cursor Shortcuts"
    Ctrl+A    # (1)!
    Ctrl+E    # (2)!
    Alt+B     # (3)!
    Alt+F     # (4)!

    Ctrl+W    # (5)!
    Ctrl+K    # (6)!
    Ctrl+U    # (7)!
    Ctrl+L    # (8)!
    ```

    1. Jump to the beginning of the line.
    2. Jump to the end of the line.
    3. Jump back one word.
    4. Jump forward one word.
    5. Delete the word before the cursor.
    6. Delete from the cursor to the end of the line.
    7. Delete from the cursor back to the start of the line.
    8. Clear the screen (same as `clear`).

    **Key insight:** `Ctrl+W` deletes back to the previous space, so it removes a whole path or argument in one keystroke. (On macOS terminals, the `Alt` shortcuts may need the Option key set to act as Meta in the terminal's settings.)

</div>

---

## Navigating History Without Ctrl+R

`Ctrl+R` covers most needs; the arrow keys, the numbered list and `grep` cover the rest:

``` bash title="History Navigation"
↑                       # (1)!
↓                       # (2)!

history                 # (3)!
# 1001  ls -lh /var/log
# 1002  cat /etc/nginx/nginx.conf
# 1003  sudo systemctl restart nginx
# 1004  history

!1003                   # (4)!
# → sudo systemctl restart nginx

history | grep nginx    # (5)!
# 1002  cat /etc/nginx/nginx.conf
# 1003  sudo systemctl restart nginx
```

1. Previous command — the arrow keys scroll through history one command at a time.
2. Next command.
3. View your full command history.
4. Re-run a specific command from history by its number.
5. Search history for matching commands.

??? tip "Persist History Across Sessions"
    Bash keeps each session's history in memory and writes it to `~/.bash_history` when the shell exits. Two things go wrong with that. With several sessions open at once, a command typed in one doesn't appear in another until both have exited. And a session that never exits cleanly, because the machine crashed or the shell was killed, loses whatever it hadn't written. The default shell setup on Fedora, RHEL, Debian and Ubuntu already turns on `histappend`, so sessions add to the file rather than overwrite it; these settings close the remaining gaps:

    ``` bash title="Better History Settings (~/.bashrc)"
    HISTSIZE=10000                                  # (1)!
    HISTFILESIZE=20000                              # (2)!
    HISTCONTROL=ignoreboth                          # (3)!
    shopt -s histappend                             # (4)!
    PROMPT_COMMAND="history -a${PROMPT_COMMAND:+; $PROMPT_COMMAND}"  # (5)!
    ```

    1. Keep 10,000 commands in memory (the defaults are 500 in Bash itself, 1,000 on most distributions).
    2. Keep 20,000 commands in `~/.bash_history`.
    3. Don't record a command identical to the one before it, or one typed with a leading space.
    4. Add to the history file instead of overwriting it (already on by default in most distributions; harmless to repeat).
    5. Write each command to the file as soon as it finishes, before the next prompt, keeping any `PROMPT_COMMAND` the distribution already set.

    After editing, run `source ~/.bashrc` to apply.

    !!! danger "History records secrets"
        Anything typed on a command line, including a password or token passed as an argument, is saved in `~/.bash_history`, and while the command runs, any user on the system can see it with `ps`. Don't put secrets on the command line: let the tool prompt for them, or read them from a file only you can read. A leading space keeps a command out of history (with `ignoreboth`), but it doesn't hide it from `ps`.

---

## Command Chaining

Chaining joins commands on one line so that each runs, or doesn't, depending on how the one before it ended. That depends on exit codes, so they come first.

### Exit Codes: The Glue of Chaining

Every command finishes with a numeric exit code: `0` means success, and anything else means failure:

``` bash title="Checking Exit Codes"
ls /etc/nginx
echo $?
# 0   → success, directory exists

ls /etc/doesnotexist
echo $?
# 2   → failure, directory not found
```

You don't usually check `$?` directly in interactive sessions — but it's what the chaining operators use behind the scenes.

### The Three Chaining Operators

=== "; — Always Run Both"

    **Runs the second command regardless of whether the first succeeded.**

    ``` bash title="Semicolon: Sequential Execution"
    date ; uptime   # (1)!
    ```

    1. Prints the date, then the uptime; the second runs whatever happened to the first.

    Use it only when the second command doesn't depend on the first. When it does, a `;` is a bug waiting to happen: the second step runs on top of a failed first one.

=== "&& — Run Only on Success"

    **Runs the second command only if the first succeeded (exit code 0).**

    ``` bash title="AND: Conditional Execution"
    mkdir ~/myapp && cd ~/myapp                        # (1)!
    sudo nginx -t && sudo systemctl reload nginx       # (2)!
    ```

    1. `cd` only if `mkdir` succeeded, so you never end up working in the wrong directory.
    2. Reload nginx only if its new configuration passes the test; a broken configuration never reaches the running server.

    This is the pattern you'll see most in production scripts. It's defensive: if something fails early, the rest doesn't run.

=== "|| — Run Only on Failure"

    **Runs the second command only if the first failed.**

    ``` bash title="OR: Fallback Execution"
    command_that_might_fail || echo "Something went wrong"   # (1)!

    grep -q 'nginx' /etc/hosts || echo "nginx not found in hosts"
    ```

    1. Prints the message only if the command failed.

    Use for fallbacks, error messages, or default behavior.

### Combining Chains

These operators compose naturally:

``` bash title="Combining Chains in Practice"
mkdir ~/myproject && cd ~/myproject && git init                                   # (1)!
sudo cp -p /etc/nginx/nginx.conf ~/nginx.conf.bak && sudoedit /etc/nginx/nginx.conf  # (2)!
```

1. Create a directory, move into it, and start a Git repository; `&&` stops the chain at the first failure.
2. Back up a config file, then edit it with `sudoedit`; the edit only starts if the backup succeeded. The [Day One safety guide](../day_one/safety_guide.md) explains why the backup goes in your home directory.

!!! tip "Chain or Script?"
    If you find yourself writing the same chain more than twice, turn it into a shell script. But start with chains — they're fast to prototype and easy to reason about.

---

## Common Scenarios

=== "I Can't Remember the Full Path"

    **Use tab completion to explore.**

    You know the file is somewhere in `/var/log` but you can't remember the exact path.

    ``` bash title="Exploring With Tab"
    ls /var/log/<TAB><TAB>
    # Shows everything in /var/log/

    ls /var/log/nginx/<TAB><TAB>
    # access.log   error.log

    tail -f /var/log/nginx/access.log
    ```

    **Pattern:** Tab twice to see options, type a few characters to narrow down, Tab to complete.

=== "I Ran This Command Before"

    **Use Ctrl+R to find it.**

    You ran a complex `find` command last week and want to run it again.

    ``` bash title="Finding Previous Commands"
    # Press Ctrl+R
    (reverse-i-search)`find': find /var/log -name "*.log" -mtime -7 -size +10M
    # Press Enter to run immediately
    # Press Right arrow to edit before running
    ```

    **Pattern:** Press `Ctrl+R`, type something distinctive from the command (like the directory or a flag), hit Enter.

=== "Permission Denied — Need Sudo"

    **Use !! to avoid retyping.**

    ``` bash title="Adding Sudo Without Retyping"
    cat /etc/sudoers
    # cat: /etc/sudoers: Permission denied

    sudo !!
    # → sudo cat /etc/sudoers
    ```

    **Pattern:** `sudo !!` re-runs the refused command as root. Check what it expands to before relying on it (see `histverify` above).

=== "Long Command With a Typo"

    **Use cursor shortcuts to fix it without retyping.**

    You typed a long command but the path at the beginning is wrong.

    ``` bash title="Fixing a Typo Mid-Command"
    tail -f /var/lgo/nginx/access.log   # (1)!
    #              ^^^
    ```

    1. You typed `/var/lgo/` by mistake. `Ctrl+A` jumps to the start of the line, and `Alt+F` four times moves the cursor to just after `lgo` (Bash counts `tail`, `f`, `var` and `lgo` as words). `Ctrl+W` then deletes back to the previous space, removing `/var/lgo`, and you type `/var/log`.

    **Pattern:** `Ctrl+A` to jump to the start, `Alt+F` to hop over words, `Ctrl+W` to delete back to a space and retype.

---

## Quick Reference

### Keyboard Shortcuts

| Shortcut | What It Does |
|----------|-------------|
| `Tab` | Complete command, path, or filename |
| `Tab Tab` | Show all possible completions |
| `↑` / `↓` | Scroll through history |
| `Ctrl+R` | Reverse search through history |
| `Ctrl+A` | Jump to beginning of line |
| `Ctrl+E` | Jump to end of line |
| `Alt+B` | Jump back one word |
| `Alt+F` | Jump forward one word |
| `Ctrl+W` | Delete word before cursor |
| `Ctrl+K` | Delete from cursor to end of line |
| `Ctrl+U` | Delete from cursor to start of line |
| `Ctrl+L` | Clear the screen |
| `Ctrl+C` | Cancel current command |
| `Ctrl+D` | On an empty line: end of input, which exits the shell |

### History Expansion

| Shortcut | What It Does |
|----------|-------------|
| `!!` | Entire last command |
| `!$` | Last argument of previous command |
| `!^` | First argument of previous command |
| `!1003` | Run command #1003 from history |
| <code>history &#124; grep X</code> | Search history for X |

### Chaining Operators

| Operator | Behavior |
|----------|----------|
| `;` | Run second command regardless |
| `&&` | Run second command only if first succeeded |
| <code>&#124;&#124;</code> | Run second command only if first failed |

---

## Practice Exercises

??? question "Exercise 1: Tab Completion Practice"
    Without using your arrow keys or retyping, navigate to `/var/log/` and list the contents using only Tab completion.

    Then try: complete `systemctl stat<TAB>` — what does it expand to?

    ??? tip "Solution"
        ``` bash title="Tab Completion Navigation"
        cd /var/log/        # (1)!
        ls                  # (2)!
        systemctl stat<TAB>
        # → systemctl status
        ```

        1. Type `cd /var/l` then Tab to complete.
        2. List what's here.

        If Tab didn't complete `systemctl stat`, press Tab twice to see if there are multiple completions.

??? question "Exercise 2: History Recall"
    Run this command:

    ``` bash title="Run First"
    ls -lh /var/log/
    ```

    Now, without retyping it, use `Ctrl+R` to find and run it again. Then use `!$` to `cd` into the same directory.

    ??? tip "Solution"
        ``` bash title="History Recall"
        # Press Ctrl+R, type 'var/log' — you'll see the ls command
        # Press Enter to run it

        cd !$       # (1)!
        # → cd /var/log/
        ```

        1. `!$` = the last argument of the previous command = `/var/log/`.

??? question "Exercise 3: Chaining Practice"
    Write a single chained command that:

    1. Creates a directory `~/testproject`
    2. Only if that succeeded, creates a file inside it called `README.md`
    3. Only if that succeeded, prints "Setup complete"

    ??? tip "Solution"
        ``` bash title="Chained Setup Command"
        mkdir ~/testproject && touch ~/testproject/README.md && echo "Setup complete"
        ```

        The `&&` operator ensures each step only runs if the previous one succeeded. If `mkdir` fails (directory already exists), neither `touch` nor `echo` will run.

??? question "Exercise 4: The sudo !! Pattern"
    Run the following command and get a permission denied error:

    ``` bash title="This Will Fail"
    cat /etc/sudoers
    ```

    Then, without retyping the command, run it with `sudo`.

    ??? tip "Solution"
        ``` bash title="sudo !! Pattern"
        cat /etc/sudoers
        # cat: /etc/sudoers: Permission denied

        sudo !!
        # → sudo cat /etc/sudoers
        ```

        `!!` is replaced by the shell with the entire previous command before execution.

---

## Quick Recap

The fundamentals from this article:

- **Command anatomy:** `COMMAND [OPTIONS] [ARGUMENTS]` — short options combine (`-lht`), long options self-document (`--human-readable`)
- **Tab completion:** one Tab to complete, two Tabs to list every possibility
- **Ctrl+R:** find any previous command by typing a few characters
- **History expansion:** `sudo !!` (repeat last command), `cd !$` (last argument), `!1003` (by number); `histverify` shows the expansion before it runs
- **History hygiene:** `history -a` in `PROMPT_COMMAND` saves every command at once; never type secrets on a command line
- **Cursor shortcuts:** `Ctrl+A/E` to navigate, `Ctrl+W` to delete back to a space, `Ctrl+L` to clear
- **Chaining:** `;` (always), `&&` (on success), `||` (on failure) — the backbone of shell automation

## What's Next?

[Filesystem Hierarchy](filesystem_hierarchy.md) comes next: the directory layout every Linux system shares, and what belongs in `/etc`, `/var`, `/usr` and the rest.

---

## Further Reading

### Command References

- `man bash` — the complete Bash reference manual (long, but comprehensive)
- `help history` — the `history` builtin (Bash's own commands are documented with `help`, not `man`)
- `bash --version` — which version of Bash you're running

### Deep Dives

- [Bash Guide for Beginners](https://tldp.org/LDP/Bash-Beginners-Guide/html/) — The Linux Documentation Project's thorough Bash guide
- [The Art of Command Line](https://github.com/jlevy/the-art-of-command-line) — a long, community-maintained collection of command line tips
- [Bash Hackers Wiki (archive)](https://bash-hackers.gabe565.com/) — a detailed reference for Bash scripting and interactive use; the original site is offline, and this is a community-hosted copy

### Official Documentation

- [GNU Bash Manual](https://www.gnu.org/software/bash/manual/) — the authoritative Bash reference, including the history and line-editing chapters

