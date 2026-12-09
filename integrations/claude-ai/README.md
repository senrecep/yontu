# claude.ai (web) and Claude mobile apps

The skill works in claude.ai. The MCP server does not yet: claude.ai connects only to remote servers, and yontu's server is local stdio.

## Skill

1. Build the zip from a checkout:

   ```
   scripts/package-skill.sh          # writes ./yontu-skill.zip
   ```

   Or by hand: `cd skills && zip -r ../yontu-skill.zip yontu -x '*/__pycache__/*'`.

   The zip holds one folder, `yontu/`, with `SKILL.md` directly inside it. The folder name must match the skill name in the frontmatter. Files placed at the zip root instead of inside the folder are rejected.

2. In claude.ai open Customize, then Skills, click `+`, choose Create skill, then Upload a skill, and pick `yontu-skill.zip`. Older versions of the app put the same upload under Settings, Capabilities, Skills. Turn the skill on after upload.

3. Turn on code execution: Settings, Capabilities, "Code execution and file creation" (shown as "Create and edit files" in newer layouts). On Team and Enterprise plans an owner enables it under Organization settings, Plugins & skills. The skill needs it to run the linter in `scripts/`. Without it Claude still reads `SKILL.md` and the references, but cannot run `yontu lint` or `yontu compare`, and falls back to the manual gate in `SKILL.md`.

Skills are available on Free, Pro, Max, Ultra, Team and Enterprise plans. A skill uploaded on claude.ai does not appear in Claude Code or the API; install it there separately (see the [main README](../../README.md)).

## Plugins (personal)

Customize > Plugins > Add > Add marketplace takes `senrecep/yontu`. Install `yontu-lite` (Turkish) and `yontu-english` (English); `yontu` also works but its hooks and MCP server do not run in chat. Without a marketplace, each release attaches `yontu-plugin.zip`, `yontu-lite-plugin.zip` and `yontu-english-plugin.zip` for Add > Upload plugin, in releases made after 2026-12-09 (the English zip comes with the next English release).

## Organization (Team, Enterprise)

Organization sync reads only private or internal GitHub repositories, so an Owner keeps a one-file private copy:

1. Create a private repository in your GitHub account or organization.
2. Add [`org-marketplace/.claude-plugin/marketplace.json`](org-marketplace/.claude-plugin/marketplace.json) to it at the same path. Its entries are `git-subdir` sources that fetch `plugins/<name>` from this public repository.
3. In Organization settings > Plugins & skills, choose Add > Add marketplace > Sync from GitHub and pick that repository. Install the Claude GitHub App on it if asked.
4. Set who gets each plugin. A new yontu release arrives when you choose Re-sync, or on the next push to the private repository.

Tested on 2026-12-09 with a private repository holding only this file: all three plugins synced, and in Claude Code the same file installed them with their skills, hooks and MCP servers.

## yontu-english

The English skill uploads the same way:

```
scripts/package-skill.sh --skill yontu-english   # writes ./yontu-english-skill.zip
```

The zip holds one folder, `yontu-english/`, with `SKILL.md` inside it and a copy of yontu's linter code under `scripts/yontu/`, so its linter runs with code execution on. Release pages attach the same zip from release `yontu-english-v0.1.0` on. Not uploaded to claude.ai yet.

## Mobile apps (iOS, Android)

Anthropic's help pages do not say whether the iOS and Android apps run custom skills or sync them from claude.ai. Upload on the web, then ask for a Turkish text check in the mobile app to see if the skill triggers. Treat mobile as not tested until that works for you.

## MCP server

Planned: a remote server at `https://yontu.senrecep.com/mcp`, added in claude.ai as a custom connector. It is not live yet, and no release is set for it. Until then the MCP server runs only in clients that start a local process, such as Claude Desktop ([claude-desktop](../claude-desktop/)) and Claude Code.

## Hooks

None.

## Status

Zip layout checked with `unzip -l` and by running the linter from the unpacked zip. The upload itself, and behavior on mobile, were not run. Menu names come from Anthropic's help center and can change.
