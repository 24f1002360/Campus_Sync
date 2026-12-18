# CampusSync — GitHub setup, commits and integration guide

Read PROJECT_SPEC.md and TECHNICAL_CONTRACT.md first. All commands run from the local repository root unless specified. Replace angle-bracket placeholders; do not paste them literally. This is one existing team repo, not three repos. A GitHub feature branch isolates work, but changes only become shared after merging.

## 1. Team lead first: initial setup (once)

1. Open your existing repo on GitHub. Verify repository owner/name and default branch (use main in these instructions; if different, substitute it consistently or agree to rename it). In Settings → Collaborators/access, invite both teammates using their GitHub usernames; have them accept. If your repo plan supports it, protect main with PR review and no direct force pushes.
2. Before copying, clone and inspect your real repo (or use your current clone):
   ```bash
   git clone <YOUR_REPOSITORY_HTTPS_URL>
   cd <YOUR_REPOSITORY_FOLDER>
   git status
   git remote -v
   git branch --show-current
   git pull --ff-only origin main
   ```
3. Extract the starter zip. Copy **contents of CampusSync_Starter_Pack/** into the repo root (not as a nested project). Compare any existing README/app/requirements/.gitignore before replacing; preserve pre-existing important work, do not overwrite blindly. Do not copy another .git folder.
4. Review scope and implementation conventions with all 3 members; confirm choices marked in contract and name role owners. Commit provided docs, scaffold, package markers, data/.gitkeep and tests/__init__.py. **Do not create empty implementation files** for Members 1–3; each creates their own.
   ```bash
   git switch -c chore/project-baseline
   git add README.md requirements.txt .gitignore app.py docs/ campussync/ data/.gitkeep tests/__init__.py
   git diff --cached --stat
   git diff --cached
   git commit -m "chore: freeze CampusSync v1.0 scope and project scaffold"
   git push -u origin chore/project-baseline
   ```
   On GitHub, open PR base main ← compare chore/project-baseline; review, then merge. First commit directly to main is acceptable only if the repository has no commits and no branch exists; otherwise use PR. If initial repo is empty, copy starter, run `git add ...`, commit, ensure branch is main and `git push -u origin main` first.
5. Create three GitHub issues titled:
   - [M1] Student experience — S01–S06
   - [M2] Matching engine and shared service — M01–M04
   - [M3] Restaurant and operations — R01–R05
   Link the guides, assign respective teammate, identify branch and test matrix. Record agreed technical defaults in a baseline PR or issue. No extra implementation before scope confirmed.
6. Send teammates the repository URL and baseline commit/PR; ask them to clone only after baseline merged. Lead owns shared root files, integration test and final demo.

## 2. Each member: local environment

```bash
git clone <YOUR_REPOSITORY_HTTPS_URL>
cd <YOUR_REPOSITORY_FOLDER>
git status
git switch main
git pull --ff-only origin main
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Windows PowerShell: `py -3.11 -m venv .venv`, then `.venv\Scripts\Activate.ps1`. Verify `python --version` and `git --version`. If activation is restricted, use `.venv\Scripts\python.exe -m pip install -r requirements.txt` and the same interpreter for test/run commands. Use your configured GitHub credential helper, SSH or authenticated HTTPS; never paste access tokens into committed source. Configure name/email locally if Git needs them:

```bash
git config user.name "Your Name"
git config user.email "your-github-commit-email@example.com"
```

## 3. Create only your branch

| Owner | Feature branch | Assigned directories |
|---|---|---|
| Member 1 | feat/student-experience | campussync/student + tests/test_student.py |
| Member 2 | feat/matching-engine | campussync/core + tests/test_core_*.py |
| Member 3 | feat/restaurant-operations | campussync/operations + tests/test_operations.py |

Example for Member 1 (others replace branch name):
```bash
git switch main
git pull --ff-only origin main
git switch -c feat/student-experience
git push -u origin feat/student-experience
```

Member 2: first use a separate quick `chore/core-contract` branch from main to implement models, config, initial service signatures and seed/schema skeleton. Open a small PR into main clearly marked **contract scaffolding**, with unimplemented methods explicit (raise NotImplementedError, no fake behavior); after review/merge create `feat/matching-engine` from latest main. Members 1/3 may start UI structure in parallel from baseline; sync main immediately after contract PR merges. Do not mistake contract stubs for completed service.

## 4. Daily workflow and commits

Before work, check branch and changes:
```bash
git status
git fetch origin
git merge origin/main
```
If working tree is dirty, commit your logical chunk first or stash deliberately and reapply. Never merge with unreviewed local edits in another member's files. Work only on your owned paths.

After finishing a logical milestone:
```bash
git status
git diff
git add campussync/student/cart.py tests/test_student.py
git diff --cached
git commit -m "feat(student): add independent cart and quantity validation"
git push
```
Use member-specific paths, not `git add .` unless you have inspected all changes. Use `git diff --cached --stat` before commit. Run the tests relevant to the commit, and report known failures/unfinished tests in PR.

### Commit style and suggested milestones

- feat(student): implement campus and pickup selection
- feat(student): add restaurant discovery and cart
- feat(student): wire checkout and matching countdown
- feat(student): show fee comparison and wallet tracking
- test(student): verify student workflows
- feat(core): initialize shared SQLite schema and catalog
- feat(core): implement idempotent placement and matching
- feat(core): calculate fees and batch cancellation
- feat(core): enforce operations and collection lifecycle
- test(core): cover timing boundaries and concurrency
- feat(ops): add restaurant scoped dashboard
- feat(ops): render batch membership and prep progress
- feat(ops): wire ready dispatch and collection controls
- test(ops): validate restaurant action enablement
- test(integration): verify full CampusSync lifecycle

Use fix(scope): ... for bugs; docs(scope): ... for documentation. Commit by milestone, not every keystroke or one enormous final upload.

## 5. Pull requests and review

Push branch, open Pull Request on GitHub from your feature branch → main. Draft early if still implementing. Use this body:

```text
## What
- Requirement IDs:
- Files changed:
## Tests
- Commands:
- Scenarios passed:
- Manual screenshots/notes:
## Integration
- Uses agreed contract/signatures:
- Any unresolved issue or required dependency:
## Checklist
- [ ] Only owned paths (shared changes separately approved)
- [ ] No secrets, database, .venv or personal data
- [ ] Scope unchanged, no unapproved dependency
- [ ] Tests pass or failures explicitly documented
- [ ] Reviewed by affected teammate and lead
Closes #<issue_number>
```

Lead reviews ownership, contract, tests and scope; affected members verify shared interfaces. Do not have all three independently push main. Lead merges when Ready for Review, after approving. Use squash-merge or ordinary merge consistently; never force-push main. Delete merged feature branch through GitHub only after approval (not needed immediately).

### Merge order

| Step | Gate |
|---|---|
| 0 | Lead merges baseline PR and confirms conventions. |
| 1 | M2 merges small contract scaffold PR: exact signatures/models/config/catalog seed plan. |
| 2 | All work on own feature branches; M1/M3 layout/fixtures parallel with M2 engine. |
| 3 | M2 completes matching/data/lifecycle tests; merge engine PR first. |
| 4 | M1 and M3 run git fetch origin + git merge origin/main on their feature branch, replace test-only doubles in production wiring with real service. Run their own tests and manual checks. |
| 5 | Merge M1 then M3 (or reverse if fully independent); second author syncs main again before merge. |
| 6 | Lead integration branch `test/integration` adds tests/test_end_to_end.py, tests all roles and updates README status truthfully. Review/merge. |
| 7 | Fresh clone test, end-to-end demo, clean status; tag v1.0 only when all requirements pass. |

## 6. Conflicts: safe troubleshooting

When merge reports conflicts:
```bash
git status
# open conflicting text files, compare markers, coordinate with code owner
git add <resolved-file>
git commit
git push
```
If unsure, use `git merge --abort` while merge is in progress and ask lead/owner. Don't accept all "ours" or "theirs" blindly. Never use reset --hard, clean -fd, force push, or delete a teammate's branch just to bypass a conflict. If push rejected because branch changed, fetch and inspect before merging; don't force push. Never commit SQLite binary or working DB - recreate locally via initialization. If a tracked DB/secret exists, notify lead; .gitignore does not untrack historical files or remove secrets from history.

## 7. Final team demo and release

In clean clone on main:
```bash
python -m pip install -r requirements.txt
python -m pytest -q
streamlit run app.py
```
Use two or more browser tabs/sessions pointed at the **same server**. One role Student; another Restaurant. For the canonical demo, place A/B/C independent shared orders within five minutes for Pizza Corner at Hostel A, Main Gate. Wait five actual minutes from first order; while waiting, show the independent/blocked examples. Alternatively run the fake-clock end-to-end **test** to demonstrate deterministic five-minute behavior without waiting; never silently shorten the UI timer.

Demonstrate batch membership, ₹40 vs ₹20, pending credit, prep/ready/dispatch, collected/no-show and confirmed credit for a collected student, then no-match individual continuation. Check reload persistence. Do not reset live DB during demo. For a clean demo database, stop app, back up then move your own local DB and any SQLite WAL/SHM sidecars safely, then restart; do not delete shared/production data.

Lead records test result, setup, known limitations, actual team names. Only then, if agreed:
```bash
git switch main
git pull --ff-only origin main
git tag -a v1.0 -m "CampusSync v1.0 prototype"
git push origin v1.0
```

## 8. Team coordination cadence

Each member posts: completed milestones/commit IDs; next task; blockers; test results; any change request. For shared changes, tag affected owner and wait for approval. Scope freeze stays in effect for all AI coding assistants too: share the exact guide + common contract and never accept conflicting generated files blindly.

Reference: GitHub Flow — https://docs.github.com/en/get-started/using-github/github-flow
