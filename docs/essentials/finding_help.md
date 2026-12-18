---
date: "2025-07-22 07:44"
title: "Finding Help in Linux: man Pages, tldr, and Documentation"
description: "Get answers at the Linux prompt: --help, whatis, man and its sections, searching man pages with man -k, tldr examples, info pages, and reliable online references."
---

# Finding Help

<!-- PATHWAY_ROADMAP:START -->
<div class="pathway-pills" markdown>
:material-map-marker-path: <span class="pathway-pills__label">Part of a deep dive:</span> [The Command Line](command_line_fundamentals.md){: .pathway-pill }
</div>

??? abstract ":material-map-legend: Consult the map"

    <div class="grid cards" markdown>

    -   :material-console-line: __The Command Line__ — step 4 of 4

        ---

        ← [Finding Files](finding_files.md) · **you are here** · *(last step)* →

        [Start the deep dive →](command_line_fundamentals.md)

    </div>
<!-- PATHWAY_ROADMAP:END -->

!!! tip "Prerequisites"
    If you're trying to find documentation about a *specific system* you've been handed (configs, logs, git history), see [Finding Documentation](../day_one/finding_docs.md) in Day One.

Runbooks and incident notes are full of commands that someone used once, and flags nobody remembers. The fastest answer is usually already on the server: nearly every installed command carries its own documentation, readable over SSH, with no browser and no internet connection, and written for the exact version installed.

Fast lookups come from a habit, not a memory: start with the smallest source that can answer the question, and move to a bigger one only when it can't. This article goes through those sources from smallest to largest, then covers searching when you don't know the command's name, and where to go when the built-in help runs out.

## Where You Might Have Seen This

`command /?` in Windows `cmd.exe` is the counterpart of `--help`, and PowerShell's `Get-Help` is the counterpart of `man`: a full reference page for one command, with `Get-Help -Examples` playing the part of `tldr`. `Get-Help` with a keyword in place of a command name, which searches the help topics, works like `man -k`.

One difference to expect: many server images, including container images and Ubuntu's "minimized" cloud images, leave out the man pages to save space. On those, `man` has nothing to show even for installed commands (Ubuntu's minimized images say so and name the `unminimize` command that restores them), and `--help` or the online copies at man7.org fill the gap.

---

## Choosing Your Source

Each help source answers a different size of question, so the choice comes down to how much you need:

<figure markdown>
![A decision fan for getting help, by how much you need. A one-line summary: whatis. The flags, quickly: --help. Worked examples: tldr. Everything: man, the complete reference. You don't know the command's name: man -k with a keyword, the same as apropos.](../images/finding_help/choose_source.svg){ width="900" }
<figcaption>From one line to the full manual.</figcaption>
</figure>

---

## The Tools

The four cards run from the quickest lookup to the most complete:

<div class="grid cards" markdown>

-   :material-help-circle: **--help — Fastest Flag Reference**

    ---

    **Why it matters:** when you know the command but not the flag, `--help` is the fastest lookup. It prints a summary of the options straight to the terminal, with no pager to navigate.

    ``` bash title="Using --help"
    find --help
    grep --help
    systemctl --help
    ```

    **Key insight:** `--help` output is meant to be scanned for the flag you need, not read top to bottom. Some tools accept only `-h`, but don't try `-h` blindly: for many commands it's an ordinary option (`df -h` and `ls -h` mean human-readable sizes, `grep -h` hides file names), so it runs the command instead of describing it. Bash's own builtins, such as `cd` and `read`, are documented by `help cd`.

    ``` bash title="When --help is Too Long"
    find --help | grep -e '-name'   # (1)!
    find --help | less              # (2)!
    ```

    1. Filter for the flag you need. `-e` tells `grep` that the next argument is the pattern, even though it starts with a dash.
    2. Page through it.

