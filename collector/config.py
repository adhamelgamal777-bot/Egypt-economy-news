"""Sources, search queries and ranking rules for the Egypt economy & banking news collector.

Edit this file to add sources, queries or keywords. No code changes are needed elsewhere.
"""

# ---------------------------------------------------------------------------
# 1. Reliable sources (whitelist). Only stories from these domains are kept.
#    tier: 1.30 = official / primary source, 1.25 = top international wire,
#          1.15 = specialised economic press, 1.05 = reputable general press
# ---------------------------------------------------------------------------
SOURCES = {
    # Official & multilateral
    "cbe.org.eg": ("Central Bank of Egypt", 1.30),
    "mof.gov.eg": ("Ministry of Finance", 1.30),
    "cabinet.gov.eg": ("Egyptian Cabinet", 1.30),
    "sis.gov.eg": ("State Information Service", 1.20),
    "egx.com.eg": ("Egyptian Exchange", 1.30),
    "fra.gov.eg": ("Financial Regulatory Authority", 1.30),
    "capmas.gov.eg": ("CAPMAS", 1.30),
    "imf.org": ("IMF", 1.30),
    "worldbank.org": ("World Bank", 1.30),
    "ebrd.com": ("EBRD", 1.25),
    "afdb.org": ("African Development Bank", 1.25),
    "fitchratings.com": ("Fitch Ratings", 1.30),
    "moodys.com": ("Moody's", 1.30),
    "spglobal.com": ("S&P Global", 1.30),
    # International wires & business press
    "reuters.com": ("Reuters", 1.25),
    "bloomberg.com": ("Bloomberg", 1.25),
    "ft.com": ("Financial Times", 1.25),
    "wsj.com": ("Wall Street Journal", 1.20),
    "cnbc.com": ("CNBC", 1.15),
    "economist.com": ("The Economist", 1.20),
    "apnews.com": ("Associated Press", 1.20),
    "bbc.com": ("BBC", 1.10),
    "bbc.co.uk": ("BBC", 1.10),
    "thenationalnews.com": ("The National", 1.10),
    "agbi.com": ("AGBI", 1.15),
    "zawya.com": ("Zawya (LSEG)", 1.15),
    "arabnews.com": ("Arab News", 1.05),
    "al-monitor.com": ("Al-Monitor", 1.05),
    "semafor.com": ("Semafor", 1.05),
    # Egyptian English-language
    "enterprise.press": ("Enterprise", 1.20),
    "enterpriseam.com": ("Enterprise", 1.20),
    "english.ahram.org.eg": ("Ahram Online", 1.10),
    "dailynewsegypt.com": ("Daily News Egypt", 1.10),
    "egypttoday.com": ("Egypt Today", 1.05),
    "egyptindependent.com": ("Egypt Independent", 1.05),
    "madamasr.com": ("Mada Masr", 1.10),
    "arabfinance.com": ("Arab Finance", 0.0),  # off: Google News shows its old articles with new dates
    "amwalalghad.com": ("Amwal Al Ghad", 1.15),
    "egyptoil-gas.com": ("Egypt Oil & Gas", 1.05),
    # Arabic-language economic press
    "almalnews.com": ("المال", 1.15),
    "alborsanews.com": ("البورصة", 1.15),
    "asharqbusiness.com": ("الشرق بلومبرغ", 1.20),
    "cnbcarabia.com": ("CNBC عربية", 1.15),
    "mubasher.info": ("مباشر", 1.10),
    "argaam.com": ("أرقام", 1.10),
    "alarabiya.net": ("العربية", 1.05),
    "skynewsarabia.com": ("سكاي نيوز عربية", 1.05),
    "aawsat.com": ("الشرق الأوسط", 1.05),
    "independentarabia.com": ("اندبندنت عربية", 1.05),
    # Arabic-language Egyptian press
    "ahram.org.eg": ("الأهرام", 1.10),
    "gate.ahram.org.eg": ("بوابة الأهرام", 1.10),
    "akhbarelyom.com": ("أخبار اليوم", 1.05),
    "shorouknews.com": ("الشروق", 1.05),
    "almasryalyoum.com": ("المصري اليوم", 1.05),
    "youm7.com": ("اليوم السابع", 1.00),
    "masrawy.com": ("مصراوي", 1.00),
    "elwatannews.com": ("الوطن", 1.00),
    "alqaheranews.net": ("القاهرة الإخبارية", 1.00),
    "masress.com": ("مصرس", 0.0),  # aggregator: ignored on purpose
    # Fact-checkers (track rumors that spread on social media)
    "matsda2sh.com": ("متصدقش (fact-check)", 1.10),
    "fatabyyano.net": ("فتبينوا (fact-check)", 1.10),
}

