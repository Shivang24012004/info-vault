# InfoVault — frontend design brief

## Product description (for design AI)

Use this section as the product brief when asking an AI to design InfoVault. It describes what the product is, who it is for, what people do in it, and what must not appear in the design. Keep the UI calm, precise, and trustworthy.

### What InfoVault is

InfoVault is a private document vault for a single organization. One organization equals one **workspace**. Inside that workspace, people keep files (PDF, Word, images), open the ones shared with them, and administrators decide exactly who can see or change each file.

It is not a public drive, not a team chat, not a generic admin console, and not an AI chatbot product. The first experience should feel like a quiet private archive: clear ownership, controlled access, and a short path from “create workspace” to “upload and open a document.”

The product is a desktop-first web app. Phone layouts are a narrower version of the same screens, not a separate mobile app.

### Problem it solves

Organizations often need a place where sensitive files live with explicit access, without forcing everyone into a sprawling shared drive. InfoVault gives one workspace a single home for documents, a clear list of people, and plain-language access grants such as “can view this document” or “can manage people.” A reader with access to one contract should see only that contract. An administrator should be able to invite a colleague and grant them the right level of access without reading technical permission strings.

### Who uses it

| Role | Goal |
| --- | --- |
| Workspace admin | Create and run the workspace, manage settings, people, access, and documents |
| People manager | Invite, edit, and remove members |
| Access manager | Grant and revoke what each person can do |
| Member with upload rights | Add, rename, replace, and remove documents they can write |
| Reader | Open documents shared with them; no upload, edit, or delete |

A workspace admin is created when the workspace is created and can do everything above. Roles are expressed through grants, not a heavy role-builder UI.

### Core concepts

- **Workspace** — the organization boundary. User-facing word is always “Workspace,” never “tenant.” Sign-in requires the workspace ID plus email and password. The same email in another workspace is a different person.
- **People** — members of the workspace. Admins add people with a temporary password. There is no self-serve signup into an existing workspace and no forgot-password flow in v1; an admin sets a new password from People.
- **Documents** — files stored in the vault. Supported types for the first design: PDF, DOCX, and images. Upload is one file at a time. The uploader becomes the owner of that document. Duplicate content in the same workspace is rejected (same file fingerprint).
- **Access** — what a person may do. Grants cover the entire workspace, managing people, managing access, all documents, or one document with “Can view” / “Can edit.” The UI must speak in those words. Raw permission URIs stay in an Advanced view only.
- **Replace file** — same document identity and same people on it; only the file bytes change. Background reading of the new file may show a quiet status on document detail (queued, reading, ready, failed). Do not invent a full version-history product in the design.

### Primary user journeys

1. **Create a workspace** — public form for display name, short workspace name, timezone, and the first administrator. After create, show setup progress, then ready or failure. The person needs the workspace ID to sign in later.
2. **Sign in** — workspace ID, email, password. Generic failure message. No social login, magic link, or forgot-password.
3. **Browse documents** — home screen after sign-in. Search by file name, filter by type, sort. Table shows only documents the signed-in person can open. Empty library is normal.
4. **Upload a document** — modal over the library: drop or browse one file, confirm name, upload. Hide storage URLs, checksums, and MIME fields from the person.
5. **Open a document** — detail with preview when possible, file details, who has access, rename / replace / remove when allowed.
6. **Manage people** — list members, add person, edit, set password, remove.
7. **Manage access** — grant plain-language access; Advanced may show the technical catalog for admins.
8. **Workspace settings** — rename display name / workspace name, timezone, copy workspace ID, delete workspace with typed confirmation.

### Information architecture

Signed-in chrome: left sidebar with InfoVault wordmark, workspace display name, nav (Documents, People, Access, Settings — hide items the person cannot use), and account control at the bottom. Main column has a serif page title and the content for that area. No notification bell, help widget, app switcher, global AI search, or billing.

Public pages (create workspace, tenant, sign in, session expired, workspace unavailable) use a centered card on a paper background with no sidebar.

### Product principles for design

- Trust over spectacle: paper surfaces, ink text, one deep-green accent, thin line icons, no gradients, glass, neon, or mascots.
- Least privilege visible: nav and actions disappear when the person cannot use them; do not tease locked features with fake paywalls.
- Plain language: Workspace, People, Access, Document, Replace file, Remove.
- Honest empty and error states: no stack traces, no fake analytics filling blank space.
- One job per screen: library lists files; detail opens a file; People manages members; Access manages grants; Settings manages the workspace.

