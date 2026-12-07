#!/bin/sh
# Install the yontu (or yontu-english) skill into the skill folders of local agents.
# Dry run by default. Touches only the skill folders, never agent configs. No network.
# --profile standard|full also prints the hook and MCP config to merge by hand.
set -u

usage() {
	cat <<'EOF'
Usage: scripts/install.sh [agents] [--skill yontu|yontu-english] [--profile lite|standard|full]
                          [--apply] [--copy] [--force]

Agents (one or more):
  --claude        ~/.claude/skills/yontu
  --codex         ~/.agents/skills/yontu
  --cursor        ~/.cursor/skills/yontu
  --gemini        ~/.gemini/skills/yontu
  --antigravity   ~/.gemini/config/skills/yontu
  --hermes        ~/.hermes/skills/yontu
  --all           all of the above
  (with --skill yontu-english the folder is named yontu-english)

Profiles (what the agent loads; docs/CONTEXT.md lists the token cost):
  lite       skill only (default)
  standard   skill, plus the hook config to merge by hand
  full       skill, plus the hook and MCP server config to merge by hand

Options:
  --skill S     yontu (default, Turkish) or yontu-english (also --skill=S)
  --profile P   one of the profiles above (also --profile=P)
  --apply       make the changes (without it, only print what would happen)
  --copy        copy the skill instead of linking to this checkout
  --force       replace an existing skill folder at the target
  --help        show this text

Only the skill folder is written. Hook and MCP configs are printed, never written.
See integrations/<agent>/README.md.
EOF
}

here=$(cd "$(dirname "$0")" && pwd -P) || exit 1
root=$(dirname "$here")
if [ -z "${HOME:-}" ]; then
	echo "error: HOME is not set" >&2
	exit 1
fi

apply=0 copy=0 force=0 agents="" profile=lite skill=yontu
add() {
	case " $agents " in
	*" $1 "*) ;;
	*) agents="$agents $1" ;;
	esac
}

set_profile() {
	case "$1" in
	lite | standard | full) profile=$1 ;;
	*) echo "error: --profile takes lite, standard or full" >&2; exit 2 ;;
	esac
}

set_skill() {
	case "$1" in
	yontu | yontu-english) skill=$1 ;;
	*) echo "error: --skill takes yontu or yontu-english" >&2; exit 2 ;;
	esac
}

[ $# -eq 0 ] && { usage; exit 2; }
while [ $# -gt 0 ]; do
	arg=$1
	shift
	case "$arg" in
	--claude | --codex | --cursor | --gemini | --antigravity | --hermes) add "${arg#--}" ;;
	--all) for a in claude codex cursor gemini antigravity hermes; do add "$a"; done ;;
	--profile=*) set_profile "${arg#--profile=}" ;;
	--profile)
		if [ $# -eq 0 ]; then
			echo "error: --profile needs a value" >&2
			exit 2
		fi
		set_profile "$1"
		shift
		;;
	--skill=*) set_skill "${arg#--skill=}" ;;
	--skill)
		if [ $# -eq 0 ]; then
			echo "error: --skill needs a value" >&2
			exit 2
		fi
		set_skill "$1"
		shift
		;;
	--apply) apply=1 ;;
	--copy) copy=1 ;;
	--force) force=1 ;;
	-h | --help) usage; exit 0 ;;
	*) echo "error: unknown option $arg" >&2; usage >&2; exit 2 ;;
	esac
done
if [ -z "$agents" ]; then
	echo "error: name at least one agent, or --all" >&2
	exit 2
fi

# cp -RL for yontu-english: its scripts/yontu link to skills/yontu/scripts/yontu becomes files.
if [ "$skill" = yontu ]; then
	src="$root/skills/yontu" cli=yontu script=yontu cpflags=-R tools=YONTU_MCP_TOOLS nfull=9
else
	src="$root/english/yontu-english" cli=yontu-english script=yontu_english cpflags=-RL
	tools=YONTU_ENGLISH_MCP_TOOLS nfull=9
fi
if [ ! -f "$src/SKILL.md" ]; then
	echo "error: $src/SKILL.md not found" >&2
	exit 1
fi

target() {
	case "$1" in
	claude) echo "$HOME/.claude/skills/$skill" ;;
	codex) echo "$HOME/.agents/skills/$skill" ;;
	cursor) echo "$HOME/.cursor/skills/$skill" ;;
	gemini) echo "$HOME/.gemini/skills/$skill" ;;
	antigravity) echo "$HOME/.gemini/config/skills/$skill" ;;
	hermes) echo "$HOME/.hermes/skills/$skill" ;;
	esac
}

