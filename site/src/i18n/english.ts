// Text for /english/, the yontu English product page. English only.
// Terminal output below is real: yontu-english 0.3.0 run from the repository
// checkout on the sample shown on the page, with the command as shown.
import type { Segment } from './samples';

export const en = {
  htmlLang: 'en',
  title: 'yontu English · AI-pattern and style linter for English text',
  description:
    'yontu English is an offline humanizer and linter for agent output: it flags AI patterns and style drift, labels the evidence for each finding, and gates rewrites on fidelity. It is not an AI detector.',
  ogImageAlt: 'yontu English: AI-pattern and style linter for AI agents',
  skip: 'Skip to content',
  brand: 'yontu English',
  home: 'yontu English home',
  turkishLink: 'Checking Turkish? Use yontu',
  turkishLinkShort: 'Turkish',
  copy: 'Copy',
  copied: 'Copied',

  heroTitle: ['Lints your agent’s English.', 'Keeps the facts in place.'],
  heroSub:
    'yontu English is an offline humanizer and linter for agent output: it flags AI patterns and style drift, labels the evidence for each finding, and gates rewrites on fidelity. It is not an AI detector.',
  ctaLabel: 'Install in Claude Code',
  proof: ['Offline', 'Python 3.9 and later', 'standard library only', 'MIT license'],

  checksTitle: 'What it checks',
  checksIntro:
    'There are 29 rules in three layers. Each finding names its rule, its level and its evidence label. Every rule is info or warning; none is an error. Only four wordy phrases are ever rewritten, and only when you ask with --fix.',
  layers: [
    {
      tag: 'EAI-01 … EAI-17',
      title: 'AI tells',
      body: 'Chatbot reply text left in a document, stock phrases such as “it’s important to note”, vague attribution, trailing “-ing” comments on significance. At most a warning, and never fixed automatically.',
    },
    {
      tag: 'EST-01 … EST-07',
      title: 'Style',
      body: 'Sentence length outside the register’s band, very even or very clipped rhythm, mixed quote styles, emoji at the start of headings.',
    },
    {
      tag: 'EDN-01 … EDN-05',
      title: 'Wordy phrasing',
      body: 'Wordy phrases with a shorter equal: “due to the fact that”, “is able to”, “with regard to”.',
    },
  ],
  registersTitle: 'Registers',
  registersBody:
    'Thresholds follow the register: docs, commit or blog. Pass one with --register, or let the linter detect it; text it cannot place falls back to neutral. Ten genres sit under the registers, such as howto, pr and email; --genre picks one and sets its register, unless the config file sets a register.',

  sampleTitle: 'One file, before and after',
  sampleBefore: 'Before: notes.md',
  sampleAfter: 'After: notes-new.md',
  legendDrop: 'dropped in the rewrite',
  legendRule: 'rule the linter reported',
  sampleKept:
    'Kept: the parser, the cache and the reason it skips files. Dropped: the comment on significance, the aside, two wordy phrases and the chatbot sign-off. The rewrite adds no fact.',
  sampleSource: 'Output from yontu-english 0.3.0, run from the repository checkout.',

  gateTitle: 'The fidelity gate',
  gateBody:
    'A rewrite may remove words, not add facts. compare checks that the new text keeps the numbers, dates, names, negation and modality of the old one, and exits with code 1 when it adds a fact.',
  gateExit: 'exit code 1: the agent takes the edit back',

  limitsTitle: 'Limits',
  limits: [
    'It is not an AI detector. A finding says a pattern is there, not who wrote the text.',
    'It does not check grammar or spelling. Use Harper or LanguageTool for those.',
    'The rules are heuristics. Most stay at info, and they can fire on human text.',
    'Only English sentences are checked. Turkish sentences in the same file are left to yontu.',
  ],

  installTitle: 'Install',
  routes: [
    {
      name: 'Claude Code plugin',
      note: 'Brings the skill, the MCP server, the post-edit and Stop hooks and the slash commands /yontu-english:humanize and /yontu-english:lint. It does not need pip and can sit next to the yontu plugin.',
      code: '/plugin marketplace add senrecep/yontu\n/plugin install yontu-english@yontu',
    },
    {
      name: 'From a clone of the repository',
      note: 'The CLI runs from the checkout without installing anything.',
      code: 'git clone https://github.com/senrecep/yontu\ncd yontu\npython3 english/yontu-english/scripts/yontu_english lint README.md',
    },
  ],
  // Split around the command, so the page can set it as code.
  pipNote: ['Without Claude Code, install it from PyPI: ', 'pipx install yontu-english', '.'],

  footerLicense: 'MIT license',
  footerLinks: { repo: 'GitHub', readme: 'README', turkish: 'yontu for Turkish' },
};

// The text of notes.md, split so the page can strike the dropped phrases.
// Joined, each paragraph is the file's line that lintBefore reports on.
const before: Segment[][] = [
  [{ t: '# Release notes' }],
  [
    { t: 'The new parser ' },
    { t: 'serves as the backbone', drop: true },
    { t: ' of the build' },
    { t: ', highlighting its importance for the team', drop: true, rule: 'EAI-03' },
    { t: '. ' },
    { t: 'It\'s important to note that ', drop: true, rule: 'EAI-07' },
    { t: 'the cache ' },
    { t: 'is able to', drop: true, rule: 'EDN-05' },
    { t: ' skip unchanged files ' },
    { t: 'due to the fact that', drop: true, rule: 'EDN-02' },
    { t: ' it hashes each input.' },
  ],
  [{ t: 'I hope this helps! Let me know if you have any other questions.', drop: true, rule: 'EAI-09' }],
];

export const sample = {
  before,
  after: ['# Release notes', 'The new parser is the core of the build. The cache skips unchanged files because it hashes each input.'],
};

export const lintBefore = {
  cmd: 'python3 english/yontu-english/scripts/yontu_english lint notes.md --register docs',
  lines: [
    'notes.md:3:53: info EAI-03 [ai] A trailing "-ing" clause adds a vague comment on significance "highlighting" -> cut the clause or state the concrete fact behind it',
    'notes.md:3:95: info EAI-07 [ai] Didactic aside: "it\'s important to note" "It\'s important to note" -> drop the frame and state the point',
    'notes.md:3:133: info EDN-05 [density] "is able to" and "has the ability to" can be "can" "is able to" -> can / could',
    'notes.md:3:165: info EDN-02 [density] "due to the fact that" can be "because" "due to the fact that" -> because',
    'notes.md:5:1: warning EAI-09 [ai] Chatbot reply text left in the document "I hope this helps" -> delete it; it was written to the person who asked, not to the reader',
  ],
  summary: 'notes.md: 0 errors, 1 warnings, 4 info · docs/reference (argument)',
};

export const lintAfter = {
  cmd: 'python3 english/yontu-english/scripts/yontu_english lint notes-new.md --register docs',
  summary: 'notes-new.md: 0 errors, 0 warnings, 0 info · docs/reference (argument)',
};

export const gate = {
  old: 'The new parser is the core of the build. The cache skips unchanged files because it hashes each input.',
  // The new text split around the added fact, so the page can mark it.
  new: ['The new parser is the core of the build. The cache skips ', '90% of', ' unchanged files because it hashes each input.'],
  cmd: 'python3 english/yontu-english/scripts/yontu_english compare notes-new.md notes-bad.md',
  lines: ['error SD-01 New number: 90%'],
  summary: 'fidelity: 1 errors, 0 warnings',
  exit: 1,
};
