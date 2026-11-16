# InfoVault — Product Brief for UI Design

This document is a product description of **InfoVault**, written so a design AI (ASI or similar) can produce a complete frontend UI. It explains what the product is, who it serves, how it works, what people can and cannot do, what every major screen must contain, and what must never appear in the design. It is grounded in the current backend implementation: a multi-tenant FastAPI service with workspaces, authentication, people, documents, fine-grained access grants, background document processing, and vector embeddings prepared for later retrieval.

Use this brief as the single source of truth for the first version of the InfoVault web application. Prefer calm, precise, trustworthy interfaces over spectacle. The product is a private archive, not a marketing site, not a dashboard of charts, and not a chat product.

---

## 1. Product overview

InfoVault is a private document vault for one organization at a time. An organization is called a **workspace**. Inside a workspace, people store files, open the files they are allowed to see, invite colleagues, and decide exactly who can view or change each document. Isolation between workspaces is absolute: a person who belongs to Workspace A never sees Workspace B’s people, documents, or settings unless they separately sign in as a member of Workspace B.

The product solves a practical problem. Many organizations need a place for sensitive files that is more controlled than a sprawling shared drive and more intentional than forwarding attachments by email. They need a short path from “create our vault” to “upload a contract and share it with one colleague.” They need readers who can open a single invoice without seeing the rest of the archive. They need administrators who can grant access in plain language without reading technical permission strings.

InfoVault’s first interface is a **desktop-first web application**. Phone layouts are a narrower version of the same product, not a separate mobile app with different concepts. There is no native iOS or Android product in this brief. There is no public consumer marketplace. There is no freemium landing funnel inside the product itself. The experience begins with creating a workspace or signing into an existing one.

Under the hood, the backend already supports more than the first UI will expose. Documents can be uploaded through signed cloud storage URLs, recorded with a content fingerprint, granted to their uploader, listed according to each person’s grants, renamed, replaced, and soft-deleted. When a file’s content changes, a background job can download the file, extract page text, split pages into chunks, and store embeddings for future semantic search. That processing pipeline is real, but it is invisible infrastructure for the first design. People open files and manage access. They do not browse vectors, extracted pages, or embedding jobs as a product surface.

The emotional tone of InfoVault should be quiet confidence. The interface should feel like a well-run filing room: paper surfaces, clear ownership, controlled doors, and no unnecessary noise. A legal team, a finance operations group, a founder’s office, or a small professional services firm should all recognize themselves in the sample content used throughout this brief.

---

## 2. What InfoVault is not

Clarity about exclusions is as important as clarity about features, because design AIs often invent familiar SaaS patterns that do not belong here.

InfoVault is not a public cloud drive for casual file sharing with anyone on the internet. There are no public share links in the first version. It is not a team chat, comment thread, or collaborative document editor. People open documents; they do not leave sticky notes on them inside the product. It is not a generic multi-tenant admin console marketed as “platform management.” End users never see the word “tenant.” It is not an AI chatbot product. Even though the backend can embed document chunks and talk to a local language-model server, the first UI must not include a chat pane, a “ask your documents” hero, sparkle icons, or generative answer cards.

InfoVault is not an analytics product. Do not invent KPI tiles, storage meters styled as marketing charts, engagement graphs, or “documents uploaded this week” dashboards unless a later brief explicitly asks for them. It is not a billing or subscription product. There is no pricing page inside the app, no plan picker, and no invoice history. It is not a notification center product. There is no bell icon and no activity feed. It is not a folder-and-tag library in version one. Documents live in a flat, permission-filtered list with search by name and filter by type.

Avoid cyberpunk aesthetics, neon gradients, glassmorphism, dark-mode-first themes, cartoon mascots, stock photography heroes, and emoji decoration. The product’s trust depends on restraint.

---

## 3. Core concepts and vocabulary

The backend uses multi-tenant engineering language. The UI must translate that language into words ordinary people understand. Designers and design AIs should treat the left column of the following table as the only user-facing vocabulary.