### Near-term product direction (do not over-design yet)

The backend can store documents, extract text, and embed chunks for later retrieval. That work runs on the server. For the first design, people open and manage files; they do not browse extracted pages, vectors, embedding jobs, or a chat-with-documents experience. Reserve that future knowledge layer mentally, but do not invent screens for semantic search, AI assistants, comments, folders, tags, public share links, audit logs, billing, or notifications unless a later brief asks for them.

### Sample organization for mockups

Use a legal workspace named **Northwind Legal** (workspace name `northwind`), admin **Maya Chen**, and a small set of PDF/DOCX documents such as engagement letters, board minutes, a lease, an invoice, and an employee handbook. Dates like `2 Nov 2026`, timezone Asia/Kolkata. This keeps every screen feeling like one real product, not placeholder lorem ipsum.

### Success criteria for a design AI

A good InfoVault design set includes create-workspace, tenant, sign-in, document library (admin and reader variants), upload, document detail, people, access, settings, and denied/expired states; shares one visual system; uses the vocabulary above; and never adds charts, chatbot UI, KPI tiles, or features listed as out of scope.

---

## How to use this in Stitch

Stitch designs one screen more reliably than a whole product at once. Work in this order:

1. Paste **Style prefix** (the fenced block below) as the first message so every screen shares one visual system.
2. Paste one **Screen prompt** at a time, in the order listed. Ask Stitch to match the style of the previous screen.
3. After the desktop screens exist, paste the **Mobile prompt** and ask for the same product at 390px wide.
4. If a screen comes back with charts, a chatbot, billing, or a notification center, regenerate it. Those are not part of InfoVault.

Generate these screens:

| Order | Screen | Why it matters |
| --- | --- | --- |
| 1 | Create workspace | First-run entry |
| 2 | Tenant | Waiting, success, and failure |
| 3 | Sign in | Returning users |
| 4 | Document library | Home screen after sign-in |
| 5 | Upload document | Primary creation flow |
| 6 | Document detail | Open, rename, replace, delete, see who has access |
| 7 | People | Invite and manage members |
| 8 | Access | Grant what each person can do |
| 9 | Workspace settings | Rename the workspace and the danger zone |
| 10 | Signed-out and denied states | Session expired and no permission |

---

## Style prefix

Paste this before the first screen, and again if a later screen drifts.

```text
Design a desktop web app called InfoVault, a private document vault for one organization. Frame: 1440px wide, light theme.

Visual system:
- Feel: a quiet private archive. Precise, calm, and trustworthy. Not a startup dashboard, not a chat app, not cyberpunk.
- Colors: paper background #F6F3EE, white cards #FFFFFF, ink text #1C1917, secondary text #6F675E, hairline borders #E6E0D6, accent deep green #1F6B4A, accent hover #18573C, danger #9F2D2D, warning amber #8A5A12, success green #1F6B4A.
- Type: "Newsreader" for the InfoVault wordmark and page titles. "Inter" for all UI, tables, and forms. No playful display fonts.
- Shape: 12px card radius, 8px input and button radius, very soft shadow (0 1px 2px rgba(28,25,23,0.06)).
- Icons: thin line icons, 20px. File-type marks for PDF, DOCX, and images. No illustrations, no stock photos, no 3D, no mascots.
- Density: comfortable desktop admin UI. Tables with 48px rows, clear section headings, generous page padding of 32px.
- Buttons: primary is solid deep green with white text. Secondary is white with an ink border. Destructive is white with danger text, confirmed in a dialog.
- Do not add charts, KPI tiles, AI chat, emoji, gradients, glassmorphism, or a dark theme.
```

---

## Product

InfoVault is a private vault where one organization keeps its files and decides exactly who can see or change each file.

An organization is a **workspace**. Every person belongs to one workspace. A person only sees documents they have been granted. Uploading a file makes the uploader the owner of that file. An administrator can invite people and grant access to the whole vault, or to a single document.

The product is a desktop web app. Phone layouts are a narrower version of the same screens, not a separate app.

### What a person can do

| Person | What they came to do | What they can see in the nav |
| --- | --- | --- |
| Workspace admin | Run the organization | Documents, People, Access, Settings |
| People manager | Invite and edit members | Documents, People |
| Access manager | Decide who can open which files | Documents, Access |
| Member with upload rights | Add and update files | Documents, plus Upload |
| Reader | Open files shared with them | Documents only. No Upload, no edit, no delete |

