[Tiếng Việt](README.md) | English

<p align="center">
  <img src="docs/images/banner.svg" width="100%" alt="Desktiny, three tiers: Tier 1 is the shared Core at the bottom; Tier 2 is Workspace, the console and other clients plugging into it through the API; Tier 3 is interface packs and plugins plugging into Workspace">
</p>

<p align="center"><img src="design-system/desktiny/logo/desktiny-logo.svg" width="96" alt="Desktiny logo"></p>

<h1 align="center">Desktiny</h1>

<p align="center">
  <b>An open-source digital transformation OS (DX-OS Open-Core): a shared headless Core with an H-P-D-I digital office on top.</b><br>
  An organisation moves to a new line of business by installing a <code>.zip</code> package, not by rewriting the system.
</p>

<p align="center">
  <a href="LICENSE"><img alt="License Apache-2.0" src="https://img.shields.io/github/license/Dking2007/DXOS_Desktiny"></a>
  <a href="https://github.com/Dking2007/DXOS_Desktiny/actions/workflows/ci.yml?query=branch%3Amain"><img alt="CI" src="https://github.com/Dking2007/DXOS_Desktiny/actions/workflows/ci.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/Dking2007/DXOS_Desktiny/releases/latest"><img alt="Version" src="https://img.shields.io/github/v/release/Dking2007/DXOS_Desktiny?label=version"></a>
  <a href="https://github.com/Dking2007/DXOS_Desktiny/actions/workflows/reuse.yml"><img alt="REUSE" src="https://github.com/Dking2007/DXOS_Desktiny/actions/workflows/reuse.yml/badge.svg?branch=main"></a>
  <a href="https://desktiny.cloud/"><img alt="Live instance desktiny.cloud" src="https://img.shields.io/website?url=https%3A%2F%2Fdesktiny.cloud%2Fidentity%2Frealms%2Fdx%2F.well-known%2Fopenid-configuration&label=desktiny.cloud&up_message=online&down_message=offline"></a>
</p>

<p align="center">
  <a href="https://desktiny.cloud/"><b>Live instance</b></a> ·
  <a href="#documentation"><b>Documentation</b></a> ·
  <a href="https://github.com/Dking2007/DXOS_Desktiny/releases"><b>Download a release</b></a> ·
  <a href="https://github.com/Dking2007/Desktiny_expansion_pack"><b>Expansion packs</b></a> ·
  <a href="docs/doi-chieu-de-thi.md"><b>Contest requirements map</b></a> (Vietnamese)
</p>

<p align="center">
  <img src="docs/images/hero-ghep.png" width="100%" alt="Desktiny screens: case list, home page, process designer and the phone version">
</p>

