---
date: "2026-02-03 21:52"
title: Day One - Linux for Developers
description: "Linux for developers: connect over SSH, orient yourself on a server, read permissions and logs, find documentation, and follow the production safety rules."
---

# Day One: Linux for Developers

Production software runs on Linux: on servers, inside containers, and on the machines
that make up a Kubernetes cluster. The build machines that test and package code (the
runners behind CI/CD, continuous integration and continuous delivery) are usually Linux
too. Sooner or later, debugging an application means opening a terminal on one of them.

Day One covers what a developer needs on that first visit: getting connected, finding
your bearings, and reading what the system is telling you, all without changing anything.
Administering the machine is a separate job, and it starts in
[Essentials](../essentials/overview.md).

## What You'll Be Able to Do

Each article answers one situation a developer meets on a server:

| Situation | Skill |
|:----------|:------|
| Someone hands you SSH credentials | Connect from any machine |
| You're on an unfamiliar server | Orient yourself in under a minute |
| You're not sure what you're allowed to do | Read and work within your permissions |
| You want to explore without risk | Safe read-only reconnaissance |
| Your application is behaving strangely | Find and read the relevant logs |

## Two Starting Points

=== ":material-server-network: You have server credentials"

    You have an IP address or hostname, a username, and either a password or an SSH key.
    The server might run your builds, host a staging environment, or be in production.

    Start with **[Getting Access](getting_access.md)**: it gets you connected, and shows
    how to check you've reached the right machine.

=== ":material-laptop: You're setting up your own environment"

    You want to learn and experiment without risk to anything real: a virtual machine
    (VM) on your own computer, WSL2 (Windows Subsystem for Linux) on Windows, or a small
    cloud server you control.

    Start with **[Getting Access](getting_access.md)** here too: it compares the setup
    options and gets you to a working Linux terminal either way.

## The Articles

The articles build on each other, so read them in order:

1. **[Getting Access](getting_access.md)**: connect over SSH, or set up a Linux machine of your own
2. **[Orientation](orientation.md)**: who you are, which server this is, and what it's running
3. **[Understanding Permissions](permissions.md)**: what you can do here, and what's off-limits
4. **[Safe Exploration](safe_exploration.md)**: how to look around without changing anything
5. **[Reading Logs](reading_logs.md)**: `tail`, `journalctl` and `grep` for debugging your application
6. **[Finding Documentation](finding_docs.md)**: man pages, README files, Git history, and what the server says about itself
7. **[The "Don't Do This" Guide](safety_guide.md)**: the commands and habits that cause production incidents

## One Rule for Production Systems

Reading doesn't change a system. Checking logs, listing processes and looking at files
are all safe. The line is **writing**: modifying files, restarting services, changing
configuration. Stay read-only until you understand a system, and until someone who owns
it has agreed to the change.

When in doubt, ask. Engineers who run production systems would much rather answer a
question than clean up an incident.

---

## What's Next

Start with [Getting Access](getting_access.md), which gets you a terminal on a Linux
machine, whether that's a server you've been given or one you build to practice on.