A workspace admin is created when the workspace is created, and can do all of the above. A reader might have access to one contract and nothing else. The library must show only that contract.

### Words to use in the interface

| Say this | Do not say this |
| --- | --- |
| Workspace | Tenant, org, account |
| People | Users |
| Access | Permission URI, ACL, RBAC |
| Document | Resource, object, blob |
| Display name | Label |
| Workspace ID | Tenant UUID |
| Replace file | Re-ingest, re-embed |
| Remove | Hard delete |

Never show a raw permission string such as `/{id}/documents/{id}/*` in the main interface. The Access screen translates those into plain choices. An Advanced section may show the technical value in small monospace type for an administrator.

---

## Sample content

Use this data on every screen so the designs look like a real legal workspace, not placeholder text.

**Workspace**

- Display name: Northwind Legal
- Workspace name: northwind
- Workspace ID: `8b1f0d9a-ec85-46a2-9dc0-a5de2f2c0f4f`
- Timezone: Asia/Kolkata

**Signed-in person (admin)**

- Maya Chen, maya.chen@northwind.example

**Other people**

| Name | Email | Access summary |
| --- | --- | --- |
| Maya Chen | maya.chen@northwind.example | Workspace admin |
| Elena Rossi | elena.rossi@northwind.example | All documents, can upload |
| Jonah Patel | jonah.patel@northwind.example | 2 documents, can edit |
| Priya Shah | priya.shah@northwind.example | 1 document, view only |

**Documents**

| Name | Type | Size | Added | Who |
| --- | --- | --- | --- | --- |
| Engagement Letter — Acme.pdf | PDF | 248 KB | 2 Nov 2026 | Maya Chen, owner |
| Board Minutes — Q3 2026.docx | DOCX | 1.2 MB | 28 Oct 2026 | Elena Rossi, owner |
| Lease — 400 Market Street.pdf | PDF | 860 KB | 14 Oct 2026 | Jonah Patel can edit |
| Invoice 1044.pdf | PDF | 96 KB | 9 Oct 2026 | Priya Shah can view |
| Employee Handbook.pdf | PDF | 3.4 MB | 2 Oct 2026 | Everyone with all-documents access |

---

## App shell

Every signed-in screen uses the same chrome.

**Left sidebar, 248px, paper background, right border.**

- Top: small vault-mark icon plus the wordmark "InfoVault". Under it, the workspace display name "Northwind Legal" in secondary text.
- Nav items, with a filled green pill on the active item:
  - Documents
  - People (hidden for readers and for people who cannot manage members)
  - Access (hidden unless the person can manage access)
  - Settings (hidden unless the person is a workspace admin)
- Bottom: avatar with initials "MC", the name Maya Chen, and the email truncated. Clicking opens the account menu.

**Top bar of the main column.**

- Page title on the left, in the serif face.
- No global search in the top bar. Search lives on the document library.
- Right side is empty. The account control stays in the sidebar so the page title has room.

**Account menu**

- Name, email, and the line "Northwind Legal".
- Workspace ID in monospace with a Copy button.
- Sign out.

There is no notification bell, no help widget, and no app switcher.

---

## Screen 1 — Create workspace

Public page, no sidebar. Centered card, max width 560px, on the paper background. Small InfoVault wordmark above the card.

**Title:** Create a workspace
**Supporting line:** Set up a private vault for your organization. You will be its first administrator.

**Form, in this order:**

1. Display name — text, placeholder "Northwind Legal". Helper: "Shown throughout the app."
2. Workspace name — text, placeholder "northwind". Helper: "A short name for this workspace. Letters, numbers, and hyphens."
3. Timezone — select, default Asia/Kolkata, with a short list of common zones.
4. A quiet divider labeled "Administrator".
5. First name, last name — two columns.
6. Work email.
7. Password — with a show/hide control. Helper: "At least 8 characters." The confirm-password check is only in the browser. The server stores one password.
8. Primary button, full width: "Create workspace".

**Footer link:** "Already have a workspace? Sign in".

**Validation to show in the design:** display name and workspace name required, email looking like an email address, password at least 8 characters, and a mismatch message under the second password if you add a confirm field. Keep the confirm field. It is a frontend check only.

---

## Screen 2 — Tenant