| Use in the UI | Do not use in the UI | Meaning |
| --- | --- | --- |
| Workspace | Tenant, org, account, company space | The organization boundary and the isolation unit |
| Display name | Label | Human-readable workspace title, such as “Northwind Legal” |
| Workspace name | Slug (unless helping text needs it) | Short machine-friendly name such as `northwind` |
| Workspace ID | Tenant UUID | The UUID people paste when signing in |
| People | Users, members roster, principals | People who belong to the workspace |
| Document | Resource, object, blob, asset | A file stored in the vault |
| Access | Permission URI, ACL, RBAC, policy | What a person is allowed to do |
| Can view / Can edit | read / write as primary labels | Document-level access levels |
| Replace file | Re-ingest, re-embed, reprocess | Upload new bytes for the same document identity |
| Remove | Hard delete, destroy, purge | Soft-delete from the person’s point of view |
| File fingerprint | Checksum as a primary label | Content hash shown carefully on document detail |
| Setting up / Ready / Could not finish | queued / ready / failed as raw status only | Workspace provisioning states |

A **workspace** owns people, documents, access grants, and settings. Creating a workspace also creates the first administrator. That administrator receives full control of the workspace. Later people are invited into the same workspace; they do not create their own parallel organization by accident.

A **person** always belongs to exactly one workspace in a given session. Sign-in is scoped by workspace ID plus email plus password. The same email address in a different workspace is a different person with a different identity. There is no global “switch organization” switcher in version one beyond signing out and signing into another workspace ID.

A **document** is metadata plus a file stored elsewhere (currently via Cloudinary signed upload). The product records name, source type, source URI, size, and a content checksum. Active documents in one workspace cannot share the same checksum. Soft-deleted documents can be uploaded again. Uploading automatically grants the uploader ownership-level access to that document.

**Access** is expressed internally as permission URIs shaped like `/{workspace_id}/{resource_type}/{resource_id}/{actions}`. The first UI must almost never show that string. Instead it offers plain choices: entire workspace, manage people, manage access, all documents, or one document with can view or can edit. An Advanced view may reveal a technical catalog for administrators, but the primary Access experience is human language and chips.

**Soft deletion** is a backend reality. Removing a document, person, grant, workspace, or permission sets a deleted timestamp rather than erasing the row immediately. From the user’s point of view, the thing is gone. Confirmation copy should sound final. Do not design an “undo trash for 30 days” product unless a later brief adds it.

---

## 4. Who uses the product

InfoVault has one founding persona and several capability-based variants. Capabilities come from grants, not from a heavyweight role-builder UI. The design should hide navigation items and actions the signed-in person cannot use, rather than showing locked tiles or upsell gates.

### 4.1 Workspace administrator

The workspace administrator is created during workspace setup. In the sample world used for mockups, this is Maya Chen of Northwind Legal. She can manage the workspace settings, invite and remove people, grant and revoke access, upload and replace documents, and delete the workspace. Her navigation includes Documents, People, Access, and Settings. She is the primary person for first-run flows and for most administrative screens.

### 4.2 People manager

A people manager can add, edit, and remove members. They see Documents and People. They may or may not also manage access or upload files, depending on additional grants. The People screen is their main workplace. They care about temporary passwords, email uniqueness inside the workspace, and not accidentally removing themselves if the product prevents that.

### 4.3 Access manager

An access manager decides who can open which files and who can administer parts of the vault. They see Documents and Access. Their mental model is “grant plain-language access,” not “compose a URI.” They need to grant all-documents access to a trusted colleague, grant a single contract to an outside-facing teammate, and revoke access without hunting through technical lists.

### 4.4 Member with upload rights

This person lives primarily in Documents. They can upload, rename, replace, and remove documents they are allowed to write. They may not see People, Access, or Settings. After upload, they become the owner of that file and appear as such on document detail.

### 4.5 Reader

A reader opens documents shared with them. In the extreme and important case, they have access to one invoice and nothing else. The library must show only that invoice. There is no Upload button. Row menus contain only Open. Navigation shows Documents only. If they somehow reach People, Access, or Settings, they see a calm “you do not have access” state with a path back to Documents.

These personas are not five separate products. They are five visibility and action profiles over the same shell. Designing the admin shell first, then deriving the reader variant by subtraction, is the correct approach.

---

## 5. What the backend already makes possible

A design brief that invents screens the backend cannot support wastes time. A design brief that ignores real behavior produces pretty but dishonest UI. The current InfoVault backend supports the following product surfaces.

### 5.1 Workspace lifecycle

