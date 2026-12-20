# DEPLOY.md - ten steps, no guessing

You do not need to install anything, own a domain, or know Git. Everything below
is clicking and copy-paste. Budget 15 minutes.

You need the folder `klymb-context-war` on your computer (the one you were given,
with `app.py`, `requirements.txt`, `vercel.json`, `tests.py`, `README.md`,
`PROMPTS.md`, `DEPLOY.md` and the `api` folder inside it).

---

## Step 1 - Check the folder is complete

Open the folder. It must contain exactly this, with `api` as a subfolder:

```
klymb-context-war/
  app.py
  requirements.txt
  vercel.json
  tests.py
  README.md
  PROMPTS.md
  DEPLOY.md
  .gitignore
  api/
    index.py
    engine.py
    ui.py
    samples.py
```

If a file is missing, do not continue - the deploy will fail.

## Step 2 - Create the GitHub repository

1. Go to <https://github.com> and sign in (create a free account if you have none).
2. Top right, click **+** then **New repository**.
3. **Repository name:** `klymb-context-war`
4. Select **Public**. (Private repos are not judged.)
5. Do **not** tick "Add a README file". Leave everything else empty.
6. Click **Create repository**.

## Step 3 - Upload the files

1. On the empty repo page, click **uploading an existing file** (or **Add file**
   then **Upload files**).
2. Open your `klymb-context-war` folder, select **everything inside it**
   (`Ctrl+A` / `Cmd+A`), and drag it into the browser box. Drag the *contents*,
   not the folder itself, so the files land at the top level of the repo.
3. Wait until the list shows all 8 files plus the `api/` folder.
4. In the message box at the bottom type: `Context War engine`
5. Click **Commit changes**.

## Step 4 - Copy the commit hash

1. Click the **Commits** link (top of the file list, e.g. "1 Commit").
2. You will see something like `a1b2c3d`. That short hash is your **deployed
   commit**. Copy it - you need it in Step 9 and in the submission notes.

## Step 5 - Create the Vercel account

1. Go to <https://vercel.com/signup>
2. Click **Continue with GitHub** and approve the access prompt.
3. If it asks for a plan, choose **Hobby** (free). No card needed.

## Step 6 - Import the repo and deploy

1. On the Vercel dashboard click **Add New...** then **Project**.
2. Find `klymb-context-war` in the list and click **Import**. If you do not see it,
   click **Adjust GitHub App Permissions**, grant access to the repo, come back.
3. Do **not** change any setting. Framework Preset stays as detected, Root
   Directory stays `./`, Build Command stays empty.
4. Click **Deploy** and wait 30-90 seconds for the confetti.

## Step 7 - Get your live URL and open it

1. On the "Congratulations" screen, click **Continue to Dashboard**.
2. Under **Domains** you will see something like
   `klymb-context-war-abc123.vercel.app`. That is your **live deployed URL**.
   Copy it.
3. Open it in a new tab. You should see the dark **Context War** page with the demo
   case already loaded and a green `eligible` badge citing `D1 D3 D5`.

If the page loads, the deploy worked. This is the URL the judges will open.

## Step 8 - Test the actual endpoint

The page uses `/api/analyze`; judges call `/api/context-war`. Check it once:

1. Open your live URL with `/api/health` on the end, e.g.
   `https://your-project.vercel.app/api/health` - you should see
   `{"status":"ok","engine":"deterministic"}`.
2. Open your live URL, press `F12` (browser console), paste this one line and press
   Enter:

```js
fetch('/api/context-war',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({case_id:'demo-nexa',question:'Does Asha qualify for the Nexa drive?',documents:[{id:'D1',type:'final_policy',date:'2026-12-10',text:'Final policy for the Nexa drive: a student must have a CGPA of at least 7.0 and zero active backlogs.'},{id:'D2',type:'draft_policy',date:'2026-11-20',text:'Draft policy for the Nexa drive: minimum CGPA 7.5 and no active backlogs.'},{id:'D3',type:'official_record',date:'2026-12-12',text:"Asha's CGPA is 7.2, verified by the examination cell."},{id:'D5',type:'official_record',date:'2026-12-12',text:'Asha has no active backlogs.'}]})}).then(r=>r.json()).then(console.log)
```

You should get back `{decision: 'eligible', evidence: Array(3), case_id: 'demo-nexa'}`
with the evidence array reading `D1, D3, D5`.

## Step 9 - Fill in the two blanks in the README

The judges are asked to see the deployed commit and the live URL in the repo.

1. In your GitHub repo, click `README.md`, then the pencil (**Edit**) icon.
2. Near the top, replace `https://<your-project>.vercel.app` with your real URL.
3. Replace `<paste the short commit hash from GitHub here>` with the hash from
   Step 4.
4. Click **Commit changes** (leave the default message). Vercel redeploys by
   itself in about a minute; the URL does not change.

## Step 10 - Submit the entry

1. Open <https://www.klymb.ai/hackathons/klymb-vibe-code> and sign in.
2. Go to **Your entry** under your team (team code `PVYY6E`).
3. Fill in:
   - **Public GitHub repo:** `https://github.com/<your-username>/klymb-context-war`
   - **Live deployed URL:** your Vercel URL from Step 7
   - **AI-usage log:** it is already in the repo as `PROMPTS.md` (if there is a
     field, paste the repo link and add `/blob/main/PROMPTS.md` to it)
4. Save, then reopen the entry and confirm all three links are there and clickable.
5. Do this before **8:45 PM IST on Sunday 20 December**. The entry stays editable
   until then, so submit early and improve after.

---

## If something goes wrong

| Symptom | Fix |
|---|---|
| Vercel build fails | `requirements.txt` did not upload, or uploaded inside a subfolder. It must sit next to `app.py`. |
| The page loads but shows "waiting" forever | Open `/api/samples` on your URL. If that 404s, `app.py` is missing from the repo root. |
| `/api/context-war` returns 404 | `vercel.json` is missing. Add it at the repo root and redeploy. |
| Judges see a 500 | You are on an old deploy. Vercel dashboard -> Deployments -> the newest one should be "Ready". |
| "Deployment blocked" | You signed up on a team plan. Re-import under your personal Hobby account. |

## Optional: run it on your own laptop first

Only if you already have Python installed. In a terminal inside the folder:

```bash
pip install -r requirements.txt
python -m uvicorn app:app --port 8000
```

Open <http://127.0.0.1:8000/> and run `python tests.py` - it should print
`16 passed, 0 failed`.
