const KBO_TEAMS = {
    "LG Twins":       { name_kr: "LG 트윈스",    primary: "#C30452", secondary: "#000000" },
    "Doosan Bears":   { name_kr: "두산 베어스",   primary: "#131230", secondary: "#FFFFFF" },
    "KT Wiz":         { name_kr: "KT 위즈",      primary: "#000000", secondary: "#EB1C2D" },
    "SSG Landers":    { name_kr: "SSG 랜더스",    primary: "#CE0E2D", secondary: "#C89648" },
    "NC Dinos":       { name_kr: "NC 다이노스",   primary: "#315288", secondary: "#C5A05F" },
    "Kiwoom Heroes":  { name_kr: "키움 히어로즈", primary: "#570514", secondary: "#D4A76F" },
    "Samsung Lions":  { name_kr: "삼성 라이온즈", primary: "#074CA1", secondary: "#FFFFFF" },
    "Lotte Giants":   { name_kr: "롯데 자이언츠", primary: "#041E42", secondary: "#D00F31" },
    "Hanwha Eagles":  { name_kr: "한화 이글스",   primary: "#F37321", secondary: "#000000" },
    "KIA Tigers":     { name_kr: "KIA 타이거즈",  primary: "#EA0029", secondary: "#000000" },
    "Neutral":        { name_kr: "중립",          primary: "#6B7280", secondary: "#9CA3AF" },
};

const AUDIO_MAP = {
    ON:      { text: "중계 ON", color: "var(--audio-on)" },
    OFF:     { text: "중계 OFF", color: "var(--audio-off)" },
    UNKNOWN: { text: "미확인", color: "var(--audio-unknown)" },
};

const MAP_CONFIG = {
    center: [37.5665, 126.9780],
    zoom: 12,
    tileUrl: "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png",
    tileAttribution: '&copy; <a href="https://carto.com/">CARTO</a>',
    maxZoom: 19,
};
