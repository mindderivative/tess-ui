# 2. Version control and Forgejo

**Goal.** Put the project under git, make your own repository on the homelab Forgejo, push to it, and learn the loop you will use at the end of every
section: a branch, a pull request, a squash merge, and back to `main`.

**At the end** you have a local repository with one commit, a private repository `tess-editor` on your Forgejo with the same commit, and one pull request
that you made, merged and cleaned up. About 40 minutes. Everything is done by hand; nothing in this tutorial pushes for you.

## What you need

The project from section 1 (`app.py`, `Views/Main_View.tdl`, `notes.fish`, `NOTES.md`), `git` (`sudo pacman -S --needed git openssh`), and an account on your
Forgejo, which is a web page on your own network: <http://192.168.4.202:3000>. In this text `phil` stands for your Forgejo user name.

## Steps

### 1. Tell git who you are

Git puts a name and an e-mail address on every commit. Set them once for your user. Use the e-mail address of your Forgejo account (Settings, Account) or
the "no-reply" address that Settings, Profile shows beside **Hide email address** (it looks like `phil@noreply.192.168.4.202`), so the commits are linked to you. Also make `main` the name of the first branch, which is what Forgejo uses:

```fish
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
git config --global init.defaultBranch main
git config --global --list | grep -E "user|defaultbranch"
```

The last line prints the three values back. If you skip this, git either stops the first commit (`Author identity unknown`, `*** Please tell me who you are.`) or guesses a name and an address from your computer's name, which you will not want in your history.

### 2. Make the repository

In the project folder (the one with `app.py`; your environment is not inside it):

```fish
cd ~/Projects/pyDev/projects/tess-editor
git init -b main
git status --short
```

Git lists the files it has not seen: `?? Views/`, `?? app.py`, `?? notes.fish`, `?? NOTES.md`, `?? __pycache__/` once you have run the app (Python writes it) and, if you used `mkpy`, `?? .vscode/`. A few of those must never
be committed. A file called `.gitignore` says which. Create it with this content:

```text title=".gitignore"
--8<-- "docs/code-editor-tutorial/code/s02/gitignore"
```

- `__pycache__/` and `*.pyc` are what Python writes when it runs your code.
- `.vscode/` is the folder `mkpy` made: VS Code's settings for this machine. They name a path on your disk, so they do not belong in a repository
  other people (or you on another machine) will clone.
- `.tesserae/` is a copy of Tesserae's schema, which `tesserae schema --project` makes again whenever you want it.
- There is no `.venv/` line because your environment lives outside the project. (If you made one inside the project with the box in section 1, add `.venv/`.)

Check what git sees now:

```fish
git status --short
```

`.vscode/` is gone from the list and `.gitignore` is in it.

### 3. The first commit

A commit is a snapshot with a message. Say which files go into it (`add`), look at what will be recorded, then record it:

```fish
git add .gitignore app.py Views notes.fish NOTES.md
git status --short
git commit -m "Section 1: a first window"
git log --oneline
```

`git status --short` shows the five paths with an `A` in the first column (added, ready). `git log --oneline` shows your one commit with a short hash. Naming the
files is a habit worth keeping: `git add .` would add everything that is not ignored, including a secret you forgot about.

### 4. Create the repository on Forgejo

In the browser, open <http://192.168.4.202:3000>, sign in, and press the **+** button at the top right (its label is "Create…"), then **New repository**. Fill in the form:

- **Owner:** you (`phil`). Keep the repository under your own account: the build runner of section 8 serves only your own repositories.
- **Repository name:** `tess-editor`.
- **Make repository private:** tick the box. It is **not** ticked by default, so a repository you do not tick is public.
- **Initialize repository** (README, .gitignore, license) must stay **off**, which it is by default. Your repository already has its first commit; an initialized one
  would have a different first commit and the push below would be refused.
- **Advanced settings** (click to expand) holds the **Default branch**: it already says `main`, so there is nothing to change.
- There is no mirror to turn on or off here. This repository is yours alone.

Press **Create repository**. The next page is empty and shows two tabs, **HTTP** and **SSH**, each with the address of the repository and "Pushing an existing
repository from the command line". The SSH tab shows `ssh://forgejo@192.168.4.202:2222/phil/tess-editor.git`.

