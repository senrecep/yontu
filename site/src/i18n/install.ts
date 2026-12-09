// Text for the install pages: /en/install/ (English) and /kurulum/ (Turkish).
// Text between backticks renders as inline code. Every command here was run on 2026-12-09 unless its note says it was not tested.

export type InstallLang = 'en' | 'tr';

interface Route {
  id: string;
  title: string;
  who: string;
  steps?: string[];
  code?: string;
  note?: string;
  link?: { href: string; label: string };
}

const releases = 'https://github.com/senrecep/yontu/releases/latest';
const integrations = 'https://github.com/senrecep/yontu/tree/main/integrations';
const orgFile = 'https://github.com/senrecep/yontu/blob/main/integrations/claude-ai/org-marketplace/.claude-plugin/marketplace.json';

export const install: Record<InstallLang, {
  htmlLang: string;
  title: string;
  description: string;
  heading: string;
  intro: string[];
  routes: Route[];
  copy: string;
  copied: string;
  home: string;
  contents: string;
  other: { href: string; label: string };
  path: string;
}> = {
  en: {
    htmlLang: 'en',
    title: 'Install yontu · Claude, Codex, Gemini CLI and other agents',
    description:
      'Install the yontu plugins for Turkish and English text in Claude Code, claude.ai, a Claude organization, Codex, Gemini CLI and other agents.',
    heading: 'Install yontu',
    intro: [
      'yontu ships as three plugins: yontu (Turkish, with the skill, the MCP server and the hooks), yontu-lite (Turkish, the skill only) and yontu-english (English).',
      'Install yontu or yontu-lite, not both. yontu-english can sit next to either. Everything runs offline with Python 3.9 or later.',
    ],
    routes: [
      {
        id: 'claude-code',
        title: 'Claude Code',
        who: 'Skill, MCP server, hooks and slash commands.',
        code: '/plugin marketplace add senrecep/yontu\n/plugin install yontu@yontu\n/plugin install yontu-english@yontu',
      },
      {
        id: 'claude-apps',
        title: 'claude.ai, Claude Desktop and Cowork',
        who: 'For yourself.',
        steps: [
          'Open Customize > Plugins, choose Add > Add marketplace and enter `senrecep/yontu`.',
          'Install yontu-lite for Turkish and yontu-english for English.',
        ],
        note: 'In chat, the skills and commands load; hooks and local MCP servers do not run there. Turn on code execution so the linter can run. Without a marketplace, download `yontu-lite-plugin.zip` or `yontu-english-plugin.zip` from the latest release and use Add > Upload plugin.',
        link: { href: releases, label: 'Latest release' },
      },
      {
        id: 'claude-org',
        title: 'A Claude organization (Team, Enterprise)',
        who: 'For an Owner who sets plugins for everyone.',
        steps: [
          'Create a private GitHub repository and add the file linked below to it as `.claude-plugin/marketplace.json`.',
          'In Organization settings > Plugins & skills, choose Add > Add marketplace > Sync from GitHub and pick the new repository. Install the Claude GitHub App on it if asked.',
          'Choose who gets each plugin: yontu-lite for chat users, yontu for Claude Code users, yontu-english for English writers.',
        ],
        note: 'Organization sync reads only private or internal repositories. The file points at the public plugin folders, so a new yontu release arrives when you choose Re-sync.',
        link: { href: orgFile, label: 'marketplace.json' },
      },
      {
        id: 'codex',
        title: 'Codex',
        who: 'Codex CLI.',
        code: 'codex plugin marketplace add senrecep/yontu\ncodex plugin add yontu-lite@yontu\ncodex plugin add yontu-english@yontu',
        note: 'Tested with Codex CLI 0.175.0: the skills load. The hooks and MCP servers are written for Claude Code and were not tested in Codex. ChatGPT lists plugins from OpenAI\'s directory, where yontu is not listed yet.',
      },
      {
        id: 'gemini',
        title: 'Gemini CLI',
        who: 'Turkish only: the skill and the MCP server.',
        code: 'gemini extensions install https://github.com/senrecep/yontu',
      },
      {
        id: 'other',
        title: 'Cursor, Copilot, Windsurf, OpenCode and other agents',
        who: 'Any agent that reads skill folders.',
        code: 'npx skills add senrecep/yontu',
        note: 'This copies the two skills only. For an agent\'s MCP server and hooks, use its folder in `integrations/`.',
        link: { href: integrations, label: 'Per-agent setup' },
      },
      {
        id: 'cli',
        title: 'Command line and any MCP client',
        who: 'The linters on PATH, and the MCP servers.',
        code: 'pipx install yontu yontu-english\nyontu lint metin.md\nyontu-english lint notes.md',
        note: 'MCP: run `yontu mcp` or `yontu-english mcp` as a stdio server, or `uvx yontu mcp` without an install.',
      },
    ],
    contents: 'Routes',
    copy: 'Copy',
    copied: 'Copied',
    home: 'yontu home',
    other: { href: 'kurulum/', label: 'Türkçe' },
    path: 'en/install/',
  },
  tr: {
    htmlLang: 'tr',
    title: 'yontu kurulumu · Claude, Codex, Gemini CLI ve diğer ajanlar',
    description:
      'Türkçe ve İngilizce metin için yontu eklentilerini Claude Code, claude.ai, Claude organizasyonu, Codex, Gemini CLI ve diğer ajanlara kurun.',
    heading: 'yontu kurulumu',
    intro: [
      'yontu üç eklentidir: yontu (Türkçe; skill, MCP sunucusu ve kancalar), yontu-lite (Türkçe, yalnız skill) ve yontu-english (İngilizce).',
      'yontu ile yontu-lite\'tan yalnız birini kurun. yontu-english ikisinin yanına da kurulabilir. Hepsi Python 3.9 ve üstüyle çevrim dışı çalışır.',
    ],
    routes: [
      {
        id: 'claude-code',
        title: 'Claude Code',
        who: 'Skill, MCP sunucusu, kancalar ve komutlar.',
        code: '/plugin marketplace add senrecep/yontu\n/plugin install yontu@yontu\n/plugin install yontu-english@yontu',
      },
      {
        id: 'claude-apps',
        title: 'claude.ai, Claude Desktop ve Cowork',
        who: 'Kendiniz için.',
        steps: [
          'Customize > Plugins bölümünde Add > Add marketplace seçin ve `senrecep/yontu` yazın.',
          'Türkçe için yontu-lite, İngilizce için yontu-english kurun.',
        ],
        note: 'Sohbette skill ve komutlar yüklenir; kancalar ve yerel MCP sunucuları orada çalışmaz. Denetleyicinin çalışması için kod çalıştırmayı açın. Marketplace eklemeden kurmak için son sürümden `yontu-lite-plugin.zip` ya da `yontu-english-plugin.zip` dosyasını indirip Add > Upload plugin ile yükleyin.',
        link: { href: releases, label: 'Son sürüm' },
      },
      {
        id: 'claude-org',
        title: 'Claude organizasyonu (Team, Enterprise)',
        who: 'Eklentileri herkes için ayarlayan yönetici (Owner) için.',
        steps: [
          'Özel (private) bir GitHub deposu açın ve aşağıdaki dosyayı `.claude-plugin/marketplace.json` adıyla ekleyin.',
          'Organization settings > Plugins & skills bölümünde Add > Add marketplace > Sync from GitHub seçip yeni depoyu gösterin. İstenirse Claude GitHub uygulamasını bu depoya kurun.',
          'Her eklentinin kime açılacağını seçin: sohbet kullananlara yontu-lite, Claude Code kullananlara yontu, İngilizce yazanlara yontu-english.',
        ],
        note: 'Organizasyon eşitlemesi yalnız özel (private) ya da kurum içi (internal) depoları okur. Bu dosya public eklenti klasörlerini gösterir; yeni bir yontu sürümü, Re-sync seçtiğinizde gelir.',
        link: { href: orgFile, label: 'marketplace.json' },
      },
      {
        id: 'codex',
        title: 'Codex',
        who: 'Codex CLI.',
        code: 'codex plugin marketplace add senrecep/yontu\ncodex plugin add yontu-lite@yontu\ncodex plugin add yontu-english@yontu',
        note: 'Codex CLI 0.175.0 ile denendi: skill\'ler yükleniyor. Kancalar ve MCP sunucuları Claude Code için yazıldı; Codex\'te denenmedi. ChatGPT eklentileri OpenAI\'ın dizininden alır; yontu henüz orada yok.',
      },
      {
        id: 'gemini',
        title: 'Gemini CLI',
        who: 'Yalnız Türkçe: skill ve MCP sunucusu.',
        code: 'gemini extensions install https://github.com/senrecep/yontu',
      },
      {
        id: 'other',
        title: 'Cursor, Copilot, Windsurf, OpenCode ve diğer ajanlar',
        who: 'Skill klasörü okuyan her ajan.',
        code: 'npx skills add senrecep/yontu',
        note: 'Bu komut yalnız iki skill\'i kopyalar. Bir ajanın MCP sunucusu ve kancaları için `integrations/` altındaki klasörüne bakın.',
        link: { href: integrations, label: 'Ajan başına kurulum' },
      },
      {
        id: 'cli',
        title: 'Komut satırı ve her MCP istemcisi',
        who: 'Denetleyiciler ve MCP sunucuları.',
        code: 'pipx install yontu yontu-english\nyontu lint metin.md\nyontu-english lint notes.md',
        note: 'MCP için `yontu mcp` ya da `yontu-english mcp` komutunu stdio sunucusu olarak çalıştırın; kurmadan denemek için `uvx yontu mcp`.',
      },
    ],
    contents: 'Kurulum yolları',
    copy: 'Kopyala',
    copied: 'Kopyalandı',
    home: 'yontu ana sayfa',
    other: { href: 'en/install/', label: 'English' },
    path: 'kurulum/',
  },
};
