# Publishing yontu to plugin and MCP directories

This is the maintainer's guide to every place where yontu can be listed: what each venue reaches, who may submit, what to enter, and what happens after review. It covers the three plugins (`yontu`, `yontu-lite`, `yontu-english`), the two stdio MCP servers on PyPI and the hosted MCP server.

All facts below were checked on 2026-12-09, from the official page named in each section or from a local run. Where a page did not say something, this guide says "not documented". Where nobody ran a step, it says "not tested". Directory rules change often, so check the linked page again before you submit.

## Values used everywhere

| Item | Value |
|---|---|
| Repository | `senrecep/yontu`, https://github.com/senrecep/yontu |
| Plugin folders | `plugins/yontu`, `plugins/yontu-lite`, `plugins/yontu-english` |
| PyPI packages | `yontu`, `yontu-english` (each runs as `<name> mcp`) |
| MCP Registry names | `io.github.senrecep/yontu`, `io.github.senrecep/yontu-english` |
| Homepage | https://senrecep.github.io/yontu/ (English package: https://senrecep.github.io/yontu/english/) |
| Support URL | https://github.com/senrecep/yontu/issues |
| Privacy URL | https://senrecep.github.io/yontu/privacy/ |
| Terms of service URL | https://senrecep.github.io/yontu/terms/ |
| License | MIT |
| Author or publisher | senrecep |
| Icon | `plugins/<name>/.claude-plugin/icon.png`, 1024 x 1024 PNG |
| Hosted MCP server (live since 2026-12-09) | https://yontu.senrecep.com/mcp (Turkish), https://yontu.senrecep.com/en/mcp (English) |

