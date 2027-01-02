# Planning tests

Six short conversations that check what the plugin does with a real model: when it starts, what it asks, and what it must never claim. Every trip in them is made up.

Run them before a release, from the plugin's folder, in a terminal where Claude Code is signed in:

```
claude plugin eval . --no-publish
```

- **It uses your plan or API credit.** Each case runs three times with the plugin and three times without it, so the whole set is 36 short runs plus the graders. For a quick look, add `--runs 1 --ablation none` (6 runs).
- **One case only:** add `--case asks-which-trip`.
- **Each case is graded** by its files in `graders/`. Two of the cases need no second model to judge them.

They cover planning in the chat only. Email, finance, calendar and drive apps aren't connected in these runs, so changes there still need a check by hand. The checks that run on every pull request don't include these tests, because those need a signed-in account. The format is described in [Test plugins with evals](https://code.claude.com/docs/en/plugin-evals).