Same centered card. Three states. Design all three as separate artboards.

**Setting up**

- Title: Setting up Northwind Legal
- A calm progress indicator, not a spinner that implies failure.
- Status line: "Creating the workspace and the administrator account."
- Workspace ID already visible in a copy row, because the person needs it to sign in.
- No button except "Copy workspace ID".

**Ready**

- Title: Northwind Legal is ready
- Body: "Sign in with the administrator email and the password you just chose."
- Workspace ID in a copy row.
- Primary button: "Continue to sign in".

**Could not finish**

- Title: Setup did not finish
- Body: a short human sentence, for example "The workspace could not be created. Nothing was saved."
- Secondary button: "Try again".
- Do not show a stack trace.

---

## Screen 3 — Sign in

Same public layout as Create workspace. Centered card, max width 440px.

**Title:** Sign in
**Supporting line:** Use the workspace ID from when the workspace was created.

**Fields:**

1. Workspace ID — monospace input. Placeholder is the sample UUID. Helper: "This identifies your organization."
2. Email.
3. Password, with show/hide.

**Primary button:** Sign in.

**Error state, inline under the button, not a toast:** "Email or password is incorrect, or this person is not in that workspace." Do not reveal which of the three was wrong.

**Footer link:** "Create a workspace".

There is no "Forgot password" link. The product has no password-reset flow. A workspace admin sets a new password from the People screen.

---

## Screen 4 — Document library

This is the home screen after sign in. Use the app shell. Nav item Documents is active.

**Header row**

- Title: Documents
- Supporting line: "Files you can open in Northwind Legal."
- Primary button on the right: "Upload". Hide this button in the reader variant.

**Toolbar under the header**

- Search input, placeholder "Search by file name", width about 320px. This filters the list the person can already see. It is not an AI search box. Do not add a sparkle icon.
- A type filter: All types, PDF, DOCX, Image.
- Sort: Newest first (default), Name.

**Table**

Columns: Name, Type, Size, Added, Access.

- Name cell: file-type icon, file name in ink, and a second line only when useful (none for the sample).
- Type: quiet text, "PDF" or "DOCX".
- Access: a short phrase — "Owner", "Can edit", "Can view", or "All documents".
- Row hover shows a light paper tint. The whole row opens the document.
- The end of the row has a kebab menu: Open, Rename, Replace file, Remove. For a reader, the menu is only Open.

**Footer of the table:** "Showing 5 documents" on the left. Simple previous/next paging on the right. Do not invent a page-size control.

**Empty state, separate artboard**

- Same header and Upload button.
- Center of the page: a thin document icon, the title "No documents yet", the line "Upload a file to keep it in this workspace.", and a secondary "Upload" button.
- Reader empty state copy is different: "No documents have been shared with you." No upload button.

**Reader variant:** same table, five rows reduced to the single row "Invoice 1044.pdf", Access "Can view", no Upload button, kebab menu contains only Open.

---

## Screen 5 — Upload document

A modal over the library, width 560px. Title "Upload a document". Close icon at the top right.

**Drop zone**

- Dashed border, paper fill, 160px tall.
- Line icon of a document with an arrow.
- "Drop a PDF, Word file, or image here"
- Secondary text button: "Browse files".
- One file at a time.

**After a file is chosen**, replace the drop zone with a selected-file row: icon, filename, size, and a Remove control. Then show:

- Document name — prefilled from the filename, editable.
- The person does not choose a storage URL, a checksum, or a MIME type. Those are handled by the app after the file is selected.

**Footer:** Cancel (secondary) and Upload (primary). Upload is disabled until a file is chosen.

**Uploading state:** the primary button reads "Uploading…" and is disabled. A thin progress line sits under the file row. Keep the modal open.

**Duplicate state:** the file row remains, and an inline error says "This file is already in the vault." The primary button returns to "Upload". Do not create a second copy.

**Success:** close the modal. The new file is the first row of the library, with Access "Owner". A small toast at the bottom left: "Engagement Letter — Acme.pdf added."

---

## Screen 6 — Document detail

App shell. A text button "Documents" with a back arrow sits above the title and returns to the library.

**Header**

- File-type icon, then the serif title "Engagement Letter — Acme.pdf".
- Meta line: PDF · 248 KB · Added 2 Nov 2026 · Owner.
- Actions on the right: "Replace file" (secondary), "Remove" (danger text button). A reader does not see these.

