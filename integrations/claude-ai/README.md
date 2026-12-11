# claude.ai (web) and Claude mobile apps

The skill works in claude.ai. The MCP server reaches claude.ai only as a remote server, added as a custom connector; the hosted one runs at `https://yontu.senrecep.com/mcp` (see [MCP server](#mcp-server)).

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

Customize > Plugins > Add > Add marketplace takes `senrecep/yontu`. Install `yontu-lite` (Turkish) and `yontu-english` (English); `yontu` also works but its hooks and MCP server do not run in chat. Without a marketplace, Add > Upload plugin takes a zip from the [releases](https://github.com/senrecep/yontu/releases): yontu releases since v0.15.0 attach `yontu-plugin.zip` and `yontu-lite-plugin.zip`, and yontu-english releases since yontu-english-v0.6.0 attach `yontu-english-plugin.zip`.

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

claude.ai connects only to remote MCP servers, over HTTPS on port 443. yontu has a Streamable HTTP mode (`yontu mcp --http`, `yontu-english mcp --http`) and a container that serves both, in [deploy/mcp](../../deploy/mcp/README.md). The hosted URLs are:

| Server | URL |
|---|---|
| yontu (Turkish) | `https://yontu.senrecep.com/mcp` |
| yontu-english | `https://yontu.senrecep.com/en/mcp` |

Both have been live since 2026-12-09. On that day both servers were added in a claude.ai organization: the dialog detected No sign-in, and a chat called all nine Turkish tools and the English `lint_text` and `compare_texts`.

These links open the dialog with the name and the URL filled in; you check them and choose Add:

| Server | Pro, Max, Ultra, Free | Team and Enterprise Owner |
|---|---|---|
| yontu | [Add yontu](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=yontu&connectorUrl=https%3A%2F%2Fyontu.senrecep.com%2Fmcp) | [Add for the organization](https://claude.ai/admin-settings/connectors?modal=add-custom-connector&connectorName=yontu&connectorUrl=https%3A%2F%2Fyontu.senrecep.com%2Fmcp) |
| yontu-english | [Add yontu-english](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=yontu-english&connectorUrl=https%3A%2F%2Fyontu.senrecep.com%2Fen%2Fmcp) | [Add for the organization](https://claude.ai/admin-settings/connectors?modal=add-custom-connector&connectorName=yontu-english&connectorUrl=https%3A%2F%2Fyontu.senrecep.com%2Fen%2Fmcp) |

Added by hand, claude.ai suggests a name from the domain (Senrecep MCP), so type `yontu` or `yontu-english` in the Name field.

To add one on Free, Pro, Max or Ultra:

1. Open Customize > Connectors and choose Add custom connector.
2. Enter the URL from the table and the name `yontu`. claude.ai detects No sign-in; the server has no authentication.
3. Turn the connector on in a chat from the `+` menu.

On Team and Enterprise an Owner or Primary Owner adds it once under Organization settings > Connectors (on Enterprise, a custom role that can manage libraries can too). Each member then clicks Connect, or the Owner turns on Auto-connect so members need no click. The URL of a connector cannot be edited later: you remove it and add it again, and members connect again.

A connector added this way works in claude.ai on the web, in Claude Desktop and in the Claude mobile apps, because Anthropic's cloud makes the connection, not the device. The Free plan allows one custom connector. Claude Code signed in with a claude.ai subscription loads the account's connectors too; with an API key it does not, and `claude mcp add --transport http yontu https://yontu.senrecep.com/mcp` adds the server directly.

Over HTTP all nine tools are listed, since a connector user cannot set `YONTU_MCP_TOOLS`. Every tool is read-only and carries a title and `readOnlyHint`. `deep` mode is off. One argument may hold at most 50,000 characters, with no run of more than 1,000 characters without whitespace, so a long URL or a data URI in the text is refused; remove it or run yontu locally. A call that takes longer than 20 seconds ends with an error. claude.ai cuts tool results at about 150,000 characters, so send long texts with many findings in parts. Full limits: [deploy/mcp](../../deploy/mcp/README.md).

Text you send to a remote connector leaves your device and reaches the server through Anthropic's cloud and the reverse proxy. The server keeps no text. It logs the method, the tool name, the status and the time taken, and for an error only the exception type, never the text or your address. For text that must stay on your machine, use the skill with code execution, or the stdio server in Claude Desktop or Claude Code.

## Hooks

None.

## Status

Zip layout checked with `unzip -l` and by running the linter from the unpacked zip. The upload itself, and behavior on mobile, were not run. The HTTP server was tested locally in its container (initialize, tools/list, tools/call on both paths, the error codes). On 2026-12-09 both servers were added as custom connectors in a claude.ai organization: claude.ai detected No sign-in, and a chat called all nine Turkish tools and the English `lint_text` and `compare_texts`. The connector was not tried in the mobile apps. Menu names come from Anthropic's help center and can change.
