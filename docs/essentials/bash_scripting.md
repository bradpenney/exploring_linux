---
date: "2026-06-03 21:58"
title: "Bash Scripting Essentials — First Script to Functions"
description: "A six-article bash scripting series for IT professionals. From your first shebang line to reusable functions — variables, arguments, conditionals, loops."
---

# Bash Scripting

Any sequence of commands typed more than a few times is worth saving as a script, so it runs the same way every time. This series goes from a first executable file to scripts with variables, arguments, decisions, loops and reusable functions: the foundation of Bash automation.

!!! tip "Before you start"
    You should be comfortable with [Pipes and Redirection](pipes_and_redirection.md) before working through this series, because scripts use pipelines and exit codes constantly.

The six articles build in order:

<div class="grid cards two-col" markdown>

-   :material-numeric-1-circle: **[Your First Bash Script](bash_first_script.md)**

    ---

    The shebang line, `chmod +x`, and where to store scripts so they're available system-wide or team-wide.

-   :material-numeric-2-circle: **[Variables and Quoting](bash_variables.md)**

    ---

    How Bash splits and expands unquoted variables, the bugs that causes, and the quoting rules that prevent them.

-   :material-numeric-3-circle: **[Arguments and Exit Codes](bash_arguments.md)**

    ---

    `$1`, `$@`, `$#`, and `$?` — how to accept input and communicate success or failure to callers and pipelines.

-   :material-numeric-4-circle: **[Conditionals](bash_conditionals.md)**

    ---

    `if/elif/else` and the `[[ ]]` operator — file tests, string comparisons, and numeric checks that make decisions reliably.

-   :material-numeric-5-circle: **[Loops](bash_loops.md)**

    ---

    `for` and `while`: iterating over files, lists and command output, including the safe way to read a file line by line.

-   :material-numeric-6-circle: **[Functions](bash_functions.md)**

    ---

    Define, scope, and reuse logic: the `local` variable rule, returning values, and the `main "$@"` pattern that keeps large scripts readable.

</div>

---

## What's Next

Start with [Your First Bash Script](bash_first_script.md): the shebang line, making a file executable, and where scripts should live.

