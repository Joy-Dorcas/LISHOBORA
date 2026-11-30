# Putting the project on GitHub

The repository is already committed locally (branch main). Choose one way.

## A. From a computer with git
    unzip lishobora.zip && cd lishobora
    git remote add origin https://github.com/YOUR_USER/lishobora-ai.git
    git push -u origin main
Create the empty repository on github.com first (no README, no licence). Sign in with the GitHub CLI (gh auth login) or a personal access token. Never share the token in a chat.
If git asks who you are: git config user.name "Your Name" and git config user.email "you@example.com", then git commit --amend --reset-author --no-edit.

## B. From the browser, no git
1. Create a new repository on github.com.
2. Unzip lishobora.zip on your device.
3. Repository page, Add file, Upload files, drag the unzipped folders and files. Include the hidden .github folder, .gitignore, .dockerignore and .env.example if your device shows them. GitHub accepts up to 100 files per browser upload, so upload in two batches (rules/data holds 10 files, data and docs several more).
4. Commit. Open the Actions tab to see the tests run.

## After upload
Add a licence you have confirmed (see NOTICE.md), turn on branch protection if the team grows, and add the reviewers as collaborators.
