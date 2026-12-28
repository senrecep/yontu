// Text for the install pages: /install/ (English) and /tr/install/ (Turkish).
// One entry per provider and surface. `gets` and the commands are shared by both
// languages, so a status changes in one place. `tested` is the date a route was
// run; `false` means the steps come from the vendor's documentation, read on
// DOCS_CHECKED, and were not run. Text between backticks renders as inline code.

export type InstallLang = 'en' | 'tr';

/** What a route gives you for one part (skill, hooks, MCP server). */
export type Get = 'yes' | 'no' | 'notyet' | 'local' | 'hand' | 'peragent' | 'unclear';

interface RouteText {
  title: string;
  who?: string;
  steps?: string[];
  note?: string;
}

interface Route {
  id: string;
  /** Skill, hooks, MCP server. */
  gets: [Get, Get, Get];
  code?: string;
  /** ISO date the route was run, or false for documented but not run. Omitted for yontu's own commands. */
  tested?: string | false;
  /** href is absolute, or a path under the site base. */
  links?: { href: string; en: string; tr: string }[];
  en: RouteText;
  tr: RouteText;
}

interface Provider {
  id: string;
  en: { title: string; intro?: string };
  tr: { title: string; intro?: string };
  routes: Route[];
}

export const DOCS_CHECKED = '2026-12-09';

const repo = 'https://github.com/senrecep/yontu';
const releases = `${repo}/releases/latest`;
const englishReleases = `${repo}/releases?q=yontu-english`;
const integrations = `${repo}/tree/main/integrations`;
const orgFile = `${repo}/blob/main/integrations/claude-ai/org-marketplace/.claude-plugin/marketplace.json`;
const claudeCode = '/plugin marketplace add senrecep/yontu\n/plugin install yontu@yontu\n/plugin install yontu-english@yontu';