**Two columns, about 2/3 and 1/3.**

**Main column — file**

- A preview card. For a PDF, show a realistic first-page preview on white, with the filename in the document header area and a few lines of a legal letter (Acme engagement, dated 2 November 2026). Toolbar inside the preview: page indicator "Page 1 of 4" and an "Open file" text button.
- If the file cannot be previewed, show a large file icon, the filename, and a primary "Open file" button instead of a fake page.

**Side column — details**

Card "Details":

- Type: PDF
- Size: 248 KB
- Added: 2 Nov 2026
- Updated: 2 Nov 2026
- Checksum: first 12 characters in monospace, with Copy. Label it "File fingerprint", not "checksum", with the monospace value under it.

Card "Who has access":

- Maya Chen — Owner
- Jonah Patel — Can edit
- Priya Shah — Can view
- Text button "Manage access" visible only to an access manager or workspace admin. It opens the grant dialog in Screen 8, already focused on this document.

**Rename:** clicking the title, or a small pencil next to it, turns the title into an input with Save and Cancel. Empty name is not allowed. A reader sees a static title.

**Replace file:** same drop zone as upload, in a modal titled "Replace file". Body copy: "The new file replaces the current one. People who can open this document keep their access." After confirm, the details card shows a status row:

- Queued — "Waiting to read the new file."
- Reading — "Reading the new file."
- Ready — "The new file is saved."
- Failed — "The new file could not be read." with a "Try again" text button.

Design the Ready state as the default artboard, and one extra artboard with the Reading status.

**Remove:** a confirmation dialog. Title "Remove this document?" Body "People will no longer be able to open Engagement Letter — Acme.pdf. You can upload it again later." Buttons: Cancel, and a danger button "Remove".

---

## Screen 7 — People

App shell. Nav item People is active. A reader never sees this page. If they open it directly, use the denied state in Screen 10.

**Header:** title "People", supporting line "Members of Northwind Legal.", primary button "Add person".

**Table columns:** Name, Email, Access, Added.

- Name cell: circle with initials, then full name. Maya Chen has a small "You" chip beside the name.
- Access is the summary from the sample table, not a list of technical grants.
- Row click opens the person in a side panel.
- Kebab: Edit, Set new password, Remove. The Remove item is absent on the current admin's own row.

**Add person — side panel, 420px, not a new page.**

Title "Add person". Fields: first name, last name, email, temporary password. Helper under the password: "Share this password with them. They will use it with the workspace ID." Footer: Cancel and Add person.

**Errors inside the panel:** "A person with this email is already in the workspace."

**Edit** uses the same panel, title "Edit person", password field hidden unless "Set new password" was chosen. That version shows one new-password field.

**Remove** uses a confirmation dialog: "Remove Jonah Patel? They will lose access to every document in this workspace." Danger button: "Remove".

**Empty state:** "No other people yet. Add someone to share documents with them."

---

## Screen 8 — Access

App shell. Nav item Access is active. This screen is how an administrator grants access without seeing a permission string.

**Header:** title "Access", supporting line "Choose what each person can do in Northwind Legal."

**Two segments under the header:** People, and Advanced. People is selected by default.

### People segment

A list of the four sample people. Each row shows the name, email, and chips for their grants:

- Maya Chen — chip "Workspace admin" (this chip is not removable in the UI; it is the founding administrator).
- Elena Rossi — chip "All documents".
- Jonah Patel — chips "Lease — 400 Market Street.pdf · Can edit" and "Board Minutes — Q3 2026.docx · Can edit".
- Priya Shah — chip "Invoice 1044.pdf · Can view".

Each row has a text button "Grant access".

**Grant access dialog, 520px.**

- Person, preselected, not editable when opened from a row.
- What: a select with these exact options:
  - Entire workspace
  - Manage people
  - Manage access
  - All documents
  - One document
- When "One document" is chosen, show a document select (the five sample files) and a level select: Can view, Can edit.
- When "All documents" is chosen, level is fixed as Can edit and the level select is hidden.
- Entire workspace, Manage people, and Manage access have no level select. Short helper text under the select:
  - Entire workspace: "Can manage the workspace, its people, its access, and every document."
  - Manage people: "Can add, edit, and remove people."
  - Manage access: "Can grant and revoke access."
  - All documents: "Can open, upload, replace, and remove every document."
- Footer: Cancel and Grant access.
- If that grant already exists, inline message: "Elena Rossi already has this access."

