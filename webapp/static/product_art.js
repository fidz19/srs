/* SHOPPING-YUK — Studio Product Illustrations (Editorial Monochrome + Warm Studio Plinth) */

(function (global) {
  const PALETTES = [
    { bg1: "#f6f6f0", bg2: "#ecece4", fill: "#ffffff", accent: "#e4e4dc", stroke: "#18181b" },
    { bg1: "#f4f5f2", bg2: "#e8eae4", fill: "#ffffff", accent: "#dce2dc", stroke: "#18181b" },
    { bg1: "#f7f6f2", bg2: "#ebe8df", fill: "#ffffff", accent: "#e3dfd5", stroke: "#18181b" },
    { bg1: "#f3f5f6", bg2: "#e5eaec", fill: "#ffffff", accent: "#d8e0e3", stroke: "#18181b" },
  ];

  function pickPalette(item) {
    const idx = Math.abs(Number(item.itemid || 0)) % PALETTES.length;
    return PALETTES[idx];
  }

  function svgWrap(pal, inner) {
    return `
      <svg viewBox="0 0 220 156" width="100%" height="100%" aria-hidden="true" style="display:block;">
        <defs>
          <linearGradient id="bg-${pal.bg1.slice(1)}" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="${pal.bg1}"/>
            <stop offset="100%" stop-color="${pal.bg2}"/>
          </linearGradient>
        </defs>
        <rect width="220" height="156" fill="url(#bg-${pal.bg1.slice(1)})"/>
        <ellipse cx="110" cy="126" rx="54" ry="8" fill="rgba(0,0,0,0.08)"/>
        ${inner}
      </svg>
    `;
  }

  /* Recognizable studio product drawings */
  const DRAWINGS = {
    shirt: (p) => `
      <path d="M84 36 L60 48 L48 76 L68 84 L74 68 L74 122 L146 122 L146 68 L152 84 L172 76 L160 48 L136 36 C128 46 92 46 84 36 Z" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2" stroke-linejoin="round"/>
      <path d="M92 38 C98 50 122 50 128 38" fill="none" stroke="${p.stroke}" stroke-width="1.6"/>
      <line x1="110" y1="47" x2="110" y2="122" stroke="${p.stroke}" stroke-width="1.2" stroke-dasharray="3 4"/>
      <rect x="119" y="64" width="16" height="18" rx="2" fill="${p.accent}" stroke="${p.stroke}" stroke-width="1.4"/>
    `,
    trouser: (p) => `
      <path d="M78 34 L142 34 L148 122 L120 122 L110 74 L100 122 L72 122 Z" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2" stroke-linejoin="round"/>
      <line x1="78" y1="44" x2="142" y2="44" stroke="${p.stroke}" stroke-width="1.5"/>
      <line x1="110" y1="34" x2="110" y2="62" stroke="${p.stroke}" stroke-width="1.4"/>
    `,
    sneaker: (p) => `
      <path d="M46 96 C46 86 58 76 74 72 L96 52 L118 68 C134 74 156 76 172 86 C178 90 180 98 176 106 L48 106 C45 103 45 99 46 96 Z" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2" stroke-linejoin="round"/>
      <path d="M46 106 L178 106 L176 116 C175 119 171 120 166 120 L54 120 C48 120 46 116 46 112 Z" fill="${p.accent}" stroke="${p.stroke}" stroke-width="2"/>
      <line x1="98" y1="62" x2="110" y2="70" stroke="${p.stroke}" stroke-width="1.6"/>
      <line x1="106" y1="68" x2="118" y2="76" stroke="${p.stroke}" stroke-width="1.6"/>
      <line x1="114" y1="74" x2="126" y2="82" stroke="${p.stroke}" stroke-width="1.6"/>
      <path d="M62 94 C78 92 98 94 122 100" fill="none" stroke="${p.stroke}" stroke-width="1.4"/>
    `,
    earbuds: (p) => `
      <rect x="66" y="42" width="88" height="72" rx="22" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2"/>
      <line x1="66" y1="68" x2="154" y2="68" stroke="${p.stroke}" stroke-width="1.6"/>
      <circle cx="92" cy="56" r="9" fill="${p.accent}" stroke="${p.stroke}" stroke-width="1.6"/>
      <circle cx="128" cy="56" r="9" fill="${p.accent}" stroke="${p.stroke}" stroke-width="1.6"/>
      <circle cx="110" cy="86" r="3" fill="${p.stroke}"/>
      <rect x="96" y="102" width="28" height="4" rx="2" fill="${p.accent}"/>
    `,
    speaker: (p) => `
      <rect x="62" y="34" width="96" height="86" rx="12" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2"/>
      <circle cx="110" cy="86" r="24" fill="${p.accent}" stroke="${p.stroke}" stroke-width="2"/>
      <circle cx="110" cy="86" r="9" fill="${p.stroke}"/>
      <circle cx="110" cy="50" r="8" fill="${p.accent}" stroke="${p.stroke}" stroke-width="1.8"/>
      <circle cx="76" cy="48" r="2.5" fill="${p.stroke}"/>
    `,
    headphones: (p) => `
      <path d="M66 84 A44 44 0 0 1 154 84" fill="none" stroke="${p.stroke}" stroke-width="5" stroke-linecap="round"/>
      <rect x="54" y="78" width="18" height="38" rx="8" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2"/>
      <rect x="148" y="78" width="18" height="38" rx="8" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2"/>
      <rect x="64" y="84" width="6" height="26" rx="3" fill="${p.accent}"/>
      <rect x="150" y="84" width="6" height="26" rx="3" fill="${p.accent}"/>
    `,
    laptop_stand: (p) => `
      <path d="M60 44 L154 44 L166 92 L48 92 Z" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2" stroke-linejoin="round"/>
      <rect x="70" y="52" width="74" height="32" rx="3" fill="${p.accent}" stroke="${p.stroke}" stroke-width="1.2"/>
      <path d="M74 92 L66 118 L154 118 L146 92" fill="none" stroke="${p.stroke}" stroke-width="2" stroke-linejoin="round"/>
      <line x1="58" y1="118" x2="162" y2="118" stroke="${p.stroke}" stroke-width="2.5" stroke-linecap="round"/>
    `,
    bag: (p) => `
      <path d="M92 42 C92 28 128 28 128 42" fill="none" stroke="${p.stroke}" stroke-width="2.5"/>
      <rect x="68" y="42" width="84" height="78" rx="16" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2"/>
      <rect x="80" y="76" width="60" height="32" rx="8" fill="${p.accent}" stroke="${p.stroke}" stroke-width="1.6"/>
      <line x1="88" y1="86" x2="132" y2="86" stroke="${p.stroke}" stroke-width="1.6"/>
      <circle cx="110" cy="60" r="3.5" fill="${p.stroke}"/>
    `,
    kettle: (p) => `
      <path d="M78 54 L134 54 L142 118 L70 118 Z" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2" stroke-linejoin="round"/>
      <ellipse cx="106" cy="54" rx="28" ry="6" fill="${p.accent}" stroke="${p.stroke}" stroke-width="2"/>
      <circle cx="106" cy="46" r="5" fill="${p.stroke}"/>
      <path d="M137 64 C160 64 162 104 140 108" fill="none" stroke="${p.stroke}" stroke-width="3" stroke-linecap="round"/>
      <path d="M73 102 C54 96 56 64 46 56" fill="none" stroke="${p.stroke}" stroke-width="2.6" stroke-linecap="round"/>
    `,
    cup: (p) => `
      <path d="M76 52 L138 52 L132 114 C131 119 125 122 107 122 C89 122 83 119 82 114 Z" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2"/>
      <path d="M136 62 C156 62 156 96 134 98" fill="none" stroke="${p.stroke}" stroke-width="2.5"/>
      <ellipse cx="107" cy="52" rx="31" ry="6" fill="${p.accent}" stroke="${p.stroke}" stroke-width="1.8"/>
    `,
    knife: (p) => `
      <path d="M44 92 L124 60 L128 78 C108 94 74 100 44 92 Z" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2" stroke-linejoin="round"/>
      <path d="M124 60 L172 52 C176 52 178 62 172 64 L128 74 Z" fill="${p.stroke}"/>
      <circle cx="144" cy="62" r="2" fill="${p.fill}"/>
      <circle cx="160" cy="59" r="2" fill="${p.fill}"/>
    `,
    bottle: (p) => `
      <rect x="96" y="30" width="28" height="14" rx="3" fill="${p.stroke}"/>
      <path d="M98 44 L122 44 L132 60 L132 118 C132 121 129 123 126 123 L94 123 C91 123 88 121 88 118 L88 60 Z" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2" stroke-linejoin="round"/>
      <rect x="95" y="72" width="30" height="32" rx="2" fill="${p.accent}" stroke="${p.stroke}" stroke-width="1.2"/>
      <line x1="101" y1="84" x2="119" y2="84" stroke="${p.stroke}" stroke-width="1.5"/>
      <line x1="104" y1="92" x2="116" y2="92" stroke="${p.stroke}" stroke-width="1.2"/>
    `,
    lamp: (p) => `
      <path d="M74 74 L92 38 L128 38 L146 74 Z" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2" stroke-linejoin="round"/>
      <line x1="110" y1="74" x2="110" y2="114" stroke="${p.stroke}" stroke-width="3"/>
      <ellipse cx="110" cy="116" rx="28" ry="6" fill="${p.accent}" stroke="${p.stroke}" stroke-width="2"/>
      <line x1="122" y1="74" x2="122" y2="88" stroke="${p.stroke}" stroke-width="1.5"/>
      <circle cx="122" cy="90" r="3" fill="${p.stroke}"/>
    `,
    vase: (p) => `
      <path d="M94 36 L126 36 L122 52 C142 68 140 106 124 120 L96 120 C80 106 78 68 98 52 Z" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2" stroke-linejoin="round"/>
      <ellipse cx="110" cy="36" rx="16" ry="4" fill="${p.accent}" stroke="${p.stroke}" stroke-width="1.8"/>
      <path d="M90 82 Q110 90 130 82" fill="none" stroke="${p.stroke}" stroke-width="1.4"/>
    `,
    planter: (p) => `
      <path d="M110 72 C106 54 90 42 84 44 C82 54 94 68 108 74" fill="${p.accent}" stroke="${p.stroke}" stroke-width="1.8"/>
      <path d="M110 72 C114 52 132 40 138 44 C138 56 126 68 112 74" fill="${p.accent}" stroke="${p.stroke}" stroke-width="1.8"/>
      <path d="M110 72 C110 50 110 34 110 30" fill="none" stroke="${p.stroke}" stroke-width="2"/>
      <path d="M78 72 L142 72 L134 120 L86 120 Z" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2" stroke-linejoin="round"/>
      <rect x="74" y="66" width="72" height="10" rx="3" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2"/>
    `,
    watch: (p) => `
      <rect x="98" y="24" width="24" height="28" rx="4" fill="${p.accent}" stroke="${p.stroke}" stroke-width="2"/>
      <rect x="98" y="104" width="24" height="28" rx="4" fill="${p.accent}" stroke="${p.stroke}" stroke-width="2"/>
      <circle cx="110" cy="78" r="28" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2.2"/>
      <circle cx="110" cy="78" r="22" fill="none" stroke="${p.stroke}" stroke-width="1" stroke-dasharray="2 4"/>
      <line x1="110" y1="78" x2="110" y2="62" stroke="${p.stroke}" stroke-width="2" stroke-linecap="round"/>
      <line x1="110" y1="78" x2="122" y2="82" stroke="${p.stroke}" stroke-width="1.8" stroke-linecap="round"/>
      <circle cx="110" cy="78" r="2.5" fill="${p.stroke}"/>
      <rect x="138" y="74" width="5" height="8" rx="1.5" fill="${p.stroke}"/>
    `,
    eyewear: (p) => `
      <rect x="46" y="60" width="54" height="36" rx="12" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2.6"/>
      <rect x="120" y="60" width="54" height="36" rx="12" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2.6"/>
      <path d="M100 72 C105 66 115 66 120 72" fill="none" stroke="${p.stroke}" stroke-width="2.6"/>
      <line x1="56" y1="70" x2="72" y2="86" stroke="${p.accent}" stroke-width="3" stroke-linecap="round"/>
      <line x1="130" y1="70" x2="146" y2="86" stroke="${p.accent}" stroke-width="3" stroke-linecap="round"/>
    `,
    book: (p) => `
      <rect x="68" y="32" width="84" height="90" rx="5" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2"/>
      <line x1="82" y1="32" x2="82" y2="122" stroke="${p.stroke}" stroke-width="1.8"/>
      <rect x="92" y="48" width="46" height="22" rx="2" fill="${p.accent}" stroke="${p.stroke}" stroke-width="1.2"/>
      <line x1="94" y1="84" x2="134" y2="84" stroke="${p.stroke}" stroke-width="1.5"/>
      <line x1="94" y1="94" x2="124" y2="94" stroke="${p.stroke}" stroke-width="1.2"/>
    `,
    pen: (p) => `
      <g transform="rotate(-32 110 78)">
        <rect x="52" y="71" width="106" height="14" rx="7" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2"/>
        <polygon points="158,71 176,78 158,85" fill="${p.stroke}"/>
        <line x1="76" y1="71" x2="76" y2="85" stroke="${p.stroke}" stroke-width="1.6"/>
        <path d="M62 71 L96 71 L96 65" fill="none" stroke="${p.stroke}" stroke-width="2"/>
      </g>
    `,
    power: (p) => `
      <rect x="74" y="34" width="72" height="88" rx="12" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2"/>
      <rect x="86" y="46" width="48" height="22" rx="4" fill="${p.accent}" stroke="${p.stroke}" stroke-width="1.4"/>
      <circle cx="94" cy="106" r="3" fill="${p.stroke}"/>
      <circle cx="104" cy="106" r="3" fill="${p.stroke}"/>
      <circle cx="114" cy="106" r="3" fill="${p.accent}" stroke="${p.stroke}" stroke-width="1"/>
      <path d="M112 51 L106 58 L112 58 L108 64" fill="none" stroke="${p.stroke}" stroke-width="1.8" stroke-linejoin="round"/>
    `,
    textile: (p) => `
      <rect x="56" y="46" width="108" height="26" rx="8" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2"/>
      <rect x="56" y="68" width="108" height="26" rx="8" fill="${p.accent}" stroke="${p.stroke}" stroke-width="2"/>
      <rect x="56" y="90" width="108" height="26" rx="8" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2"/>
      <line x1="74" y1="59" x2="146" y2="59" stroke="${p.stroke}" stroke-width="1" stroke-dasharray="4 4"/>
    `,
    fitness: (p) => `
      <rect x="56" y="54" width="108" height="46" rx="23" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2"/>
      <ellipse cx="78" cy="77" rx="16" ry="23" fill="${p.accent}" stroke="${p.stroke}" stroke-width="2"/>
      <ellipse cx="78" cy="77" rx="6" ry="10" fill="${p.fill}" stroke="${p.stroke}" stroke-width="1.5"/>
    `,
    coffee: (p) => `
      <path d="M74 44 L146 44 L152 120 L68 120 Z" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2" stroke-linejoin="round"/>
      <rect x="74" y="34" width="72" height="12" rx="2" fill="${p.accent}" stroke="${p.stroke}" stroke-width="2"/>
      <rect x="86" y="64" width="48" height="36" rx="4" fill="${p.accent}" stroke="${p.stroke}" stroke-width="1.4"/>
      <circle cx="110" cy="82" r="8" fill="${p.fill}" stroke="${p.stroke}" stroke-width="1.5"/>
    `,
    crate: (p) => `
      <rect x="54" y="48" width="112" height="72" rx="8" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2"/>
      <rect x="92" y="60" width="36" height="10" rx="5" fill="${p.accent}" stroke="${p.stroke}" stroke-width="1.6"/>
      <line x1="54" y1="84" x2="166" y2="84" stroke="${p.stroke}" stroke-width="1.5"/>
      <line x1="90" y1="84" x2="90" y2="120" stroke="${p.stroke}" stroke-width="1.4"/>
      <line x1="130" y1="84" x2="130" y2="120" stroke="${p.stroke}" stroke-width="1.4"/>
    `,
    blocks: (p) => `
      <rect x="64" y="76" width="44" height="44" rx="5" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2"/>
      <rect x="112" y="76" width="44" height="44" rx="5" fill="${p.accent}" stroke="${p.stroke}" stroke-width="2"/>
      <polygon points="110,34 136,76 84,76" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2" stroke-linejoin="round"/>
      <circle cx="86" cy="98" r="8" fill="${p.accent}" stroke="${p.stroke}" stroke-width="1.4"/>
    `,
    frame: (p) => `
      <rect x="64" y="30" width="92" height="94" rx="4" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2.5"/>
      <rect x="76" y="42" width="68" height="70" rx="2" fill="${p.accent}" stroke="${p.stroke}" stroke-width="1.2"/>
      <circle cx="110" cy="70" r="16" fill="${p.fill}" stroke="${p.stroke}" stroke-width="1.6"/>
      <path d="M84 102 L104 82 L120 96 L136 86" fill="none" stroke="${p.stroke}" stroke-width="1.6"/>
    `,
  };

  function selectDrawingKey(item) {
    const title = String(item.title || "").toLowerCase();
    const dept = String(item.department || "").toLowerCase();

    if (/trouser/.test(title)) return "trouser";
    if (/shirt|tee|crew|jacket|shell|romper/.test(title)) return "shirt";
    if (/sneaker|loafer|runner|slip-on|boot/.test(title)) return "sneaker";
    if (/earbud/.test(title)) return "earbuds";
    if (/speaker|amp/.test(title)) return "speaker";
    if (/headphone|boom|pop filter/.test(title)) return "headphones";
    if (/stand|dock|keycap|monitor|sleeve|desk mat/.test(title)) return "laptop_stand";
    if (/pack|bag|pouch|tote|duffel|cube|wallet|cardholder|folio|roll/.test(title)) return "bag";
    if (/kettle|carafe|can\b/.test(title)) return "kettle";
    if (/cup|mug|glass|dripper/.test(title)) return "cup";
    if (/knife|shear/.test(title)) return "knife";
    if (/lamp|sconce|candle/.test(title)) return "lamp";
    if (/vase|vessel/.test(title)) return "vase";
    if (/planter|seed|mister/.test(title)) return "planter";
    if (/watch|timer|clock/.test(title)) return "watch";
    if (/frame|shade|glass|lens|optic/.test(title)) return "eyewear";
    if (/notebook|book|monograph|issue|zine|lookbook|pad|calendar|vinyl/.test(title)) return "book";
    if (/pen\b/.test(title)) return "pen";
    if (/power|plug|cable|tag|organizer/.test(title)) return "power";
    if (/throw|cushion|duvet|towel|runner|napkin|mat/.test(title)) return "textile";
    if (/roller|rope/.test(title)) return "fitness";
    if (/roast|canister|whisk/.test(title)) return "coffee";
    if (/crate|shelf|tray|box|hook|coaster|board/.test(title)) return "crate";
    if (/block|toy/.test(title)) return "blocks";
    if (/print|piece|capsule|collector|drop/.test(title)) return "frame";
    if (/serum|mist|balm|wash|oil|soak|salve|gel|mask|flask|bottle|kit/.test(title)) return "bottle";

    // Department fallbacks
    if (dept.includes("apparel")) return "shirt";
    if (dept.includes("footwear")) return "sneaker";
    if (dept.includes("audio")) return "speaker";
    if (dept.includes("workspace")) return "laptop_stand";
    if (dept.includes("carry") || dept.includes("outdoor")) return "bag";
    if (dept.includes("kitchen")) return "kettle";
    if (dept.includes("wellness") || dept.includes("beauty")) return "bottle";
    if (dept.includes("lighting")) return "lamp";
    if (dept.includes("home")) return "vase";
    if (dept.includes("garden")) return "planter";
    if (dept.includes("watch")) return "watch";
    if (dept.includes("eyewear")) return "eyewear";
    if (dept.includes("book") || dept.includes("stationery")) return "book";
    if (dept.includes("smart")) return "power";
    if (dept.includes("textile")) return "textile";
    if (dept.includes("fitness")) return "fitness";
    if (dept.includes("coffee")) return "coffee";
    if (dept.includes("storage")) return "crate";
    if (dept.includes("kids")) return "blocks";
    return "frame";
  }

  global.renderProductVisual = function (item) {
    const pal = pickPalette(item);
    const key = selectDrawingKey(item);
    const draw = DRAWINGS[key] || DRAWINGS.frame;
    return svgWrap(pal, draw(pal));
  };
})(window);