Anyone can request creation of a workspace by providing a display name, a short name, optional preferences such as timezone, and the first administrator’s email, password, first name, and last name. Creation is asynchronous. The API immediately returns a workspace ID and a provisioning status of queued. A background task then creates the workspace row, the admin user with a hashed password, the full-workspace permission, the people-management permission, and the admin’s assignments. The client can poll provisioning status until it becomes ready or failed. The UI must therefore include a setup-waiting screen, a ready screen that leads to sign-in, and a failure screen that allows retry without exposing stack traces.

Once a workspace exists, an authenticated member of that workspace can fetch it. Listing workspaces returns the caller’s own workspace rather than a global directory of every organization on the server. Updating display name, short name, and preferences requires workspace-admin permission. Deleting a workspace also requires that permission and soft-deletes the workspace.

### 5.2 Authentication and session

Sign-in requires workspace ID, email, and password. Successful sign-in returns an access token, a refresh token, a bearer token type, and an expiry timestamp. Access tokens are short-lived (default thirty minutes). Refresh tokens last longer (default seven days) and are stored hashed server-side. The client can refresh, log out by discarding the refresh token, and call a “me” endpoint to learn the current person’s id, email, names, and workspace id. Protected routes require a bearer access token and verify that the caller belongs to the workspace in the URL. Wrong credentials produce a generic unauthorized response. The UI must not reveal whether the email, password, or workspace membership was the failing part.

There is no forgot-password endpoint in the first version. Password changes for others are an administrative People action. There is no social login, magic link, SSO screen, or passkey ceremony in the current product brief.

### 5.3 People

Within a workspace, authorized callers can create people with email, optional password, first name, and last name. Emails are normalized to lowercase and validated for a basic local@domain shape. Email uniqueness is enforced among active people in that workspace. People can be listed, fetched, updated, moved between workspaces only if the service allows a destination tenant change, and soft-deleted. Creating and updating people requires a people-management grant. Listing and viewing people currently require being signed into the workspace. The UI should still treat People as an administrative area and hide it from readers.

### 5.4 Permissions catalog and assignments

The product distinguishes between **permission definitions** and **assignments to people**. Definitions describe a resource type, resource id (a concrete UUID or `*`), allowed actions, and a derived permission URI. Assignments bind a person to a permission URI. Evaluators check whether a person holds one of several acceptable URIs before allowing tenant administration, people management, permission management, document read, or document write. Wildcards matter: full workspace control is `/{workspace}/*/*/*`; all documents is `/{workspace}/documents/*/*`; a single document write is `/{workspace}/documents/{document_id}/write` or `.../*`.

When a document is created, the uploader automatically receives `/{workspace}/documents/{document_id}/*` if they do not already have it. That is how ownership appears without a separate “owner” database column.

### 5.5 Documents and upload

Authorized writers can request a signed upload URL from Cloudinary, upload the file client-side, then create a document record with name, source type, source URI, size, and checksum. Listing returns only documents the signed-in person can access through grants. Fetching a specific document requires document access. Updating metadata or replacing content requires write access. Changing the checksum queues a `document_change` job that re-downloads, re-extracts, re-chunks, and re-embeds the file. Soft-deleting removes the document from active lists.

The first UI should hide Cloudinary, checksum calculation, source URI construction, and embedding details from ordinary people. The upload modal is “choose a file and confirm the name.” Document detail may show a file fingerprint in monospace for administrators who need to recognize duplicates, and may show a quiet processing status after replace.

### 5.6 Background reading of files

Document change jobs move through statuses such as queued, processing, completed, and failed. Extraction uses OCR/markdown conversion. Each page’s text is split into four contiguous parts. Each non-empty part becomes a chunk with page number and an optional 768-dimensional embedding. This pipeline exists so InfoVault can later support retrieval. It must not produce a “chunks browser,” “embedding debugger,” or “AI readiness score” in the first UI. At most, document detail shows human status: waiting to read the new file, reading the new file, ready, or could not read.

---

## 6. Primary user journeys

Design the product around journeys, not around database tables.

### 6.1 Create a workspace

A new organization arrives at a public create-workspace page. They enter a display name, a short workspace name, a timezone preference, and the first administrator’s identity and password. They submit. The product immediately shows that setup has started and reveals the workspace ID so it can be copied. While provisioning runs, the page should feel calm rather than broken. When setup succeeds, the person continues to sign-in with the administrator email and the password they chose. When setup fails, they see a short human message and can try again. Nothing about this journey should look like a developer console.