# ---------------------------------------------------------------------------
# 2. Search queries. Each runs against Google News RSS for the last 24 hours.
#    Results are then filtered by the SOURCES whitelist above.
# ---------------------------------------------------------------------------
QUERIES_EN = [
    "Egypt economy",
    "Central Bank of Egypt",
    "Egyptian pound",
    "Egypt interest rates",
    "Egypt inflation",
    "Egypt IMF",
    "Egypt banks",
    "Egypt banking sector",
    "Egypt foreign reserves",
    "Egypt external debt",
    "Egypt bonds OR sukuk OR eurobond",
    "Egypt credit rating",
    "Egypt foreign direct investment",
    "Egypt budget deficit",
    "Egypt Suez Canal revenue",
    "Egypt remittances",
    "Egypt tourism revenue",
    "Egypt fuel prices",
    "Egypt gas imports LNG",
    "EGX Egyptian Exchange",
    "Egypt privatisation state assets",
    "National Bank of Egypt OR Banque Misr OR CIB Egypt",
]

QUERIES_AR = [
    "الاقتصاد المصري",
    "البنك المركزي المصري",
    "سعر الجنيه المصري",
    "سعر الدولار في مصر",
    "أسعار الفائدة مصر",
    "التضخم في مصر",
    "صندوق النقد الدولي مصر",
    "البنوك المصرية",
    "القطاع المصرفي المصري",
    "الاحتياطي النقدي مصر",
    "الدين الخارجي لمصر",
    "سندات مصر صكوك",
    "التصنيف الائتماني لمصر",
    "الاستثمار الأجنبي المباشر مصر",
    "عجز الموازنة مصر",
    "إيرادات قناة السويس",
    "تحويلات المصريين بالخارج",
    "إيرادات السياحة مصر",
    "أسعار الوقود مصر",
    "البورصة المصرية",
    "وزارة المالية المصرية",
    "البنك الأهلي المصري بنك مصر",
]

# Bing News RSS gives the real article link (Google News hides it), so every article's date can be checked.
SEARCH_EN = "https://www.bing.com/news/search?q={q}&format=rss&mkt=en-US&qft=interval%3d%227%22&count=50"
SEARCH_AR = "https://www.bing.com/news/search?q={q}&format=rss&mkt=ar-XA&qft=interval%3d%227%22&count=50"

# Direct RSS feeds from reliable sources (optional extras; failures are ignored).
DIRECT_FEEDS = [
    # (feed url, source domain, language). Publishers' own feeds carry the true publish date.
    # A feed that fails is skipped; the run log lists how many items each feed gave.
    ("https://www.dailynewsegypt.com/feed/", "dailynewsegypt.com", "en"),
    ("https://www.egyptindependent.com/feed/", "egyptindependent.com", "en"),
    ("https://www.madamasr.com/en/feed/", "madamasr.com", "en"),
    ("https://enterprise.press/feed/", "enterprise.press", "en"),
    ("https://almalnews.com/feed/", "almalnews.com", "ar"),
    ("https://alborsanews.com/feed/", "alborsanews.com", "ar"),
    ("https://amwalalghad.com/feed/", "amwalalghad.com", "ar"),
    ("https://www.cnbc.com/id/20910258/device/rss/rss.html", "cnbc.com", "en"),
    ("https://feeds.bloomberg.com/economics/news.rss", "bloomberg.com", "en"),
    ("https://feeds.bloomberg.com/markets/news.rss", "bloomberg.com", "en"),
    ("https://www.ft.com/global-economy?format=rss", "ft.com", "en"),
    ("https://www.ft.com/middle-east?format=rss", "ft.com", "en"),
    ("https://feeds.a.dj.com/rss/RSSWorldNews.xml", "wsj.com", "en"),
    ("https://www.federalreserve.gov/feeds/press_all.xml", "federalreserve.gov", "en"),
    ("https://www.arabnews.com/cat/3/rss.xml", "arabnews.com", "en"),
    ("https://www.agbi.com/feed/", "agbi.com", "en"),
]

