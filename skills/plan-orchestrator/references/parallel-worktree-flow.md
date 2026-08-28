# Parallel worktree flow

All of this runs from the orchestrator's own working copy (the main
checkout), never from inside a sub-agent. Sub-agents only work inside their
assigned worktree and never touch `main` or other worktrees.

## 1. Ignore the worktree directory too

Same reasoning as scratch-pad — the working directory itself shouldn't be
tracked:

```bash
grep -qxF '.worktrees/' .gitignore 2>/dev/null || echo '.worktrees/' >> .gitignore
```

## 2. Create up to 5 worktrees for the current batch

```bash
for task in t1 t2 t3 t4 t5; do
  git worktree add ".worktrees/$task" -b "impl/$task" main
  ln -s "$(pwd)/scratch-pad" ".worktrees/$task/scratch-pad"
done
```

Dispatch each task's implement → review → revise → commit loop scoped to its
own worktree path. Each sub-agent commits on its own branch inside its own
worktree when its task is approved. Nothing here touches `main`.

## 3. Integrate branches back into main — one at a time

Do this sequentially even though implementation ran in parallel. Merging two
branches concurrently into the same `main` is a race condition regardless of
git worktrees.

For each completed branch, in commit-ready order:

```bash
# from the main checkout, not the worktree
git fetch . "impl/$task":"impl/$task"   # no-op if already up to date locally
cd ".worktrees/$task"
git rebase main
```

**If the rebase reports conflicts:** do not resolve them automatically. Run
`git rebase --abort`, mark the task `blocked` in the state file with the
conflicting file list, leave the worktree in place for the user to inspect,
and stop processing further merges in this batch. Report this to the user
plainly — this is exactly the kind of judgment call that shouldn't be made
silently by an unattended process.

**If the rebase is clean:**

```bash
cd <main-checkout>
git merge --ff-only "impl/$task"
```

`--ff-only` guarantees this only succeeds if the rebase actually replayed
cleanly on top of current `main` — if it would need a merge commit, it fails
loudly instead of silently creating one, which is what "fast-forward" means
here.

## 4. Clean up per task after a successful merge

```bash
git worktree remove ".worktrees/$task"
git branch -d "impl/$task"
```

## 5. Between batches

Later batches should branch from the *updated* `main` (after earlier batches
have merged), not from the `main` that existed when the whole run started —
otherwise every batch after the first will hit avoidable rebase conflicts
against changes it never saw. Create each batch's worktrees only once the
previous batch has fully merged.