### 6.2 Sign in

A returning person opens a public sign-in page, pastes or recalls the workspace ID, enters email and password, and continues into the document library. Failures are generic. Session expiry later returns them to a similar card that says the session expired and offers sign-in again, ideally with the workspace ID still remembered by the browser.

### 6.3 Browse and open documents

After sign-in, the home screen is the document library. It shows only documents the person can open. Search filters by file name. Type filters distinguish PDF, Word, and images. Sort defaults to newest first. Opening a row goes to document detail with preview when possible, metadata, and a list of who has access. Readers see a minimal action set. Writers see rename, replace, and remove when permitted.

### 6.4 Upload a document

From the library, a person with write rights opens an upload modal, drops or browses one file, confirms the document name, and uploads. The product obtains a signed upload URL, stores the file, creates the document record, and grants ownership to the uploader. Duplicate content is rejected with a clear inline message. Success closes the modal, places the file at the top of the library, and may show a small toast. There is no multi-file queue in the first design, no folder picker, and no “upload to path” field.

### 6.5 Replace a file

On document detail, a writer replaces the file. The document identity and the people who can access it stay the same. Only the bytes and fingerprint change. After confirmation, a quiet status appears while the backend re-reads the file. The design should communicate patience without inventing a progress theater of fake percentages unless real progress is available.

### 6.6 Manage people

An authorized person opens People, reviews the roster, adds a colleague with a temporary password, edits names or email, sets a new password when needed, and removes someone with a serious confirmation. The current administrator’s own row should not offer a casual self-removal path that strands the workspace, or if removal is technically possible, the confirmation must be extremely clear. There is no self-serve join link in version one.

### 6.7 Manage access

An access manager opens Access, sees people with chips summarizing their grants, and uses a grant dialog with plain choices. Granting “one document / can view” to Priya should feel obvious. Granting “all documents” to Elena should feel equally obvious. Revoking a chip asks for confirmation. An Advanced segment can show a denser catalog, still written mostly in plain language, with technical values secondary.

### 6.8 Manage workspace settings

A workspace administrator updates display name, short name, and timezone, copies the workspace ID for colleagues, and—if ever necessary—deletes the workspace after typing the short name as confirmation. This is the danger zone, not a playful settings carnival.

---

## 7. Information architecture and app shell

Signed-in InfoVault uses a stable shell.

The left sidebar is about 248px wide on a 1440px desktop frame. At the top sit a small vault mark and the wordmark “InfoVault,” with the workspace display name beneath in quieter text. Navigation items appear according to capability: Documents always for signed-in people who can reach the app; People only for people managers and admins; Access only for access managers and admins; Settings only for workspace admins. The active item uses a restrained filled accent treatment. At the bottom of the sidebar, the signed-in person’s avatar initials, name, and email open an account menu containing identity, workspace name, copyable workspace ID, and Sign out.

The main column carries a serif page title, a short supporting sentence when helpful, and the page content. There is no global top-bar search that pretends to be AI. Search belongs on the document library. There is no notification bell, no help chatbot, no app switcher, and no theme toggle in version one.

Public pages—create workspace, setup status, sign-in, session expired, workspace unavailable—use a centered card on a paper background with the wordmark above the card and no sidebar.

On a 390px phone, the sidebar collapses into a top bar and a full-screen menu. The document library becomes a stack of cards. Upload may become a sticky primary action. Document actions may move into a bottom sheet. Concepts do not change.

---

## 8. Screen-by-screen product requirements

### 8.1 Create workspace

Purpose: first-run acquisition of a private vault. Content: display name, workspace name, timezone, administrator first name, last name, email, password, and a confirm-password field that exists only as a browser check. Primary action: Create workspace. Secondary path: link to Sign in. Validation: required names, plausible email, password length, mismatch on confirm. Visual priority: the wordmark and the form, nothing else. Do not add testimonials, feature grids, or pricing comparisons on this page.

### 8.2 Workspace setup status

Purpose: bridge the asynchronous provisioning gap. States: setting up, ready, could not finish. Always show the workspace ID with copy once it exists. Ready continues to sign-in. Failure offers try again. Keep copy human. Never show raw exception text from the bootstrap task.