# Sites whose RSS feeds are found automatically from their homepage.
FEED_SITES = [
    ("https://www.youm7.com/", "youm7.com", "ar"),
    ("https://www.almasryalyoum.com/", "almasryalyoum.com", "ar"),
    ("https://www.shorouknews.com/", "shorouknews.com", "ar"),
    ("https://www.masrawy.com/", "masrawy.com", "ar"),
    ("https://www.elwatannews.com/", "elwatannews.com", "ar"),
    ("https://gate.ahram.org.eg/", "gate.ahram.org.eg", "ar"),
    ("https://english.ahram.org.eg/", "english.ahram.org.eg", "en"),
    ("https://www.akhbarelyom.com/", "akhbarelyom.com", "ar"),
    ("https://www.almalnews.com/", "almalnews.com", "ar"),
    ("https://www.cnbcarabia.com/", "cnbcarabia.com", "ar"),
    ("https://asharqbusiness.com/", "asharqbusiness.com", "ar"),
    ("https://www.skynewsarabia.com/", "skynewsarabia.com", "ar"),
    ("https://www.independentarabia.com/", "independentarabia.com", "ar"),
    ("https://www.egypttoday.com/", "egypttoday.com", "en"),
    ("https://www.zawya.com/", "zawya.com", "en"),
    ("https://www.thenationalnews.com/", "thenationalnews.com", "en"),
    ("https://www.aleqt.com/", "aleqt.com", "ar"),
    ("https://www.mubasher.info/", "mubasher.info", "ar"),
    ("https://www.alarabiya.net/", "alarabiya.net", "ar"),
    ("https://english.aawsat.com/", "aawsat.com", "en"),
    ("https://aawsat.com/", "aawsat.com", "ar"),
    ("https://www.dostor.org/", "dostor.org", "ar"),
    ("https://www.elbalad.news/", "elbalad.news", "ar"),
]

# ---------------------------------------------------------------------------
# 3. Egypt relevance. A story must mention at least one of these.
# ---------------------------------------------------------------------------
EGYPT_TERMS = [
    "egypt", "egyptian", "cairo", "cbe", "egp", "egx", "suez", "nbe", "banque misr",
    "مصر", "المصري", "المصرية", "المصريين", "القاهرة", "الجنيه", "المركزي", "السويس",
    "البورصة المصرية",
]