-   :material-information: **whatis — One-Line Summaries**

    ---

    **Why it matters:** `whatis` prints the one-line description of a command from its man page: enough to know what an unfamiliar command does before you run it.

    ``` bash title="Using whatis"
    whatis find
    # find (1)              - search for files in a directory hierarchy

    whatis chmod
    # chmod (1)             - change file mode bits

    whatis passwd
    # passwd (1)            - change user password
    # passwd (1ossl)        - OpenSSL application commands
    # passwd (5)            - password file
    ```

    **Key insight:** when `whatis` shows several results, as for `passwd`, the text in parentheses is the man page section: 1 is user commands, 5 is file formats, and a suffix such as `ossl` marks a page from a particular package, here OpenSSL. [Man Page Sections](#man-page-sections) below shows how to open the one you want.

-   :material-book-open: **man — Complete Documentation**

    ---

    **Why it matters:** a man page (short for manual page) is the full reference for a command: every option, the edge cases, and the files it uses. It's installed with the command, so it describes the version you actually have.

    ``` bash title="Reading Man Pages"
    man find
    man chmod
    man 5 passwd    # (1)!
    man hier        # (2)!
    ```

    1. Section 5: the `/etc/passwd` file format.
    2. The filesystem layout, covered in [Filesystem Hierarchy](filesystem_hierarchy.md).

    **Key insight:** a man page is long because it's complete, and reading one from the top is the slow way to use it. [Reading Man Pages Effectively](#reading-man-pages-effectively) covers the fast way.

-   :material-lightning-bolt: **tldr — Practical Examples First**

    ---

    **Why it matters:** `tldr` (from "too long; didn't read") shows a handful of worked examples for a command, written and reviewed by the community project tldr-pages. For a command you use occasionally, an example is often quicker to adapt than a list of options.

    ``` bash title="Using tldr"
    tldr find
    # find
    # Find files or directories under a directory tree, recursively.
    #
    # Find files by extension:
    #   find path/to/directory -name '*.ext'
    #
    # Find files matching multiple path/name patterns:
    #   find path/to/directory -path '**/path/**/*.ext' -or -name '*pattern*'
    ```

    `tldr` usually isn't installed by default. It's packaged for both families:

    ``` bash title="⚠️ Caution (Installs Software): Install tldr"
    sudo dnf install tldr        # (1)!
    sudo apt install tldr        # (2)!
    tldr --update                # (3)!
    ```

    1. Fedora; on RHEL and its rebuilds it comes from EPEL (Extra Packages for Enterprise Linux), a repository that has to be enabled first.
    2. Debian and Ubuntu.
    3. Download the example pages.

    **Key insight:** the examples are a starting point, not the whole story. They show common uses and skip the options and caveats a man page covers, so check the man page before relying on an example in a script.

</div>

---

## Reading Man Pages Effectively

A man page is a reference document: look things up in it, the way you'd use a dictionary, instead of reading it from the top. That takes three skills: knowing its layout, reading its usage summary, and searching inside it.

### The Structure of a Man Page

Man pages share a common set of headings, in roughly the same order. Open one to follow along:

``` bash title="Open a Man Page"
man tar
```

Not every page has every heading; EXAMPLES in particular is missing from many.

| Section | What It Contains | When to Read It |
|---------|-----------------|-----------------|
| **NAME** | Command name and one-line description | Confirm you have the right page |
| **SYNOPSIS** | All usage patterns in compact notation | Find the pattern matching your use case |
| **DESCRIPTION** | What the command does, detailed | When you need to understand behavior |
| **OPTIONS** | Every flag explained | When you know the flag name |
| **EXAMPLES** | Real usage examples | The fastest path to an answer, when the page has them |
| **FILES** | Configuration files and paths | When you need to find related files |
| **SEE ALSO** | Related commands | When this isn't quite what you needed |

### Reading the SYNOPSIS

The SYNOPSIS packs every way of calling the command into a few lines, using a compact notation:

``` bash title="Example SYNOPSIS from man find"
find [-H] [-L] [-P] [-D debugopts] [-Olevel] [starting-point...] [expression]
```

- `[-H]` — square brackets mark something optional
- `...` — the item before it can be repeated
- `starting-point` — a word in plain or italic type is a placeholder for a value you supply; outside square brackets, it's required
- `|` — choose one of the items it separates (when present)

In this example everything is in brackets: `find` with no arguments at all is valid, and searches the current directory. Scan the SYNOPSIS for the overall shape (what's required, what's optional, what order things go in) before reading the options.

### Navigating Inside man

`man` displays pages in a pager, usually `less`, and these are its keys:

``` bash title="Navigation Shortcuts Inside man"
/keyword        # search for "keyword" forward
?keyword        # search for "keyword" backward
n               # jump to next search match
N               # jump to previous match
q               # quit
Space           # page down
b               # page up
G               # jump to end of page
g               # jump to beginning
```

**The fastest workflow:** open the page, press `/` and type the flag or topic, press `n` to step through the matches, and press `q` when done.

``` bash title="Practical Example: Finding the -exec Flag in man find"
man find
# Press: /^ *-exec
# Press: n to cycle through results
# Found it — read the description, press q to quit
```

The search is a regular expression. `/-exec` also stops at every passing mention of `-exec` in other options' descriptions; `^ *-exec` matches only where a line starts with it, after the indentation, which is where the option itself is described.

### Man Page Sections

The manual is divided into numbered sections, and the same name can appear in more than one with different meanings:

| Section | Contents |
|---------|----------|
| 1 | User commands (`ls`, `grep`, `find`) |
| 2 | System calls (`read`, `write`, `fork`) |
| 3 | Library functions (C standard library) |
| 4 | Device files (`/dev/null`, `/dev/sda`) |
| 5 | File formats (`/etc/passwd`, `/etc/fstab`) |
| 6 | Games |
| 7 | Miscellaneous (`regex`, `signal`, `man` conventions) |
| 8 | System administration (`mount`, `iptables`, `useradd`) |

``` bash title="Specifying Man Page Sections"
man passwd        # (1)!
man 5 passwd      # (2)!
man 8 useradd     # (3)!
```

1. With no section, `man` opens the first match in its search order, which puts the commands in sections 1 and 8 first: here, the `passwd` command.
2. Section 5: the `/etc/passwd` file format.
3. Section 8: the `useradd` administration command. `man useradd` finds it without the number, because only one section has a page by that name.

A reference like `passwd(5)` in documentation means the `passwd` page in section 5. `man -a passwd` opens every page with that name, one after another.

---

## Searching When You Don't Know the Command

Often you know what you want to do but not which command does it. `man -k` searches the one-line descriptions of every installed man page; `apropos` is the same search under another name:

``` bash title="Keyword Search Across All Man Pages"
man -k "space usage"
# df (1)               - report file system space usage
# du (1)               - estimate file space usage

apropos -s 8 routing                 # (1)!
# ip (8)               - show / manipulate routing, network devices, interfaces...
# ip-route (8)         - routing table management
```

1. `-s 8` limits the search to section 8, the administration commands; without it, programming interfaces from sections 2 and 3 crowd the results.

The search matches only the words in those one-line descriptions, so the trick is to guess the words the page's author used. `man -k "disk usage"` misses both `df` and `du`, because their descriptions say "space usage". When a search finds nothing useful, try a synonym, a shorter phrase, or a section filter.

``` bash title="Full-Text Search Across All Man Pages"
man -K "TCP_NODELAY"    # (1)!
```

1. Capital `-K` searches the full text of every man page, not just the descriptions.

It reads every page on the system, so it's slow, and by default it stops at each match to ask whether to open it. It's the tool for a specific term, such as an option name or an error string, when you want to know which pages mention it.

---

## info Pages

GNU tools (such as `bash`, `gawk`, `grep` and the core utilities like `ls` and `cp`) also ship `info` manuals: longer, organized into chapters, and written to be read in order:

``` bash title="Using info Pages"
info bash       # (1)!
info grep       # (2)!
info coreutils  # (3)!
```

1. the full Bash reference manual.
2. grep's info documentation.
3. documentation for `ls`, `cp`, `mv`, and other coreutils.

Info has its own navigation: `n` for the next node (section), `p` for the previous one, `u` to go up a level, and `q` to quit.

??? tip "When to Use info vs man"
    `man` is quicker for looking up one option. `info` repays the time for tools you use every day and want to understand properly, `bash` above all; its info manual is the same text as the GNU Bash Manual online. The info manuals may need their own package (`info` on both families) on a minimal install.

---

## When Built-in Help Isn't Enough

Sometimes the man page has no example for your situation, or the tool's own documentation is thin. These online sources are reliable, grouped by the kind of question they answer:

=== "Distro-Specific Documentation"

    For questions about your specific distribution:

    - **RHEL family:** [docs.redhat.com](https://docs.redhat.com/) for RHEL, and [docs.fedoraproject.org](https://docs.fedoraproject.org/) for Fedora
    - **Debian / Ubuntu:** [ubuntu.com/server/docs](https://ubuntu.com/server/docs) and [The Debian Administrator's Handbook](https://debian-handbook.info/)
    - **Arch Linux Wiki:** [wiki.archlinux.org](https://wiki.archlinux.org) — written for Arch, but useful on any distribution

    !!! tip "Using the Arch Wiki on other distributions"
        The Arch Wiki explains how components such as systemd, SSH and the boot process work, and that holds on every distribution. What changes are the package names, file paths and default settings, so check those against your own distribution's documentation before copying a command.

=== "Universal References"

    For command syntax, system calls, and file formats:

    - **[man7.org](https://man7.org/linux/man-pages/)** — the Linux man pages online, cross-referenced and searchable
    - **[explainshell.com](https://explainshell.com/)** — paste a command line and see each part matched to its man page entry
    - **[GNU Coreutils Manual](https://www.gnu.org/software/coreutils/manual/)** — the full reference for `ls`, `cp`, `mv` and the other core utilities (`find` has its own [findutils manual](https://www.gnu.org/software/findutils/manual/find.html))

=== "Community Resources"

    When you have a specific error or unusual situation:

    - **Unix & Linux Stack Exchange** — searching the exact error message often finds a direct answer; check the date and the distribution before applying it
    - **Project issue trackers** — for open source tools, issues often document edge cases the man page doesn't
    - **Vendor documentation** — for products such as nginx, Podman or PostgreSQL, the project's own documentation is usually far more detailed than its man page

    Read any command found online before running it, especially one that ends up running as root: the [Day One safety guide](../day_one/safety_guide.md) covers why.

---

## Quick Reference

### Help Tool Selection

| What You Need | Command | Speed |
|--------------|---------|-------|
| "What does this command do?" | `whatis command` | Instant |
| "What flags are available?" | `command --help` (Bash builtins: `help command`) | Instant |
| "Show me common examples" | `tldr command` | Instant |
| "Full documentation" | `man command` | Opens pager |
| "Which sections have a page?" | `whatis command` | Instant |
| "I don't know the command name" | `man -k keyword` or `apropos keyword` | Fast |
| "Find a specific term anywhere" | `man -K term` | Slow (full text) |
| "GNU tool deep dive" | `info command` | Opens pager |

### man Page Navigation

| Key | Action |
|-----|--------|
| `/keyword` | Search forward |
| `?keyword` | Search backward |
| `n` | Next match |
| `N` | Previous match |
| `Space` | Page down |
| `b` | Page up |
| `G` | End of page |
| `g` | Beginning of page |
| `q` | Quit |

---

## Practice Exercises

??? question "Exercise 1: Efficient man Page Lookup"
    You need to use `tar` to extract a `.tar.gz` file but can't remember the exact flags. Use `man tar` to find the answer without reading the whole page.

    ??? tip "Solution"
        ``` bash title="Finding tar Extract Syntax"
        man tar
        # Press: /extract
        # Or press: /EXAMPLES (look for examples section)
        # Or press: /-xzf (if you remember part of the syntax)
        ```

        The flags for extracting a `.tar.gz` file:

        ``` bash title="tar Extract"
        tar -xzf archive.tar.gz         # (1)!
        tar -xzf archive.tar.gz -C /dest/  # (2)!
        ```

        1. Extract a gzip-compressed archive into the current directory.
        2. Extract into a specific directory.

        `-x` = extract, `-z` = decompress with gzip, `-f` = the archive's file name follows. GNU `tar` also detects the compression by itself when extracting, so `tar -xf archive.tar.gz` works too. Run `tar -tzf archive.tar.gz` first to list what's inside: an archive can contain absolute paths or a few thousand loose files.

??? question "Exercise 2: Finding the Right Command"
    You need to convert text to uppercase, but you don't know which Linux command does this. Use `man -k` to find it.

    ??? tip "Solution"
        The obvious search finds the wrong thing:

        ``` bash title="Finding a Command by Description"
        man -k uppercase
        # toupper (3)          - convert uppercase or lowercase
        # towupper (3)         - convert a wide character to uppercase

        man -k -s 1 characters
        # strings (1)          - print the sequences of printable characters in files
        # tr (1)               - translate or delete characters
        ```

        The first search finds only C library functions (section 3), because no command's description contains "uppercase". Restricting the search to commands (`-s 1`) and thinking of the job in more general terms ("change characters") finds `tr`:

        ``` bash title="Converting to Uppercase with tr"
        echo "hello world" | tr '[:lower:]' '[:upper:]'
        # HELLO WORLD
        ```

??? question "Exercise 3: Man Page Sections"
    The command `man crontab` shows one page, but there's also a `crontab(5)` that documents the file format. Open the file format documentation.

    ??? tip "Solution"
        ``` bash title="Opening a Specific Man Page Section"
        man crontab      # (1)!
        man 5 crontab    # (2)!

        # Check which sections exist
        whatis crontab
        # crontab (1)          - maintains crontab files for individual users
        # crontab (5)          - files used to schedule the execution of programs
        ```

        1. section 1: the crontab command.
        2. section 5: the crontab file format.

---

## Quick Recap

- **`--help`** — fastest way to see flags; pipe to `grep` or `less` when it's too long; `help` for Bash builtins; `-h` is often a real option, not help
- **`whatis`** — one-line description; shows available man page sections
- **`tldr`** — community examples; install it if it's not there
- **`man`** — complete reference; navigate with `/keyword` not by reading top to bottom
- **`man -k` / `apropos`** — search the one-line descriptions when you don't know the command name; try the author's words, and `-s` to filter sections
- **Man sections** — `man 5 passwd` accesses file formats; `man 8 useradd` accesses admin commands
- **Online:** your distribution's documentation first; the Arch Wiki for how components work, checked against your distribution's paths and defaults

## What's Next?

[File Permissions](file_permissions.md) is next: how Linux decides who can read, write and run each file, and how to change it without locking anyone out.

---

## Further Reading

### Command References

- `man man` — the manual for `man` itself, including the full list of sections and the SYNOPSIS conventions
- `man apropos` — keyword search options
- `man whatis` — one-line description lookup
- `info info` — how to navigate `info`
- `help` — Bash's builtin commands

### Deep Dives

- [man7.org](https://man7.org/linux/man-pages/) — Linux man pages online, cross-referenced
- [explainshell.com](https://explainshell.com/) — paste commands and see annotated explanations
- [Arch Linux Wiki](https://wiki.archlinux.org/) — comprehensive Linux documentation for any distro

### Official Documentation

- [GNU Coreutils Manual](https://www.gnu.org/software/coreutils/manual/) — authoritative reference for standard Unix utilities
- [Red Hat Enterprise Linux Documentation](https://docs.redhat.com/) — RHEL system administration guides
- [tldr-pages](https://tldr.sh/) — the project behind `tldr`, with every page browsable online
- [Ubuntu Server Documentation](https://ubuntu.com/server/docs) — Ubuntu-specific server guides