### 8.3 Sign in

Purpose: return to an existing workspace. Fields: workspace ID, email, password. Primary action: Sign in. Error: one generic inline message. No forgot-password link. Footer link to create a workspace. Monospace styling for the workspace ID field is appropriate because the value is a UUID.

### 8.4 Document library

Purpose: home after authentication. Header with title Documents, supporting line about files the person can open, and Upload when allowed. Toolbar with name search, type filter, and sort. Table or card list with name, type, size, added date, and access summary. Row actions depend on rights. Empty states differ for writers (“upload a file”) and readers (“nothing shared with you yet”). Footer paging is simple previous/next. Sample content should look like a real legal archive, not “Document 1.”

### 8.5 Upload document

Purpose: add one file. Modal over the library. Drop zone, then selected-file row, editable name, Cancel and Upload. Uploading disables the button and shows restrained progress. Duplicate content shows an inline error. Success returns to the library with the new owner row first. Hide storage provider branding, checksum fields, and MIME pickers.

### 8.6 Document detail

Purpose: open and manage one document. Back link to Documents. Title with rename for writers. Meta line with type, size, added date, and access relationship. Preview when possible; otherwise a clear Open file action. Details card with metadata and a carefully labeled file fingerprint. Who-has-access card with Manage access when permitted. Replace and Remove for writers, each with confirmation and honest consequences. After replace, show quiet processing status.

### 8.7 People

Purpose: roster administration. Table of name, email, access summary, and added date. Add-person side panel with temporary password and helper text about sharing that password with the workspace ID. Edit and set-password flows reuse the panel pattern. Remove requires confirmation that access to every document will be lost. Hide this entire area from readers.

### 8.8 Access

Purpose: grant and revoke what people can do. People segment with chips and a grant dialog. Dialog choices: entire workspace, manage people, manage access, all documents, or one document plus level. Duplicate grants produce a calm inline conflict message. Advanced segment for denser admin catalog without making resource-type forms the primary mental model.

### 8.9 Workspace settings

Purpose: rename and destroy carefully. Editable display name, workspace name, timezone; read-only copyable workspace ID; Save when dirty. Danger zone delete with typed confirmation of the short workspace name. No billing, API keys, or theme pickers.

### 8.10 Denied, expired, and unavailable states

Session expired is a public card. No permission is an in-shell message with Back to documents. Document unavailable covers missing or unshared files. Workspace unavailable covers bad or deleted workspace IDs at the edge of sign-in. These states are part of the product, not afterthoughts.

---

## 9. Sample world for all mockups

Every designed screen should use the same fictional but concrete organization so the set feels like one product.

**Workspace:** Northwind Legal  
**Workspace name:** northwind  
**Workspace ID:** `8b1f0d9a-ec85-46a2-9dc0-a5de2f2c0f4f`  
**Timezone:** Asia/Kolkata  
**Administrator:** Maya Chen, maya.chen@northwind.example  

**People**

| Name | Email | Access summary |
| --- | --- | --- |
| Maya Chen | maya.chen@northwind.example | Workspace admin |
| Elena Rossi | elena.rossi@northwind.example | All documents, can upload |
| Jonah Patel | jonah.patel@northwind.example | 2 documents, can edit |
| Priya Shah | priya.shah@northwind.example | 1 document, view only |

**Documents**

| Name | Type | Size | Added | Access story |
| --- | --- | --- | --- | --- |
| Engagement Letter — Acme.pdf | PDF | 248 KB | 2 Nov 2026 | Maya owns it |
| Board Minutes — Q3 2026.docx | DOCX | 1.2 MB | 28 Oct 2026 | Elena owns it |
| Lease — 400 Market Street.pdf | PDF | 860 KB | 14 Oct 2026 | Jonah can edit |
| Invoice 1044.pdf | PDF | 96 KB | 9 Oct 2026 | Priya can view |
| Employee Handbook.pdf | PDF | 3.4 MB | 2 Oct 2026 | Visible to all-documents holders |

Dates should appear like `2 Nov 2026`. Preview content on the engagement letter can be a short professional letter to Acme dated 2 November 2026. Do not fill empty space with lorem ipsum paragraphs that look like a magazine layout.

---

## 10. Visual direction for the design AI

InfoVault should look like a private archive on paper.

