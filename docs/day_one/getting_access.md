---
date: "2026-02-03 21:52"
title: "How to Access Linux: SSH and Local VM Setup"
description: Connect to a Linux server over SSH with a key or password, check the server's fingerprint, or build a practice server in a VM, WSL2, or the cloud.
---

# Getting Access to Linux

!!! tip "Part of Day One"
    This is the first practical article in the [Day One: Getting Started](overview.md) series. If you're new to Linux, start there for the full roadmap.

Working on Linux starts with a terminal session on a Linux machine, and there are two common ways to get one:

- **Scenario A:** someone gave you credentials for an existing server, and you connect to it over the network
- **Scenario B:** you set up a Linux machine of your own to learn on

Pick your scenario below, complete the setup, then meet us at the [validation checkpoint](#validation-checkpoint).

---

=== "Scenario A: SSH to Existing Server"

    ## Connecting via SSH

    Access to a server usually arrives as a hostname or IP address and a username, in an onboarding document, a ticket, or a chat message. You connect with SSH (Secure Shell), the standard way to open an encrypted terminal session on a remote Linux machine. Every command you type travels over that encrypted connection, and every line of output comes back the same way.

    ### What You'll Need

    Before you connect, make sure you have:

    - **Hostname or IP address**: for example `192.168.1.100` or `server.example.com`
    - **Username**: your account name on the server
    - **A credential**: either a password, or an SSH key that the server has been told to trust (see the next section)

    ### Password or Key?

    SSH can prove who you are in two ways, and which one you need is the server's choice, not yours. A password works the way it does everywhere else. A key pair is two files you generate on your own machine: the **private key** never leaves it, and the **public key** is copied to the server, into a file called `~/.ssh/authorized_keys` in your account. When you connect, your machine proves it holds the private key without ever sending it.

    Production servers often turn password login off and accept only keys, because a key can't be guessed and isn't typed into anything that might capture it. If your team asked for "your public key", create a key pair on your own machine (this works the same in a Linux, macOS, or Windows terminal):

    ``` bash title="⚠️ Caution (Creates Files): Create a Key Pair on Your Own Machine" linenums="1"
    ssh-keygen -t ed25519     # (1)!
    cat ~/.ssh/id_ed25519.pub # (2)!
    ```

    1. Creates two files in your `.ssh` directory: `id_ed25519` (the private key) and `id_ed25519.pub` (the public key). `ed25519` is the modern key type. When it asks for a passphrase, set one: the passphrase encrypts the private key on disk, so a stolen laptop doesn't hand over your server access.
    2. Prints the public key, a single line beginning `ssh-ed25519`. That line is what you send to your team. Never send the file without `.pub`: the private key is the credential itself.

    Once your public key is on the server, `ssh` uses the key automatically; you'll be asked for the passphrase, not a server password. The Dev Tools site's [SSH article](https://tools.bradpenney.io/efficiency/ssh_mastery/#setting-up-key-based-auth) goes further, into the key agent and a config file that saves typing.

    ### Choose Your Platform

    The connection command is the same on every platform; only where you type it differs.

    === "Linux / macOS"

        The SSH client comes pre-installed on macOS and on most Linux distributions. Open a terminal and connect:

        ``` bash title="✅ Safe: SSH Connection Command" linenums="1"
        ssh username@hostname
        ```

        With real values:

        ``` bash title="✅ Safe: Connecting to a Server" linenums="1"
        ssh jsmith@192.168.1.100
        # or
        ssh jsmith@staging.example.com
        ```

        **What happens next:**

        1. On a first connection, SSH shows the server's fingerprint and asks whether to trust it. Check it before typing `yes` ([how to check](#first-connection-the-fingerprint-warning)).
        2. Enter your password, or your key's passphrase, when prompted. Nothing appears on screen as you type; that's deliberate.
        3. You're in when the prompt changes to something like `jsmith@staging:~$`.

    === "Windows"

        Windows has more than one SSH client. Pick the one that matches your setup:

        === "Windows Terminal (Recommended)"

            Current releases of Windows 10 and 11 include the OpenSSH client, the same one Linux and macOS use. Open Windows Terminal (or PowerShell) and use the same command:

            ``` bash title="✅ Safe: SSH from Windows Terminal" linenums="1"
            ssh username@hostname
            ```

            The first-connection prompt, the silent password entry and the changed prompt all behave exactly as described in the **Linux / macOS** tab.

        === "PuTTY"

            PuTTY is a graphical SSH client that was the usual choice on Windows before OpenSSH shipped with it. You'll still find it in older team documentation; for new setups, the built-in client in Windows Terminal does the same job from the command line.

            **Download:** only from the [official PuTTY site](https://www.chiark.greenend.org.uk/~sgtatham/putty/). Look-alike download sites exist, and an SSH client from the wrong source sees every password you type.

            **How to connect:**

            1. Open PuTTY
            2. Enter your hostname or IP address
            3. Leave the port at 22 unless your team gave you another
            4. Set connection type to "SSH"
            5. Click "Open"
            6. Enter your username, then your password, when prompted

            PuTTY stores keys in its own format (`.ppk`); its bundled PuTTYgen tool creates and converts them.

        === "WSL"

            Windows Subsystem for Linux (WSL) runs a real Linux environment inside Windows, so its terminal has the standard Linux SSH client. Open your WSL terminal and follow the **Linux / macOS** tab.

    ### First Connection - The Fingerprint Warning

    The first time you connect to a server, on any platform, SSH has no way yet to tell whether the machine answering is the real one:

    ``` text title="The First-Connection Prompt" linenums="1"
    The authenticity of host '192.168.1.100 (192.168.1.100)' can't be established.
    ED25519 key fingerprint is SHA256:abc123def456...
    Are you sure you want to continue connecting (yes/no/[fingerprint])?
    ```

    Every SSH server has a **host key** that identifies it, and the fingerprint is a short summary of that key. Before typing `yes`, compare it with the fingerprint your team publishes for the server; an administrator can print it on the server with `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub`. If the two match, type `yes`. SSH saves the key in `~/.ssh/known_hosts` and checks it silently on every later connection.

    If nobody can give you a fingerprint, typing `yes` trusts whichever machine answered this first time. That practice is called trust on first use (TOFU). It's common, and it's weaker: an attacker positioned between you and the server on that first connection would go unnoticed. Asking for the fingerprint costs one message.

    After that first connection, SSH only warns again if the server's key changes. That happens when a server is rebuilt or its keys are regenerated, and, rarely, when something is impersonating the server (a man-in-the-middle, or MITM, attack). The [Host Key Verification Failed](#troubleshooting-common-ssh-issues) entry below covers what to do.

    ### SSH with a Specific Port

    SSH servers listen on port 22 by default. Some are moved to another port to cut down the automated login attempts that every internet-facing port 22 receives; that reduces noise in the logs but isn't a security control on its own. If your server uses a different port:

    ``` bash title="✅ Safe: SSH on a Custom Port" linenums="1"
    ssh -p 2222 username@hostname  # (1)!
    ```

    1. `-p` sets the port number. Your team will tell you if a custom port is required.

    ### Troubleshooting Common SSH Issues

    Each error message below points at a different layer: the network, the SSH service, or your credential. Expand the one you're seeing:

    ??? question "Connection Refused"
        **What it means:** your machine reached the server's address, but nothing accepted a connection on the SSH port. The network path works; the problem is at the server end.

        **Possible causes:**

        - The SSH service isn't running on the server
        - SSH listens on a different port (see [SSH with a Specific Port](#ssh-with-a-specific-port))
        - A firewall is actively rejecting the connection
        - The hostname points at a different machine than you think

        **What to try:** run the connection again with `-v` (verbose). SSH prints each step it takes, and the last lines show exactly where it stopped:

        ``` bash title="✅ Safe: See Where the Connection Stops" linenums="1"
        ssh -v username@hostname
        ```

        Bring that output to your team along with the hostname and port you used; it answers most of their questions before they ask them.

    ??? question "Connection Timeout"
        **What it means:** your connection attempt got no answer at all, so something on the path is silently dropping it.

        **Possible causes:**

        - You need to be on the company VPN (virtual private network) first
        - The server is on a private network your machine can't reach
        - A firewall is dropping packets without replying

        **What to try:**

        - Connect to the VPN, if your team uses one, and retry
        - Check you're on the network the server expects
        - Ask your team which networks can reach the server

        `ping hostname` is sometimes suggested here, but many networks block `ping`, so a failed ping doesn't prove the server is down.

    ??? question "Permission Denied (Publickey)"
        **What it means:** the server accepts only key-based login, and none of the keys your machine offered is in your account's `authorized_keys` file.

        **Why this happens:**

        - Your public key hasn't been added to the server yet
        - It was added to a different account than the username you connected with
        - Your private key isn't in the default location, so `ssh` didn't find it to offer

        **What to do:** send your **public** key (the `.pub` line from [Password or Key?](#password-or-key)) through your team's access process, and confirm the username it was added for. `ssh -v` shows which keys your machine offered.

    ??? question "Host Key Verification Failed"
        **What it means:** the server's host key is different from the one SSH saved the first time you connected, so SSH refuses to continue.

        **Why this happens:**

        - The server was rebuilt or reinstalled
        - The server's SSH keys were regenerated
        - Someone is intercepting your connection (rare, and the reason this check exists)

        **What to try:** first, confirm with your team that the server really was rebuilt or rekeyed, and get the new fingerprint. Don't work around this warning on a guess.

        Once confirmed, remove the old saved key:

        ``` bash title="⚠️ Caution (Modifies ~/.ssh/known_hosts): Remove an Old Host Key" linenums="1"
        ssh-keygen -R hostname  # (1)!
        # or
        ssh-keygen -R 192.168.1.100
        ```

        1. `-R` removes that host's entry from `~/.ssh/known_hosts`, the file where SSH stores the host keys it has accepted. It touches only your own machine's record; nothing on the server changes.

        Then connect again. You'll get the first-connection prompt; compare the fingerprint with the new one your team gave you before typing `yes`.

=== "Scenario B: Set Up Your Own Environment"

    ## Setting Up Your Own Linux Environment

    A machine of your own is the best place to learn, because you can try anything without consequences for anyone else. Production Linux servers have no graphical desktop, so the most useful practice machine doesn't either: install a **server** edition and work at the command line from the start. Two server distributions cover the two families this site teaches:

    - **Rocky Linux**: a free rebuild of Red Hat Enterprise Linux (RHEL), the family that includes Fedora and AlmaLinux
    - **Ubuntu Server**: from the Debian family

    Either one works for everything in Day One. If your company's servers run one of them, practice on that family. Pick the setup that matches your situation:

    === "VirtualBox/VMware (Recommended)"

        **Best for:** the closest match to a real server, with snapshots to undo mistakes

        **How it works:** Linux runs as a virtual machine (VM), a complete computer simulated by software on your existing Windows, Mac, or Linux machine

        **Setup time:** 30–60 minutes

        **Get started:**

        1. Install [VirtualBox](https://www.virtualbox.org/) (free) or the VMware product for your platform
        2. Download a server image (an ISO file): [Rocky Linux](https://rockylinux.org/download) or [Ubuntu Server](https://ubuntu.com/download/server)
        3. Create a VM from the image and follow the installer: the [Rocky Linux installation guide](https://docs.rockylinux.org/guides/installation/) walks through each screen
        4. After installing, connect to the VM over SSH from your own terminal, exactly as in Scenario A. That's how you'll reach real servers, so it's worth practicing here

        | Pros | Cons |
        |------|------|
        | **Snapshots:** save the VM's state before a risky step, roll back in seconds | Needs 4 GB+ of RAM on your machine |
        | Completely separate from your main operating system | Takes 20 GB+ of disk space |
        | Works on Windows, Mac, or Linux | Longest initial setup of these options |
        | Behaves like a real server, SSH included | |

        **Hardware requirements:**

        - 4 GB of RAM minimum (8 GB+ recommended)
        - 25 GB of free disk space
        - A CPU with virtualization support (almost every CPU from the last decade)

    === "WSL2 (Windows Quick Start)"

        **Best for:** Windows users who want a Linux command line in minutes

        **How it works:** WSL2 runs a real Linux kernel inside Windows, with a full Linux terminal

        **Setup time:** 5–10 minutes

        **Get started:** follow [Microsoft's WSL installation guide](https://learn.microsoft.com/en-us/windows/wsl/install). `wsl --install` installs Ubuntu by default; `wsl --list --online` shows the other distributions available, which include members of the RHEL family.

        | Pros | Cons |
        |------|------|
        | Fastest setup: one command | Windows 10/11 only |
        | No separate VM to manage | Doesn't behave exactly like a server (services and startup differ) |
        | Windows and Linux files reachable from both sides | Terminal only |
        | Good for development work | |

        **When to choose this:**

        - You're on Windows and want to start immediately
        - You mainly need the Linux command line
        - You can accept that some server behaviors, such as how services start at boot, will differ from a real server

    === "Cloud Provider"

        **Best for:** a real server on the internet, reachable from anywhere

        **How it works:** a cloud provider runs a small Linux server for you; many offer a free tier with limits on size and time

        **Setup time:** 15–30 minutes

        **Get started:** create an account with a provider, launch a small instance running Rocky Linux or Ubuntu Server, and connect over SSH as in Scenario A. Cloud servers almost always use key-based login, so you'll create a key pair as part of setup.

        | Pros | Cons |
        |------|------|
        | A real server environment | Requires a credit card, even for the free tier |
        | Reachable from anywhere | Costs start when the free period ends |
        | Teaches cloud basics too | Needs an internet connection |
        | No hardware requirements | Exposed to the internet from the moment it starts |

        **Important:** set up billing alerts before launching anything, so the end of a free period doesn't arrive as a surprise charge.

    === "Physical Install"

        **Best for:** a spare computer you can dedicate to Linux

        **How it works:** Linux is installed directly on the hardware, either as the only operating system or beside an existing one (dual-boot)

        **Setup time:** 1–2 hours

        **Get started:** the same server images and installation guide as the VM tab

        | Pros | Cons |
        |------|------|
        | Full native performance | Dual-boot setups can go wrong: back up first |
        | Real hardware to explore | No snapshots to roll back a mistake |
        | Puts old hardware to use | Requires compatible hardware |

        **Best use case:** an old laptop or desktop you can dedicate to learning.

        !!! tip "Have a Raspberry Pi?"
            A Raspberry Pi is a small, inexpensive, low-power computer that runs Linux well, which makes it a good learning machine if you already own one.

            - [Raspberry Pi documentation](https://www.raspberrypi.com/documentation/)
            - A Pi uses the ARM processor architecture rather than the x86 found in most servers. Day-to-day commands are the same on both, and ARM servers are increasingly common in the cloud (AWS Graviton, for example).

    ### Why We Recommend VMs

    A virtual machine is the closest thing to a real server you can break without consequences:

    - **Snapshots:** take one before trying something risky, and roll back if it goes wrong
    - **Safe experimentation:** nothing you do inside the VM affects your main machine
    - **Server behavior:** services, startup and SSH work exactly as they do in production
    - **Professional relevance:** engineers use VMs every day to test changes before they reach real servers

    Every option leads to the same Linux command line, though. Pick what fits your situation.

---

## Validation Checkpoint

Whichever path you took, three read-only commands confirm the environment works:

``` bash title="✅ Safe: Validation Test" linenums="1"
whoami
# jsmith

pwd
# /home/jsmith

ls
# projects
```

**What these commands tell you:**

- `whoami`: your username (here, `jsmith`), your identity on this system
- `pwd`: your current location in the filesystem (here, your home directory, `/home/jsmith`), which is where every login starts
- `ls`: what's in the current directory. An empty result is fine; it just means your home directory has nothing in it yet

**If all three run without errors, you're in and the environment works.**

---

## Practice Problems

These two problems use only read-only commands, so they're safe on any server, including a production one.

??? question "Problem 1: Check Your SSH Environment"
    You're connected. Run the following and interpret what each command tells you about the server:

    ``` bash title="✅ Safe: Environment Snapshot" linenums="1"
    whoami && id && hostname && uptime
    ```

    What's your privilege level? Are you in the `wheel` or `sudo` group? What's the server's load?

    ??? tip "Answer"
        `whoami` gives your username. `id` lists every group you belong to. Membership of `wheel` (the RHEL family's administrators group) or `sudo` (Debian and Ubuntu's) means you can run commands as the administrator. `hostname` confirms which server you're on, which matters when several terminal windows are open to different machines. `uptime` shows how long the server has been running and its load average; the next article explains how to read the load.

??? question "Problem 2: Find Hidden SSH Configuration"
    Run `ls -la ~` and look at what's in your home directory. Is there a `.ssh` directory? What's in it?

    ??? tip "Answer"
        ``` bash title="✅ Safe: Inspect the SSH Directory" linenums="1"
        ls -la ~
        ls -la ~/.ssh 2>/dev/null || echo "No .ssh directory yet"  # (1)!
        ```

        1. `2>/dev/null` hides the error if `.ssh` doesn't exist. `||` runs the `echo` only when the command before it fails, a common shell pattern for a fallback when a path may not exist.

        On a server, `.ssh` may contain `authorized_keys` (the public keys allowed to log in as you) and `known_hosts` (the host keys of servers you've connected to from here). On your own machine it holds your key pair, `id_ed25519` and `id_ed25519.pub`, and possibly a `config` file of connection shortcuts. A fresh account may have no `.ssh` directory at all until a key or connection creates it.

---

## Quick Recap

| Situation | What to do |
|:----------|:-----------|
| Connecting to a server | `ssh username@hostname`, with `-p` for a non-standard port |
| Asked for your public key | `ssh-keygen -t ed25519` with a passphrase, then send the `.pub` line only |
| First-connection prompt | Compare the fingerprint with your team's before typing `yes` |
| Connection refused | The server answered but nothing listens on that port: check the port, and `ssh -v` |
| Connection timeout | Nothing answered: check VPN and network access |
| Permission denied (publickey) | Your public key isn't on the server for that username yet |
| Host key verification failed | Confirm the rebuild with your team before `ssh-keygen -R` |
| No server yet | A Rocky Linux or Ubuntu Server VM, reached over SSH from your own terminal |

---

## What's Next?

With a terminal open on a Linux machine, the next step is [Orientation](orientation.md): the read-only checks for who you are, which server you're on, and what it's running.

---

## Further Reading

### Command References

- `man ssh`: every connection option and flag
- `man ssh-keygen`: creating keys, printing fingerprints, and managing `known_hosts`
- `man ssh_config`: the configuration file for saved connection settings

### Official Documentation

- [OpenSSH manual pages](https://www.openssh.com/manual.html): the reference for the SSH client and server
- [Microsoft's WSL installation guide](https://learn.microsoft.com/en-us/windows/wsl/install): installing WSL and choosing a distribution
- [Rocky Linux installation guide](https://docs.rockylinux.org/guides/installation/): installing a RHEL-family server step by step

### Related Articles

- [The Dev Tools SSH article](https://tools.bradpenney.io/efficiency/ssh_mastery/): keys, the agent, `~/.ssh/config` and jump hosts on the Dev Tools site
- [Orientation](orientation.md): what to do immediately after you've connected
- [Understanding Your Permissions](permissions.md): what you're allowed to do on the server