Entry of team **PSA_BN**, competing for the **People's Security Academy** (Học viện An ninh nhân dân), in the OLP Open Source Software contest 2026, brief **DX-OS Open-Core**. Three tiers as the brief asks:
**Tier 1** a headless Core (identity, API gateway, structured and unstructured data, workflow; API only);
**Tier 2** Workspace, a digital office in the H-P-D-I space; **Tier 3** pluggable `.zip` packs and plugins. Each of the
four technical principles has a one-command demo ([below](#four-technical-principles)). Latest
release: **v1.2.0** (9 Dec 2026); changes per release are in the [CHANGELOG](CHANGELOG.md).
*Desk + destiny*; the former name was DX Workspace, so code, databases and containers still use `dx_workspace` /
`dx-workspace`. The user interface is in Vietnamese only.

> From 1.0.0, Desktiny commits to a **stable API and pack format**; operationally it is still a pilot. The Compose setup in this repository is a development configuration, not a production one.
> **Submission pair: Core v1.0.1 + Expansion Pack v1.3.3.** Accepted on 5 Dec 2026 on the release files of this very pair and of the
> previous pair v1.0.0 + v1.3.2; the runs passed every step: the four
> principles, the case flow in a browser, ClamAV, attack scenarios, accessibility, self-healing, backup → restore. Record: [docs/nghiem-thu.md](docs/nghiem-thu.md) (Vietnamese); submission index:
> [docs/nop-bai.md](docs/nop-bai.md).
> Acceptance results and the steps that still need real services: [docs/acceptance.md](docs/acceptance.md).

[Problem](#problem) · [Users](#users) · [Solution](#solution) · [Features](#key-features) ·
[Architecture](#architecture) · [Business flow](#business-flow) · [Expansion packs](#expansion-packs) ·
[Four principles](#four-technical-principles) · [Technology](#technology-and-licences) · [Quick start](#quick-start) ·
[Demo](#demo) · [Installation](#installation) · [Testing](#testing) · [Limitations](#limitations) ·
[Documentation](#documentation) · [Team](#team) · [Licence](#licence)

## Problem

1. **Nobody knows whose desk a case is on.** A leave request goes out by email; three days later the requester still
   has to ask each department who is holding it.
2. **Data becomes islands.** Administration uses one program, HR a spreadsheet, the records office a paper book;
   accounts, files and processing history cannot be connected.
3. **Every new line of business is a rewrite.** Adding a one-stop intake process means paying for code changes or
   buying yet another system.
4. **Vendor lock-in.** Data sits in closed formats; changing vendor means losing history.

## Users

| Who | Needs | Desktiny provides |
|---|---|---|
| Staff | Know what to do today, submit cases quickly | *Today's work* home page; forms with conditional fields; a *Workflow* tab that shows who the case is waiting for |
| Heads of department, directors | Decide on time, see overdue work | Approve, return, reject, ask for parallel opinions; time-limited approval delegation; overdue reports, CSV export |
| Records office, one-stop desk | Store and find documents, receive applications | Versioned document store with folder sharing; Records and One-stop expansion packs |
| Administrators | Change processes without writing code | Drag-and-drop process designer with test runs on sample data; install `.zip` packs and plugins |
| Pack and plugin authors | Add a line of business without touching the Core | `desktiny-pack/1`, `desktiny-plugin/1` and `/2` formats, the `desktiny-plugin` SDK, a scoped plugin API |

## Solution

Desktiny separates a **shared headless Core** (identity, data, files, workflow, audit log) from the applications
that run on it. The Core has only an API; the Workspace application is one client of the Core like any other.
Each organisation's specific business lives in **interface packs** and **plugins**, installed as `.zip` files.

| Tier | Components | Role |
|---|---|---|
| Tier 1: headless Core (API `/core/v1/` only) | `core-api`, `core-worker`, Keycloak, Nginx gateway, PostgreSQL, RustFS | Principal/ACL, schema/record, versioned files, workflow, audit log |
| Tier 2: user-facing applications | Workspace (`workspace-api`, `workspace-worker`, Vue web) | Organisation, tasks, cases, approvals, documents, messaging, plugins, optional AI |
| Tier 2: technical admin tool | Core admin (`apps/core-admin`, `/console/`) | Only a client of the Core API, holds no Core logic |
| Tier 3: pluggable packs and plugins | Interface packs, plugin `.zip` files; plugin server ([Expansion Pack](https://github.com/Dking2007/Desktiny_expansion_pack) repo) | Each organisation's own business: an admin uploads, approves permissions, installs into Workspace without code changes |
| Optional integrations | ONLYOFFICE Docs, ClamAV | Separate services, off by default |

| H-P-D-I space of the brief | In Desktiny |
|---|---|
| H, human collaboration | Tasks, messaging, news feed, unified search |
| P, process | Cases, multi-step approval, canvas-drawn processes, delegation |
| D, data | Versioned document store, reports (partial), optional ONLYOFFICE editing |
| I, intelligence | Assistant and 20 AI features, off by default, suggestions only |

| Highlight | Concrete mechanism |
|---|---|
| A Core without a user interface | Workspace calls the Core over HTTP through `CoreClient` and never reads the Core database; the Core keeps serving other clients when Workspace is off ([`examples/core-client`](examples/core-client)) |
| Change the line of business with one `.zip` | Interface packs change wording, colours, processes, forms and assistant knowledge; plugins add pages, process steps and events ([packs.md](docs/packs.md), [plugins.md](docs/plugins.md)) |
| Processes without code | Drag-and-drop canvas, test runs on sample data, replay of each run; a case is pinned to the published process version |
| A trail that cannot be silently edited | File versions carry SHA-256; the Core audit log is a hash chain, checked with `GET /core/v1/audit-logs/verify` |
| Protection at the edge | Gateway checks the token or session before passing an API call on, rate limits, CSP `default-src 'self'`, `/internal/` returns 404; uploads are checked by type and content signature, scanned by ClamAV when enabled; personal-data warning on files |
| AI never decides | 19 features switched on one by one, all off by default; works with self-hosted AI servers (Ollama, vLLM) |
| Open source only | OSI licences, an SPDX header on every file, `reuse lint` in CI |
| Contributing back | ONLYOFFICE merged the team's document-layout plugin ([PR #730](https://github.com/ONLYOFFICE/onlyoffice.github.io/pull/730)); a Keycloak pull request awaits review ([details](#contributing-back-to-open-source)) |

## Key features

| Need | Desktiny has |
|---|---|
| Assign work and follow it to completion | Assign to people or units (people picker with accent-insensitive search, whole-department selection); subtasks, checklists; returning, flagging a blocker or changing a deadline all need a reason and are logged. Paper view (one sheet per task) or list; the home page is *Today's work*. |
| Submit and approve cases | Forms with conditional fields; approve, return, reject, parallel opinions; time-limited approval delegation; withdraw a case while nobody has decided |
| Design processes yourself | Drag-and-drop canvas: conditions, waits, notifications, task creation, webhooks, approval steps; copy/paste, undo, auto-layout; test runs on sample data |
| Manage documents | Folders, sharing inherited through folders, versions, labels, copies; view PDF, images, video in the app; open Office files in ONLYOFFICE (optional) |
| Talk, search and report | Direct, group and department channels; news feed; search works without Vietnamese accents ("bao cao" finds "Báo cáo") and returns only what the searcher may see; overdue reports, CSV export |
| AI help (optional, off by default) | Assistant answering from an admin-curated knowledge base; reads documents to pre-fill forms, summarises cases, drafts documents per Decree 30/2020, semantic search. AI only suggests; it never submits, approves or sends |
| Personal settings | Light/dark, font size, density, reduced motion, higher contrast, date and time format |

<table>
  <tr>
    <th width="50%">A staff member opens “Today's work”</th>
    <th width="50%">Cases filed as folders: number, status, deadline and who is handling it</th>
  </tr>
  <tr>
    <td><img src="docs/images/trang-chu.png" width="100%" alt="Home page listing tasks due today, cases awaiting approval and summary figures"></td>
    <td><img src="docs/images/ho-so.png" width="100%" alt="Case list as folders, each with a cover showing number, status, deadline and current handler"></td>
  </tr>
  <tr>
    <th>An administrator drags a process together and test-runs it on sample data</th>
    <th>A director sees overdue work and cases by status</th>
  </tr>
  <tr>
    <td><img src="docs/images/quy-trinh-canvas.png" width="100%" alt="Canvas process designer with approval, condition and notification steps connected"></td>
    <td><img src="docs/images/bao-cao.png" width="100%" alt="Reports page with overdue tasks and cases by status and department"></td>
  </tr>
  <tr>
    <th>A head of department assigns work to a person or a whole department and follows it</th>
    <th>The records office finds versioned documents shared by folder</th>
  </tr>
  <tr>
    <td><img src="docs/images/cong-viec.png" width="100%" alt="Tasks screen with tasks, assignees, deadlines and status"></td>
    <td><img src="docs/images/tai-lieu.png" width="100%" alt="Document store with folder tree, file list, labels and versions"></td>
  </tr>
  <tr>
    <th>The whole organisation reads announcements on the news feed</th>
    <th>Everyone signs in once through Keycloak</th>
  </tr>
  <tr>
    <td><img src="docs/images/bang-tin.png" width="100%" alt="News feed with organisation-wide posts, images and comments"></td>
    <td><img src="docs/images/dang-nhap.png" width="100%" alt="Desktiny sign-in page"></td>
  </tr>
</table>

<p align="center">
  <img src="docs/images/dt-trang-chu.png" width="180" alt="Home on a phone">
  <img src="docs/images/dt-ho-so.png" width="180" alt="Cases on a phone">
  <img src="docs/images/dt-cong-viec.png" width="180" alt="Tasks on a phone">
  <img src="docs/images/dt-dang-nhap.png" width="180" alt="Sign-in on a phone">
  <br><sub>The web app on a phone: home, cases, tasks, sign-in</sub>
</p>

<table>
  <tr>
    <th width="50%">Case detail: step-by-step progress and who is handling it</th>
    <th width="50%">The same screen in dark mode</th>
  </tr>
  <tr>
    <td><img src="docs/images/ho-so-chi-tiet.png" width="100%" alt="Case detail page in light mode with processing steps"></td>
    <td><img src="docs/images/toi-ho-so.png" width="100%" alt="Case detail page in dark mode"></td>
  </tr>
</table>

<sub>All images: synthetic sample data. Image provenance: [docs/images/README.md](docs/images/README.md). Full feature
description and scope (Vietnamese): [docs/tinh-nang.md](docs/tinh-nang.md); AI features:
[docs/ai-features.md](docs/ai-features.md).</sub>

## Architecture

<p align="center">
  <img src="docs/images/kien-truc-dong.svg" width="100%" alt="Animated three-tier architecture diagram (Vietnamese labels). Users go through the Nginx gateway (rate limits, CSP, /internal/ returns 404). The gateway routes / to Workspace web, /workspace/v1/ to workspace-api and workspace-worker, /console/ to Core admin, /office/ to optional ONLYOFFICE, /identity/ to Keycloak on the left, /core/v1/ to core-api. Tier 2 reaches Tier 1 only over HTTP /core/v1/ with an OIDC token. Tier 1 is core-api and core-worker, with optional ClamAV. Storage: PostgreSQL with three databases dx_identity, dx_workspace, dx_core; RustFS holds file bytes; Valkey is provisioned but unused. On the right is Tier 3, pluggable: interface packs and plugin .zip files an admin uploads and approves; the plugin server receives HMAC-signed events and calls back the plugin API with a scoped token; external systems only talk to the plugin server. Six numbered steps light up in turn, matching the list below">
  <br><sub>Animated diagram, labels in Vietnamese: a request travels through the gateway, the two tiers, storage and the plugin server; steps 1–6 match the list below.</sub>
</p>

<details>
<summary>Text diagram (Mermaid)</summary>

```mermaid
flowchart TB
    U["Users<br/>browser, phone"]
    GW["Nginx gateway<br/>routing, token check, rate limits, CSP<br/>/internal/ returns 404"]

    subgraph T2["Tier 2 · applications"]
        WEB["Workspace web<br/>Vue 3 + TypeScript"]
        WAPI["workspace-api + workspace-worker<br/>organisation, tasks, cases, Drive, plugins, optional AI"]
        ADM["Core admin /console/<br/>client of the Core API"]
        OO["ONLYOFFICE Docs<br/>optional, profile office"]
    end

    subgraph T1["Tier 1 · headless Core"]
        KC["Keycloak<br/>SSO, OIDC + PKCE"]
        CAPI["core-api + core-worker<br/>principal/ACL, schema/record, versioned files,<br/>workflow, hash-chained audit"]
        PG[("PostgreSQL<br/>separate DBs for Core, Workspace, Keycloak")]
        S3[("RustFS<br/>S3")]
        AV["ClamAV<br/>optional, profile security"]
    end

    subgraph T3["Tier 3 · pluggable packs and plugins"]
        PK[".zip packs<br/>interface packs, plugins<br/>admin uploads, approves permissions"]
        PL["Plugin server<br/>Expansion Pack repo"]
    end

    U --> GW
    GW -- "/" --> WEB
    GW -- "/workspace/v1/" --> WAPI
    GW -- "/console/" --> ADM
    GW -- "/core/v1/" --> CAPI
    GW -- "/identity/" --> KC
    GW -- "/office/" --> OO
    WAPI -- "HTTP + OIDC token" --> CAPI
    WAPI <-->|"JWT, save callback"| OO
    CAPI --> PG
    WAPI --> PG
    CAPI --> S3
    CAPI -. "file scan" .-> AV
    WAPI <-->|"HMAC-signed events and API"| PL
    PK -. "installs into Workspace" .-> WAPI

    classDef own fill:#1E3A5F,stroke:#0F172A,color:#FFFFFF
    class WEB,WAPI,ADM,CAPI,PK,PL own
```

</details>

Dark blue blocks are the project's own code; the others are open-source software used unchanged from official images.
Arrow colours: blue is request/response, green is a data write, brown is an event, purple is a file; dashed means
optional.

1. Every request goes through the Nginx gateway (in the dev configuration it listens only on `127.0.0.1:8080`). The
   gateway routes by prefix, rate-limits, adds CSP and returns 404 for `/internal/`.
2. Sign-in goes through Keycloak (OIDC code flow, PKCE). The browser only holds a session cookie issued by the
   backend, never a token.
3. `workspace-api` calls the Core over HTTP with an OIDC token (service client or on behalf of the user); the Core
   still checks ACLs. The three databases are separate, with no foreign keys or SQL across tiers.
4. The Core stores records in PostgreSQL and file bytes in RustFS, each version with SHA-256. When `CLAMAV_HOST` is
   set, the Core scans each file before storing it; a failed scan rejects the file.
5. `core-worker` advances workflow runs. `workspace-worker` processes the outbox: starts processes, syncs file
   permissions to the Core, delivers plugin events, webhooks and email.
6. Core admin is a static web app that calls `/core/v1/` directly like any other client. ONLYOFFICE talks only to
   `workspace-api` (JWT-signed).

### Where the data lives

<p align="center">
  <img src="docs/images/luong-du-lieu-dong.svg" width="100%" alt="Animated three-column diagram (Vietnamese labels): what the user does, which service writes, where the data lives. Sign-in: Keycloak, database dx_identity holds accounts, hashed passwords, TOTP keys. Submitting and approving cases, tasks, messages: workspace-api writes to dx_workspace (organisation, tasks, cases, snapshots, decisions, file names, shares, outbox). Workspace calls core-api over /core/v1/; dx_core holds principals, ACLs, versioned schemas and records, file versions with SHA-256, runs, human tasks and the hash-chained audit log. File bytes live in RustFS. When a file is previewed, the personal-data check result is not stored. Devices and citizens send to plugin servers, whose data lives in each plugin's own SQLite; closed cases are written by the archive plugin to a JSONL file chained with sha256">
  <br><sub>Animated diagram, labels in Vietnamese: user actions on the left, the service that writes in the middle, where each kind of data is stored on the right.</sub>
</p>

Each kind of data has exactly one owner ([docs/architecture.md](docs/architecture.md), section *Nguồn sự thật*).
Connected plugins keep their data in the plugin server's volume, not in Desktiny's databases, so back it up separately.

| Mandatory requirement of the brief | Component | Configuration, code |
|---|---|---|
| Headless Core in Tier 1, no user interface | `core-api`, `core-worker` | [`services/core-api`](services/core-api), [`contracts/core.openapi.json`](contracts/core.openapi.json) |
| Identity, SSO | Keycloak 26.8.2, realm generated by bootstrap | [`scripts/bootstrap.py`](scripts/bootstrap.py), [`infra/identity`](infra/identity) |
| API gateway | Nginx 1.30.8 | [`infra/gateway/nginx.conf`](infra/gateway/nginx.conf) |
| Structured data | Versioned schema/record, PostgreSQL | [`dx_core/models.py`](services/core-api/src/dx_core/models.py), `/core/v1/schemas`, `/core/v1/records` |
| Unstructured data | Versioned files, RustFS (S3) | [`dx_core/storage.py`](services/core-api/src/dx_core/storage.py), `/core/v1/storage/*` |
| Workflow | Graph engine, runs, human tasks | [`dx_core/workflow.py`](services/core-api/src/dx_core/workflow.py), [`packages/flowkit`](packages/flowkit) |
| At least one H-P-D-I application | Workspace | [`apps/workspace-web`](apps/workspace-web), [`services/workspace-api`](services/workspace-api) |
| Deployment | Docker Compose, pinned image versions | [`infra/compose/compose.yaml`](infra/compose/compose.yaml) |

The Core runs on its own with Workspace switched off: profile `core` plus the sample client
[`examples/core-client`](examples/core-client). Details: [docs/architecture.md](docs/architecture.md).

## Business flow

One case, from submission to decision:

<p align="center">
  <img src="docs/images/luong-ho-so-dong.svg" width="100%" alt="Animated swimlane diagram (Vietnamese labels) with four lanes: staff member, Workspace, Core, head of department; ten steps light up from left to right. 1 Staff fills in the form and attaches files. 2 The Core stores a versioned file: bytes to RustFS, SHA-256 to dx_core. 3 Staff submits. 4 Workspace pins the form, file and process snapshot in dx_workspace. 5 The worker holds the files and starts a run; the approval step is a human task in dx_core. 6 Workspace creates the approval task and notifies. 7 The head approves, returns, rejects or asks for opinions. 8 The decision is recorded in Workspace first. 9 The Core completes the human task and appends to the hash-chained audit log. 10 Staff sees the result on the Workflow tab">
  <br><sub>Animated diagram, labels in Vietnamese: who does each of the ten steps and where each step writes its data.</sub>
</p>

<details>
<summary>Text diagram (Mermaid)</summary>

```mermaid
sequenceDiagram
    autonumber
    actor NV as Staff member
    actor TP as Head of department
    participant WA as Workspace API
    participant WW as Workspace worker
    participant C as Core API + worker
    NV->>WA: Fill in the form, attach files
    WA->>C: Store versioned files
    C-->>WA: File version + SHA-256 (content checked, scanned if enabled)
    NV->>WA: Submit the case
    WA->>WA: Pin form snapshot, file versions, process version, write outbox
    WW->>C: Hold the file versions, start a workflow run
    C-->>WW: Approval step is a human task
    WW-->>TP: Create the approval task, notify
    TP->>WA: Approve / return / reject / ask for opinions
    WA->>WA: Record the decision in Workspace first
    WW->>C: Complete the human task
    C->>C: Append to the hash-chained audit log
    WA-->>NV: Result and history on the Workflow tab
```

</details>

The animated diagram numbers ten steps in time order; the list below groups them by the service that runs them.

1. **Store files** (`workspace-api` → `core-api`): the Core checks extension, content signature and decompression
   limits and scans with ClamAV when enabled; an `.exe` is rejected with `unsupported_file_type`.
2. **Submit** (`workspace-api`): the snapshot is pinned, so later draft edits never change what was submitted; the
   start job is written to the outbox in the same transaction.
3. **Start** (`workspace-worker` → `core-api`): places a hold on the submitted file versions, then creates the run;
   `core-worker` advances it to the step that needs a person.
4. **Assign the approval** (`workspace-worker`): each Core human task becomes an item in the right person's
   *Awaiting approval* list, with a notification.
5. **Decide** (`workspace-api` → `workspace-worker` → `core-api`): the decision is recorded in Workspace first, then
   the human task is completed. Users cannot call the Core to mark a case *approved* themselves.
6. **Withdraw**: only by the creator, only while the case is submitted and nobody has decided
   (`case_already_decided`); the Core run is cancelled with it.

## Expansion packs

The [Desktiny Expansion Pack](https://github.com/Dking2007/Desktiny_expansion_pack) repository holds **expansion
packs**: each has one [interface pack](docs/packs.md) and several [plugins](docs/plugins.md). Administrators install
the `.zip` files under **Admin › Interface packs** and **Admin › Plugins**; not a single line of Core code changes.

<p align="center">
  <img src="docs/images/mo-rong-dong.svg" width="100%" alt="Animated diagram: an administrator uploads a .zip, Workspace checks and previews it; a theme pack applies at once, packaged and connected plugins wait for permission approval and receive an install token and HMAC signing key once. At run time Workspace applies the pack's look, runs plugin pages in a sandboxed iframe, sends HMAC-signed events from its outbox and plugin_action steps to the plugin server; the plugin server calls back the plugin API with a scoped token; external systems such as devices and the citizen portal talk to the plugin server; Workspace calls Core over /core/v1/ and Core code is unchanged"><br>
  <sub>Labels in the diagram are in Vietnamese.</sub>
</p>

<details>
<summary>Text diagram (Mermaid)</summary>

```mermaid
flowchart TB
    QT["Administrator"]
    subgraph EP["Expansion pack: .zip files"]
        direction LR
        GP["Interface pack<br/>desktiny-pack/1<br/>wording, colours, processes,<br/>forms, assistant knowledge"]
        PD["Packaged plugin<br/>desktiny-plugin/2<br/>pages, scripts, images"]
        PK["Connected plugin<br/>desktiny-plugin/1<br/>manifest pointing to a plugin server"]
    end
    subgraph W["Workspace"]
        direction LR
        FR["Sandboxed<br/>UI frame"]
        OB["Event outbox"]
        WF["Process step<br/>plugin_action"]
        PA["Plugin API<br/>scoped token"]
    end
    C["Headless Core<br/>/core/v1/"]
    SV["Plugin server"]
    EXT["External systems<br/>time clocks, devices"]

    QT -- "upload, approve permissions" --> EP
    EP --> W
    W -- "records, files, audit" --> C
    OB -- "HMAC-signed events" --> SV
    WF -- "HMAC-signed HTTP" --> SV
    SV -- "read, write within approved scope;<br/>inbound events" --> PA
    EXT --> SV
```

</details>

1. The administrator uploads the `.zip`, previews it, then **approves permissions**: only the scopes, events and
   writable fields the plugin asks for.
2. Interface packs and packaged plugins run inside Workspace at once; plugin pages always sit in a `sandbox` frame.
3. Business events (case approved, task overdue…) go through the outbox, HMAC-signed, retried when the plugin server
   fails.
4. The plugin server calls back the plugin API with a token; the scope is always the intersection of the approved
   permissions and the token's scope, and every call is written to the plugin log.
5. A `plugin_action` process step calls the plugin server (HMAC-signed) and waits for the result to choose a branch.
6. External systems never call Desktiny directly; they go through the plugin server, which authenticates them.

| Expansion pack | For | Bundled plugins |
|---|---|---|
| **One-stop desk (commune level)** | One-stop office of a commune People's Committee: civil status, certification, mediation | Document register, Digital signature, Online intake, Deadline calculator, Document reader |
| **Business HR** | HR department: request workflows, policies for the assistant | GPS attendance, Payroll and KPI, Record-deadline reminders |
| **Records and administration** | Records office: incoming and outgoing documents, archiving | Incoming register; shares Document register, Digital signature, Deadline calculator |

These are samples: agency names are fictitious, deadlines and amounts are illustrative, and the digital signature is
simulated. **Compatibility:** the Expansion Pack needs Desktiny **0.4.0**
or later; the sensor-to-incident flow and the intake register linking dossiers need **0.5.0**.

<p align="center">
  <img src="docs/images/goi-truoc-sau.png" width="100%" alt="Numbered comparison: home, case detail and sign-in page before and after installing the commune one-stop pack, orange boxes mark each difference"><br>
  <sub>Before and after installing the “commune one-stop” pack: 8 numbered differences (agency name and logo, terms, hidden menu item, Apps section added by plugins, colour, plugin buttons and tabs on the case, Incoming register panel) plus the pack’s own sign-in page. Labels are in Vietnamese.</sub>
</p>

<table>
  <tr>
    <td width="33%"><img src="docs/images/goi-mot-cua.png" width="100%" alt="Desktiny home page with the Commune one-stop pack"><br><sub>Commune one-stop</sub></td>
    <td width="33%"><img src="docs/images/goi-nhan-su.png" width="100%" alt="Desktiny home page with the Company HR pack"><br><sub>Company HR</sub></td>
    <td width="33%"><img src="docs/images/goi-van-thu.png" width="100%" alt="Desktiny home page with the Records office pack"><br><sub>Records office</sub></td>
  </tr>
</table>

<sub>Synthetic sample data.</sub>

## Four technical principles

Each principle of the brief has a working implementation in Core and a demo command that prints every step it
checked. Run them after `make up`; `make up-ot` adds the MQTT broker, `make up-secure` adds ClamAV.

| Principle | Command | What Desktiny does | Not yet |
|---|---|---|---|
| (i) Data lifecycle, history pushed to a data lake | `make demo-lake` | Every hour `core-worker` exports audit rows, record versions and finished runs as Parquet to a separate `dx-lake` bucket, split by month and incremental; a manifest holds each file's SHA-256 and chains to the previous one. Analysis reads the lake with DuckDB, never PostgreSQL | No Iceberg/Delta tables, no distributed query engine |
| (ii) IT/OT convergence, digital twins | `make demo-ot` | Readings over MQTT (Mosquitto) or HTTP update each device's digital twin: a Core record versioned per reading. Above a limit it raises an alert, writes the audit log and opens the incident workflow | Simulated devices; no OPC UA, no time-series database |
| (iii) Lineage, provenance, data quality | `make demo-lineage` | Every export and every new device records an OpenLineage event (input datasets, job, output datasets) with row counts, nulls, and not-null/unique checks on `id`; `GET /core/v1/lineage` returns the graph | No graph page in the UI yet |
| (iv) Zero-Trust, GitOps, malware scanning at the edge, self-healing | `make demo-audit`, `make demo-clamav`, `make reconcile` | Every call checks the token and per-resource permissions; uploads pass ClamAV and are refused if they cannot be scanned; the audit log cannot be changed without detection, even if the whole chain is recomputed (its head is anchored in the lake); `scripts/reconcile.py` follows the release tag, rolls back on failure and recreates deleted containers | No mTLS between services; ClamAV is off by default (its virus database is about 300 MB) |

Full mapping to the brief (four mandatory services, seven clusters, H-P-D-I, PoF, likely jury questions), in
Vietnamese: [docs/doi-chieu-de-thi.md](docs/doi-chieu-de-thi.md).

## Technology and licences

Versions come from `THIRD_PARTY.md`, `requirements.lock`, `package-lock.json` and the image tags in
[`compose.yaml`](infra/compose/compose.yaml). The full table per tier, with where each component runs and what it is for
(in Vietnamese): [COPYRIGHT.md](COPYRIGHT.md).

| Layer | Component | Version | Licence (SPDX) | Role in Desktiny | How it is used |
|---|---|---|---|---|---|
| Identity | Keycloak | 26.8.2 | Apache-2.0 | SSO, OIDC + PKCE, TOTP | separate service |
| Identity | PyJWT · cryptography | 2.15.1 · 50.0.2 | MIT · Apache-2.0 OR BSD-3-Clause | Token checks, encryption of stored keys | pip library |
| Gateway | Nginx | 1.30.8 | BSD-2-Clause | Routing, token check, rate limits, CSP | separate service |
| Data | PostgreSQL | 17.12 | PostgreSQL | Databases for Core, Workspace, Keycloak | separate service |
| Data | RustFS | 1.0.7 | Apache-2.0 | File bytes over the S3 protocol | separate service |
| Data | Valkey | 8.1.12 | BSD-3-Clause | Provisioned for queues and cache; not used by the code yet | separate service |
| Data | SQLAlchemy · Alembic | 2.0.43 · 1.16.5 | MIT | ORM, migrations | pip library |
| Data | psycopg | 3.2.10 | LGPL-3.0-only | PostgreSQL driver | pip library, dynamically linked, unmodified |
| Data | boto3 | 1.40.44 | Apache-2.0 | Core access to S3 storage | pip library |
| Services | Python | 3.13.18 | PSF-2.0 | API runtime | base image |
| Services | FastAPI · Starlette · Uvicorn | 0.165.0 · 1.10.0 · 0.37.0 | MIT · BSD-3-Clause · BSD-3-Clause | `core-api`, `workspace-api` | pip library |
| Workflow | dx-flowkit (this project) | 0.2.0 | Apache-2.0 | Validates and runs process graphs | package in this repo |
| Workflow | jsonschema | 4.25.1 | MIT | Form data validation | pip library |
| Interface | Vue · Vue Router · Pinia | 3.5.47 · 4.5.1 · 2.3.1 | MIT | Workspace web, Core admin | npm library |
| Interface | TanStack Vue Query · Vue Flow | 5.66.11 · 1.48.2 | MIT | Cached API calls; process canvas | npm library |
| Interface | pdfjs-dist · lucide-vue-next | 4.10.38 · 0.468.0 | Apache-2.0 · ISC | PDF viewer; icons | npm library |
| Interface | Be Vietnam Pro · Source Sans 3 | 5.1.1 | OFL-1.1 | Self-hosted fonts | npm library |
| Documents | ONLYOFFICE Docs | 10.0.0.1 | AGPL-3.0-only | Office file editing | optional, off by default, separate service |
| Documents | pypdf | 6.21.4 | BSD-3-Clause | PDF text extraction | pip library |
| Security | ClamAV | 1.4.7 | GPL-2.0-only | Malware scan of uploads | optional, off by default, separate service |
| Security | dx-piivn (this project) | 0.1.0 | Apache-2.0 | Finds and masks personal data in files | package in this repo |
| Intelligence | anthropic · httpx | 2.3.0 · 0.28.1 | Apache-2.0 · BSD-3-Clause | Calls the AI service configured by the admin | pip library, features off by default |
| Extension | desktiny-plugin (this project) | 0.4.0 | Apache-2.0 | SDK and CLI to check, package and sign plugins and packs | package in this repo |
| Operations | Node.js | 22.17.1 | MIT | Frontend build | build time only |
| Tools (not shipped) | Vite · TypeScript · Vitest · Playwright · ESLint | 6.4.6 · 5.7.3 · 4.1.12 · 1.64.1 · 9.39.5 | MIT · Apache-2.0 · MIT · Apache-2.0 · MIT | Build, type checks, tests, E2E, lint | npm library |
| Tools (not shipped) | pytest · ruff | 9.2.0 · 0.13.3 | MIT | Python tests and lint | pip library |

Every component uses an OSI-approved licence; no third-party code is copied into the repository. Copyleft components
are isolated: ONLYOFFICE (AGPL-3.0) and ClamAV (GPL-2.0) run in their own containers, off by default, and talk only
over HTTP/JWT and a TCP socket; psycopg (LGPL-3.0) is used as a dynamically linked library, unmodified. Full list
(67 Python packages, 67 npm packages shipped in the product, 244 npm packages for build and test only):
[THIRD_PARTY.md](THIRD_PARTY.md), [NOTICE](NOTICE).

### Open standards

Desktiny talks to the outside world through open standards, so replacing a component with another product that speaks
the same standard is a configuration change. Why each technology was chosen: [docs/adr/](docs/adr/README.md) (Vietnamese).

| Area | Standard | Where in Desktiny |
|---|---|---|
| API | OpenAPI 3.1.0 | [`contracts/`](contracts/) (Core, Workspace, plugin); interactive docs at `/core/v1/docs` |
| Sign-in | OpenID Connect, OAuth 2.0 + PKCE, TOTP (RFC 6238) | Keycloak; a third-party client registers an OIDC client and calls `/core/v1/` |
| Forms | JSON Schema 2020-12 | Record schemas in Core, forms in interface packs |
| Processes | BPMN 2.0 (diagram export) | Process designer, "Export BPMN 2.0" button |
| Storage | S3 API, S3 Object Lock | Files and the data lake; point `S3_ENDPOINT` at another S3 service |
| Analytics data | Apache Parquet | `dx-lake` data lake, read with DuckDB |
| Data lineage | OpenLineage | `GET /core/v1/lineage`, *Lineage & quality* page |
| Devices | MQTT, Ed25519 signatures | MQTT bridge verifies each reading's signature (`make demo-ot`) |
| Administrative documents | Decree 30/2020/ND-CP formatting | ONLYOFFICE plugin `vn-document-format`, accepted by ONLYOFFICE |
| Accessibility | WCAG 2.1 A and AA | Checked with axe-core on 32 pages (light and dark) in every full run |
| Software supply chain | SPDX, REUSE 3.3, CycloneDX, Sigstore, SLSA provenance | Per-file headers; SBOM, signature and provenance attached to every Release |
| Versioning | SemVer 2.0, Keep a Changelog 1.1 | [CHANGELOG.md](CHANGELOG.md), `scripts/check_version.py` |

## Quick start

**Nothing to install:** the team runs a live instance at <https://desktiny.cloud/>; sign in with an account
issued by the team. To run it on your machine, from the repository root:

```bash
# Linux, macOS: type python3 instead of python
python scripts/bootstrap.py                    # 1. generate .env, the Keycloak realm and random passwords locally
docker compose --env-file .env -f infra/compose/compose.yaml --profile workspace up --build -d   # 2. build the stack
python scripts/seed.py --confirm-demo          # 3. sample organisation: roles, two departments, demo users
python scripts/seed_demo.py --confirm-demo     # 4. (optional) sample cases, tasks, feed posts, messages, documents
```

| System requirement | Level |
|---|---|
| Docker Engine + Compose v2 | Required |
| Python | 3.13 (bootstrap and seed use the standard library only) |
| RAM | ≥ 6 GB; with ONLYOFFICE ≥ 8 GB recommended; ClamAV needs about 1–1.5 GB more (measured per profile below) |
| Free disk | ≥ 8 GB |
| Port | `8080` (change with `--base-url` at bootstrap) |

Memory measured on 04/12/2026 on `v0.8.4` (Windows 11 + Docker Desktop, 16 GB machine, 20 cores): total container memory
once every service had been healthy for 90 seconds, averaged over 3 `docker stats` readings. Excludes the Docker VM's own
memory.

| Profile | Containers | RAM | Adds |
|---|:--:|--:|---|
| `core` (core only, no UI) | 7 | ~2.6 GB | Keycloak, gateway, Core API and worker, PostgreSQL, RustFS, Valkey |
| `workspace` (default) | 11 | ~2.9 GB | Workspace API, worker, web and Core admin |
| `workspace` + `ot` + `security` | 14 | ~4.0 GB | Mosquitto, MQTT bridge; ClamAV about 1 GB |
| `workspace` + `ot` + `security` + `office` | 15 | ~5.3 GB | ONLYOFFICE about 1.5 GB |

Keycloak alone takes 2.2–2.3 GB: it runs on the JVM and sizes its heap from the RAM the Docker VM has, so it takes less on
smaller machines. Desktiny's own services (two APIs, two workers, web) add up to under 0.6 GB.

Each account's password is in `infra/identity/generated/demo-credentials.txt` on your machine; the repository holds
no fixed passwords. Seed data is labelled synthetic data.

| Account | Role | Try |
|---|---|---|
| `staff` | Administration staff member | Create a case, submit it, check the *Workflow* tab; upload a file to the document store |
| `manager` | Head of Administration | *Awaiting approval*: approve or return; assign work to the department |
| `director` | Director | Reports page: overdue work, cases by status |
| `staff-b`, `manager-b` | Engineering department | Isolation check: unshared cases and documents stay invisible |
| `technical-admin` | Technical administrator | Core admin `/console/`, system log |
| `lanh-dao-mfa` | Deputy director | First sign-in requires setting up TOTP |

| Address (under `http://localhost:8080`) | What it is | Sign-in needed |
|---|---|---|
| `/` | Workspace web | Yes |
| `/console/` | Core admin | Yes |
| `/core/v1/docs` | Core OpenAPI | Viewing no; calling the API needs a token |
| `/identity/admin/` | Keycloak admin (account in `demo-credentials.txt`) | Yes |
| `/office/` | ONLYOFFICE, when profile `office` is on | Through Workspace |

15-minute demo script (Vietnamese): [docs/demo.md](docs/demo.md).

## Demo

Live instance: <https://desktiny.cloud/>. To run it locally: [Quick start](#quick-start); 15-minute walkthrough:
[docs/demo.md](docs/demo.md) (Vietnamese).

**Accounts:** judges use `staff` (staff member), `manager` (head of department), `director` (management, sees Reports).
Passwords come with the submission and are not in the repository. The live instance has its own passwords, different
from every development machine.

| On the live instance | Available | Not available (run on the demo machine or your own) |
|---|---|---|
| Digital office | Cases, approvals, tasks, document store, chat, news feed; synthetic data of a fictional company | Keycloak admin console (blocked from the Internet) |
| Editing | ONLYOFFICE Document Server 10.0.0.1 (DOCX, XLSX, PPTX) | |
| Expansions | *Records office* pack with the Document register, Incoming register, Signing (simulated), Deadline plugins | *Commune one-stop*, *HR*, *Operations* packs |
| Four principles | | `make demo-lake`, `demo-ot`, `demo-lineage`, `demo-audit` (profile `ot`), malware scanning (profile `security`) |
| AI assistant | On for trying out: Google Gemini (`gemini-3.1-flash-lite`), 19 features, 50 requests per person per day; what you ask is sent to Google | A self-hosted model (Ollama, vLLM). A fresh install has AI off and bundles no model |

**Why the live instance uses Gemini:** the server rented for it has only 6 CPUs, 8 GB of RAM and no GPU, not enough to run a
language model locally, so it uses the Google Gemini service for now. This is a hardware limit of the demo, not of the software: Desktiny
still supports self-hosted **Ollama** and **vLLM** servers and OpenAI-compatible gateways, as well as Claude, OpenAI and DeepSeek. Switch
the service under *Administration › AI assistant*, with no code change. An organisation that must keep its data in-house runs Ollama or
vLLM on its own server (tested for real with Ollama `gpt-oss:20b` and `bge-m3`, 31/10/2026).

<table>
  <tr>
    <th width="50%">A staff member submits a case, the head of department approves, the log records it</th>
    <th width="50%">An administrator opens a process on the canvas: zoom, pan, select a step</th>
  </tr>
  <tr>
    <td><img src="docs/media/gif-trinh-duyet.gif" width="100%" alt="Animation: create a case, submit, sign in as head of department, approve, view history"></td>
    <td><img src="docs/media/gif-thiet-ke-quy-trinh.gif" width="100%" alt="Animation: open the marital-status certificate process on the canvas, zoom in, pan and select a step to see its settings"></td>
  </tr>
  <tr>
    <th>Switch the theme pack: default Desktiny becomes one-stop, HR, records office</th>
    <th>A citizen applies online, the one-stop desk receives it</th>
  </tr>
  <tr>
    <td><img src="docs/media/gif-doi-nghiep-vu.gif" width="100%" alt="Animation: the home page in the default look, then switched to the commune one-stop, company HR and records office packs"></td>
    <td><img src="docs/media/gif-cong-dan-nop.gif" width="100%" alt="Animation: fill in the online application form, the case appears in the intake register"></td>
  </tr>
  <tr>
    <th>A device crosses a threshold; a flow opens an incident case</th>
    <th>A department head checks tasks on a phone</th>
  </tr>
  <tr>
    <td><img src="docs/media/gif-canh-bao-cam-bien.gif" width="100%" alt="Animation: a sensor reading crosses the threshold, the plugin logs an incident and a flow creates an incident case"></td>
    <td align="center"><img src="docs/media/gif-dien-thoai.gif" width="60%" alt="Animation: on a phone, open the home page, the task list, then one task"></td>
  </tr>
</table>

<sub>Synthetic sample data.</sub>

## Installation

Full guide (Ubuntu, Windows, Docker and local runs, Vietnamese): [docs/installation.md](docs/installation.md).
Building from source and installing with `make venv deps build test install PREFIX=…`: [BUILD.md](BUILD.md).

<details>
<summary>Change the port, enable ONLYOFFICE, enable ClamAV, run only the Core</summary>

- **Change the port:** run bootstrap from the start with `python scripts/bootstrap.py --base-url http://localhost:8090`.
  Bootstrap refuses to overwrite an existing configuration; do not use it to provision production.
- **ONLYOFFICE:** set `ONLYOFFICE_ENABLED=true` in `.env`, then run
  `docker compose --env-file .env -f infra/compose/compose.yaml --profile workspace --profile office up -d`.
  Wait for the Document Server to be ready, then open documents from the document store.
- **ClamAV:** set `CLAMAV_HOST=clamav` in `.env` and add `--profile security`. Once set, uploads depend on ClamAV: a
  failed scan rejects the file ([docs/security.md](docs/security.md)).
- **Core only:** `docker compose --env-file .env -f infra/compose/compose.yaml --profile core up --build -d`. Core
  **has no user interface**: the gateway serves only the API `/core/v1/` (docs at `/core/v1/docs`) and `/identity/`; `/` and
  `/console/` return 404. Try Core with [`examples/core-client`](examples/core-client): the `core-example` client uses
  namespace `equipment` and secret `CORE_EXAMPLE_CLIENT_SECRET` in `.env`. For the Core admin technical console (a separate
  client of the Core API, tier 2) add `--profile console`.

</details>

<details>
<summary>Local development</summary>

You need Python 3.13 and Node.js 22. The backends still need PostgreSQL, Keycloak and S3 for real integration.

```bash
python -m venv .venv            # then activate: .venv/Scripts/activate (Windows) or .venv/bin/activate
python -m pip install -r requirements-dev.txt
npm ci
# Each backend runs from its service directory with its own DATABASE_URL:
#   services/core-api:      python -m alembic upgrade head && python -m uvicorn dx_core.main:app --port 8001
#   services/workspace-api: python -m alembic upgrade head && python -m uvicorn dx_workspace.main:app --port 8002
npm run dev --workspace apps/workspace-web
```

</details>

<details>
<summary>Troubleshooting</summary>

| Symptom | Cause and fix |
|---|---|
| Port 8080 is taken | Delete `.env` and `infra/identity/generated/`, rerun `python scripts/bootstrap.py --base-url http://localhost:8090` |
| APIs not `healthy`, sign-in fails right after start | Keycloak is still importing the realm; wait, then read `docker compose … logs identity core-migrate workspace-migrate` |
| Seed says "Run bootstrap first" | `.env` or `demo-users.json` is missing; run bootstrap first |
| Sign-in fails after regenerating secrets | The old realm and database keep the old secrets; bootstrap does not rotate stored data |
| Postgres creates no databases on Windows | An old clone converted `init-databases.sh` to CRLF; the repository now forces LF through `.gitattributes`, so clone again |
| Upload fails with `scan_unavailable` | `CLAMAV_HOST` is set but ClamAV is not ready yet (the first signature download takes a few minutes) |
| Office editor does not save | Tell apart the browser's public URL and the container-internal URL ([docs/installation.md](docs/installation.md)) |

</details>

## Testing

| Command | Checks | Needs |
|---|---|---|
| `python -m ruff check packages services scripts tests examples infra` | Python lint | `requirements-dev.txt` |
| `python -m pytest -q` | Core, Workspace, flowkit, scripts | `requirements-dev.txt`; real PostgreSQL tests need `DX_TEST_POSTGRES_URL` |
| `npm run lint && npm run typecheck && npm run test && npm run build` | ESLint, vue-tsc, Vitest, build | `npm ci` |
| `npm run test:e2e` | Playwright E2E with sign-in | Running, seeded stack |
| `scripts/chay_that.sh` | Builds the stack and runs it for real: `make demo-*`, the case flow in a browser, ClamAV, attack scenarios (`vuot-rao.mjs`), accessibility, self-healing, backup → restore into a scratch project (CI runs it on every push) | Docker, Python 3.13, Node.js 22, Playwright Chromium |
| `scripts/thu_nang_cap.sh` | Builds the latest release from its `.tar.gz`, loads data, upgrades to the current code, then rolls back; row counts and content of 13 tables must not change, and a full dossier runs at each stage | Same as `chay_that.sh`, plus a signed-in `gh` |
| `scripts/chay_chi_core.sh` | Core alone (`--profile core`): no Workspace and no web page, while the external `examples/core-client` and 5 demos work; CI builds it from the release source archive | Docker, Python 3.13 |
| `node tests/acceptance/tiep-can.mjs` | WCAG 2.1 A/AA accessibility of 22 views: 11 main pages, case and task details, dialogs, 5 console tabs (axe-core); serious findings fail the command | Running stack, credential file; axe-core installed apart: `npm install --prefix /tmp/axe axe-core@4.14.0`, then `AXE_SOURCE=/tmp/axe/node_modules/axe-core/axe.min.js` (a measuring tool, kept out of the lockfile) |
| `make doctor` | Read-only self-check of the host, `.env` (missing keys, sample values, Secure cookie) and the running stack, with fixes | Python 3 |
| `node scripts/add_spdx_headers.mjs --check` · `reuse lint` | SPDX headers, REUSE compliance | Node.js; the `reuse` tool |
| `node scripts/gen_third_party.mjs && git diff --exit-code THIRD_PARTY.md` | `THIRD_PARTY.md` matches the lockfiles | `npm ci` |

CI ([`ci.yml`](.github/workflows/ci.yml)) runs the steps above, including E2E on a live stack and an upgrade rehearsal, on every push and pull request; [`codeql.yml`](.github/workflows/codeql.yml) runs static analysis of Python and TypeScript and [`scorecard.yml`](.github/workflows/scorecard.yml) the OpenSSF Scorecard. Every action is pinned to a commit SHA; dependabot proposes updates weekly. Test
doubles check the logic but do not replace acceptance with real PostgreSQL, SSO, Office or a clean install:
[docs/acceptance.md](docs/acceptance.md).

## Limitations

- **Pilot:** the Compose setup is a development configuration, not production; no performance or RPO/RTO commitment
  until measured. Keycloak runs in production mode (`start`) but behind an HTTP gateway and with demo accounts. The live
  instance runs this configuration behind a TLS reverse proxy: realm `dx` is set to `sslRequired: external`, the Keycloak
  admin console is blocked from the Internet, and the records-office plugins run on port 8443 as a separate origin.
- **One organisation** per deployment; no multi-tenant SaaS, no support for one person in several units.
- **No legally valid digital signature.** Approval rights and the audit log do not replace one; the Digital signature
  plugin in the One-stop pack is simulated.
- **No native mobile app**; phones use the web version.
- **Malware scanning is optional** (ClamAV, off by default); stored files are not rescanned when new signatures
  arrive. The personal-data warning is a hint, not DLP.
- **MFA** is enforced only for one demo account (`lanh-dao-mfa`); the other demo accounts have no second factor so seeding
  and e2e tests can log in. Production should enable MFA for managers and administrators ([docs/security.md](docs/security.md)).
- **IT/OT** takes readings over MQTT or HTTP from simulated devices; no OPC UA or time-series database yet. The **data lake**
  is Parquet files with manifests in object storage, read with DuckDB; no Iceberg or distributed query engine yet.
- **AI needs an external service** (Claude, OpenAI, Gemini, DeepSeek) or a self-hosted AI server (Ollama, vLLM)
  configured by the organisation. Tested with fake services and one real run against Ollama (31/10/2026); not yet
  tried with real Claude or OpenAI. Real Google Gemini runs on the live instance (since 29/11/2026).
- Messaging and notifications refresh by polling, no WebSocket yet; tasks have no Gantt or month calendar; automations
  have no loop node or OAuth2 connector.
- Open bugs and tasks: [Issues](https://github.com/Dking2007/DXOS_Desktiny/issues); plans: [ROADMAP.md](ROADMAP.md).

## Documentation

Most documents are in Vietnamese.

| Document | For |
|---|---|
| [Installation](docs/installation.md) · [Build](BUILD.md) · [Operations, backup, restore](docs/operations.md) · [Security](docs/security.md) | System administrators |
| [Features in detail](docs/tinh-nang.md) · [AI features](docs/ai-features.md) · [Demo script](docs/demo.md) | Users, reviewers |
| [Business processes, test runs, tracing](docs/process-packages.md) · [Interface packs](docs/packs.md) · [Plugins](docs/plugins.md) | Pack and plugin authors |
| [Architecture](docs/architecture.md) · [Architecture decisions (ADR)](docs/adr/README.md) · [Original design](docs/design/Thiet_ke_DX_Workspace_FastAPI_Vue3.md) · [Third-party inventory](docs/third-party-inventory.md) | Developers |
| [Contest requirements map](docs/doi-chieu-de-thi.md) · [PoF self-review](SELF_REVIEW.md) · [Acceptance](docs/acceptance.md) | Judges |
| [CHANGELOG](CHANGELOG.md) · [V3 vs V2](docs/V3_CHANGES.md) · [V2 vs V1](docs/V2_CHANGES.md) · [Roadmap](ROADMAP.md) | Everyone |

## Contributing back to open source

Status re-checked through the GitHub API on 02/12/2026. Every step, link and maintainer reply is in
[docs/contribution-log.md](docs/contribution-log.md) (Vietnamese).

| Work | Receiving project | Status |
|---|---|---|
| Plugin checking administrative document layout per Decree 30/2020/NĐ-CP ([`plugins/vn-document-format`](plugins/vn-document-format)) | ONLYOFFICE marketplace: [PR #730](https://github.com/ONLYOFFICE/onlyoffice.github.io/pull/730) | **Merged 07/11/2026** into `master` of `onlyoffice.github.io` (`sdkjs-plugins/content/vn-document-format`). The maintainers asked for `translations/langs.json`; the team added it on 02/11. Their follow-up ideas of 10/11 are done in this repository ([#56](https://github.com/Dking2007/DXOS_Desktiny/issues/56)), not yet sent as a new PR |
| Add 2 missing notes to the "Migrating to 26.7.5" section of the upgrade guide | Keycloak: PR [#54464](https://github.com/keycloak/keycloak/pull/54464), fixing issue [#53650](https://github.com/keycloak/keycloak/issues/53650) (reported by another user) | Sent 29/10/2026, awaiting maintainer review. As of 02/12 no human review yet, only an automated bot comment |
| `dx-flowkit`: validate and test-run JSON process graphs ([`packages/flowkit`](packages/flowkit)) | Standalone package split out of Desktiny | Not published outside this repository yet (not on PyPI) |
| Volume permission error when running RustFS as non-root | RustFS [#8992](https://github.com/rustfs/rustfs/issues/8992) | Reviewed, not sent: the maintainers had already fixed it |

### Pull requests in the team's two repositories

Every change goes through a PR with CI. The convention is that another member looks before merging; in a team of three
many PRs were merged by their author once CI was green, and the PR history shows who wrote and who merged. Full lists:
[Desktiny](https://github.com/Dking2007/DXOS_Desktiny/pulls?q=is%3Apr) ·
[Expansion pack](https://github.com/Dking2007/Desktiny_expansion_pack/pulls?q=is%3Apr).

| Member | Main PRs (merged unless noted) |
|---|---|
| [Mai1174](https://github.com/Mai1174) | Desktiny [#35](https://github.com/Dking2007/DXOS_Desktiny/pull/35) canvas case processes · [#37](https://github.com/Dking2007/DXOS_Desktiny/pull/37) sector packs · [#47](https://github.com/Dking2007/DXOS_Desktiny/pull/47) the four principles in Core · [#48](https://github.com/Dking2007/DXOS_Desktiny/pull/48) backup with configuration; Expansion pack [#5](https://github.com/Dking2007/Desktiny_expansion_pack/pull/5) Python SDK as a dependency |
| [Raphael-Fug](https://github.com/Raphael-Fug) | Desktiny [#36](https://github.com/Dking2007/DXOS_Desktiny/pull/36) business processes, task assistant, profiles · [#38](https://github.com/Dking2007/DXOS_Desktiny/pull/38) revert of sector packs pending agreement · [#43](https://github.com/Dking2007/DXOS_Desktiny/pull/43) logo and favicon · [#49](https://github.com/Dking2007/DXOS_Desktiny/pull/49) notification panel |
| [Dking2007](https://github.com/Dking2007) | Desktiny [#29](https://github.com/Dking2007/DXOS_Desktiny/pull/29)–[#34](https://github.com/Dking2007/DXOS_Desktiny/pull/34) build, `dx-flowkit`, AI, audit hash chain · [#39](https://github.com/Dking2007/DXOS_Desktiny/pull/39) release 0.3.0 · [#40](https://github.com/Dking2007/DXOS_Desktiny/pull/40) user experience · [#41](https://github.com/Dking2007/DXOS_Desktiny/pull/41)–[#46](https://github.com/Dking2007/DXOS_Desktiny/pull/46) presentation, diagrams, version renumbering; Expansion pack [#1](https://github.com/Dking2007/Desktiny_expansion_pack/pull/1)–[#4](https://github.com/Dking2007/Desktiny_expansion_pack/pull/4), [#6](https://github.com/Dking2007/Desktiny_expansion_pack/pull/6); reviews of #43, #47, #48, #49 and Expansion pack #5 |

## Contributing

1. Open an issue with one of the forms (bug report, proposal, trial feedback).
2. Create a branch from `main`: `feat/<issue-number>-<description>`, `fix/…` or `docs/…`.
3. Open a pull request with `Fixes #<number>` and update `CHANGELOG.md`; ask another member to
   review it.
4. Merge only when CI is green.

Details: [CONTRIBUTING.md](CONTRIBUTING.md) · [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) · [SECURITY.md](SECURITY.md) ·
[Milestones](https://github.com/Dking2007/DXOS_Desktiny/milestones) · [ROADMAP.md](ROADMAP.md).

## Team

Team **PSA_BN**, competing for the **People's Security Academy** (Học viện An ninh nhân dân). Members are listed by GitHub account; areas come from the commit history.

| GitHub | Main areas |
|---|---|
| [Dking2007](https://github.com/Dking2007) | Headless Core (hash-chained audit, malware scan, `dx-flowkit`); build, CI, releases; licence compliance; operations (backup, restore, MFA); personal-data warning; user-experience review; contributions to Keycloak and ONLYOFFICE |
| [Raphael-Fug](https://github.com/Raphael-Fug) | Workspace web and design system; business processes and 12 sample processes; assistant and AI features; personal profile, reports; packaged plugins `desktiny-plugin/2` |
| [Mai1174](https://github.com/Mai1174) | Interface packs `desktiny-pack/1`; connected plugins `desktiny-plugin/1`, plugin API v2 and SDK; canvas-drawn case processes |

### How the team works

1. **Issue first:** every piece of work has an issue, labels and a milestone on the
   [bug tracker](https://github.com/Dking2007/DXOS_Desktiny/issues).
2. **One branch** per piece of work, created from `main`.
3. **Small commits** following [Conventional Commits](https://www.conventionalcommits.org/), written in Vietnamese,
   each person under their own account ([`.mailmap`](.mailmap) merges old display names).
4. **Pull requests** with a checklist; the convention is cross review by another member.
5. **CI** runs lint, tests, build, SPDX, REUSE and `THIRD_PARTY.md` checks on every pull request.
6. **Releases** from a `vX.Y.Z` tag: [`release.yml`](.github/workflows/release.yml) packs a `.tar.gz` with
   `SHA256SUMS`; from 0.5.0 it also checks the version number against SemVer and attaches a CycloneDX SBOM.
7. **Upstream bugs** go back to the upstream project ([Contributing back](#contributing-back-to-open-source)).

## Contact

| Channel | Use for |
|---|---|
| [Issues](https://github.com/Dking2007/DXOS_Desktiny/issues) | Bugs, proposals, trial feedback |
| [Private vulnerability report](https://github.com/Dking2007/DXOS_Desktiny/security/advisories/new) | Security vulnerabilities, not public ([SECURITY.md](SECURITY.md)) |
| [Pull requests](https://github.com/Dking2007/DXOS_Desktiny/pulls) | Code and documentation |

## Licence

Code written by the project is released under the **Apache License 2.0** (SPDX: `Apache-2.0`).

- **Why Apache-2.0:** a permissive OSI licence with an explicit patent grant, compatible with every library the
  project uses (MIT/BSD/Apache/MPL/PSF/OFL; psycopg LGPL-3.0 used as a dynamically linked library, unmodified).
  Optional copyleft services (ONLYOFFICE AGPL-3.0, ClamAV GPL-2.0) run separately and are not linked into the code.
- Full texts: [LICENSE](LICENSE) and [LICENSES/](LICENSES/) following the [REUSE](https://reuse.software/) standard.
  Every code file carries an `SPDX-License-Identifier` header; files that cannot carry one are declared in
  [REUSE.toml](REUSE.toml). The code of conduct is CC-BY-4.0, as is the original Contributor Covenant. Checked with
  `reuse lint`.
- External components (ONLYOFFICE, RustFS, Keycloak…) keep their own licences: [THIRD_PARTY.md](THIRD_PARTY.md),
  [NOTICE](NOTICE). When redistributing, review artifacts, notices, source offers and trademarks for the exact release.