# Config to merge by hand: "<file under integrations/> -> <agent config>".
hook_config() {
	if [ "$skill" = yontu-english ]; then
		case "$1" in
		claude) echo "none outside the plugin. /plugin install yontu-english@yontu brings the skill, hooks and MCP server: use it instead of this skill folder, not with it" ;;
		codex) echo "codex/hooks.english.json (merge these events into ~/.codex/hooks.json)" ;;
		cursor) echo "cursor/hooks.english.json (merge these events into ~/.cursor/hooks.json)" ;;
		gemini) echo "gemini-cli/hooks.settings.english.json (merge these events into ~/.gemini/settings.json)" ;;
		antigravity) echo "antigravity/hooks.english.json (merge this block into ~/.gemini/config/hooks.json, set enabled: true)" ;;
		hermes) echo "none (Hermes has no feedback hook)" ;;
		esac
		return
	fi
	case "$1" in
	claude) echo "claude-code/README.md (hooks block) -> ~/.claude/settings.json" ;;
	codex) echo "codex/hooks.json -> ~/.codex/hooks.json" ;;
	cursor) echo "cursor/hooks.json -> ~/.cursor/hooks.json" ;;
	gemini) echo "gemini-cli/hooks.settings.json -> ~/.gemini/settings.json" ;;
	antigravity) echo "antigravity/hooks.json -> ~/.gemini/config/hooks.json (set enabled: true)" ;;
	hermes) echo "none (Hermes has no feedback hook)" ;;
	esac
}

mcp_config() {
	run_src=$src
	[ "$copy" -eq 1 ] && run_src=$2
	if [ "$skill" = yontu-english ]; then
		case "$1" in
		claude) echo "run: claude mcp add yontu-english -- python3 \"$run_src/scripts/yontu_english\" mcp" ;;
		codex) echo "codex/config.english.toml -> ~/.codex/config.toml" ;;
		gemini) echo "gemini-cli/settings.english.json -> ~/.gemini/settings.json" ;;
		*) echo "README.md, yontu-english section: the yontu entry with yontu-english mcp" ;;
		esac
		return
	fi
	case "$1" in
	claude) echo "run: claude mcp add yontu -- python3 \"$run_src/scripts/yontu\" mcp" ;;
	codex) echo "codex/config.toml -> ~/.codex/config.toml" ;;
	cursor) echo "cursor/mcp.json -> ~/.cursor/mcp.json" ;;
	gemini) echo "gemini-cli/settings.json -> ~/.gemini/settings.json" ;;
	antigravity) echo "antigravity/mcp_config.json -> ~/.gemini/config/mcp_config.json" ;;
	hermes) echo "hermes/config.yaml (mcp_servers) -> ~/.hermes/config.yaml" ;;
	esac
}

run() {
	if [ "$apply" -eq 1 ]; then
		"$@" || exit 1
	else
		echo "  would run: $*"
	fi
}

[ "$apply" -eq 1 ] || echo "Dry run. Add --apply to make these changes."
echo "Profile: $profile"
status=0
for agent in $agents; do
	dest=$(target "$agent")
	echo "$agent: $dest"
	if [ -L "$dest" ] && [ "$copy" -eq 0 ] && [ "$(readlink "$dest")" = "$src" ]; then
		echo "  already linked"
		continue
	fi
	if [ -e "$dest" ] || [ -L "$dest" ]; then
		if [ "$force" -eq 0 ]; then
			echo "  exists, left unchanged (use --force to replace)"
			status=1
			continue
		fi
		run rm -rf "$dest"
	fi
	run mkdir -p "$(dirname "$dest")"
	if [ "$copy" -eq 1 ]; then
		run cp "$cpflags" "$src" "$dest"
		if [ "$apply" -eq 1 ]; then
			# python -m build writes *.egg-info into the source folder
			find "$dest" \( -name __pycache__ -o -name '*.egg-info' \) -type d -prune -exec rm -rf {} + 2>/dev/null
		fi
	else
		run ln -s "$src" "$dest"
	fi
done

if [ "$profile" = lite ]; then
	cat <<EOF

Profile lite: the skill only, the smallest context cost. The skill calls the linter
through the shell, so it needs no MCP server. For hooks or MCP use --profile standard
or full, or see integrations/<agent>/README.md.
EOF
	exit "$status"
fi

echo
echo "Merge by hand. This script never edits agent configs. Files: $root/integrations/"
for agent in $agents; do
	echo "$agent:"
	echo "  hook: $(hook_config "$agent")"
	if [ "$profile" = full ]; then
		echo "  mcp:  $(mcp_config "$agent" "$(target "$agent")")"
	fi
done
echo
if [ "$copy" -eq 1 ]; then
	echo "The configs call '$cli'. Without a pip install, use 'python3 \"<skill folder above>/scripts/$script\"'"
else
	echo "The configs call '$cli'. Without a pip install, use 'python3 \"$src/scripts/$script\"'"
fi
echo "in its place, followed by 'hook ...' or 'mcp'."
if [ "$profile" = full ]; then
	echo "The MCP server lists 3 tools. Set $tools=full in its env for all $nfull."
	echo "In Claude Code the plugin gives all of this: /plugin marketplace add senrecep/yontu"
	[ "$skill" = yontu ] || echo "then /plugin install yontu-english@yontu, in place of the skill folder and the claude mcp add line, or the skill is listed twice"
fi
exit "$status"