Clicking a removable chip asks "Remove this access?" in a small confirm popover, with Cancel and Remove.

### Advanced segment

For an administrator who needs the underlying catalog. Quiet, dense, still on-brand.

Table columns: Applies to, Level, Granted to.

Sample rows, written in plain language with the technical value in a second monospace line:

- Entire workspace — Full — Maya Chen
- People — Full — Maya Chen
- All documents — Full — Elena Rossi
- Lease — 400 Market Street.pdf — Can edit — Jonah Patel
- Invoice 1044.pdf — Can view — Priya Shah

A "New grant" button opens the same Grant access dialog. Do not design a form whose primary fields are "resource type", "resource id", and "allowed actions".

---

## Screen 9 — Workspace settings

App shell. Nav item Settings is active. Only a workspace admin sees this nav item.

**Title:** Settings
**Supporting line:** Northwind Legal

**Card "Workspace", max width 640px.**

- Display name — input, value "Northwind Legal".
- Workspace name — input, value "northwind".
- Timezone — select, value Asia/Kolkata.
- Workspace ID — read-only monospace row with Copy. Helper: "People need this ID to sign in."
- Footer of the card, right aligned: Save. Disabled until something changes. After save, a small toast "Workspace updated."

**Card "Danger zone" below it, danger-tinted border, not a red filled card.**

- Title: Delete this workspace
- Body: "Removes Northwind Legal, its people, and its documents. This cannot be undone from the app."
- Button: "Delete workspace".
- Confirmation dialog requires the person to type `northwind` to enable the danger button "Delete workspace". Include a Cancel button.

---

## Screen 10 — Signed-out and denied states

Design these as full screens with the app shell where noted.

**Session expired.** Centered card on the paper background, no sidebar. Title "Your session expired." Body "Sign in again to return to Northwind Legal." Primary button "Sign in". The workspace ID can stay filled in.

**No permission.** App shell stays. Main area is a centered message: title "You do not have access to this page." Body "Ask a workspace admin if you need it." Text button "Back to documents". Use this for People, Access, and Settings when the signed-in person is a reader.

**Document unavailable.** App shell, Documents active. Title "This document is not available." Body "It may have been removed, or it was never shared with you." Text button "Back to documents".

**Workspace unavailable.** Public centered card. Title "This workspace is not available." Body "Check the workspace ID and try again." Button "Back to sign in".

---

## Mobile prompt

Paste after the desktop screens exist.

```text
Adapt InfoVault to a 390px wide phone. Same visual system: paper #F6F3EE, ink #1C1917, deep green #1F6B4A, Newsreader titles, Inter UI.

Design these screens:
1. Sign in, single column, same fields.
2. Document library. The sidebar becomes a top bar: wordmark, workspace name, and an avatar that opens a full-screen menu with Documents, People, Access, Settings, workspace ID, and Sign out. The library is a stack of cards, not a table. Each card shows file icon, name, type, size, added date, and access. Upload is a green button fixed to the bottom.
3. Document detail, stacked: title and meta, preview, details, who has access. Replace and Remove sit in a bottom action sheet.
4. Grant access dialog as a full-screen sheet.

Keep the same sample content for Northwind Legal. No charts, no chat, no new features.
```

---

## Screen prompts

Each prompt assumes the style prefix is already in the Stitch project. Paste one block at a time.

### Prompt 1 — Create workspace

```text
Design the InfoVault "Create a workspace" page at 1440px.

Public page, no sidebar. Paper background #F6F3EE. Centered white card, max width 560px. InfoVault wordmark in Newsreader above the card, with a small vault icon.

Title: Create a workspace
Line: Set up a private vault for your organization. You will be the first administrator.

Form: Display name (placeholder Northwind Legal, helper "Shown throughout the app."). Workspace name (placeholder northwind, helper "A short name. Letters, numbers, and hyphens."). Timezone select set to Asia/Kolkata. A quiet divider labeled Administrator. First name and last name side by side. Work email. Password with show/hide, helper "At least 8 characters." Confirm password.

Full-width deep green button: Create workspace.
Footer text link: Already have a workspace? Sign in.

Show the form in its empty, ready-to-type state. No charts, no hero illustration, no testimonials.
```

### Prompt 2 — Tenant