# ---------------------------------------------------------------------------
# 4. Topics and importance weights. Score = sum of matched topic weights
#    (each topic counted once), plus impact words, then multiplied by source tier.
# ---------------------------------------------------------------------------
TOPICS = {
    "Monetary policy": {
        "weight": 10,
        "terms": ["interest rate", "key rates", "rates unchanged", "holds rates", "keeps rates", "rate decision",
                  "rate cut", "rate hike", "monetary policy", "mpc", "overnight deposit",
                  "basis points", "bps", "corridor",
                  "سعر الفائدة", "أسعار الفائدة", "لجنة السياسة النقدية", "السياسة النقدية", "نقطة أساس",
                  "خفض الفائدة", "رفع الفائدة", "تثبيت الفائدة", "الكوريدور"],
    },
    "Currency (EGP)": {
        "weight": 9,
        "terms": ["egyptian pound", "pound", "exchange rate", "devaluation", "flotation", "parallel market",
                  "black market", "dollar", "forex", "fx ",
                  "الجنيه", "سعر الصرف", "الدولار", "تعويم", "السوق الموازية", "السوق السوداء", "العملة الأجنبية",
                  "النقد الأجنبي"],
    },
    "IMF & financing": {
        "weight": 9,
        "terms": ["imf", "international monetary fund", "world bank", "loan", "tranche", "bailout", "programme review",
                  "program review", "eu macro-financial", "financing",
                  "صندوق النقد", "البنك الدولي", "قرض", "شريحة", "المراجعة", "تمويل", "الاتحاد الأوروبي"],
    },
    "Inflation": {
        "weight": 8,
        "terms": ["inflation", "consumer prices", "cpi", "core inflation", "capmas",
                  "التضخم", "أسعار المستهلكين", "التضخم الأساسي", "الجهاز المركزي للتعبئة"],
    },
    "Reserves & debt": {
        "weight": 8,
        "terms": ["reserves", "external debt", "debt", "eurobond", "sukuk", "bond", "treasury bill", "t-bill",
                  "default", "repayment", "debt service",
                  "الاحتياطي", "الدين الخارجي", "الديون", "الدين", "سندات", "صكوك", "أذون الخزانة", "سداد", "خدمة الدين"],
    },
    "Credit rating": {
        "weight": 8,
        "terms": ["credit rating", "sovereign rating", "rating agency", "downgrades egypt", "upgrades egypt", "fitch", "moody", "s&p",
                  "التصنيف الائتماني", "تصنيف", "النظرة المستقبلية", "فيتش", "موديز", "ستاندرد"],
    },
    "Banking sector": {
        "weight": 7,
        "terms": ["bank", "banking", "lender", "deposits", "certificates", "lending", "credit", "npl", "fintech",
                  "national bank of egypt", "banque misr", "cib", "instapay",
                  "بنك", "البنوك", "مصرف", "المصرفي", "الودائع", "شهادات", "الائتمان", "القروض", "التمويل العقاري",
                  "البنك الأهلي", "بنك مصر", "التجاري الدولي", "إنستاباي", "الشمول المالي"],
    },
    "Regulation": {
        "weight": 6,
        "terms": ["regulation", "regulator", "decree", "new law", "circular", "fra", "instructions", "ban",
                  "قرار", "تعليمات", "قانون", "لائحة", "الرقابة المالية", "ضوابط", "حظر"],
    },
    "Investment & FDI": {
        "weight": 6,
        "terms": ["investment", "fdi", "investor", "deal", "acquisition", "stake", "privatisation", "privatization",
                  "ipo", "ras el-hekma", "golden license",
                  "استثمار", "الاستثمار", "المستثمرين", "صفقة", "استحواذ", "حصة", "الطروحات", "الخصخصة", "طرح",
                  "رأس الحكمة", "الرخصة الذهبية"],
    },
    "Fiscal & budget": {
        "weight": 6,
        "terms": ["budget", "deficit", "tax", "vat", "subsidy", "subsidies", "ministry of finance", "spending",
                  "primary surplus",
                  "الموازنة", "عجز", "الضرائب", "ضريبة", "الدعم", "وزارة المالية", "الإنفاق", "الفائض الأولي"],
    },
    "External sector": {
        "weight": 6,
        "terms": ["suez canal", "remittances", "tourism", "exports", "imports", "trade deficit", "current account",
                  "balance of payments", "red sea",
                  "قناة السويس", "تحويلات", "السياحة", "الصادرات", "الواردات", "الميزان التجاري", "الحساب الجاري",
                  "ميزان المدفوعات", "البحر الأحمر"],
    },
    "Energy & commodities": {
        "weight": 5,
        "terms": ["fuel", "gas", "lng", "oil", "electricity", "wheat", "gold", "petrol", "diesel",
                  "الوقود", "البنزين", "السولار", "الغاز", "البترول", "الكهرباء", "القمح", "الذهب"],
    },
    "Markets": {
        "weight": 5,
        "terms": ["egx", "stock", "shares", "bourse", "index", "egx30",
                  "البورصة", "الأسهم", "المؤشر", "إيجي إكس"],
    },
    "Growth & data": {
        "weight": 5,
        "terms": ["gdp", "growth", "pmi", "unemployment", "recession",
                  "الناتج المحلي", "النمو", "مؤشر مديري المشتريات", "البطالة", "الركود"],
    },
}

# Words that signal a big, market-moving event. Each adds points (max counted: 3).
IMPACT_TERMS = {
    "emergency": 6, "record": 4, "historic": 4, "surprise": 5, "unexpected": 5, "slashes": 5, "hikes": 5,
    "cuts": 4, "raises": 4, "devalu": 6, "float": 5, "default": 6, "crisis": 4, "billion": 3, "approves": 3,
    "agreement": 3, "signs": 2, "downgrade": 5, "upgrade": 5, "plunge": 4, "surge": 4, "soars": 4, "tumbles": 4,
    "decides": 3, "announces": 2,
    "طارئ": 6, "قياسي": 4, "تاريخي": 4, "مفاجئ": 5, "يخفض": 4, "خفض": 4, "يرفع": 4, "رفع": 4, "تعويم": 6,
    "أزمة": 4, "مليار": 3, "يوافق": 3, "موافقة": 3, "اتفاق": 3, "توقيع": 2, "يقرر": 3, "قرر": 3, "تراجع": 3,
    "ارتفاع": 3, "انخفاض": 3, "يعلن": 2, "تثبيت": 3, "يثبت": 3, "holds": 3, "unchanged": 3,
}

