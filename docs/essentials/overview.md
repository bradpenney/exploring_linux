---
date: "2026-06-03 21:58"
title: "Essentials — Linux for IT Professionals"
description: "The Linux commands and concepts behind everyday administration, in five categories: the command line, users and access, text and pipelines, processes, and Bash."
---

# Essentials

Administering Linux draws on the same ideas as administering any other system (accounts, permissions, services, automation), but with its own tools and conventions. Essentials covers those Linux specifics, and each article connects them to their equivalents elsewhere, such as Windows, Active Directory and PowerShell, in a section called "Where You Might Have Seen This".

The five categories build in order, each using the commands from the ones before it.

<figure markdown>
![A route through the five Essentials categories in order: The Command Line, Users and Access, Text and Pipelines, System, and Bash Scripting. Each one unlocks the next.](../images/essentials_overview/route.svg){ width="900" }
<figcaption>The five categories, in reading order.</figcaption>
</figure>

<div class="grid cards" markdown>

-   :material-console: **[The Command Line](command_line_overview.md)**

    ---

    Navigation, the filesystem layout, finding files, and getting help. The mental model every other Linux skill depends on.

-   :material-account-lock: **[Users & Access](users_access_overview.md)**

    ---

    The Linux permissions model: `chmod`, `chown`, the default-permissions mask (`umask`), the special set-user-ID and set-group-ID bits, and managing users and groups.

-   :material-filter: **[Text & Pipelines](text_pipelines_overview.md)**

    ---

    The three streams every process has (standard input, output and error), pipes, redirection, and `grep`: the tools for slicing and searching any text output.

-   :material-monitor: **[System](system_overview.md)**

    ---

    Processes: finding them with `ps` and `top`, reading what they're doing, signals, and job control.

-   :material-file-code: **[Bash Scripting](bash_scripting.md)**

    ---

    Six articles from a first script to reusable functions, turning the commands from the earlier categories into automation.

</div>

---

## What's Next

After Essentials, [Efficiency](../efficiency/overview.md) goes underneath the commands, into the kernel features that isolate and limit processes and that every container is built from.