```text
Design three InfoVault artboards, same public centered card as Create workspace, 1440px.

1. Setting up. Title "Setting up Northwind Legal". Calm progress indicator. Text "Creating the workspace and the administrator account." A copy row with workspace ID 8b1f0d9a-ec85-46a2-9dc0-a5de2f2c0f4f and a Copy button.

2. Ready. Title "Northwind Legal is ready". Text "Sign in with the administrator email and the password you just chose." Same workspace ID copy row. Deep green button "Continue to sign in".

3. Could not finish. Title "Setup did not finish". Text "The workspace could not be created. Nothing was saved." Secondary button "Try again". No error code, no stack trace.
```

### Prompt 3 — Sign in

```text
Design the InfoVault sign-in page at 1440px. Public, no sidebar, paper background, centered white card max width 440px, InfoVault wordmark above it.

Title: Sign in
Line: Use the workspace ID from when the workspace was created.

Fields: Workspace ID in monospace, placeholder 8b1f0d9a-ec85-46a2-9dc0-a5de2f2c0f4f, helper "This identifies your organization." Email. Password with show/hide.

Deep green button: Sign in.
Show an inline error under the button: "Email or password is incorrect, or this person is not in that workspace."
Footer link: Create a workspace.

Do not add Forgot password, social login, or a marketing panel.
```

### Prompt 4 — Document library

```text
Design the InfoVault document library at 1440px, the home screen after sign in. Use the shared style. Left sidebar 248px, paper, right border. Wordmark InfoVault. Under it, "Northwind Legal". Nav: Documents (active, green pill), People, Access, Settings. Bottom of sidebar: initials MC in a circle, Maya Chen, maya.chen@northwind.example.

Main area: serif title Documents. Line "Files you can open in Northwind Legal." Deep green button "Upload" at the top right.

Toolbar: search input "Search by file name", a type filter set to All types, sort "Newest first".

Table with 48px rows. Columns Name, Type, Size, Added, Access. Rows:
- Engagement Letter — Acme.pdf, PDF, 248 KB, 2 Nov 2026, Owner
- Board Minutes — Q3 2026.docx, DOCX, 1.2 MB, 28 Oct 2026, Owner
- Lease — 400 Market Street.pdf, PDF, 860 KB, 14 Oct 2026, Can edit
- Invoice 1044.pdf, PDF, 96 KB, 9 Oct 2026, Can view
- Employee Handbook.pdf, PDF, 3.4 MB, 2 Oct 2026, All documents

File-type icons in the name cells. Footer: "Showing 5 documents" and previous/next paging. No charts, no storage meter, no AI search icon.
```

### Prompt 5 — Upload

```text
Design the InfoVault library from the previous screen with a 560px modal on top titled "Upload a document".

The modal shows a chosen file row: PDF icon, "Engagement Letter — Acme.pdf", "248 KB", and a Remove control. Below it, a Document name field prefilled with "Engagement Letter — Acme.pdf".

Footer: Cancel, and a deep green "Upload" button in the busy state labeled "Uploading…" with a thin progress line under the file row.

Also describe the error as visible inline, not as a second modal: "This file is already in the vault." Keep the visual focus on the uploading state. No cloud-provider logos, no URL field, no checksum field.
```

### Prompt 6 — Document detail

```text
Design the InfoVault document detail page at 1440px, same sidebar as the library, Documents still active.

Above the title, a text button "Documents" with a back arrow. Serif title "Engagement Letter — Acme.pdf" with a small pencil. Meta line: PDF · 248 KB · Added 2 Nov 2026 · Owner. Top right: secondary "Replace file" and a danger-text "Remove".

Main column, two thirds: a white preview card showing page 1 of a legal letter to Acme, dated 2 November 2026, with a small toolbar "Page 1 of 4" and "Open file".

Side column: a Details card with Type PDF, Size 248 KB, Added 2 Nov 2026, Updated 2 Nov 2026, and File fingerprint "a91c0e44b217" in monospace with Copy. Below it, a "Who has access" card: Maya Chen Owner, Jonah Patel Can edit, Priya Shah Can view, and a text button "Manage access".

Quiet, documentary, lots of paper-colored space. No comment thread, no activity feed.
```

### Prompt 7 — People