# Stories mentioning these are almost always noise for this dashboard.
EXCLUDE_TERMS = [
    "football", "match", "league", "celebrity", "horoscope", "recipe",
    "مباراة", "الدوري", "كأس", "فنانة", "مسلسل", "حظك اليوم", "الأبراج", "وصفة", "ملعب",
    "stadium",
]

# Sources whose stories are about Egypt even if the headline doesn't say "Egypt".
EGYPT_DOMAINS = ["cbe.org.eg", "mof.gov.eg", "cabinet.gov.eg", "sis.gov.eg", "egx.com.eg", "fra.gov.eg",
                 "capmas.gov.eg"]

# Phrases that a topic should ignore (e.g. "central bank" is monetary policy, not the banking sector).
TOPIC_IGNORE = {
    "Banking sector": ["central bank", "البنك المركزي", "البنك الدولي", "world bank", "development bank",
                       "بنك التنمية", "البنك الأفريقي", "national investment bank", "بنك الاستثمار القومي"],
    "Currency (EGP)": ["pound sterling", "british pound", "الجنيه الذهب", "الجنيه الاسترليني"],
}

# Routine or low-value formats get points removed (daily price tickers, opinion, video, explainers).
ROUTINE_TERMS = {
    "سعر سهم": 12, "اليوم الجمعة": 6, "اليوم السبت": 6, "اليوم الأحد": 6, "اليوم الاثنين": 6,
    "اليوم الثلاثاء": 6, "اليوم الأربعاء": 6, "اليوم الخميس": 6, "عيار 21": 8, "في الصاغة": 8,
    "خبير": 5, "خبيرة": 5, "فيديو": 6, "إنفوجراف": 4, "تليفزيون": 6, "اعرف": 3, "متى": 3, "كيف": 3, "لماذا": 3,
    "price today": 8, "share price": 10, "opinion": 6, "commentary": 6, "infographic": 4, "in photos": 6,
    "weekly recap": 8, "video": 6, "explainer": 3,
    "تحديث لحظي": 10, "سعر الذهب اليوم": 10, "ختام تعاملات": 6, "منتصف تعاملات": 6, "التعاملات المسائية": 6,
    "التعاملات الصباحية": 6, "صباح": 3, "أسعار الشراء والبيع": 10, "سعر الريال": 10, "سعر اليورو": 8,
    "آخر سعر": 8, "خلال أسبوع": 4,
}

KEEP_DAYS = 7           # how many days of stories to keep in the dashboard data
MAX_ITEMS = 600         # hard cap on stored stories

# ---------------------------------------------------------------------------
# 5. Rumors & expectations page.
#    Stories with these markers are unconfirmed (leaks, forecasts, plans under study).
#    They go to the Rumors page with a plausibility score instead of the main list.
# ---------------------------------------------------------------------------
RUMOR_QUERIES_EN = [
    "Egypt social media rumor bank OR pound OR dollar",
    "Egypt central bank expected",
    "Egypt sources said",
    "Egypt considering OR mulls OR weighs",
    "Egyptian pound forecast",
    "Egypt interest rate poll",
    "Egypt IMF talks",
    "Egypt bank stake sale",
]
RUMOR_QUERIES_AR = [
    "مواقع التواصل الاجتماعي الدولار مصر",
    "السوشيال ميديا البنوك المصرية",
    "منشور متداول البنك المركزي",
    "متداول على مواقع التواصل الجنيه",
    "شائعة البنوك مصر",
    "رصد شائعات مجلس الوزراء",
    "متصدقش اقتصاد",
    "مصادر مصرفية",
    "مصادر حكومية الاقتصاد",
    "توقعات أسعار الفائدة مصر",
    "توقعات سعر الجنيه",
    "مصر تدرس",
    "الحكومة تتجه",
    "شائعات اقتصادية مصر",
    "حقيقة البنك المركزي",
    "مجلس الوزراء ينفي",
]

