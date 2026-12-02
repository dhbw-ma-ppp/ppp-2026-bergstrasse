# How we work in this repository

The same cycle as the weekly exercises, only within your team: an issue, a branch, a pull
request, a review by a teammate, then merge.

This repository is **public**, like ppp-2026: anyone can read it. Never commit passwords, API
keys or personal data, and only commit data whose licence allows it (otherwise add a download
script).

## 1. Every work package is an issue

Issues are the list of everything the team has to do. Write one per work package.

- **Small:** one person, a day or two at most. "Make the website" isn't an issue; it's the
  whole project.
- **Done when …:** say how anyone can check it's finished, ideally as a test you could write.
  "Endpoint `/hot-days/{year}` returns the number of days ≥ 30 °C; 404 for a year without data"
  is done when those two tests pass.
- **Assigned:** whoever works on it is the assignee. An issue without an assignee is one nobody
  is doing.
- Anything that comes up along the way (a bug, a question about the data, an idea for later)
  becomes an issue too, not a chat message that gets lost.

## 2. The Project board shows who does what

The repository's Project board has the columns *Todo*, *In progress* and *Done*. Every issue is
on it. Move your card when you start and when you finish: then anyone can see where the team
stands without a meeting.

Start with what the others need: usually loading and cleaning the data. Do it first, and keep it
small, so everyone else can build on it.

## 3. A branch and a pull request per issue

```
git switch main
git pull
git switch -c hot-days-endpoint      # a branch named after the work package
# ... work, commit as often as you like ...
git push -u origin hot-days-endpoint
```

Then open a pull request into `main`. Fill in the PR template, and write `Closes #12` (the issue
number) in the description: merging the PR then closes the issue.

**Small PRs, merged often.** Two people working for a week on separate branches will spend
Thursday evening on merge conflicts. Pull `main` into your branch when a teammate has merged
something you need.

## 4. A teammate reviews, then you merge

- CI (ruff and pytest) must be green. That's necessary, not enough.
- A teammate reviews the PR, as in the exercises: does it do what the issue says, are there tests
  for the awkward cases, is there anything they can't explain? Comments are answered in the PR.
- Then the author merges. GitHub enforces this: `main` only changes through a pull request with
  one approval from a teammate and green CI. You can't push to `main` directly, and you can't
  approve your own PR.

Everyone must be able to explain and change any part of the code, including what someone else's
AI wrote. Reviewing each other's PRs is how that happens.

## 5. The cross-team review (Tue Dec 8, 17:00)

By **Sun Dec 6, 20:00** everyone has opened at least one PR of their own (a PR belongs to
whoever opened it). One PR per student is then reviewed by a student from another team; a
comment on the PR says who. Answer that review in the PR before the Wednesday session (Dec 9).
Details in `project/README.md` in ppp-2026.

## 6. The milestone (Thu Dec 10, 17:00)

Open a pull request from `main` into the branch `start` (the empty template this repository began
with), titled "Milestone". It shows all your code as one diff. It is never merged. What it needs
is in the project README in ppp-2026 (`project/README.md`).