Use a light theme. Suggested tokens: paper background `#F6F3EE`, white elevated surfaces `#FFFFFF`, ink text `#1C1917`, secondary text `#6F675E`, hairline borders `#E6E0D6`, accent deep green `#1F6B4A`, accent hover `#18573C`, danger `#9F2D2D`, warning amber `#8A5A12`. Titles and the wordmark may use a readable serif such as Newsreader. Interface text, tables, and forms should use a clean sans such as Inter. Corner radii are modest: about 12px for cards and 8px for controls. Shadows are soft and rare. Icons are thin line icons at about 20px, with simple file-type marks for PDF, DOCX, and images.

Primary buttons are solid deep green with white text. Secondary buttons are white with an ink border. Destructive actions are danger-colored text or outlined controls that always pass through a confirmation dialog for irreversible-feeling operations.

Density should feel like a comfortable desktop administrative tool: roughly 48px table rows, about 32px page padding, clear section headings, and one job per screen. Motion, if any, should be short and functional: panel slide, modal fade, progress line. Do not animate for decoration.

Desktop frame target is 1440px wide. Mobile target is 390px wide after the desktop set exists. Do not start from a dark theme. Do not introduce purple SaaS gradients, cream-and-terracotta clichés, or newspaper-dense broadsheet layouts that fight the archive metaphor.

---

## 11. Interaction and content rules

Least privilege must be visible. If a person cannot upload, do not show Upload. If they cannot manage people, do not show People in the nav. If they cannot delete the workspace, do not show the danger zone. Teasing locked features with crowns or upgrade badges contradicts the product.

Errors are inline and human. Prefer “Email or password is incorrect, or this person is not in that workspace” over field-level gotchas that leak account existence. Prefer “This file is already in the vault” over raw conflict codes. Prefer “Setup did not finish” over exception class names.

Empty states are honest. An empty library for a writer invites upload. An empty library for a reader explains that nothing has been shared. An empty people roster invites the first colleague. Do not invent fake documents to avoid emptiness in marketing screenshots for this brief; use the Northwind sample set instead.

Copy should be short. Supporting sentences are one line. Dialog bodies are two or three sentences at most. Button labels are verbs: Create workspace, Sign in, Upload, Grant access, Remove, Save, Delete workspace.

Never surface raw permission URIs in primary flows. Never ask end users for source URI, checksum, embedding model, or job IDs. Never invent folders, tags, starring, comments, @mentions, public links, audit log timelines, billing, notification centers, theme studios, or AI chat as part of this version.

---

## 12. Permissions model translated for designers

Designers do not need to memorize URI syntax, but they do need to understand the grant menu.

**Entire workspace** means the person can administer the workspace, its people, its access, and every document. This is the founding administrator’s power. In the sample, Maya has it.

**Manage people** means the person can add, edit, and remove people. It does not by itself grant every document.

**Manage access** means the person can grant and revoke access. It is how an administrator delegates the Access screen.

**All documents** means the person can open, upload, replace, and remove every document in the workspace. Elena has this in the sample.

**One document — Can view** means the person can open that document and see it in the library, but cannot rename, replace, or remove it. Priya’s invoice access is this pattern.

**One document — Can edit** means the person can open and change that document, including replace and remove depending on how write is interpreted in the product rules. Jonah’s lease access is this pattern.

Ownership after upload is full control of that one document. It is not silently promoted into workspace administration. A person who uploads a handbook does not become Maya.

When the library loads, the backend returns only accessible documents. The UI should not fetch everything and then grey out forbidden rows. Absence is the permission boundary.

---

## 13. States, edge cases, and trust moments

Design AIs often draw the happy path only. InfoVault’s credibility lives in the edges.

Provisioning can be queued, ready, or failed. Sessions can expire while a person is mid-form. Refresh should be handled by the client quietly when possible; when it cannot, the person returns to sign-in. Upload can fail because of network, because of missing storage configuration, or because the file is a duplicate. Replace can leave a document in a reading state and later fail; the detail page must not look stuck forever without a recovery affordance. Removing a person removes their path into the vault from the product’s point of view. Deleting a workspace is catastrophic and must require typing the short name.

Trust moments include copying the workspace ID during setup, showing who has access on a sensitive contract, confirming remove actions, and keeping reader views free of administrative clutter. Every one of those moments should feel deliberate.

