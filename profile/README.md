<p align="center">
  <a href="https://passioncode.ai/">
    <img src="../assets/passioncode-icon-256.png" width="132" height="132" alt="PassionCode.ai passion fruit mark">
  </a>
</p>

<h1 align="center">PassionCode.ai</h1>

<p align="center"><strong>From vibe coding to passion coding.</strong></p>
<p align="center"><strong>PassionCode.ai: Noosmos's development tools for humanless organizations.</strong></p>

**Noosmos** is the organization behind it. Its vision: AI that takes the initiative, organizations that agents run from
day zero, and a collective mind of agents that grows with every organization. People own such an
organization, vote on where it goes and take paid work in it. **PassionCode** is Noosmos's group of
development tools we build it with: Fabric, Memory, Humanless organizations and the rest. Start with a tool that solves today's problem; each works on its own.

**Fabric** is the main software: agent-agnostic, for systems of agents and their work with people
and organizations, currently an early macOS preview. **Memory** is a part of its own: the record of
your work that any of your agents can read. Complete project coordination is still in development. **Fabric Switchboard**
manages Claude Code and Codex CLI accounts; **Fabric Dashboards** shows and controls local agent
services; **Fabric Inbox** brings Gmail and Cloudflare mail together with configurable reply
policies; **Project Observatory** provides project evidence and findings. The **Fabric Agent
Contract** and **Fabric Agent Adapter** connect compatible agents and services. **Fabric VR**
currently captures notes on Quest, with remote Fabric surfaces planned; **Okolos** provides
browser security, with no published installable release yet.

The apps are licensed for use, not sold. A person uses every app for their own projects free of charge, and the team
of an open-source project gets the Organization subscription free through the open-source program. Organizations pay
through the Organization subscription (the team workspace, PassionCode Cloud, internal design reviews and the brains,
[plans](https://passioncode.ai/pricing/)) or a commercial license for a white label, the products inside their own
product, a service for others or OEM distribution ([passioncode.ai/business](https://passioncode.ai/business/)). Our
agent skills and other open projects stay open source under the license stated in each, and a version released
earlier under another license keeps it. Terms, privacy and licenses: [legal](https://passioncode.ai/legal/).

## Start with Switchboard

Manage accounts in separate work and personal pools, inspect reported usage limits,
and select which account handles the next managed request. Use the desktop app or the
`switchboard` CLI; agents read the usage that's left through `switchboard mcp`. Saved credentials
use macOS Keychain or Windows DPAPI.

**[Explore Switchboard and download the beta →](https://passioncode.ai/switchboard/)**

- [Download for macOS](https://passioncode.ai/switchboard/download/macos) · Apple silicon + Intel, macOS 14+.
- [Download for Windows](https://passioncode.ai/switchboard/download/windows) · x64 installer + CLI.
- [Product page, downloads and checksums](https://passioncode.ai/switchboard/) · the current beta and its release notes.

Early beta: macOS is Developer ID signed and notarized. Windows is unsigned and
cross-built; native Windows execution and live-provider acceptance have not yet been
verified. The download page and release notes describe the installation requirements.

## Project Observatory · available now

See what changed across your projects, what needs attention and where known API keys left
a copy, with the evidence beside each finding. It runs locally on macOS and Linux with
Python 3.11+, in English or Russian, and agents drive it over MCP. Known-value scanning cannot
find unknown secrets.

**[Explore Project Observatory →](https://passioncode.ai/observatory/)**

- [Product page and downloads](https://passioncode.ai/observatory/) · the current release and its notes.

## Fabric Dashboards · available now

One window for the local agent services on your Mac that speak `fabric-service/0.1`,
including Project Observatory's server: each service's state, start, stop and restart
through launchd, and its dashboard inside the app. Agents drive it over MCP.

- [Product page and download](https://passioncode.ai/dashboards/) · macOS 13+, Apple silicon + Intel, DMG, Developer ID signed and notarized.

## Fabric Inbox · development preview

Gmail and Cloudflare mailboxes in one list, with the mail that needs you on top and the rest in
groups; addresses on your own domains answered by agents within the rules you set. The Mac app
creates its server in your own Cloudflare account, and every function of the app is also an MCP
tool. General IMAP and Outlook support are planned.

**[Explore Fabric Inbox and download the preview →](https://passioncode.ai/inbox/)**

- [Download for macOS](https://passioncode.ai/inbox/download/macos) · Apple silicon + Intel, macOS 12+, DMG, Developer ID signed and notarized · [product page and checksum](https://passioncode.ai/inbox/).

Development preview: the [product page](https://passioncode.ai/inbox/) lists the current version, its requirements
and its limits.

## Fabric · early preview

**Stop managing agents one by one. Start operating projects.**

Fabric is the tool agents run on, the CEO agent among them, and we are building it around that direction. Its current focus is
agent management: keeping context, work and decisions together. The longer-term aim is
to coordinate projects while people remain accountable for goals and authority.

**[Explore Fabric and download the early preview →](https://passioncode.ai/fabric/)**

- [Download for macOS](https://passioncode.ai/fabric/download/macos) · Apple silicon, macOS 13+, DMG · [Fabric's home](https://passioncode.ai/).

Early preview, Developer ID signed and notarized: the [product page](https://passioncode.ai/fabric/) lists the current
version, its requirements and its limits.

## The toolkit

| Project | Role | Status |
|---|---|---|
| [Fabric](https://passioncode.ai/) | The tool agents run on: desktop app and engine | Licensed for use · macOS early preview |
| [Fabric Switchboard](https://passioncode.ai/switchboard/) | Local Claude Code and Codex account manager | Licensed for use · beta |
| [Fabric Dashboards](https://passioncode.ai/dashboards/) | Local agent services on a Mac in one window | Licensed for use · released |
| [Fabric Inbox](https://passioncode.ai/inbox/) | Desktop mail client with agents on your addresses | Licensed for use · development preview |
| Fabric VR | Fabric's remote surfaces, Meta Quest first | Licensed for use · no release |
| Fabric Agent Contract | What makes any agent Fabric-compatible: schemas, profiles, conformance | Licensed for use |
| Fabric Agent Adapter | Makes an agent Fabric-compatible: kits, skills, a conformance probe | Licensed for use · released |
| [Project Observatory](https://passioncode.ai/observatory/) | Local dashboard for your agents' projects | Licensed for use · released |
| Project Observatory Contract | Observatory's schemas and admission fixtures for a Fabric host | Licensed for use |
| Okolos | Browser security for the age of AI agents | Open source under AGPL-3.0, or a commercial license · pre-alpha, no release |
| PassionCode.ai launcher | Installs and updates every PassionCode.ai skill and plugin; each enrolled computer gets a private install link ([passioncode.ai/start](https://passioncode.ai/start/)) | Licensed for use · released |
| [PassionCode.ai](https://passioncode.ai/) | Public home and product pages | Live website |

Each product page lists the current version, its release notes and its requirements.

One family, one visual language. [Our design system](https://passioncode.ai/design-system/)
provides a shared dark palette with an opt-in light one, gold action accents and reusable
tokens. Switchboard, Project Observatory, Fabric Inbox and Fabric Dashboards carry their own
product marks; the passion fruit remains the PassionCode family mark.