export const providers: Provider[] = [
  {
    id: 'claude',
    en: {
      title: 'Claude',
      intro: 'On claude.ai, Claude Desktop and the mobile apps, plugins and skills belong to your account: add them once on the web or in Desktop. Chat runs the skill in Claude\'s code sandbox, so turn on code execution (Settings > Capabilities, "Code execution and file creation"; on Team and Enterprise an Owner turns it on for the organization).',
    },
    tr: {
      title: 'Claude',
      intro: 'claude.ai, Claude Desktop ve mobil uygulamalarda eklentiler ve skill\'ler hesabınıza bağlıdır: bir kez web\'de ya da Desktop\'ta ekleyin. Sohbet skill\'i Claude\'un kod ortamında çalıştırır; bu yüzden kod çalıştırmayı açın (Settings > Capabilities, "Code execution and file creation"; Team ve Enterprise planlarında organizasyon için bunu bir Owner açar).',
    },
    routes: [
      {
        id: 'claude-web',
        gets: ['yes', 'no', 'no'],
        tested: false,
        links: [
          { href: releases, en: 'Latest release', tr: 'Son sürüm' },
          { href: englishReleases, en: 'yontu-english releases', tr: 'yontu-english sürümleri' },
        ],
        en: {
          title: 'claude.ai on the web',
          steps: [
            'Open claude.ai/customize/plugins, choose Add > Add marketplace and enter `senrecep/yontu`.',
            'Install `yontu-lite` for Turkish and `yontu-english` for English.',
          ],
          note: 'Chat loads the skills, and the slash commands as skills. Hooks and local MCP servers do not run in chat, so `yontu-lite` is enough here. Without the marketplace: Add > Upload plugin takes `yontu-lite-plugin.zip` from the latest release, or upload the skill alone under Customize > Skills with `yontu-skill.zip`. For English, Add > Upload plugin takes `yontu-english-plugin.zip` from the latest yontu-english release.',
        },
        tr: {
          title: 'Web\'de claude.ai',
          steps: [
            'claude.ai/customize/plugins sayfasını açın, Add > Add marketplace seçin ve `senrecep/yontu` yazın.',
            'Türkçe için `yontu-lite`, İngilizce için `yontu-english` kurun.',
          ],
          note: 'Sohbet skill\'leri yükler, eğik çizgi komutlarını da skill olarak alır. Kancalar ve yerel MCP sunucuları sohbette çalışmaz; burada `yontu-lite` yeter. Marketplace eklemeden: Add > Upload plugin, son sürümdeki `yontu-lite-plugin.zip` dosyasını alır. Yalnız skill için Customize > Skills altında `yontu-skill.zip` yükleyin. İngilizce için Add > Upload plugin, son yontu-english sürümündeki `yontu-english-plugin.zip` dosyasını alır.',
        },
      },
      {
        id: 'claude-desktop',
        gets: ['yes', 'no', 'hand'],
        tested: false,
        links: [{ href: `${integrations}/claude-desktop`, en: 'Claude Desktop setup', tr: 'Claude Desktop ayarı' }],
        en: {
          title: 'Claude Desktop',
          who: 'macOS and Windows; Linux in beta.',
          steps: [
            'Use the same plugin page as on the web: Plugins in the sidebar, or Customize > Plugins. Plugins added on the web show up here too.',
          ],
          note: 'Desktop chat loads the same parts as web chat, so the plugin\'s MCP server does not start there. To run the MCP server, add `yontu mcp` to `claude_desktop_config.json` by hand; that config has not been run in Desktop.',
        },
        tr: {
          title: 'Claude Desktop',
          who: 'macOS ve Windows; Linux beta aşamasında.',
          steps: [
            'Web\'deki eklenti sayfasının aynısını kullanın: kenar çubuğunda Plugins ya da Customize > Plugins. Web\'de eklenen eklentiler burada da görünür.',
          ],
          note: 'Desktop sohbeti web sohbetiyle aynı parçaları yükler; eklentinin MCP sunucusu orada başlamaz. MCP sunucusu için `yontu mcp` komutunu `claude_desktop_config.json` dosyasına elle ekleyin; bu ayar Desktop\'ta denenmedi.',
        },
      },
      {
        id: 'claude-mobile',
        gets: ['yes', 'no', 'no'],
        tested: false,
        en: {
          title: 'Claude on iOS and Android',
          who: 'Uses what is already on your account.',
          note: 'Plugins and skills added on the web or in Desktop are available in mobile chat. Adding a marketplace, a plugin or a skill from the mobile apps is not documented. Code execution must be on, as on the web.',
        },
        tr: {
          title: 'iOS ve Android\'de Claude',
          who: 'Hesabınızda olanı kullanır.',
          note: 'Web\'de ya da Desktop\'ta eklenen eklentiler ve skill\'ler mobil sohbette de vardır. Mobil uygulamadan marketplace, eklenti ya da skill eklemek belgelenmemiş. Kod çalıştırma web\'deki gibi açık olmalı.',
        },
      },
      {
        id: 'cowork',
        gets: ['yes', 'yes', 'local'],
        tested: false,
        en: {
          title: 'Cowork',
          who: 'Pro, Max, Ultra, Team and Enterprise.',
          steps: ['Add plugins on the same Customize > Plugins page. Install `yontu` rather than `yontu-lite` if you want the hooks.'],
          note: 'Cowork loads skills, commands and hooks. A local MCP server loads only when the Cowork session runs on your computer; a cloud task reaches it only while Claude Desktop is open.',
        },
        tr: {
          title: 'Cowork',
          who: 'Pro, Max, Ultra, Team ve Enterprise.',
          steps: ['Eklentileri aynı Customize > Plugins sayfasından ekleyin. Kancaları istiyorsanız `yontu-lite` yerine `yontu` kurun.'],
          note: 'Cowork skill\'leri, komutları ve kancaları yükler. Yerel MCP sunucusu yalnız Cowork oturumu sizin bilgisayarınızda çalışırken yüklenir; bulutta çalışan bir görev ona ancak Claude Desktop açıkken ulaşır.',
        },
      },
      {
        id: 'claude-code',
        gets: ['yes', 'yes', 'yes'],
        code: claudeCode,
        tested: '2026-12-09',
        en: {
          title: 'Claude Code in the terminal',
          note: 'Every part loads: skill, hooks, MCP server and slash commands. Install `yontu` or `yontu-lite`, not both. From the shell: `claude plugin install yontu --marketplace senrecep/yontu` (Claude Code 2.1.292 or later; this form was not tested).',
        },
        tr: {
          title: 'Terminalde Claude Code',
          note: 'Bütün parçalar yüklenir: skill, kancalar, MCP sunucusu ve komutlar. `yontu` ile `yontu-lite` eklentilerinden yalnız birini kurun. Kabuktan: `claude plugin install yontu --marketplace senrecep/yontu` (Claude Code 2.1.292 ve üstü; bu biçim denenmedi).',
        },
      },
      {
        id: 'claude-code-apps',
        gets: ['yes', 'yes', 'yes'],
        tested: false,
        en: {
          title: 'Claude Code desktop app and IDE extensions',
          steps: [
            'Desktop app, Code tab: in a local or SSH session, open + next to the prompt box > Add plugins and install from the `senrecep/yontu` marketplace.',
            'VS Code: type `/plugins` in the Claude Code panel to open Manage plugins.',
            'JetBrains: use the terminal commands above.',
          ],
          note: 'The terminal, the desktop app\'s local sessions and the VS Code extension share the same settings files, so a user-scope install in one shows up in the others.',
        },
        tr: {
          title: 'Claude Code masaüstü uygulaması ve IDE eklentileri',
          steps: [
            'Masaüstü uygulaması, Code sekmesi: yerel ya da SSH oturumunda istem kutusunun yanındaki + > Add plugins ile `senrecep/yontu` marketplace\'inden kurun.',
            'VS Code: Claude Code panelinde `/plugins` yazıp Manage plugins ekranını açın.',
            'JetBrains: yukarıdaki terminal komutlarını kullanın.',
          ],
          note: 'Terminal, masaüstü uygulamasının yerel oturumları ve VS Code eklentisi aynı ayar dosyalarını kullanır; birinde kullanıcı kapsamında yapılan kurulum ötekilerde de görünür.',
        },
      },
      {
        id: 'claude-code-web',
        gets: ['yes', 'unclear', 'unclear'],
        tested: false,
        en: {
          title: 'Claude Code on the web',
          steps: ['Add the plugins to your claude.ai account (claude.ai/customize/plugins), then start a new session.'],
          note: 'Cloud sessions get plugins only from the claude.ai account. Plugins installed on your machine, and marketplaces listed in a repository\'s `.claude/settings.json`, do not carry over. The docs say which parts of a synced plugin load only for terminal sessions, not for cloud ones, so hooks and MCP here are unclear.',
        },
        tr: {
          title: 'Web\'de Claude Code',
          steps: ['Eklentileri claude.ai hesabınıza ekleyin (claude.ai/customize/plugins), sonra yeni bir oturum açın.'],
          note: 'Bulut oturumları eklentileri yalnız claude.ai hesabından alır. Bilgisayarınızda kurulu eklentiler ve bir deponun `.claude/settings.json` dosyasındaki marketplace\'ler oraya geçmez. Eşitlenen bir eklentinin hangi parçalarının yüklendiğini belgeler yalnız terminal oturumları için sayar; kancalar ve MCP burada belirsiz.',
        },
      },
      {
        id: 'claude-org',
        gets: ['yes', 'yes', 'yes'],
        tested: '2026-12-09',
        links: [{ href: orgFile, en: 'marketplace.json', tr: 'marketplace.json' }],
        en: {
          title: 'Team and Enterprise organizations',
          who: 'For an Owner who sets plugins for everyone. Hooks and MCP run in Claude Code and Cowork; chat gets the skills.',
          steps: [
            'Create a private GitHub repository and add the file linked below to it as `.claude-plugin/marketplace.json`.',
            'In Organization settings > Plugins & skills, choose Add > Add marketplace > Sync from GitHub and pick the new repository. Install the Claude GitHub App on it if asked.',
            'Choose who gets each plugin: `yontu-lite` for chat users, `yontu` for Claude Code users, `yontu-english` for English writers.',
          ],
          note: 'Organization sync reads only private or internal repositories. The file points at the public plugin folders, so a new yontu release arrives when you choose Re-sync. Instead of syncing, an Owner can also choose Add > Upload a plugin with a plugin zip from the latest release; that route was not tested.',
        },
        tr: {
          title: 'Team ve Enterprise organizasyonları',
          who: 'Eklentileri herkes için ayarlayan Owner için. Kancalar ve MCP, Claude Code ve Cowork\'te çalışır; sohbet skill\'leri alır.',
          steps: [
            'Özel (private) bir GitHub deposu açın ve aşağıdaki dosyayı `.claude-plugin/marketplace.json` adıyla ekleyin.',
            'Organization settings > Plugins & skills bölümünde Add > Add marketplace > Sync from GitHub seçip yeni depoyu gösterin. İstenirse Claude GitHub uygulamasını bu depoya kurun.',
            'Her eklentinin kime açılacağını seçin: sohbet kullananlara `yontu-lite`, Claude Code kullananlara `yontu`, İngilizce yazanlara `yontu-english`.',
          ],
          note: 'Organizasyon eşitlemesi yalnız özel (private) ya da kurum içi (internal) depoları okur. Bu dosya açık eklenti klasörlerini gösterir; yeni bir yontu sürümü, Re-sync seçtiğinizde gelir. Owner, eşitleme yerine Add > Upload a plugin ile son sürümdeki bir eklenti zip\'ini de yükleyebilir; bu yol denenmedi.',
        },
      },
      {
        id: 'claude-connector',
        gets: ['no', 'no', 'yes'],
        tested: '2026-12-09',
        links: [
          { href: 'https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=yontu&connectorUrl=https%3A%2F%2Fyontu.senrecep.com%2Fmcp', en: 'Add yontu (Turkish)', tr: 'yontu\'yu ekle (Türkçe)' },
          { href: 'https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=yontu-english&connectorUrl=https%3A%2F%2Fyontu.senrecep.com%2Fen%2Fmcp', en: 'Add yontu-english', tr: 'yontu-english\'i ekle' },
          { href: 'https://claude.ai/admin-settings/connectors?modal=add-custom-connector&connectorName=yontu&connectorUrl=https%3A%2F%2Fyontu.senrecep.com%2Fmcp', en: 'Owner: add yontu for the organization', tr: 'Owner: yontu\'yu organizasyona ekle' },
          { href: 'https://claude.ai/admin-settings/connectors?modal=add-custom-connector&connectorName=yontu-english&connectorUrl=https%3A%2F%2Fyontu.senrecep.com%2Fen%2Fmcp', en: 'Owner: add yontu-english for the organization', tr: 'Owner: yontu-english\'i organizasyona ekle' },
          { href: 'privacy/', en: 'Privacy of the hosted server', tr: 'Barındırılan sunucunun gizliliği' },
          { href: 'terms/', en: 'Terms of the hosted server', tr: 'Barındırılan sunucunun kullanım koşulları' },
        ],
        en: {
          title: 'Remote connector',
          who: 'The MCP server for chat on the web, in Desktop and on mobile, with nothing to install. `https://yontu.senrecep.com/mcp` checks Turkish, `https://yontu.senrecep.com/en/mcp` English.',
          steps: [
            'Pro, Max and Ultra: open one of the Add links below. It fills in the name and the URL; check them and choose Add. By hand: Customize > Connectors > Add custom connector, paste a URL and type the name `yontu`, because claude.ai suggests a name from the domain instead. A Free account can add one custom connector.',
            'Team and Enterprise: an Owner opens one of the Owner links below, or adds it in Organization settings > Connectors. Each member then chooses Connect, or the Owner turns on Auto-connect.',
          ],
          note: 'Added in a claude.ai organization on 2026-12-09: claude.ai detected No sign-in, and a chat called all nine Turkish tools and the English `lint_text` and `compare_texts`. It needs no sign-in. A connector added on the web or in Desktop also works in Cowork, in the mobile apps, and in Claude Code when it is signed in with a claude.ai subscription.',
        },
        tr: {
          title: 'Uzak bağlayıcı',
          who: 'Web\'de, Desktop\'ta ve mobilde sohbet için MCP sunucusu; kurulacak bir şey yok. `https://yontu.senrecep.com/mcp` Türkçeyi, `https://yontu.senrecep.com/en/mcp` İngilizceyi denetler.',
          steps: [
            'Pro, Max ve Ultra: aşağıdaki ekleme bağlantılarından birini açın. Bağlantı adı ve adresi doldurur; ikisine bakıp Add seçin. Elle eklemek için Customize > Connectors > Add custom connector seçip adresi yapıştırın ve ad olarak `yontu` yazın; claude.ai adı alan adından türetir. Free hesap bir özel bağlayıcı ekleyebilir.',
            'Team ve Enterprise: bir Owner aşağıdaki Owner bağlantılarından birini açar ya da bağlayıcıyı Organization settings > Connectors bölümünde ekler. Her üye sonra Connect seçer; Owner isterse Auto-connect ayarını açar.',
          ],
          note: '2026-12-09\'da bir claude.ai organizasyonuna eklendi: claude.ai giriş gerekmediğini (No sign-in) kendisi buldu. Bir sohbette dokuz Türkçe aracın hepsi ile İngilizce `lint_text` ve `compare_texts` çağrıldı. Oturum açma istemez. Web\'de ya da Desktop\'ta eklenen bağlayıcı Cowork\'te, mobil uygulamalarda ve claude.ai aboneliğiyle oturum açmış Claude Code\'da da çalışır.',
        },
      },
    ],
  },
  {
    id: 'openai',
    en: {
      title: 'ChatGPT and Codex',
      intro: 'yontu is not in OpenAI\'s plugin directory. What works today depends on your plan and on where you use it.',
    },
    tr: {
      title: 'ChatGPT ve Codex',
      intro: 'yontu, OpenAI\'ın eklenti dizininde yok. Bugün neyin çalıştığı planınıza ve nerede kullandığınıza bağlı.',
    },
    routes: [
      {
        id: 'chatgpt',
        gets: ['no', 'no', 'unclear'],
        tested: false,
        en: {
          title: 'ChatGPT on the web, desktop and mobile',
          who: 'Personal plans.',
          note: 'OpenAI documents the GitHub import and the skill upload below for workspaces only; Plus and Pro are not mentioned. The mobile apps use only plugins already on the account. A custom MCP server must be remote and is added on the web; OpenAI documents it for Business, Enterprise and Edu, so on those plans the hosted servers `https://yontu.senrecep.com/mcp` and `https://yontu.senrecep.com/en/mcp` can be added as a custom MCP server. Not tested in ChatGPT.',
        },
        tr: {
          title: 'Web\'de, masaüstünde ve mobilde ChatGPT',
          who: 'Kişisel planlar.',
          note: 'OpenAI aşağıdaki GitHub içe aktarmasını ve skill yüklemeyi yalnız çalışma alanları (workspace) için anlatır; Plus ve Pro anılmaz. Mobil uygulamalar yalnız hesapta kurulu eklentileri kullanır. Özel bir MCP sunucusu uzak olmalı ve web\'den eklenir; OpenAI bunu Business, Enterprise ve Edu için anlatır. Bu planlarda barındırılan `https://yontu.senrecep.com/mcp` ve `https://yontu.senrecep.com/en/mcp` sunucuları özel MCP sunucusu olarak eklenebilir. ChatGPT\'de denenmedi.',
        },
      },
      {
        id: 'chatgpt-workspace',
        gets: ['yes', 'no', 'unclear'],
        tested: false,
        en: {
          title: 'ChatGPT workspace: import from GitHub',
          who: 'For workspace admins.',
          steps: [
            'Admin console > your workspace > Plugins > Add > Import marketplace.',
            'Source: `https://github.com/senrecep/yontu`. Leave Path empty; the marketplace file sits at the root. Authorize GitHub when asked.',
            'Open each plugin and set its installation policy; the import does not set it.',
          ],
          note: 'A plugin that declares an MCP server gets the Desktop only label, so `yontu` and `yontu-english` run only in the desktop app, and `yontu-lite` also runs on the web and mobile. Plugin hooks do not run in cloud tasks. The sync runs daily. On the web, the hosted servers `https://yontu.senrecep.com/mcp` and `https://yontu.senrecep.com/en/mcp` can be added as a custom MCP server instead; not tested in ChatGPT.',
        },
        tr: {
          title: 'ChatGPT çalışma alanı: GitHub\'dan içe aktarma',
          who: 'Çalışma alanı yöneticileri için.',
          steps: [
            'Admin console > çalışma alanınız > Plugins > Add > Import marketplace.',
            'Source: `https://github.com/senrecep/yontu`. Path boş kalsın; marketplace dosyası kök dizinde. İstenince GitHub\'a izin verin.',
            'Her eklentiyi açıp kurulum kuralını (installation policy) seçin; içe aktarma bunu kendisi ayarlamaz.',
          ],
          note: 'MCP sunucusu tanımlayan bir eklenti Desktop only etiketi alır: `yontu` ve `yontu-english` yalnız masaüstü uygulamasında, `yontu-lite` web\'de ve mobilde de çalışır. Eklenti kancaları bulut görevlerinde çalışmaz. Eşitleme her gün yapılır. Web\'de bunun yerine barındırılan `https://yontu.senrecep.com/mcp` ve `https://yontu.senrecep.com/en/mcp` sunucuları özel MCP sunucusu olarak eklenebilir; ChatGPT\'de denenmedi.',
        },
      },
      {
        id: 'chatgpt-skill',
        gets: ['yes', 'no', 'no'],
        tested: false,
        links: [
          { href: releases, en: 'Latest release', tr: 'Son sürüm' },
          { href: englishReleases, en: 'yontu-english releases', tr: 'yontu-english sürümleri' },
        ],
        en: {
          title: 'ChatGPT: upload the skill',
          who: 'Business, Enterprise, Healthcare and Edu.',
          steps: ['Sidebar > Plugins > Skills tab > Add > Upload from your computer, and pick `yontu-skill.zip` (or `yontu-english-skill.zip` from the yontu-english release).'],
          note: 'Admins allow this with the "Enable skill uploading" permission. Each upload is scanned before it is available. OpenAI does not state the package format.',
        },
        tr: {
          title: 'ChatGPT: skill yükleme',
          who: 'Business, Enterprise, Healthcare ve Edu.',
          steps: ['Kenar çubuğu > Plugins > Skills sekmesi > Add > Upload from your computer seçip `yontu-skill.zip` dosyasını (ya da yontu-english sürümündeki `yontu-english-skill.zip` dosyasını) seçin.'],
          note: 'Yöneticiler buna "Enable skill uploading" izniyle olanak verir. Her yükleme kullanıma açılmadan önce taranır. OpenAI paket biçimini belirtmiyor.',
        },
      },
      {
        id: 'codex',
        gets: ['yes', 'yes', 'yes'],
        code: 'codex plugin marketplace add senrecep/yontu\ncodex plugin add yontu@yontu\ncodex plugin add yontu-english@yontu',
        tested: '2026-12-09',
        links: [{ href: `${integrations}/codex`, en: 'Codex MCP and hooks by hand', tr: 'Codex için elle MCP ve kanca' }],
        en: {
          title: 'Codex CLI',
          note: 'Run with Codex CLI 0.175.0: the plugins list their skills, both MCP servers answer, and all five hooks resolve to real files. Codex asks you to trust new hooks: review them in `/hooks`. The slash commands do not show up in Codex. For a skill without hooks or MCP, add `yontu-lite@yontu` instead of `yontu@yontu`.',
        },
        tr: {
          title: 'Codex CLI',
          note: 'Codex CLI 0.175.0 ile çalıştırıldı: eklentiler skill\'lerini listeliyor, iki MCP sunucusu da yanıt veriyor ve beş kancanın hepsi gerçek dosyalara çıkıyor. Codex yeni kancalara güvenmenizi ister; onları `/hooks` içinde onaylayın. Komutlar Codex\'te görünmez. Kanca ve MCP olmadan yalnız skill için `yontu@yontu` yerine `yontu-lite@yontu` ekleyin.',
        },
      },
      {
        id: 'codex-desktop',
        gets: ['yes', 'yes', 'yes'],
        tested: false,
        en: {
          title: 'Codex in the ChatGPT desktop app',
          who: 'macOS and Windows; Linux in preview.',
          note: 'Since July 9, 2026, Codex is a view of the ChatGPT desktop app. It shares `~/.codex/config.toml` with the CLI, so an MCP server added with `codex mcp add` works here too. The app also lists the plugins of a `.claude-plugin/marketplace.json` at the root of an open repository, and loads skills from `~/.agents/skills`. Plugins installed with the CLI share the same Codex home, so their hooks and MCP servers should load here too (not tested).',
        },
        tr: {
          title: 'ChatGPT masaüstü uygulamasında Codex',
          who: 'macOS ve Windows; Linux ön izlemede.',
          note: '9 Temmuz 2026\'dan beri Codex, ChatGPT masaüstü uygulamasının bir görünümü. CLI ile aynı `~/.codex/config.toml` dosyasını kullanır; `codex mcp add` ile eklenen MCP sunucusu burada da çalışır. Uygulama, açık bir deponun kökündeki `.claude-plugin/marketplace.json` dosyasının eklentilerini listeler ve `~/.agents/skills` altındaki skill\'leri yükler. CLI ile kurulan eklentiler aynı Codex klasörünü kullanır; kancaları ve MCP sunucuları burada da yüklenmeli (denenmedi).',
        },
      },
      {
        id: 'codex-ide',
        gets: ['yes', 'unclear', 'hand'],
        code: 'npx skills add senrecep/yontu -g -a codex\ncodex mcp add yontu -- yontu mcp',
        tested: false,
        en: {
          title: 'Codex IDE extension',
          note: 'The extension does not install plugins. It reads skills from `~/.agents/skills` and MCP servers from the shared `config.toml`. The `codex mcp add` line needs `pipx install yontu` first. Whether the extension runs hooks is not documented.',
        },
        tr: {
          title: 'Codex IDE eklentisi',
          note: 'Bu eklenti eklenti kurmaz. Skill\'leri `~/.agents/skills` altından, MCP sunucularını ortak `config.toml` dosyasından okur. `codex mcp add` satırından önce `pipx install yontu` gerekir. Eklentinin kanca çalıştırıp çalıştırmadığı belgelenmemiş.',
        },
      },
    ],
  },
  {
    id: 'google',
    en: {
      title: 'Google',
      intro: 'Since June 18, 2026, Antigravity CLI replaces Gemini CLI for personal Google accounts. Gemini CLI stays for Gemini Code Assist Standard and Enterprise licenses and for paid Gemini API keys.',
    },
    tr: {
      title: 'Google',
      intro: '18 Haziran 2026\'dan beri kişisel Google hesaplarında Gemini CLI\'ın yerini Antigravity CLI aldı. Gemini CLI, ücretli Gemini Code Assist lisanslarında ve ücretli Gemini API anahtarlarında sürüyor.',
    },
    routes: [
      {
        id: 'gemini-app',
        gets: ['yes', 'no', 'unclear'],
        tested: false,
        links: [{ href: releases, en: 'Latest release', tr: 'Son sürüm' }],
        en: {
          title: 'Gemini app on the web, Mac and mobile',
          who: 'Personal accounts, age 18 or over.',
          steps: [
            'Download `yontu-skill.zip` from the latest release.',
            'On gemini.google.com or in the Mac app: Customize > Skills > Create > Upload, pick the zip, review it, then choose Create.',
          ],
          note: 'Upload works on the web and in the Mac app; the mobile apps can use the skill once it exists. Whether the app runs the bundled Python linter is not documented, so the skill may work from its written rules alone. Users in the US with a personal account can add `https://yontu.senrecep.com/en/mcp` under Settings > Connected Apps > Custom apps. Google lists custom apps as English only. Not tested.',
        },
        tr: {
          title: 'Web\'de, Mac\'te ve mobilde Gemini uygulaması',
          who: 'Kişisel hesaplar, 18 yaş ve üstü.',
          steps: [
            'Son sürümden `yontu-skill.zip` dosyasını indirin.',
            'gemini.google.com\'da ya da Mac uygulamasında: Customize > Skills > Create > Upload ile zip\'i seçin, gözden geçirip Create seçin.',
          ],
          note: 'Yükleme web\'de ve Mac uygulamasında yapılır; skill oluşunca mobil uygulamalar da onu kullanabilir. Uygulamanın skill içindeki Python denetleyicisini çalıştırıp çalıştırmadığı belgelenmemiş; skill yalnız yazılı kurallarıyla çalışabilir. ABD\'deki kişisel hesaplar `https://yontu.senrecep.com/en/mcp` adresini Settings > Connected Apps > Custom apps altından ekleyebilir. Google özel uygulamaları yalnız İngilizce için sunuyor. Denenmedi.',
        },
      },
      {
        id: 'antigravity',
        gets: ['yes', 'unclear', 'yes'],
        code: 'agy plugin import claude',
        tested: false,
        en: {
          title: 'Antigravity CLI and IDE',
          steps: ['Install the plugins in Claude Code first (above), then run the import. It copies every enabled user-scope Claude Code plugin. From a clone, `agy plugin import /path/to/yontu/plugins/yontu` imports one folder.'],
          note: 'The import copies the skills, turns slash commands into skills and moves the MCP config over. It maps only the hook events Antigravity supports, and Antigravity has no SessionEnd event, so which yontu hooks survive is unclear. `agy plugin install` from a GitHub URL needs a plugin manifest at the repository root, which yontu does not have.',
        },
        tr: {
          title: 'Antigravity CLI ve IDE',
          steps: ['Önce eklentileri Claude Code\'a kurun (yukarıda), sonra içe aktarmayı çalıştırın. Komut, kullanıcı kapsamında etkin olan bütün Claude Code eklentilerini kopyalar. Bir klondan `agy plugin import /path/to/yontu/plugins/yontu` tek bir klasörü aktarır.'],
          note: 'İçe aktarma skill\'leri kopyalar, komutları skill\'e çevirir ve MCP ayarını taşır. Kancalardan yalnız Antigravity\'nin desteklediği olayları çevirir; Antigravity\'de SessionEnd olayı yok, yontu kancalarından hangilerinin kaldığı belirsiz. GitHub adresinden `agy plugin install`, depo kökünde bir eklenti tanımı ister; yontu\'da bu yok.',
        },
      },
      {
        id: 'gemini',
        gets: ['yes', 'hand', 'yes'],
        code: 'gemini extensions install https://github.com/senrecep/yontu',
        tested: '2026-11-06',
        links: [{ href: `${integrations}/gemini-cli`, en: 'Gemini CLI setup', tr: 'Gemini CLI ayarı' }],
        en: {
          title: 'Gemini CLI',
          who: 'Code Assist Standard and Enterprise, and paid API keys.',
          note: 'The extension is Turkish only: the `yontu` skill and MCP server, without hooks. For English, add the skill with `npx skills add senrecep/yontu -g -a gemini-cli` (not tested); the hooks and the English MCP server are set up by hand.',
        },
        tr: {
          title: 'Gemini CLI',
          who: 'Ücretli Code Assist lisansları ve ücretli API anahtarları.',
          note: 'Uzantı yalnız Türkçedir: `yontu` skill\'i ve MCP sunucusu, kancasız. İngilizce için skill\'i `npx skills add senrecep/yontu -g -a gemini-cli` ile ekleyin (denenmedi); kancalar ve İngilizce MCP sunucusu elle ayarlanır.',
        },
      },
    ],
  },
  {
    id: 'cursor',
    en: { title: 'Cursor' },
    tr: { title: 'Cursor' },
    routes: [
      {
        id: 'cursor-plugin',
        gets: ['yes', 'hand', 'unclear'],
        code: 'npx plugins add senrecep/yontu -t cursor',
        tested: false,
        links: [{ href: `${integrations}/cursor`, en: 'Cursor hooks and MCP by hand', tr: 'Cursor için elle kanca ve MCP' }],
        en: {
          title: 'Cursor',
          note: 'Cursor reads skills from `~/.cursor/skills`, `~/.agents/skills` and `~/.claude/skills`, so a Claude Code install reaches it too, and `npx skills add senrecep/yontu -g -a cursor` copies the skills alone. Cursor uses its own hook event names and a root `mcp.json`, which yontu\'s plugins do not carry for hooks yet. The plugins now have a root Agent Plugins `plugin.json` and `mcp.json`, which Cursor accepts; whether Cursor starts that MCP server was not tested. Until then add the hooks by hand.',
        },
        tr: {
          title: 'Cursor',
          note: 'Cursor skill\'leri `~/.cursor/skills`, `~/.agents/skills` ve `~/.claude/skills` altından okur; Claude Code kurulumu ona da ulaşır. Yalnız skill\'ler için `npx skills add senrecep/yontu -g -a cursor` yeter. Cursor kendi kanca olay adlarını ve kökte bir `mcp.json` dosyası kullanır; yontu eklentilerinde kanca için bunlar henüz yok. Eklentilerde artık Cursor\'ın kabul ettiği kök Agent Plugins `plugin.json` ve `mcp.json` dosyaları var; Cursor\'ın bu MCP sunucusunu başlatıp başlatmadığı denenmedi. O zamana kadar kancaları elle ekleyin.',
        },
      },
    ],
  },
  {
    id: 'copilot',
    en: { title: 'VS Code and GitHub Copilot' },
    tr: { title: 'VS Code ve GitHub Copilot' },
    routes: [
      {
        id: 'vscode',
        gets: ['yes', 'unclear', 'unclear'],
        code: '"chat.plugins.enabled": true,\n"chat.plugins.marketplaces": ["senrecep/yontu"]',
        tested: false,
        en: {
          title: 'VS Code with GitHub Copilot',
          steps: ['Add these two lines to your VS Code user settings, then install `yontu` and `yontu-english` from that marketplace. The marketplace setting is experimental.'],
          note: 'VS Code reads the root Agent Plugins `plugin.json` and `mcp.json` first. Hooks and commands come only from `com.github.copilot/`, which holds the post-edit hook, so the Stop hooks (and the session-end hook of yontu) do not load. Not tested.',
        },
        tr: {
          title: 'GitHub Copilot ile VS Code',
          steps: ['Bu iki satırı VS Code kullanıcı ayarlarınıza ekleyin, sonra o marketplace\'ten `yontu` ve `yontu-english` kurun. Marketplace ayarı deneme aşamasında.'],
          note: 'VS Code önce kökteki Agent Plugins `plugin.json` ve `mcp.json` dosyalarını okur. Kancaları ve komutları yalnız `com.github.copilot/` klasöründen alır; orada yalnız düzenleme sonrası kancası var, yanıt sonu kancaları (ve yontu\'nun oturum sonu kancası) yüklenmez. Denenmedi.',
        },
      },
      {
        id: 'copilot-cli',
        gets: ['yes', 'unclear', 'unclear'],
        code: 'copilot plugin marketplace add senrecep/yontu\ncopilot plugin install yontu@yontu\ncopilot plugin install yontu-english@yontu',
        tested: '2026-12-09',
        en: {
          title: 'GitHub Copilot CLI',
          note: 'Copilot CLI 1.0.123 installed the plugins on 2026-12-09 and registered their MCP servers from `mcp.json`. It reads hooks from `com.github.copilot/hooks/hooks.json`, which carries the post-edit hook; no Copilot session ran it.',
        },
        tr: {
          title: 'GitHub Copilot CLI',
          note: 'Copilot CLI 1.0.123, 2026-12-09\'da eklentileri kurdu ve MCP sunucularını `mcp.json` dosyasından kaydetti. Kancaları `com.github.copilot/hooks/hooks.json` dosyasından okur; bu dosyada düzenleme sonrası kancası var ama bir Copilot oturumunda çalıştırılmadı.',
        },
      },
    ],
  },
  {
    id: 'devin',
    en: { title: 'Windsurf and Devin' },
    tr: { title: 'Windsurf ve Devin' },
    routes: [
      {
        id: 'devin-plugin',
        gets: ['yes', 'notyet', 'yes'],
        code: 'devin plugins install senrecep/yontu#plugins/yontu\ndevin plugins install senrecep/yontu#plugins/yontu-english',
        tested: false,
        en: {
          title: 'Windsurf and Devin',
          note: 'Windsurf\'s docs now live under Devin. Devin reads `.claude-plugin/plugin.json` and the plugin\'s `.mcp.json`. It looks for hooks in a `hooks.json` at the plugin root, while yontu keeps them in `hooks/hooks.json`, so the hooks do not load yet.',
        },
        tr: {
          title: 'Windsurf ve Devin',
          note: 'Windsurf belgeleri artık Devin altında. Devin, `.claude-plugin/plugin.json` dosyasını ve eklentinin `.mcp.json` dosyasını okur. Kancaları eklenti kökündeki bir `hooks.json` dosyasında arar; yontu onları `hooks/hooks.json` içinde tutar, bu yüzden kancalar henüz yüklenmez.',
        },
      },
    ],
  },
  {
    id: 'other',
    en: { title: 'Other agents that read skill folders' },
    tr: { title: 'Skill klasörü okuyan öbür ajanlar' },
    routes: [
      {
        id: 'skill-folders',
        gets: ['yes', 'no', 'hand'],
        code: 'npx skills add senrecep/yontu',
        tested: false,
        links: [{ href: integrations, en: 'Per-agent setup', tr: 'Ajan başına kurulum' }],
        en: {
          title: 'OpenCode, Cline, Zed, Junie, Kiro, Amp and others',
          note: 'The command asks which agents to install for and copies both skills, `yontu` and `yontu-english`, into each agent\'s skill folder. Add the MCP server from the agent\'s folder in `integrations/`, or with `npx add-mcp` (below).',
        },
        tr: {
          title: 'OpenCode, Cline, Zed, Junie, Kiro, Amp ve ötekiler',
          note: 'Komut hangi ajanlar için kurulacağını sorar ve `yontu` ve `yontu-english` adlı iki skill\'i her ajanın skill klasörüne kopyalar. MCP sunucusunu ajanın `integrations/` altındaki klasöründen ya da `npx add-mcp` ile (aşağıda) ekleyin.',
        },
      },
    ],
  },
  {
    id: 'all',
    en: { title: 'Every agent at once' },
    tr: { title: 'Bütün ajanlara birden' },
    routes: [
      {
        id: 'npx-plugins',
        gets: ['yes', 'peragent', 'peragent'],
        code: 'npx plugins add senrecep/yontu',
        tested: false,
        en: {
          title: 'npx plugins add',
          who: 'Skills, hooks and MCP servers.',
          note: 'It installs whole plugins into every agent it finds on your PATH, among them Claude Code, Cursor, Codex, GitHub Copilot CLI and VS Code; `-t <agent>` picks one. Third-party plugins install at user scope only. Choose `yontu` or `yontu-lite` if it asks; both together list the Turkish skill twice. A dry run (`npx plugins discover senrecep/yontu`) on 2026-12-09 found all three plugins with their hooks and MCP servers. With `-t codex` the hooks and MCP servers resolve and run (tested 2026-12-09); Cursor was not tested.',
        },
        tr: {
          title: 'npx plugins add',
          who: 'Skill\'ler, kancalar ve MCP sunucuları.',
          note: 'Komut eklentileri bütünüyle PATH üzerinde bulduğu her ajana kurar; bunların arasında Claude Code, Cursor, Codex, GitHub Copilot CLI ve VS Code var. `-t <ajan>` tek birini seçer. Üçüncü taraf eklentiler yalnız kullanıcı kapsamında kurulur. Sorarsa `yontu` ile `yontu-lite` eklentilerinden birini seçin; ikisi birlikte Türkçe skill\'i iki kez listeler. 2026-12-09 tarihli bir deneme çalıştırması (`npx plugins discover senrecep/yontu`) üç eklentiyi kancaları ve MCP sunucularıyla buldu. `-t codex` ile kancalar ve MCP sunucuları çözülüyor ve çalışıyor (2026-12-09\'da denendi); Cursor denenmedi.',
        },
      },
      {
        id: 'npx-skills',
        gets: ['yes', 'no', 'no'],
        code: 'npx skills add senrecep/yontu',
        tested: '2026-12-09',
        en: {
          title: 'npx skills add',
          who: 'Skills only.',
          note: 'Copies the two skills, `yontu` and `yontu-english`, into the skill folders of the agents you pick, out of about 80. It installs no hooks and no MCP server. Needs Node.js 22.20 or later.',
        },
        tr: {
          title: 'npx skills add',
          who: 'Yalnız skill\'ler.',
          note: '`yontu` ve `yontu-english` adlı iki skill\'i seçtiğiniz ajanların skill klasörlerine kopyalar; seçenek 80 kadar ajan. Kanca ve MCP sunucusu kurmaz. Node.js 22.20 ve üstü gerekir.',
        },
      },
    ],
  },
  {
    id: 'command-line',
    en: { title: 'Command line and any MCP client' },
    tr: { title: 'Komut satırı ve her MCP istemcisi' },
    routes: [
      {
        id: 'cli',
        gets: ['no', 'hand', 'yes'],
        code: 'pipx install yontu yontu-english\nyontu lint text.md\nyontu-english lint notes.md',
        links: [{ href: integrations, en: 'Hook files per agent', tr: 'Ajan başına kanca dosyaları' }],
        en: {
          title: 'Command line',
          who: 'The linters on PATH. Python 3.9 or later, no dependencies.',
          note: 'Both packages are on PyPI and in the MCP Registry. `yontu hook` and `yontu-english hook` serve the hooks; wire them into an agent by hand.',
        },
        tr: {
          title: 'Komut satırı',
          who: 'PATH üzerinde denetleyiciler. Python 3.9 ve üstü, bağımlılık yok.',
          note: 'İki paket de PyPI\'da ve MCP Registry\'de. Kancaları `yontu hook` ve `yontu-english hook` çalıştırır; bunları ajana elle bağlayın.',
        },
      },
      {
        id: 'mcp',
        gets: ['no', 'no', 'yes'],
        code: 'uvx yontu mcp\nuvx yontu-english mcp\nnpx add-mcp "uvx yontu mcp" --name yontu -g',
        en: {
          title: 'Any MCP client',
          note: 'Both servers speak MCP over stdio; `uvx` runs them without an install. `npx add-mcp` writes the server entry into the config of the agents you choose, about 25 of them, and nothing else; that command line was not tested. Clients that take a URL can use the hosted servers `https://yontu.senrecep.com/mcp` and `https://yontu.senrecep.com/en/mcp`.',
        },
        tr: {
          title: 'Her MCP istemcisi',
          note: 'İki sunucu da MCP\'yi stdio üzerinden konuşur; `uvx` onları kurmadan çalıştırır. `npx add-mcp`, seçtiğiniz ajanların (25 kadar) ayarına yalnız sunucu girdisini yazar; bu komut satırı denenmedi. Adres alan istemciler barındırılan `https://yontu.senrecep.com/mcp` ve `https://yontu.senrecep.com/en/mcp` adreslerini kullanabilir.',
        },
      },
    ],
  },
];