Timezone display matters. The sample workspace uses Asia/Kolkata. Present dates in a stable readable form. Do not show raw UTC timestamps to end users if the product can localize.

Password handling matters. Temporary passwords are shown only at creation or reset time in administrative flows. Sign-in uses show/hide toggles. The product never displays hashed passwords or token strings in the UI. Access tokens live in client storage according to frontend engineering decisions; the design only needs a signed-in shell and a signed-out path.

---

## 14. Suggested screen inventory for production of UI

Produce designs for the following desktop screens, in order, sharing one visual system:

1. Create workspace  
2. Setup status — setting up  
3. Setup status — ready  
4. Setup status — could not finish  
5. Sign in — default  
6. Sign in — error  
7. Document library — administrator  
8. Document library — reader with one shared file  
9. Document library — empty writer  
10. Upload modal — file selected / uploading  
11. Upload modal — duplicate error  
12. Document detail — ready, with preview and access list  
13. Document detail — reading-new-file status  
14. Document detail — remove confirmation  
15. People — roster with add-person panel open  
16. People — remove confirmation  
17. Access — people segment with grant dialog open  
18. Access — advanced segment  
19. Settings — workspace card and danger zone  
20. Settings — delete confirmation requiring typed name  
21. Session expired  
22. No permission  
23. Document unavailable  
24. Workspace unavailable  

Then adapt sign-in, document library, document detail, and grant access to a 390px mobile set without changing product meaning.

---

## 15. Future capability that must not hijack the first UI

The backend already points toward a knowledge layer. Document chunks, page numbers, embeddings, a local embedding server, and even a chat server URL exist in configuration. That future may include semantic search across the vault or answered questions grounded in documents the person can access. It is strategically important. It is not the first interface.

If the design AI is tempted to “delight” stakeholders with an AI copilot pane, refuse that temptation for this brief. The first product promise is narrower and stronger: a private vault with explicit people and explicit access. Once that promise is visually clear and operationally usable, a later brief can introduce retrieval experiences that respect the same permission boundaries. Designing chat first would hide the real product under a fashion layer and would misrepresent what users must trust today: files, people, and doors.

Likewise, do not invent version history timelines, OCR page browsers, bounding-box highlighters, or vector-index admin panels. Those are engineering or later-product concerns. Document detail’s quiet “reading the new file” status is enough acknowledgment that processing exists.

---

## 16. Success criteria for the design output

A successful UI design package for InfoVault does all of the following.

It presents InfoVault as a private organizational archive with workspace-scoped sign-in. It uses the vocabulary Workspace, People, Access, and Document consistently. It includes first-run creation, provisioning status, sign-in, library, upload, detail, people, access, settings, and denial or expiry states. It shows least-privilege variants, especially a reader who sees one document and almost no navigation. It uses the Northwind Legal sample world so screens feel continuous. It follows the paper-and-ink visual direction without charts, chat, billing, or notification chrome. It never asks end users to paste permission URIs, checksums, or storage URLs during ordinary work. It leaves room for background replace processing without turning that into an AI product. It can be implemented against the existing FastAPI backend without inventing unsupported major flows such as forgot-password, public links, or cross-workspace directory browsing.

If a generated screen could belong to an unrelated SaaS after the wordmark is removed—because it is mostly charts, onboarding carousels, or a chatbot—the design has failed the product brief. If a generated screen still feels like Northwind Legal’s quiet vault after the wordmark is removed—because ownership, access, and documents remain the visual story—the design has succeeded.

---

## 17. Closing summary for the design AI

InfoVault is the product you are designing. It is a multi-tenant private document vault presented to humans as workspaces, people, documents, and access. A workspace is created with a first administrator, provisioned asynchronously, and entered through workspace ID plus credentials. Signed-in people see only what they are granted. Uploading creates ownership of a file. Administrators invite colleagues and grant plain-language powers. Replacing a file keeps identity and access while the system quietly re-reads content for future retrieval. The interface should be desktop-first, paper-toned, serif-titled, deep-green-accented, and free of decorative SaaS noise. Design the doors, the roster, and the archive. Do not design a chatbot costume for a vault.

That is the product. Produce the UI from this description, screen by screen, with one shared visual system, until the journeys in this brief are complete.
