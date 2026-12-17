# Reviews

Each review left on the **Reviews & updates** page is saved here as its own small file
(`<date-time>_<nickname>.json`), so reviews can be shared through GitHub without merge conflicts.

**To share your review:** leave it on the site, then run

```bash
git pull
git add reviews
git commit -m "Review from <your name>"
git push
```

**To see everyone's reviews:** `git pull`, then reload the Reviews & updates page.

Reviews hold only what the reviewer typed (nickname, role, page, stars, comments) and are never sent to the AI.