### 5. Connect the two and push

Forgejo takes either an SSH key or an access token. The SSH way is shorter in daily use: no password prompt, nothing to renew. Use the token way if you
cannot use SSH (a box below).

Make a key if you have none, show the public half, and add it in Forgejo: your picture (top right), **Profile and settings**, **Settings**, **SSH / GPG keys** in the left list, **Add key**:

```fish
ls ~/.ssh/*.pub
ssh-keygen -t ed25519 -C "tess-editor on my desktop"
cat ~/.ssh/id_ed25519.pub
```

(`ssh-keygen` asks where to save the key, answer with Enter, and for a passphrase; a passphrase is good.) Paste the line that `cat` printed, which starts with
`ssh-ed25519`, into the **Content** box, give the key a **Key name** (such as `desktop`) and press **Add key**; a banner says the key has been added.

Forgejo's own SSH server listens on **port 2222**, and the user is always **`forgejo`**, not `git`. Test the key:

```fish
ssh -T -p 2222 forgejo@192.168.4.202
```

The first time, ssh says it cannot establish the authenticity of the host `[192.168.4.202]:2222` and shows a fingerprint of an RSA key; it is your own server, so
type `yes`. You should then see a greeting like this, which names you and says the forge does not provide shell access:

```text
Hi there, phil! You've successfully authenticated with the key named desktop, but Homelab Forge does not provide shell access.
```

That is success (a second line about logging in with a password is part of the same message). Now connect the local repository to the remote one and push:

```fish
git remote add origin ssh://forgejo@192.168.4.202:2222/phil/tess-editor.git
git remote -v
git push -u origin main
```

`origin` is just the usual name for "the repository I came from". `-u` makes `main` remember it, so later a plain `git push` and `git pull` are enough.
Reload the repository page in the browser: your files and your commit are there.

??? note "The token way (HTTP)"
    In Forgejo, **Settings**, **Applications**, **Access tokens**, press **New access token**: give it a **Token name**, leave the repository access on
    **All**, set the row **repository** under "Select permissions" to **Read and write** (every other row stays "No access"), press **Generate token**, and copy
    the token at once: it is shown only once. The remote is the HTTP address, and git asks for your user name and the token as the password:

    ```fish
    git remote add origin http://192.168.4.202:3000/phil/tess-editor.git
    git push -u origin main
    ```

    To not type the token every time, let git keep it: `git config --global credential.helper store` writes it in plain text to `~/.git-credentials`, so use
    that only on a machine only you use; SSH keys avoid the question. A wrong or expired token ends with `remote: Credentials are incorrect or have expired.`
    and `fatal: Authentication failed for 'http://192.168.4.202:3000/phil/tess-editor.git/'`.

### 6. The loop: a branch, a pull request, a squash merge

You will use this loop at the end of every section. The first run changes something small. Make a branch (never work on `main` directly), change a file,
commit, push the branch:

```fish
git switch -c notes-section-2
fish notes.fish 2 "git and Forgejo worked as described"
git add NOTES.md
git commit -m "Notes for section 2"
git push -u origin notes-section-2
```

The push may print a link that starts the pull request (`remote: Create a new pull request for 'notes-section-2':`); it does not always. Open the repository
page in the browser instead: a banner says "You pushed on branch notes-section-2" with a **New pull request** button. It opens a page that compares `main`
with your branch (check: merge into `phil:main`, pull from `phil:notes-section-2`) with a second **New pull request** button, which opens the form: the title is
the subject of your commit and there is a description box. Press **Create pull request**.

On the pull request page, read **Files changed** (your one line in `NOTES.md`). The merge box at the bottom has a button **Create merge commit** with a small
arrow: the arrow lists the ways to merge:

- **Create merge commit** keeps every commit of the branch and adds one more to join it. The history shows each small step.
- **Rebase then fast-forward**, **Rebase then create merge commit** and **Fast-forward only** rewrite or line up the branch's commits on `main`.
- **Create squash commit** joins all commits of the branch into one commit on `main`. The history shows one commit per pull request.