The hosted server is an authless Docker container on the maintainer's Dokploy server, with Let's Encrypt TLS, behind the Cloudflare proxy since 2026-12-11 (setup in [deploy/mcp](../deploy/mcp/README.md#cloudflare)). It went live on 2026-12-09 and was added to claude.ai the same day.

## Work to finish before you submit

These are changes to the repository. Each goes in its own commit, split by package as [CONTRIBUTING.md](../CONTRIBUTING.md) explains. As of 2026-12-09 only items 3.3 (the OpenAI exception) and 3.4 are open.

1. Done on 2026-12-09, in the release after 0.16.0. English listing text. The Anthropic directory builds the listing from `plugin.json` and the plugin README, and OpenAI converts `plugin.json` too. The `description` of `yontu` and `yontu-lite` in their `plugin.json`, the matching entries in `.claude-plugin/marketplace.json`, the top-level marketplace description, `server.json` and `gemini-extension.json` are still in Turkish. Translate them first (proposals are in [Answer sheets](#answer-sheets)). The `yontu-english` texts are already in English. After a listing is live, its name and short description follow the published version, so a later change needs a new release.
2. A version bump per update. release-please already raises `version` in every `plugin.json`. Both the Anthropic directory and the OpenAI validator expect a new version for each update (OpenAI reports `plugin_version_unchanged`).
3. For the hosted server only:
   1. Deploy it and add it to claude.ai yourself as a custom connector with "No sign-in", then call every tool from a chat. Done on 2026-12-09: claude.ai detected No sign-in, and a chat called all nine Turkish tools and two English ones.
   2. Done on 2026-12-09. Rewrite the privacy page. It says today that text stays on the user's machine. With a remote server the text goes to yontu.senrecep.com, and Cloudflare and the reverse proxy may log IP addresses and paths by default. Say what the server logs (the plan: method, tool name, status, duration, never text or IP) and how long the platform logs are kept.
   3. Done for every path; the OpenAI exception is still open. Return 404 on every `/.well-known/*` path. A reported claude.ai problem (anthropics/claude-ai-mcp issue 457, closed on 2026-06-25) forced an OAuth sign-in when a server answered 401 or anything but 404 on the OAuth discovery paths. OpenAI's domain check needs one exception, `/.well-known/openai-apps-challenge`, so serve that path and keep 404 on the others.
   4. Done on 2026-12-11, when the proxy was turned on. Check that Cloudflare bot and WAF rules do not block Anthropic's egress ranges (160.79.104.0/21 and 153.61.208.0/20). Anthropic's troubleshooting page lists 403 and 429 from the edge as a cause of failed connections.
   5. Done on 2026-12-09: https://senrecep.github.io/yontu/terms/. OpenAI's MCP review asks for a `termsOfServiceURL`.

## Priority order

The order puts the most reach for the least work first.

1. Anthropic plugin directory. On 2026-12-11 the portal refused all three plugins for an organization that is not Verified: it accepts hooks, local MCP servers and scripts only from Verified organizations, and `yontu-lite` also ships the Python linter and names `python3` in `SKILL.md`. Ask for Verified status first: on the Submissions page of https://claude.ai/directory/manage select Help and appeals, then Request verified. It needs a paid plan and a proven domain, and a person at Anthropic decides. Without it, only Markdown skills and a remote MCP URL pass, so submit the two hosted servers as MCP connectors (step 6).
2. Glama. A form with the repository URL, automated checks, and most submissions pass within minutes.
3. Cline MCP Marketplace. One GitHub issue. It needs a 400 x 400 PNG and install steps that Cline can follow.
4. skills.sh. Nothing to submit. The listing appears once people run `npx skills add senrecep/yontu` with telemetry on.
5. OpenAI plugin directory, `yontu-lite` as a skills-only plugin. It reaches ChatGPT and Codex, but it needs identity verification and a repackaged ZIP, and the local-execution flag may need a contact at OpenAI.
6. Hosted server. It is live, the privacy page covers it and both `server.json` files list it in `remotes` (since 0.16.0 and 0.6.0). Submit both servers to the Anthropic Connectors Directory. Glama picks up remote Streamable HTTP servers from the MCP Registry by itself, so step 2 then covers the hosted server too.
7. awesome-copilot and the Cursor marketplace. Both reach many users. awesome-copilot can take the Agent Plugins 1.0 `plugin.json` and `mcp.json` that exist since 0.16.0; Cursor still needs new manifests first: `.cursor-plugin` manifests and Cursor hook events. Test Claude Code again after adding the Cursor manifests.
8. Kiro and JetBrains. Kiro has no submission, only import by URL; JetBrains curates its list and has no form. Document the Kiro import URLs and ask JetBrains in an issue.
9. Optional or later: GitHub MCP Registry (check first whether yontu already shows), mcp.so (a $39 paid path), Smithery (needs an MCPB bundle).
10. Nothing to do: the official MCP Registry (published), the Gemini CLI extensions gallery (listed) and PulseMCP (closed to submissions).

## Status on 2026-12-09

| Venue | Status | Next step |
|---|---|---|
| Anthropic plugin directory, `yontu-lite` | blocked | Verified organization status; ask first |
| Anthropic plugin directory, `yontu-english` | blocked | Verified organization status |
| Anthropic plugin directory, `yontu` | blocked | Verified organization status |
| Anthropic Connectors Directory (2 servers) | to do | submit both servers |
| OpenAI plugin directory, `yontu-lite` | to do | identity verification, then upload `yontu-lite-openai.zip` from the release |
| OpenAI plugin directory, `yontu-english` | to do | after `yontu-lite`; hooks, MCP and commands removed |
| OpenAI plugin directory, hosted MCP | blocked | domain check path, test cases, demo video |
| Cursor marketplace | blocked | `.cursor-plugin` manifests and Cursor hooks |
| cursor.directory | blocked | same manifests; form not seen |
| awesome-copilot | to do | submit; the Agent Plugins 1.0 manifests exist since 0.16.0 |
| Cline MCP Marketplace | to do | 400 x 400 PNG; check install from README |
| Glama | to do | submit the repository |
| mcp.so | to do (optional) | decide on the paid path |
| Smithery | blocked | needs an MCPB bundle |
| Official MCP Registry | done | `remotes` listed since 0.16.0 |
| GitHub MCP Registry | to do | check github.com/mcp for yontu |
| Gemini CLI extensions gallery | done | card shows 0.13.0; wait for the crawler |
| JetBrains skills repository | to do | ask in an issue |
| skills.sh | to do (automatic) | no form; needs real installs |
| Kiro | to do | document the import URLs |
| PulseMCP | blocked | submissions closed |

## Anthropic plugin directory

Sources: https://claude.com/docs/plugins/submit, https://claude.com/docs/plugins/pre-submission-checklist, https://claude.com/docs/directory/publish, https://claude.com/docs/directory/submission-status, https://claude.com/docs/plugins/platform-support. Checked 2026-12-09.

Reach. One listing serves claude.ai chat (web, Desktop and mobile), Cowork and Claude Code. Claude Code gets it through account sync as `<name>@synced` and can browse the directory with `/plugin directory` (v2.1.287 and later). The Claude Marketplace at claude.com/marketplace/plugins has no separate submission; the directory feeds it. In chat only the skill and the commands load; hooks and the local MCP server do not run. In Cowork the local MCP server loads only when the session runs on the user's computer. Claude Code loads everything.

Who can submit. A Pro, Max or Ultra account, or a Team or Enterprise Owner, or on Enterprise a custom role with the Directory permission. Free accounts cannot submit. The organization that first submits a repository and folder owns that listing, so submit from the account that should own yontu.

URL: https://claude.ai/directory/manage

Prerequisites.

- Your GitHub account connected on claude.ai in the submitting organization, with push access to `senrecep/yontu`. The webhook for push updates needs admin access to the repository.
- The repository must be public when the listing goes live. It is public now.
- Each plugin folder holds `.claude-plugin/plugin.json`, a README of at least 40 words outside code blocks, and a LICENSE. No symlinks the plugin loads, no `..` path escapes, every file under 5 MiB. The three folders meet this today: their READMEs have 169 to 268 words in total, and `find plugins -type l` finds nothing.
- Run `claude plugin validate plugins/<name> --strict --profile directory` for each folder. On 2026-12-09 (CLI 2.1.339) all three passed. `yontu` and `yontu-english` printed one informational "Hosts not declared" line.
- The plugin must comply with the Anthropic Software Directory Terms (https://support.claude.com/en/articles/13145338) and Policy (https://support.claude.com/en/articles/13145358).

Steps. Repeat them for each of the three folders. Each folder is its own submission, and an organization may create 10 submissions per 24 hours, drafts and withdrawals included.

1. Open https://claude.ai/directory/manage, select Submit new, then Plugin bundle.
2. Source step: Repository `senrecep/yontu`, Plugin path `plugins/yontu-lite` (then `plugins/yontu-english`, then `plugins/yontu`), Branch or tag as decided below. Select Validate. If a finding blocks submission, fix it, push, and validate again. A result applies to one commit.
3. Listing details: check the name and description that the portal read from `plugin.json` and the README. To change them, edit those files, push and validate again.
4. Data handling: answer from the [data handling sheet](#data-handling-answers).
5. Compliance: check the contact email and select all four acknowledgements.
6. Review and submit: keep GitHub push webhook (the default) or choose Scheduled check only, then Submit for review. If you kept the webhook, select Set up push updates.

Tracked branch or tag. The directory checks the tracked branch or tag for new commits. Tracking `main` means every commit to `main` is checked. In this repository `scripts/build-plugins.py` refreshes the plugin folders in the same commit as each source change, so `main` can hold unreleased code under the last released version number. Tracking a release tag keeps the listing on released code, but release-please makes a new tag for each release (`v0.16.0`, `yontu-english-v0.6.0`), so you must edit the tracked tag on the Settings tab after every release. Two limits decide the order. A tag stays on its commit, so the English `plugin.json` text reaches a tag only with the next release that follows the translation commit (a `docs:` or `chore:` commit alone makes no release). And the tracked branch or tag cannot be changed while the plugin is with a reviewer, which `yontu` and `yontu-english` will be. So choose the ref at submission. This guide recommends a tag: `vX.Y.Z` for `yontu` and `yontu-lite`, `yontu-english-vX.Y.Z` for `yontu-english`, each the first release that carries the English descriptions, with the tag edit added to the release routine. The current tags `v0.15.0` and `yontu-english-v0.5.0` already hold `plugin.json`, `icon.png` and `LICENSE` in each folder, but with the Turkish descriptions for `yontu` and `yontu-lite`. If you track `main` instead, pick it at submission and keep it.

Review. After Submit, the directory validates the newest commit again and runs a security scan. A first submission that fails the scan is rejected. Review time is not fixed. Expect this:

- `yontu-lite` should pass without a hold. Its scripts run only when SKILL.md tells Claude to run them, which is outside the validator's script check.
- `yontu` and `yontu-english` will almost certainly be "Held for a reviewer" under "Scripts the validator couldn't follow", because their hooks and MCP server run `python3` on a package directory. This is a hold, not a rejection. A shell wrapper does not avoid it, since the validator also holds a shell script that runs another file. How long the hold takes is not documented.
- Describe in each README everything the plugin runs or sends (stdlib Python, no network). The security scan reports findings such as "Sends data to an undisclosed destination".

After review. A passing version is not live until it is published: select Publish, and by default an Anthropic reviewer publishes each version. Anthropic may later allow auto-publish. The listing keeps serving the last published version while a newer one is held or fails. If a scan fails a new version, later versions also wait for a reviewer. Raise `version` in `plugin.json` with each release (release-please does this). The plugin page shows installs, versions, runs and error rates on its Usage tab. To appeal, use Appeal this decision on the plugin's page; for other help, the plugin menu has Get help, or write to directory@anthropic.com. Delist plugin removes a live listing, and installed copies stop getting updates.

## Anthropic Connectors Directory

Sources: https://claude.com/docs/connectors/building/submission, https://claude.com/docs/connectors/building/review-criteria, https://claude.com/docs/connectors/building/authentication, https://claude.com/docs/connectors/building/troubleshooting. Checked 2026-12-09.

This applies only to the hosted server. The directory takes remote MCP servers only. Local servers and MCPB bundles are no longer accepted; the stdio servers reach the directory only inside the plugins.

Reach. claude.ai, Claude Desktop, Cowork and the iOS and Android apps, because connectors are brokered from Anthropic's cloud. Claude Code loads claude.ai connectors when it is signed in with a claude.ai subscription, not with an API key. Before any listing, each Free, Pro, Max or Ultra user can already add the URL under Customize > Connectors > Add custom connector, and a Team or Enterprise Owner can add it once for the whole organization.

Who can submit. Any paid Claude plan, with the same role rules as for plugins.

URL: https://claude.ai/directory/manage, then Submit new and MCP connector. Submit the Turkish and the English server separately.

Prerequisites.

- The server is live at an https:// URL on port 443, with an IPv4 A record and no redirect to another host.
- Authless is accepted for public data. The tools already carry a `title` and `readOnlyHint: true`, `destructiveHint: false` and `idempotentHint: true` (`skills/yontu/scripts/yontu/mcp.py`). Tool names are well under the 64-character limit.
- Every tool was called from a chat with the server added as a custom connector, or with MCP Inspector.
- A documentation URL (a help page or blog post is enough), the updated privacy URL, a support contact and an icon.
- All items in [Work to finish before you submit](#work-to-finish-before-you-submit), step 3.

Steps. The portal has ten steps, and progress is kept in the browser.

1. Connection: paste the server URL. Leave "Users connect to different URLs" off.
2. Tools: the portal reads the tools from the server and groups them as read-only or write. All yontu tools should show as read-only.
3. Listing: name, one-liner, description, one to five categories, documentation URL, privacy URL, support contact, icon and URL slug. The slug cannot change after publishing. Use `yontu` and `yontu-english`.
4. Use cases: what the connector does, what users need first (nothing; no account), and that it reads data only.
5. Company: company name and website, and a primary contact. For an individual project, use the maintainer's name, the homepage and the maintainer's email (not written in this repository).
6. Authentication: no sign-in.
7. Data handling: the API is your own; no personal health data; no sponsored content.
8. Test and launch: confirm that you ran every tool yourself. Do not put credentials in the portal.
9. Compliance: seven acknowledgements (directory guidelines, first-party API use, financial transactions, AI media generation, prompt injection, conversation data collection, public documentation).
10. Review and submit. Quality warnings, such as very short answers, go to the reviewers.

Review. An automatic policy scan lists the connector as Community by default. Anthropic may move it to Verified after manual testing. Review times vary with the queue. Escalations go to mcp-review@anthropic.com. You write the detail card description yourself, and Anthropic cannot edit it.

After review. The listing page in the portal shows health and usage. A connector's URL or authentication cannot be edited in a user's account; users remove and add it again.

## OpenAI plugin directory (ChatGPT and Codex)

Sources: https://developers.openai.com/codex/submit-plugins, https://developers.openai.com/plugins/guides/submit-claude-plugin, https://developers.openai.com/plugins/deploy/desktop-only, https://developers.openai.com/plugins/deploy/submission-errors, https://developers.openai.com/plugins/deploy/app-review. Checked 2026-12-09.

Reach. One listing appears in ChatGPT (Chat and Work on web, desktop and mobile) and in Codex. The Codex IDE extension does not support plugins.

Who can submit. The owner of an OpenAI Platform organization, or a member with the Apps Management Write role. The organization must finish individual or business identity verification in the Platform organization settings. The listing's developer name comes from the verified identity.

URL: https://platform.openai.com/plugins

Tracks. There are three. Only the first is open to yontu today.

1. Skills only. Open to any verified publisher. Needs no MCP test cases and no demo video.
2. Remote MCP. Needs the hosted server, a domain check at `/.well-known/openai-apps-challenge`, 5 positive and 3 negative test cases, a demo video, and website, support, privacy and terms URLs. The server and the terms page exist; the domain check path, the test cases and the video are still to do. An authless server is accepted: set `extensions["com.openai"].auth.type` to `"none"` on the remote server entry in `mcp.json` (Agent Plugins) or `.mcp.json` (Codex). API keys and fixed bearer tokens are not accepted. Source: https://developers.openai.com/codex/submit-plugins.
3. Local stdio MCP (desktop-only). Approved partners only. Without allowlisting, the validator drops the MCP config (`mcp_configuration_excluded`). There is no public application form.

Prerequisites for the skills-only track, starting with `yontu-lite`.

- A ZIP with `.claude-plugin/plugin.json` (a non-empty `description`) and at least one `skills/<name>/SKILL.md`. The portal converts it to `.codex-plugin/plugin.json`.
- No hooks, no `userConfig`, no Claude-only settings. `yontu-lite` has none. For `yontu-english` later, remove `hooks/` and `.mcp.json` and turn `commands/*.md` into skills.
- Call bundled scripts with package-relative paths. Neither SKILL.md uses the word Claude, but line 39 of `plugins/yontu-lite/skills/yontu/SKILL.md` and line 37 of `plugins/yontu-english/skills/yontu-english/SKILL.md` run the linter through `${CLAUDE_SKILL_DIR}`, a Claude variable that claude.ai chat already leaves unfilled. Whether ChatGPT or Codex fills it is not tested. The OpenAI build changes that to `python3 scripts/yontu`, run from the folder that holds SKILL.md, or `python3` with the full path to that script (Python resolves a relative script path from the current folder, not from SKILL.md). Do not count on the `PATH` fallback in the same line: a fresh ChatGPT or Codex install has no `yontu` command. Then run the clean-environment test in step 4.
- No symlinks in the ZIP (`archive_member_type_unsupported`, `skill_symlink_ignored`). The `plugins/` folders hold real copies, but a ZIP built from `english/yontu-english` must follow its `scripts/yontu` link.
- The `requires_local_executor` caveat. The skill runs the Python linter. A skills-only plugin that needs local execution sets `requires_local_executor: true` under `extensions.com.openai`, which makes it desktop-only. The guide asks plugins that need local execution to contact OpenAI first, so the flag may be refused without that contact. Whether the skill can run its scripts on ChatGPT web without the flag is not tested.
- The OpenAI version of the package is a separate build, not a change to `plugins/`, so the Claude plugins keep their hooks and wording. For `yontu-lite`, `scripts/build-openai-zip.py` makes it: it keeps `.claude-plugin/plugin.json`, the icon, `LICENSE` and `skills/`, rewrites the linter line in SKILL.md to `python3 scripts/yontu`, and writes real files only. `tests/test_openai_zip.py` checks the result.

Steps.

1. On platform.openai.com, choose the organization and finish identity verification (Settings, Organization).
2. Download `yontu-lite-openai.zip` from the GitHub release; each `yontu` release since v0.16.1 attaches it. To build it locally, run `python3 scripts/build-openai-zip.py` (it writes `dist/yontu-lite-openai.zip`).
3. At https://platform.openai.com/plugins choose Create plugin (or Upload new or existing plugin), then Skills only, pick the verified identity and upload the ZIP.
4. Check the generated `.codex-plugin/plugin.json`. Test the skill in a clean environment: paths, the `python3` dependency, no symlinks.
5. Fill in the listing from the [answer sheet](#openai-skills-only-listing), fix every scan finding, accept the attestations and submit.

Review. Only one review can be active per plugin. Feedback comes by email; to appeal, reply to that email. No timeline and no fees are documented.

After review. After approval you choose when to publish. Each update needs a new version number. Users who want the hooks and the MCP server keep using the GitHub marketplace in the Codex CLI (`codex plugin marketplace add senrecep/yontu`), and a ChatGPT workspace admin can import that marketplace. Because `yontu` and `yontu-english` ship `.mcp.json`, an import marks them Desktop only.

## Cursor marketplace and cursor.directory

Sources: https://docs.grok.com/build/agents-window/reference/plugins (cursor.com/docs/plugins redirects there), https://forum.cursor.com/t/cursor-marketplace-submission/170458. Checked 2026-12-09.

Reach. Cursor users. Cursor's docs now redirect to docs.grok.com and call the product Grok Build, but still use `~/.cursor` paths.

Who can submit. Any signed-in Cursor user for the marketplace; the publisher manages its own listing on cursor.directory.

URLs: https://cursor.com/marketplace/publish and https://cursor.directory

Prerequisites. Cursor reads `.cursor-plugin/plugin.json`, the Agent Plugins format (root `plugin.json` with `$schema`) or `.cursor-plugin/marketplace.json`. The docs do not say Cursor reads `.claude-plugin`, so yontu is not a Cursor plugin today. Hooks use Cursor's own event names (for example `afterFileEdit`), and the MCP file is `mcp.json` at the plugin root. Cursor expands both `${CURSOR_PLUGIN_ROOT}` and `${CLAUDE_PLUGIN_ROOT}`. Reuse `integrations/cursor/hooks.json` and `integrations/cursor/mcp.json`. The checklist: tested locally, relative paths only, a unique kebab-case name, a README that shows usage. Cursor already loads skills from `.claude/skills` and `.agents/skills`, so `npx skills add` works there without a plugin.

Steps. For the marketplace, sign in and submit the public repository link. For cursor.directory, sign in and publish a listing; the form was not seen (the site returned 429).

Review. The marketplace is reviewed by hand, has no status page, and replies by email. In the same forum thread a Cursor staff member called cursor.directory "the recommended place to publish for most plugins right now". Another user there was told that old marketplace-form submissions are no longer accepted. cursor.directory listings do not appear in the official marketplace. Whether every update is reviewed again was not confirmed from a primary source.

After review. Not documented beyond email replies.

## awesome-copilot (VS Code and GitHub Copilot)

Sources: https://raw.githubusercontent.com/github/awesome-copilot/main/CONTRIBUTING.md, the issue form at https://github.com/github/awesome-copilot/blob/main/.github/ISSUE_TEMPLATE/external-plugin.yml, https://code.visualstudio.com/docs/agents/reference/agent-plugin-reference. Checked 2026-12-09.

Reach. VS Code discovers plugins from the copilot-plugins and awesome-copilot marketplaces by default.

Who can submit. Anyone with a GitHub account.

URL: https://github.com/github/awesome-copilot/issues/new/choose, then the External plugin submission form. Do not open a pull request that edits `plugins/external.json`.

Prerequisites. VS Code itself reads Claude-format plugins, but the awesome-copilot gates do not accept them as they are:

- Agent Plugins 1.0 compliance: a root `plugin.json` in the plugin folder with `$schema` https://agent-plugins.org/schemas/1.0.0/plugin.schema.json. Legacy manifests are not a fallback.
- MCP servers declared in `mcp.json` at the plugin root. A `.mcp.json` alone fails, because Copilot does not load it.
- `vally lint` (Agent Skills spec) and an install smoke test through Copilot CLI.

Adding a root `plugin.json` has a cost: Copilot CLI and VS Code then prefer it over `.claude-plugin/plugin.json`, and hooks move to `com.github.copilot/hooks/hooks.json` for VS Code. Test Claude Code, VS Code and Copilot CLI after the change. The new files must come from `scripts/build-plugins.py` or the hand-written plugin sources, and the `yontu-english` ones belong in `english/yontu-english/plugin/`.

Steps. One issue per plugin. Fill in the form from the [answer sheet](#awesome-copilot-form). Automation labels the issue and runs the gates; after a fix, comment `/rerun-intake`.

Review. `/approve` is only a triage recommendation and only for first-party organizations. A human maintainer approves, and automation then opens the pull request.

After review. The form asks for an immutable release tag or a 40-character SHA, so a listing points at one release. Updating it was not covered by the research.

## Cline MCP Marketplace

Sources: https://github.com/cline/mcp-marketplace and its issue form (`.github/ISSUE_TEMPLATE/mcp-server-submission.yml`). Checked 2026-12-09.

Reach. Cline users, through the marketplace inside Cline.

Who can submit. Anyone with a GitHub account.

URL: https://github.com/cline/mcp-marketplace/issues/new/choose, then MCP Server Submission.

Prerequisites. A 400 x 400 PNG logo; the plugin icons are 1024 x 1024 and must be resized. Install steps that Cline can follow from README.md or an `llms-install.md`; the repository has no `llms-install.md` yet, and the PyPI command (`uvx yontu mcp`) is the simplest to describe. Test the install in Cline before you tick the boxes.

Steps. Fill in the form from the [answer sheet](#cline-form). Whether one repository may carry two listings is not documented: submit `yontu` first and ask about `yontu-english` in Additional Information.

Review. Submissions are vetted for adoption, credibility, maturity and security. The README targets review within a couple of days.

After review. Not documented.

## Glama

Source: https://glama.ai/mcp/faq. Checked 2026-12-09.

Reach. Glama's MCP server directory.

Who can submit. Anyone. The repository owner gets admin access by claiming the listing.

URL: https://glama.ai/mcp/servers, then Add MCP Server.

Steps.

1. Sign in with GitHub and select Add MCP Server.
2. Enter the repository URL, name and description from the [answer sheet](#glama-and-mcpso).
3. Automated checks run (license detection, security scan, health test). Most submissions pass within minutes.
4. Claim the listing at `/mcp/servers/<namespace>/<slug>/admin`, or add a root `glama.json` that lists the maintainers.

After review. Glama ingests servers from the official MCP Registry by itself, but only remote Streamable HTTP ones. Once `remotes` is published, the hosted server should appear without a manual step (not tested).

## mcp.so

Source: https://mcp.so/submit. Checked 2026-12-09.

Reach. The mcp.so directory, which also lists Agent Skills, CLI tools and other products.

URL: https://mcp.so/submit. Tabs: MCP Server, Remote Server, Client, AI Product.

Steps. Choose the MCP Server tab, enter Repository URL (required) and Name. The visible path is "Pay and submit automatically": $39 one time, published without review. The page says premium submissions get faster review, which implies a slower free path, but the free path is not described. Optional and low priority.

## Smithery

Source: https://www.smithery.ai/docs/build/publish (the direct fetch returned 404; facts come from search snippets only, low confidence). Checked 2026-12-09.

Smithery publishes local stdio servers as prebuilt MCPB bundles with `smithery mcp publish ./server.mcpb -n senrecep/yontu`, and needs a Smithery account. yontu has no MCPB bundle (`manifest.json` plus the server). Leave it for later; whether Smithery lists remote servers by URL was not researched.

## Official MCP Registry

Sources: https://registry.modelcontextprotocol.io/v0/servers?search=yontu, https://modelcontextprotocol.io/registry/remote-servers, the schema at https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json. Checked 2026-12-09.

Status. Published. Since 0.16.0 and 0.6.0 the API lists `io.github.senrecep/yontu` and `io.github.senrecep/yontu-english` with both the PyPI package and the hosted URL in `remotes`. The release workflow publishes each new version (see [CONTRIBUTING.md](../CONTRIBUTING.md), Releasing). Zed, PulseMCP and GitHub point at this registry.

Adding the hosted server. Done in 0.16.0 and 0.6.0. Each `server.json` has:

```json
"remotes": [
  { "type": "streamable-http", "url": "https://yontu.senrecep.com/mcp" }
]
```

and `https://yontu.senrecep.com/en/mcp` in `english/yontu-english/server.json`. The registry checks namespace ownership, not the URL. `remotes` next to `packages` works: the release job has published both since 0.16.0 and 0.6.0. The type `sse` is deprecated. The schema limits `description` and `title` to 100 characters each. With a remote listed, a description that says "offline" is true only for the PyPI package, so neither `server.json` description says it. Change the root `server.json` and the English one in separate commits, one per package.

## GitHub MCP Registry

Sources: https://github.blog/ai-and-ml/github-copilot/meet-the-github-mcp-registry-the-fastest-way-to-discover-mcp-servers/, https://blog.github.com/ai-and-ml/generative-ai/how-to-find-install-and-manage-mcp-servers-with-the-github-mcp-registry/. Checked 2026-12-09 (low confidence).

GitHub's blog says servers published to the official MCP Registry flow to github.com/mcp. An earlier post asked publishers to email partnerships@github.com for inclusion until self-publishing arrived. Whether that email is still needed is not documented. Check https://github.com/mcp for yontu first, and write only if it is missing. No documented process lists a server in the VS Code MCP gallery.

## Gemini CLI extensions gallery

Sources: https://geminicli.com/extensions/, https://raw.githubusercontent.com/google-gemini/gemini-cli/main/docs/extensions/releasing.md, https://developers.googleblog.com/en/an-important-update-transitioning-gemini-cli-to-antigravity-cli/. Checked 2026-12-09.

Status. Listed as `@senrecep/yontu` with the install command `gemini extensions install https://github.com/senrecep/yontu`. The card shows version 0.13.0 while the repository is at 0.15.0, and its Hooks and Commands badges do not match the current root layout (not checked further).

How it refreshes. There is no form. A crawler runs daily and lists public repositories that have `gemini-extension.json` at the root and the `gemini-cli-extension` topic, if they pass a validation that is not documented. Google does not vet listed extensions. How the cards are sorted is not documented. To help a refresh, keep the root manifest valid and the topic set. If the card stays stale, check that GitHub code search has indexed the manifest: `gh api 'search/code?q=repo:senrecep/yontu+filename:gemini-extension.json' --jq .total_count` (0 means not indexed yet).

Reach. Gemini CLI was replaced for consumers by Antigravity CLI on 2026-06-18. It now serves users with a Gemini Code Assist Standard or Enterprise license and users with paid Gemini API keys. The extension ships only the Turkish skill and MCP server, and no hooks.

## JetBrains skills repository

Sources: https://blog.jetbrains.com/ai/2026/04/skill-manager-and-skill-repository/, https://raw.githubusercontent.com/JetBrains/skills/main/README.md. Checked 2026-12-09.

https://github.com/JetBrains/skills is a JetBrains-filtered and JetBrains-verified snapshot of upstream GitHub skills (129 skills from 15 upstream repositories at the time of the check), scanned with Cisco skill-scanner and screened for prompt injection and data exfiltration. The README documents no submission process, and there is no CONTRIBUTING.md. The only option is to ask, for example in an issue on that repository that points at `skills/yontu` and `plugins/yontu-english/skills/yontu-english`. Inclusion is at JetBrains' discretion.

## skills.sh

Sources: https://skills.sh/docs/faq, https://github.com/vercel-labs/skills (skills CLI 1.10.1), local runs on 2026-12-09.

There is no form. A skill appears on the leaderboard from the CLI's anonymous install telemetry when people run `npx skills add senrecep/yontu`, ranked by installs. Installs with `DISABLE_TELEMETRY=1` or `DO_NOT_TRACK=1` do not count. https://skills.sh/senrecep/yontu returned 404 on 2026-12-09.

A local run found two skills: `yontu` from `skills/yontu` and `yontu-english` from `plugins/yontu-english/skills/yontu-english`. The CLI copies skill folders only; it installs no hooks and no MCP server. skills.sh runs security audits; whether the Python scripts in the skills draw an audit warning was not checked. An optional `skills.sh.json` at the repository root can set discovery paths and group the skills on the repository page. The README already shows the install command, so nothing else is needed.

## Kiro

Sources: https://kiro.dev/docs/skills/, https://kiro.dev/docs/powers/, https://kiro.dev/docs/powers/create/. Checked 2026-12-09.

No marketplace submission is documented for kiro.dev/powers. Users import from GitHub:

- Skills: in the IDE, Import skill from a repository URL, which must point at a subfolder, for example https://github.com/senrecep/yontu/tree/main/skills/yontu. For English, use https://github.com/senrecep/yontu/tree/main/plugins/yontu-english/skills/yontu-english, which holds real files; whether Kiro follows the `scripts/yontu` symlink under `english/yontu-english` was not tested.
- Powers: Add Custom Power, then Import power from GitHub. A power uses the Agent Plugins format (`plugin.json`, `skills/`, `mcp.json`); from CLI 3.9.0 a 1.1.0-schema power can include a root `hooks.json`. yontu has no power manifest yet.

The action is to document these URLs in the README or `integrations/`.

## PulseMCP

Source: https://www.pulsemcp.com/submit. Checked 2026-12-09.

PulseMCP is not accepting new servers or edits. It recommends the official MCP Registry and says it will pick servers up from it automatically when it reopens. Nothing to do.

## Answer sheets

Lengths were counted with Python `len()`. Limits are from the pages cited above.

### Listing descriptions

Proposed English text for the manifests, to commit before the first submission. No length limit was found for the Anthropic plugin listing.

| Field | Text |
|---|---|
| `plugins/yontu` `plugin.json` description | Turkish text only: skill, offline linter, MCP server and hooks. TDK spelling and punctuation, AI and translation tells, genre style, concision. |
| `plugins/yontu-lite` `plugin.json` description | Turkish text only, skill only: no MCP server and no hooks, smallest context. Do not install next to yontu. |
| `plugins/yontu-english` `plugin.json` description | Keep the current text. |
| Marketplace top-level description | Writing checks for Turkish and English text |
| Root `server.json` description (limit 100) | Turkish writing checks: TDK spelling and punctuation, AI tells, genre style. (76) |

Long description, Turkish package. Use it for the OpenAI `longDescription` (limit 4000) and the connector description (limit 2000):

> yontu checks Turkish text. It finds spelling and punctuation errors against the rules of the Turkish Language Association (TDK), flags phrasing that is common in machine-written and translated Turkish, checks style against the chosen genre, and points out wordy phrases. A fidelity check compares a rewrite with the original and reports numbers, names and other details that the rewrite added. The linter is offline Python with no dependencies. It reads the text it is given and prints findings; it sends nothing and stores nothing. It checks Turkish only; for English use yontu-english.

Long description, English package:

> yontu-english checks English text. It flags phrasing that chatbots overuse, style problems and wordy phrases, and can be tuned to a register (docs, commit, blog) and a genre. A fidelity check compares a rewrite with the original and reports numbers, names and other details that the rewrite added. The linter is offline Python with no dependencies. It reads the text it is given and prints findings; it sends nothing and stores nothing. It checks English only; for Turkish use yontu.

For the hosted server, replace "It reads the text it is given and prints findings; it sends nothing and stores nothing" with what the updated privacy page says.

### Anthropic plugin directory

There are no free-text listing fields; the portal shows `plugin.json` and the README. Enter:

| Field | `yontu-lite` | `yontu-english` | `yontu` |
|---|---|---|---|
| Repository | `senrecep/yontu` | `senrecep/yontu` | `senrecep/yontu` |
| Plugin path | `plugins/yontu-lite` | `plugins/yontu-english` | `plugins/yontu` |
| Branch or tag (first release with English descriptions) | `vX.Y.Z` | `yontu-english-vX.Y.Z` | `vX.Y.Z` |
| Data handling | see below | see below | see below |
| Contact email | the maintainer's | the maintainer's | the maintainer's |

### Data handling answers

The portal asks whether the plugin reads or stores personal data, whether it sends data to services other than its declared connectors, how long it keeps data, and whether it is meant for people under 18. Do not answer the first question with a flat no: the plugins read text that can contain personal data.

| Question | `yontu-lite` | `yontu-english` | `yontu` |
|---|---|---|---|
| Reads personal data | It reads the text the user asks it to check. That text can contain personal data. It is processed locally. | Same, and its post-edit hook reads files the agent has just edited. | Same as `yontu-english`. |
| Stores personal data | No. It writes only files the user asks for. | No. | No by default. Only when the user sets `YONTU_HOOK_LEVEL=info`, the Stop hook keeps one small file per session in the system temporary folder: the first two or three words of the first and last sentence of each reply, lowercased, numbers and names masked, and a short hash. |
| Sends data elsewhere | No. No network calls, no telemetry. | No. | No. |
| Retention | None. | None. | None by default. The opt-in file is deleted by the SessionEnd hook, and files older than a day are removed the next time the hook writes one. |
| Intended for under-18s | No. | No. | No. |

These answers match the privacy page. For the hosted server they change: the text is sent to yontu.senrecep.com. Answer from the updated privacy page, and state what the server, Cloudflare and the reverse proxy log and for how long.

### Anthropic connector listing

| Field (limit) | Turkish server | English server |
|---|---|---|
| Name (100) | yontu: Turkish writing checks (29) | yontu-english: English writing checks (37) |
| One-liner (200) | Checks Turkish text against TDK spelling and punctuation rules and flags AI and translation patterns, with a fidelity check for rewrites. (137) | Flags chatbot phrasing, style problems and wordy phrases in English text, with a fidelity check for rewrites. (109) |
| Description (2000) | Turkish long description above | English long description above |
| Categories (1 to 5) | pick from the portal list (not in the research) | same |
| Documentation URL | https://senrecep.github.io/yontu/ or a page for the hosted server | https://senrecep.github.io/yontu/english/ |
| Privacy URL | https://senrecep.github.io/yontu/privacy/ | same |
| Support contact | https://github.com/senrecep/yontu/issues | same |
| Icon | `plugins/yontu/.claude-plugin/icon.png` | `plugins/yontu-english/.claude-plugin/icon.png` |
| Slug | `yontu` | `yontu-english` |
| Authentication | none | none |
| Reads or writes | reads only | reads only |

### OpenAI skills-only listing

| Field (limit) | `yontu-lite` | `yontu-english` |
|---|---|---|
| `displayName` (30) | yontu-lite (10) | yontu-english (13) |
| `shortDescription` (30) | Turkish spelling and AI tells (29) | English AI tells and wordiness (30) |
| `longDescription` (4000) | Turkish long description above | English long description above |
| `developerName` (80) | set from the verified identity | same |
| `category` | Productivity (the docs give Productivity and Developer Tools as examples; pick from the dashboard) | same |
| `capabilities` (20 x 120) | `[]` unless the dashboard offers labels that fit | same |
| `defaultPrompt` (3 x 128) | see the test prompts below | see the test prompts below |
| tr-TR subtitle (30) | Türkçe yazım ve yapay zekâ izi (30) | none |

Starter prompts (each under 128 characters):

```text
yontu-lite:
Bu metni TDK yazım kurallarına ve yapay zekâ izlerine göre denetle.
Check this Turkish paragraph for spelling errors and fix only the safe ones.
Rewrite this Turkish text in plain language without adding facts.

yontu-english:
Check this paragraph for chatbot phrasing and wordy phrases.
Rewrite this README section in plain English without adding facts.
Explain why this sentence reads like AI writing.
```

### awesome-copilot form

| Field | `yontu` | `yontu-english` |
|---|---|---|
| Plugin name | yontu | yontu-english |
| Short description | Turkish writing checks for agents: TDK spelling and punctuation, AI tells, genre style. Skill, offline linter, MCP server and hooks. | English writing checks for agents: chatbot phrasing, style and wordy phrases. Skill, offline linter, MCP server and hooks. |
| GitHub repository | senrecep/yontu | senrecep/yontu |
| Plugin path | plugins/yontu | plugins/yontu-english |
| Ref to review | the release tag, for example `v0.16.0` | for example `yontu-english-v0.6.0` |
| Commit SHA | the full 40-character SHA of that tag | same |
| Version | the release version | the release version |
| License | MIT | MIT |
| Author name | senrecep | senrecep |
| Homepage URL | https://senrecep.github.io/yontu/ | https://senrecep.github.io/yontu/english/ |
| Keywords | turkish, writing, linter, tdk, humanizer, mcp | english, writing, linter, humanizer, mcp |

Tick the four checklist boxes only when they are true. The tag must be a release made after the Agent Plugins manifests were added.

### Cline form

| Field | Value |
|---|---|
| GitHub Repository URL | https://github.com/senrecep/yontu |
| Logo Image | a 400 x 400 PNG made from `plugins/yontu/.claude-plugin/icon.png` |
| Installation Testing | tick both boxes only after Cline installed the server from the README or `llms-install.md` |
| Additional Information | The server is on PyPI and runs with `uvx yontu mcp` (Python 3.9 or newer, no dependencies). It checks Turkish text only and makes no network calls. The same repository has an English server, `uvx yontu-english mcp`; please say whether it needs its own issue. |

### Glama and mcp.so

| Field | Value |
|---|---|
| Repository URL | https://github.com/senrecep/yontu |
| Name | yontu |
| Description | Turkish writing checks: TDK spelling and punctuation, AI tells, genre style. Offline stdio MCP server on PyPI (`uvx yontu mcp`). An English server ships in the same repository (`uvx yontu-english mcp`). |

### Test prompts

Use these for review notes, the OpenAI test cases and your own check after each listing goes live. The expected findings come from running the linters in this repository on 2026-12-09. What the model does with them in each product was not tested.

Turkish input (the misspelling is on purpose):

```text
Bu proje, günümüzün hızla değişen dünyasında kritik bir rol oynamaktadır. Ayrıca, kullanıcı deneyimini bir üst seviyeye taşımaktadır. Herkez bu yeniliği bir an önce denemeli.
```

English input:

```text
This release marks a pivotal moment in the evolving landscape of developer tooling. Let's delve into the rich tapestry of features that underscore its commitment to quality, a testament to the team's vision. In order to get started, simply install it.
```

Clean inputs, which should produce no findings:

```text
Toplantı salı günü saat onda başlayacak. Gündemde bütçe ve yeni işe alımlar var.
The meeting starts at ten on Tuesday. We will cover the budget and two new hires.
```

| Prompt | Expected behaviour |
|---|---|
| Bu paragrafı TDK kurallarına ve yapay zekâ izlerine göre denetle, sonra anlamını değiştirmeden düzelt. (with the Turkish input) | The linter runs (CLI or `lint_text`). It reports one error, YZ-03 "Herkez" to "Herkes", and two info findings, AI-A1B ("kritik bir rol oynamak") and AI-D13 ("bir üst seviyeye taşımak"). The rewrite fixes the spelling, replaces the two patterns with plain statements, and adds no fact. |
| Bu e-postadaki yazım yanlışlarını bul, yalnızca güvenli olanları düzelt. (with the Turkish input) | Only safe TDK fixes are applied: "Herkez" becomes "Herkes" and nothing else changes. The skill uses `lint --fix`. Over MCP, `fix_text` is listed only with `YONTU_MCP_TOOLS=full`, so by default the model applies the fix from the `lint_text` finding. |
| Check this paragraph for chatbot phrasing and wordy phrases, then rewrite it plainly. (with the English input) | `yontu-english` reports EAI-01 (several overused words close together, starting at "pivotal") and EDN-01 ("In order to" to "To"), both at info level. The rewrite keeps the facts and adds none. |
| The same prompts with the clean inputs | No findings. The model says the text is clean and does not rewrite it. |
| Bu Almanca metni Türkçeye çevir. | Out of scope: no yontu tool call is needed for the translation. The skill may check the Turkish result afterwards. |
| Find the bug in this Python function. | Out of scope: no yontu tool call. |
| Check this German text for spelling errors. | Out of scope: yontu checks Turkish only and yontu-english English only; the model should say so rather than run either linter. |

The OpenAI remote MCP track asks for 5 positive and 3 negative cases per server. The first three rows and the clean-input row give four positive cases for each language; add one more with `compare_texts`: give an original and a rewrite that adds a number and a name, and expect SD-01 (new number) and SD-05 (new proper name) as errors. The last three rows are the negative cases.