# kind -> (base plausibility, markers)
RUMOR_KINDS = {
    "Denied by officials": (10, ["denies", "denied", "no truth", "fake news", "ينفي", "نفي", "لا صحة", "عار عن الصحة",
                                 "غير صحيح", "المركز الإعلامي لمجلس الوزراء", "توضح حقيقة", "حقيقة"]),
    "Insider leak": (55, ["sources said", "sources say", "source said", "people familiar", "familiar with the matter",
                          "according to sources", "told reuters", "told bloomberg", "officials said privately",
                          "مصادر", "مصدر مطلع", "مصدر حكومي", "مصدر مصرفي", "مطلعة", "مطلع"]),
    "Analyst forecast": (50, ["expected to", "expects", "forecast", "poll", "analysts", "economists", "projection",
                              "outlook", "likely to", "predict",
                              "توقعات", "يتوقع", "تتوقع", "متوقع", "مرجح", "ترجيح", "المحللين", "محللون", "استطلاع",
                              "مرتقب", "سيناريو"]),
    "Under consideration": (45, ["considering", "mulls", "weighs", "in talks", "plans to", "set to", "studying",
                                 "proposal", "draft bill", "draft law",
                                 "يدرس", "تدرس", "دراسة", "تتجه", "يتجه", "مفاوضات", "محادثات", "مقترح", "مشروع قانون",
                                 "تعتزم", "يعتزم", "خطة لـ"]),
    "Social media post": (20, ["__social__"]),
    "Unverified rumor": (25, ["rumor", "rumour", "speculation", "unconfirmed", "reportedly",
                              "شائعة", "شائعات", "أنباء عن", "أنباء", "تكهنات", "غير مؤكد", "جدل",
                              "مواقع التواصل", "السوشيال ميديا", "متداول", "منشور", "رواد", "social media", "viral"]),
}

# Named analysts/institutions that make a forecast more credible.
ANALYST_NAMES = [
    "goldman", "jpmorgan", "j.p. morgan", "morgan stanley", "hsbc", "citi", "barclays", "capital economics",
    "fitch", "moody", "s&p", "bmi", "imf", "world bank", "ef hermes", "hermes", "beltone", "naeem", "cicapital",
    "renaissance", "standard chartered", "reuters poll",
    "جولدمان", "جي بي مورجان", "مورجان ستانلي", "إتش إس بي سي", "سيتي", "كابيتال إيكونوميكس", "فيتش", "موديز",
    "ستاندرد", "صندوق النقد", "البنك الدولي", "هيرميس", "بلتون", "نعيم", "سي آي كابيتال", "استطلاع رويترز",
]

# Social media: Reddit search feeds (free, no key). Posts here are treated as rumors.
SOCIAL_TERMS = ["dollar", "pound", "bank", "inflation", "IMF", "economy", "interest rate", "devaluation",
                "الدولار", "الجنيه", "البنك", "الاقتصاد"]
SOCIAL_FEEDS = [
    # Reddit blocks GitHub's servers (tested Dec 2026), so it is off. Add Atom/RSS search feeds here if one works.
]

# Wider Egyptian media used ONLY for the Rumors page (they often report what is trending on social media).
# Lower trust than the main whitelist; their confirmed news is ignored.
RUMOR_SOURCES = {
    "elbalad.news": ("صدى البلد", 0.85),
    "parlmany.com": ("برلماني", 0.85),
    "cairo24.com": ("القاهرة 24", 0.80),
    "vetogate.com": ("فيتو", 0.80),
    "dostor.org": ("الدستور", 0.85),
    "alwafd.news": ("الوفد", 0.85),
    "elfagr.org": ("الفجر", 0.75),
    "rosaelyoussef.com": ("روز اليوسف", 0.85),
    "elaosboa.com": ("الأسبوع", 0.80),
    "mobtada.com": ("مبتدا", 0.75),
    "almalnews.com": ("المال", 1.15),
    "investing.com": ("Investing.com", 0.90),
    "aljazeera.net": ("الجزيرة نت", 0.90),
    "aljazeera.com": ("Al Jazeera", 0.90),
    "theguardian.com": ("The Guardian", 1.05),
    "forbesmiddleeast.com": ("Forbes Middle East", 0.95),
    "sadaelarab.com": ("صدى العرب", 0.70),
    "elmogaz.com": ("الموجز", 0.70),
}

MAX_AGE_HOURS = 48       # drop anything published earlier than this when collected
RUMOR_DAYS = 3           # rumors page keeps only the last few days