Use **Create squash commit** for this tutorial: one section, one commit on `main`. Choose it in the list (the main button then reads the same) and press it. A small form
opens with the commit title already filled in (your pull request's title with its number in brackets after a hash sign), a message box and a box
**Delete branch "notes-section-2"**. That box is **not** ticked by default: tick it (the branch has done its job) and press **Create squash commit** again. The page says
"Pull request successfully merged and closed". Had you left the box off, the page would offer a **Delete branch** button.

### 7. Back to `main`

The merge happened on Forgejo; your computer does not know yet. Go back to `main`, pull (with `--prune`, which also forgets your copy of the branch that
Forgejo deleted), and remove the branch you made:

```fish
git switch main
git pull --prune
git log --oneline
git branch -d notes-section-2
```

`git log --oneline` shows the squashed commit on top. The last command is refused:

```text
error: the branch 'notes-section-2' is not fully merged
```

That is not a problem. A squash does not carry the branch's commits into `main`, so git cannot see that their content is there. Force it, once you
have looked at the log and seen your change in `main`:

```fish
git branch -D notes-section-2
git branch -a
```

`-D` deletes the local branch. `git branch -a` shows `main` and `remotes/origin/main` (and perhaps an `origin/HEAD` line), and no `notes-section-2`.

If you left **Delete branch "notes-section-2"** unticked in step 6, the branch is still on Forgejo, and then `git branch -d` does not refuse: it deletes the local branch
and warns `warning: deleting branch 'notes-section-2' that has been merged to 'refs/remotes/origin/notes-section-2', but not yet merged to HEAD`. That is the same
situation said differently. `git branch -a` then still lists `remotes/origin/notes-section-2` until you delete the branch on Forgejo (the **Delete branch** button
on the closed pull request) and run `git fetch --prune`.

## The three most likely mistakes

1. **`Permission denied (publickey).`** followed by `fatal: Could not read from remote repository.` Forgejo does not know the key (add `~/.ssh/id_ed25519.pub` under
   Settings, SSH / GPG keys), or you wrote the address with `git@`. The scp-style `git@192.168.4.202:phil/tess-editor.git` does not even reach Forgejo: it goes to
   port 22, your server's own SSH, which fails too. Use exactly `ssh://forgejo@192.168.4.202:2222/phil/tess-editor.git`: user `forgejo`, port 2222.
2. **`! [rejected] main -> main (fetch first)`** with the hint `Updates were rejected because the remote contains work that you do not have locally`. The repository on
   Forgejo was created with a README, a license or a `.gitignore`, so it already has a commit yours does not. A plain `git pull` then stops with `You have divergent
   branches and need to specify how to reconcile them`, and after `git pull --no-rebase` with `fatal: refusing to merge unrelated histories`. The simplest cure while
   the repository has nothing you want to keep: delete it in the browser (the repository's Settings, Danger Zone) and create it again with **Initialize repository** off.
3. **`error: remote origin already exists.`** You ran `git remote add` twice. Look with `git remote -v` and correct the address with
   `git remote set-url origin <the address>`.

Also: `Author identity unknown` means step 1 was skipped, and `error: the branch ... is not fully merged` after a squash is expected (step 7).

## Check yourself

- `git log --oneline` on `main` shows your first commit and the squashed one, and `git status` says `nothing to commit, working tree clean`.
- The repository page on Forgejo shows the same two commits (the second has your pull request's number in its title), and `.vscode/` is not among its files.
- You can say, in one sentence each, what a commit, a branch, a remote and a pull request are, and why you used **Squash and merge**.

## Checkpoint

This section's own commit is the notes line you just merged. From the next section on, this is what every section ends with:

1. `git switch -c section-N` (a branch for the section), then do the work.
2. `git add` the files you changed, by name, and `git commit -m "Section N: <what you built>"`.
3. `git push -u origin section-N`, open a pull request, read **Files changed**, **Squash and merge**, delete the branch.
4. `git switch main`, `git pull`, `git branch -D section-N`.

## What is next

Section 3 gives the app a window title, a menu bar and a toolbar, and ends with the first Checkpoint of the loop above.