export const install: Record<InstallLang, {
  title: string;
  description: string;
  heading: string;
  intro: string[];
  matrixCaption: string;
  cols: [string, string, string, string];
  status: Record<Get, string>;
  legend: Record<Get, string>;
  legendTitle: string;
  tested: (date: string) => string;
  untested: string;
  untestedShort: string;
  copy: string;
  copied: string;
  home: string;
  other: { href: string; label: string };
  path: string;
  alternates: { en: string; tr: string };
}> = {
  en: {
    title: 'Install yontu · Claude, ChatGPT and Codex, Gemini, Cursor, Copilot and other agents',
    description:
      'Every way to install the yontu plugins for Turkish and English text, by provider and surface, with what each route gives you: skill, hooks, MCP server.',
    heading: 'Install yontu',
    intro: [
      'yontu ships as three plugins: `yontu` (Turkish, with the skill, the MCP server and the hooks), `yontu-lite` (Turkish, the skill only) and `yontu-english` (English). Install `yontu` or `yontu-lite`, not both; `yontu-english` sits next to either.',
      'Everything except the hosted MCP server runs offline with Python 3.9 or later. The table shows what each route gives you; each row links to its steps. Rows marked not tested follow the vendor\'s documentation and were not run.',
    ],
    matrixCaption: 'What each install route gives you',
    cols: ['Route', 'Skill', 'Hooks', 'MCP'],
    status: { yes: 'Yes', no: 'No', notyet: 'Not yet', local: 'Local', hand: 'By hand', peragent: 'Per agent', unclear: 'Unclear' },
    legend: {
      yes: 'loads with this route.',
      no: 'does not run on this surface.',
      notyet: 'the surface supports it; yontu\'s plugin files do not yet.',
      local: 'only when the session runs on your computer.',
      hand: 'you add it yourself, from `integrations/`.',
      peragent: 'depends on the agent it installs into; see the route.',
      unclear: 'not documented by the vendor and not tested.',
    },
    legendTitle: 'What the words mean',
    tested: (date) => `Tested on ${date}.`,
    untested: `Not tested. Steps from the vendor's documentation, read on ${DOCS_CHECKED}.`,
    untestedShort: 'not tested',
    copy: 'Copy',
    copied: 'Copied',
    home: 'yontu home',
    other: { href: 'tr/install/', label: 'Türkçe' },
    path: 'install/',
    alternates: { en: 'install/', tr: 'tr/install/' },
  },
  tr: {
    title: 'yontu kurulumu · Claude, ChatGPT ve Codex, Gemini, Cursor, Copilot ve öbür ajanlar',
    description:
      'Türkçe ve İngilizce metin için yontu eklentilerini kurmanın bütün yolları, sağlayıcıya ve yüzeye göre; her yolun ne verdiğiyle: skill, kancalar, MCP sunucusu.',
    heading: 'yontu kurulumu',
    intro: [
      'yontu üç eklentidir: `yontu` (Türkçe; skill, MCP sunucusu ve kancalar), `yontu-lite` (Türkçe, yalnız skill) ve `yontu-english` (İngilizce). `yontu` ile `yontu-lite` eklentilerinden yalnız birini kurun; `yontu-english` ikisinin yanına da kurulabilir.',
      'Barındırılan MCP sunucusu dışında hepsi Python 3.9 ve üstüyle çevrim dışı çalışır. Tablo her yolun ne verdiğini gösterir; her satır kendi adımlarına götürür. Denenmedi işaretli satırlar üreticinin belgelerine dayanır, çalıştırılmadı.',
    ],
    matrixCaption: 'Her kurulum yolunun verdikleri',
    cols: ['Yol', 'Skill', 'Kanca', 'MCP'],
    status: { yes: 'Var', no: 'Yok', notyet: 'Henüz yok', local: 'Yerelde', hand: 'Elle', peragent: 'Ajana göre', unclear: 'Belirsiz' },
    legend: {
      yes: 'bu yolla yüklenir.',
      no: 'bu yüzeyde çalışmaz.',
      notyet: 'yüzey destekliyor, yontu eklenti dosyaları henüz desteklemiyor.',
      local: 'yalnız oturum sizin bilgisayarınızda çalışırken.',
      hand: '`integrations/` altından kendiniz eklersiniz.',
      peragent: 'kurulduğu ajana bağlı; yolun açıklamasına bakın.',
      unclear: 'üretici belgelememiş, biz de denemedik.',
    },
    legendTitle: 'Sözcüklerin anlamı',
    tested: (date) => `${date} tarihinde denendi.`,
    untested: `Denenmedi. Adımlar üreticinin belgelerinden, ${DOCS_CHECKED} tarihinde okundu.`,
    untestedShort: 'denenmedi',
    copy: 'Kopyala',
    copied: 'Kopyalandı',
    home: 'yontu ana sayfa',
    other: { href: 'install/', label: 'English' },
    path: 'tr/install/',
    alternates: { en: 'install/', tr: 'tr/install/' },
  },
};