```text
Design the InfoVault People page at 1440px. Same sidebar, People nav item active.

Serif title People. Line "Members of Northwind Legal." Deep green button "Add person".

Table columns Name, Email, Access, Added. Rows with initial circles:
- Maya Chen, maya.chen@northwind.example, Workspace admin, 1 Sep 2026, with a small "You" chip
- Elena Rossi, elena.rossi@northwind.example, All documents, 3 Sep 2026
- Jonah Patel, jonah.patel@northwind.example, 2 documents, 18 Sep 2026
- Priya Shah, priya.shah@northwind.example, 1 document, view only, 2 Oct 2026

A 420px side panel is open over the right side, title "Add person", fields First name, Last name, Email, Temporary password. Helper: "Share this password with them. They will use it with the workspace ID." Footer Cancel and Add person. Panel covers the table edge, it is not a new page.
```

### Prompt 8 — Access

```text
Design the InfoVault Access page at 1440px. Same sidebar, Access nav item active.

Serif title Access. Line "Choose what each person can do in Northwind Legal." Two text segments: People (selected) and Advanced.

List of people with grant chips:
- Maya Chen — chip "Workspace admin"
- Elena Rossi — chip "All documents", text button Grant access
- Jonah Patel — chips "Lease — 400 Market Street.pdf · Can edit" and "Board Minutes — Q3 2026.docx · Can edit", text button Grant access
- Priya Shah — chip "Invoice 1044.pdf · Can view", text button Grant access

A 520px dialog is open, title "Grant access". Person field shows Jonah Patel and is not editable. Select "What" is set to "One document". Document select shows "Lease — 400 Market Street.pdf". Level select shows "Can edit". Helper under the selects is unnecessary for this combination. Footer: Cancel and a deep green "Grant access".

Do not show raw permission strings. No role matrix spreadsheet.
```

### Prompt 9 — Settings

```text
Design the InfoVault Settings page at 1440px. Same sidebar, Settings active. Only an admin sees this.

Serif title Settings. Line "Northwind Legal".

White card max width 640px titled Workspace. Fields: Display name "Northwind Legal", Workspace name "northwind", Timezone "Asia/Kolkata", and a read-only Workspace ID 8b1f0d9a-ec85-46a2-9dc0-a5de2f2c0f4f with Copy. Helper under the ID: "People need this ID to sign in." Card footer, right aligned, deep green Save button.

Below it, a second card with a danger-colored border, not a red fill. Title "Delete this workspace". Body "Removes Northwind Legal, its people, and its documents. This cannot be undone from the app." Text button in danger color: "Delete workspace".

No billing, no theme picker, no API keys.
```

### Prompt 10 — Denied and expired

```text
Design two InfoVault states at 1440px, same visual system.

1. Session expired. No sidebar. Centered white card on paper. Title "Your session expired." Body "Sign in again to return to Northwind Legal." Deep green button "Sign in".

2. No permission. Full app sidebar for Maya is replaced by a reader sidebar: only Documents is in the nav, bottom account is Priya Shah, priya.shah@northwind.example, initials PS. Main area centered message: title "You do not have access to this page." Body "Ask a workspace admin if you need it." Text button "Back to documents".

No illustration scene, no error code.
```

---

## Behaviors the designs should leave room for

These are already true in the product. The screens above cover them. They are listed here so a later design pass does not contradict the app.

- Sign-in is per workspace. The same email can exist in another workspace and is a different person.
- The library lists only documents the signed-in person can open. An empty library is a normal state, not an error.
- Uploading grants the uploader ownership of that document. Ownership is full control of that file, not of the workspace.
- Replacing a file keeps the same document and the same people on it. The app then reads the new file in the background. The status row on document detail is the only place that work appears.
- Two copies of the exact same file in one workspace are rejected.
- Removing a document, a person, a grant, or a workspace hides it from the product. The confirmation copy should sound final to the person using the app.
- People, Access, and Settings are absent from the sidebar when the person cannot use them.
- Session length is short. When the session expires, the person returns to Sign in, with the workspace ID still known to the browser.
- Dates display in the workspace timezone. The sample timezone is Asia/Kolkata. Use the format "2 Nov 2026".

## Out of scope for the first design

Do not add screens for semantic search, a chat assistant, document comments, version history, folders, tags, billing, notifications, audit logs, or public sharing links. File reading and embeddings happen on the server and have no page of their own. A person opens the file. They do not browse extracted pages or vectors.

## Important commands 
llama-server \
  -hf Qwen/Qwen3-1.7B-GGUF:Q8_0 \
  --host 127.0.0.1 \
  --port 8080 \
  -c 16384 --embedding --pooling last