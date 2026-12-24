"""US and Gulf economy sections, and the rules for the "Impact on Egypt" analysis sheet.

Everything here is keyword based (free, no AI). Edit freely.
"""

# Extra reliable sources for these sections (added to the main whitelist).
EXTRA_SOURCES = {
    # US
    "federalreserve.gov": ("Federal Reserve", 1.30),
    "bls.gov": ("US Bureau of Labor Statistics", 1.30),
    "treasury.gov": ("US Treasury", 1.30),
    "marketwatch.com": ("MarketWatch", 1.10),
    "nytimes.com": ("New York Times", 1.10),
    "washingtonpost.com": ("Washington Post", 1.05),
    "barrons.com": ("Barron's", 1.10),
    "axios.com": ("Axios", 1.05),
    "politico.com": ("Politico", 1.05),
    "finance.yahoo.com": ("Yahoo Finance", 1.00),
    "investing.com": ("Investing.com", 0.95),
    # Gulf
    "gulfnews.com": ("Gulf News", 1.05),
    "khaleejtimes.com": ("Khaleej Times", 1.05),
    "spa.gov.sa": ("Saudi Press Agency", 1.25),
    "wam.ae": ("WAM (UAE news agency)", 1.25),
    "qna.org.qa": ("Qatar News Agency", 1.20),
    "aleqt.com": ("الاقتصادية", 1.15),
    "alkhaleej.ae": ("الخليج", 1.05),
    "albayan.ae": ("البيان", 1.05),
    "alittihad.ae": ("الاتحاد", 1.05),
    "okaz.com.sa": ("عكاظ", 1.00),
    "alriyadh.com": ("الرياض", 1.00),
    "saudigazette.com.sa": ("Saudi Gazette", 1.00),
    "opec.org": ("OPEC", 1.30),
    "aljazeera.net": ("الجزيرة نت", 0.95),
    "aljazeera.com": ("Al Jazeera", 0.95),
}

REGIONS = {
    "us": {
        "title": "US economy",
        "queries_en": [
            "Federal Reserve interest rates", "Fed Powell", "US inflation CPI", "US jobs report payrolls",
            "US Treasury yields", "US dollar index", "US tariffs trade", "US economy recession",
            "US GDP growth", "Wall Street stocks", "US debt ceiling deficit", "oil prices",
        ],
        "queries_ar": [
            "الفيدرالي الأمريكي الفائدة", "التضخم في أمريكا", "الاقتصاد الأمريكي", "الدولار الأمريكي مؤشر",
            "الرسوم الجمركية ترامب", "أسعار النفط",
        ],
        "relevance": ["federal reserve", "fed", "powell", "u.s.", "united states", "america", "american",
                      "wall street", "treasury", "dollar", "trump", "washington", "s&p 500", "nasdaq", "dow",
                      "oil", "brent", "crude",
                      "الفيدرالي", "أمريكا", "الأمريكي", "الأمريكية", "الولايات المتحدة", "وول ستريت", "ترامب",
                      "الدولار", "النفط", "برنت"],
        "topics": {
            "Fed & interest rates": (10, ["federal reserve", "fed", "powell", "fomc", "rate cut", "rate hike",
                                          "interest rate", "الفيدرالي", "الاحتياطي الفيدرالي", "باول", "الفائدة"]),
            "US inflation": (8, ["inflation", "cpi", "pce", "consumer prices", "التضخم", "أسعار المستهلكين"]),
            "Dollar & yields": (8, ["dollar", "treasury yield", "bond yield", "treasuries", "10-year",
                                    "الدولار", "عوائد السندات", "سندات الخزانة"]),
            "Jobs & growth": (7, ["jobs", "payrolls", "unemployment", "gdp", "recession", "growth", "consumer spending",
                                  "الوظائف", "البطالة", "الناتج المحلي", "الركود", "النمو"]),
            "Trade & tariffs": (7, ["tariff", "trade war", "trade deal", "import duties", "sanction",
                                    "الرسوم الجمركية", "رسوم جمركية", "الحرب التجارية", "عقوبات"]),
            "Oil & energy": (7, ["oil", "crude", "brent", "opec", "gasoline", "lng", "النفط", "برنت", "أوبك", "الخام"]),
            "Fiscal & debt": (6, ["deficit", "debt ceiling", "national debt", "budget", "shutdown", "spending bill",
                                  "العجز", "سقف الدين", "الدين الأمريكي", "الموازنة", "الإغلاق الحكومي"]),
            "Markets": (5, ["stocks", "wall street", "s&p 500", "nasdaq", "dow", "الأسهم", "وول ستريت", "ناسداك"]),
        },
    },
    "gulf": {
        "title": "Gulf economy",
        "queries_en": [
            "Saudi Arabia economy", "UAE economy", "Qatar economy", "Kuwait economy", "GCC economy",
            "OPEC+ oil output", "Saudi Aramco", "PIF Public Investment Fund", "Gulf investment Egypt",
            "Saudi central bank SAMA", "UAE central bank", "Gulf sovereign wealth fund",
        ],
        "queries_ar": [
            "الاقتصاد السعودي", "الاقتصاد الإماراتي", "الاقتصاد القطري", "اقتصاد الكويت", "دول الخليج اقتصاد",
            "أوبك+ إنتاج النفط", "أرامكو", "صندوق الاستثمارات العامة", "استثمارات خليجية في مصر",
            "ودائع خليجية البنك المركزي المصري", "الإمارات مصر استثمار", "السعودية مصر استثمار",
        ],
        "relevance": ["saudi", "uae", "emirat", "abu dhabi", "dubai", "qatar", "kuwait", "bahrain", "oman", "gulf",
                      "gcc", "opec", "aramco", "pif", "adnoc", "mubadala", "adq",
                      "السعودية", "السعودي", "الإمارات", "الإماراتي", "أبوظبي", "دبي", "قطر", "القطري", "الكويت",
                      "البحرين", "عمان", "الخليج", "الخليجي", "الخليجية", "أوبك", "أرامكو", "صندوق الاستثمارات",
                      "مبادلة", "القابضة"],
        "topics": {
            "Gulf investment in Egypt": (10, ["egypt", "مصر", "المصري", "المصرية", "ras el-hekma", "رأس الحكمة",
                                              "علم الروم"]),
            "Oil & OPEC+": (9, ["oil", "crude", "brent", "opec", "aramco", "output", "barrel",
                                "النفط", "برنت", "أوبك", "أرامكو", "الإنتاج", "برميل"]),
            "Sovereign funds & deals": (7, ["pif", "mubadala", "adq", "qia", "sovereign", "fund", "acquisition",
                                            "stake", "deal", "صندوق", "مبادلة", "القابضة", "جهاز قطر", "صفقة",
                                            "استحواذ", "حصة"]),
            "Monetary policy": (7, ["central bank", "interest rate", "sama", "rate cut", "المركزي", "الفائدة", "ساما"]),
            "Growth & budgets": (6, ["gdp", "growth", "budget", "deficit", "non-oil", "pmi", "vision 2030",
                                     "الناتج", "النمو", "الميزانية", "العجز", "غير النفطي", "رؤية 2030"]),
            "Banking & markets": (5, ["bank", "stocks", "tadawul", "bourse", "ipo", "bond", "sukuk",
                                      "بنك", "البنوك", "الأسهم", "تداول", "البورصة", "طرح", "سندات", "صكوك"]),
            "Jobs & expats": (7, ["expat", "workers", "labour", "labor", "jobs", "visa", "remittance",
                                  "الوافدين", "العمالة", "الوظائف", "التأشيرات", "تحويلات"]),
        },
    },
}

# Rest of the world: feeds the news slide of the Global economy presentation (no tab of its own).
REGIONS["world"] = {
    "title": "World economy",
    "queries_en": [
        "world economy outlook", "IMF global growth", "European Central Bank rates", "Bank of England rates",
        "Bank of Japan rates", "China economy", "euro zone inflation", "global markets stocks bonds",
        "emerging markets currencies", "global trade shipping Red Sea",
    ],
    "queries_ar": ["الاقتصاد العالمي", "البنك المركزي الأوروبي الفائدة", "الاقتصاد الصيني", "الأسواق العالمية"],
    "relevance": ["global economy", "world economy", "global growth", "global trade", "global markets", "imf",
                  "world bank", "oecd", "wto", "ecb", "lagarde", "euro zone", "eurozone", "euro area", "europe", "european",
                  "bank of england", "uk economy", "britain", "germany", "bank of japan", "boj", "japan", "yen",
                  "china", "chinese", "pboc", "yuan", "india", "emerging markets", "federal reserve", "fed", "opec",
                  "الاقتصاد العالمي", "الأسواق العالمية", "صندوق النقد", "المركزي الأوروبي", "منطقة اليورو", "أوروبا",
                  "بنك إنجلترا", "بريطانيا", "ألمانيا", "بنك اليابان", "اليابان", "الصين", "الصيني", "الهند",
                  "الأسواق الناشئة", "الفيدرالي", "أوبك"],
    "topics": {
        "World growth": (10, ["global economy", "world economy", "global growth", "global recession", "world economic outlook",
                              "الاقتصاد العالمي", "النمو العالمي", "الركود العالمي"]),
        "Central banks": (9, ["ecb", "bank of england", "bank of japan", "boj", "pboc", "federal reserve", "fed",
                              "central bank", "rate hike", "rate cut", "interest rate", "المركزي الأوروبي",
                              "بنك إنجلترا", "بنك اليابان", "الفيدرالي", "الفائدة"]),
        "Inflation": (8, ["inflation", "cpi", "consumer prices", "التضخم"]),
        "Growth": (7, ["gdp", "recession", "industrial output", "pmi", "retail sales", "economic growth",
                       "الناتج المحلي", "الركود", "النمو"]),
        "Trade & shipping": (7, ["tariff", "trade war", "trade deal", "exports", "shipping", "red sea", "suez",
                                 "strait of hormuz", "الرسوم الجمركية", "الصادرات", "الشحن", "البحر الأحمر", "مضيق هرمز"]),
        "Energy & commodities": (7, ["oil", "brent", "opec", "gas prices", "lng", "gold", "wheat",
                                     "النفط", "برنت", "أوبك", "الذهب", "القمح"]),
        "Bonds & currencies": (6, ["bond yield", "gilts", "bunds", "treasuries", "dollar", "euro", "yen", "yuan",
                                   "السندات", "الدولار", "اليورو", "الين", "اليوان"]),
        "Stock markets": (4, ["stocks", "shares", "equities", "nikkei", "stoxx", "ftse", "الأسهم"]),
    },
}

# ---------------------------------------------------------------------------
# "Impact on Egypt" analysis sheet.
# Each channel watches some topics in a region and looks for direction words.
# up / down words decide whether today's news is good or bad for Egypt through that channel.
# ---------------------------------------------------------------------------
CHANNELS = [
    {
        "name": "US interest rates → hot money and the pound",
        "region": "us", "topics": ["Fed & interest rates"],
        "good": ["rate cut", "cuts rates", "cut rates", "lower rates", "dovish", "easing", "خفض الفائدة", "يخفض", "خفض"],
        "bad": ["rate hike", "hike", "raises rates", "hawkish", "higher for longer", "higher rates", "tightening",
                "رفع الفائدة", "يرفع", "تشديد", "رفع"],
        "why": "Foreign investors hold large amounts of Egyptian treasury bills. Lower US rates make Egypt's high yields "
               "more attractive, bringing dollar inflows that support the pound and reserves. Higher US rates pull that "
               "money back to the US.",
        "if_good": "Supportive: easier US policy should keep portfolio money flowing into Egyptian debt and ease pressure on the pound.",
        "if_bad": "Pressure: tighter US policy raises the risk of portfolio outflows and a weaker pound; the CBE may have to keep rates high.",
    },
    {
        "name": "Dollar strength and US bond yields → Egypt's borrowing costs",
        "region": "us", "topics": ["Dollar & yields"],
        "good": ["dollar falls", "dollar slips", "weaker dollar", "dollar weakens", "yields fall", "yields drop",
                 "تراجع الدولار", "انخفاض الدولار", "تراجع العوائد"],
        "bad": ["dollar rises", "dollar gains", "stronger dollar", "dollar strengthens", "yields rise", "yields climb",
                "ارتفاع الدولار", "صعود الدولار", "ارتفاع العوائد"],
        "why": "Egypt borrows abroad in dollars (Eurobonds, sukuk). A strong dollar and high US yields make new borrowing "
               "and servicing existing debt more expensive, and make emerging markets less attractive.",
        "if_good": "Supportive: cheaper global dollar funding helps Egypt refinance its external debt.",
        "if_bad": "Pressure: costlier dollar funding raises Egypt's external debt service and weighs on the pound.",
    },
    {
        "name": "US inflation → path of US rates",
        "region": "us", "topics": ["US inflation"],
        "good": ["inflation cools", "inflation eases", "inflation slows", "lower than expected", "softer",
                 "تباطؤ التضخم", "تراجع التضخم", "انخفاض التضخم"],
        "bad": ["inflation rises", "inflation accelerates", "hotter", "higher than expected", "sticky",
                "ارتفاع التضخم", "تسارع التضخم"],
        "why": "US inflation decides whether the Fed can cut rates, which in turn drives flows into Egyptian debt.",
        "if_good": "Supportive: cooling US inflation raises the chance of Fed cuts later.",
        "if_bad": "Pressure: hot US inflation keeps Fed rates high for longer.",
    },
    {
        "name": "US trade policy and tariffs → Egypt's exports",
        "region": "us", "topics": ["Trade & tariffs"],
        "good": ["exempt", "deal", "agreement", "eases tariffs", "lifts tariffs", "اتفاق", "إعفاء", "تخفيف الرسوم"],
        "bad": ["new tariffs", "raises tariffs", "trade war", "imposes", "escalat", "فرض رسوم", "رسوم جديدة", "الحرب التجارية"],
        "why": "Egypt exports to the US (QIZ textiles, agriculture) and is hit by any global trade slowdown. Some tariff "
               "shifts can also redirect orders to Egypt from countries facing higher US duties.",
        "if_good": "Supportive: calmer trade policy helps global demand and Egypt's export orders.",
        "if_bad": "Mixed to negative: a trade war slows world demand, though Egypt may win some diverted orders.",
    },
    {
        "name": "Oil prices → Egypt's import bill and fuel subsidies",
        "region": "both", "topics": ["Oil & energy", "Oil & OPEC+"],
        "good": ["oil falls", "oil drops", "prices fall", "lower oil", "output increase", "raise output", "boost output",
                 "تراجع النفط", "انخفاض أسعار النفط", "زيادة الإنتاج", "هبوط النفط"],
        "bad": ["oil rises", "oil jumps", "prices rise", "higher oil", "output cut", "cut output", "supply cut",
                "ارتفاع النفط", "ارتفاع أسعار النفط", "خفض الإنتاج", "صعود النفط"],
        "why": "Egypt is a net importer of fuel and gas. Higher oil raises its import bill, fuel subsidy costs and inflation. "
               "On the other side, high oil makes Gulf states richer, which supports Gulf investment in Egypt and "
               "remittances from Egyptians working there.",
        "if_good": "Mostly supportive: cheaper oil eases Egypt's import bill and inflation (but trims Gulf windfalls).",
        "if_bad": "Mostly pressure: dearer oil widens Egypt's import bill and subsidies (partly offset by stronger Gulf inflows).",
    },
    {
        "name": "Gulf investment and deposits → FDI and reserves",
        "region": "gulf", "topics": ["Gulf investment in Egypt", "Sovereign funds & deals"],
        "good": ["invest", "deal", "agreement", "deposit", "stake", "acquire", "signs", "billion",
                 "استثمار", "صفقة", "اتفاق", "وديعة", "ودائع", "حصة", "استحواذ", "توقيع", "مليار"],
        "bad": ["withdraw", "halt", "suspend", "delay", "cancel", "سحب", "تعليق", "تأجيل", "إلغاء", "وقف"],
        "why": "Gulf states are Egypt's biggest source of foreign direct investment and central bank deposits "
               "(for example the Ras El-Hekma deal with the UAE). New deals bring dollars quickly.",
        "if_good": "Supportive: Gulf money adds to Egypt's reserves and supports the pound.",
        "if_bad": "Pressure: delayed or withdrawn Gulf funding removes an important dollar source.",
    },
    {
        "name": "Gulf economy and jobs → remittances from Egyptians abroad",
        "region": "gulf", "topics": ["Jobs & expats", "Growth & budgets"],
        "good": ["growth", "expands", "surplus", "hiring", "jobs", "نمو", "فائض", "توسع", "وظائف", "توظيف"],
        "bad": ["contraction", "slowdown", "deficit", "layoffs", "cuts spending", "austerity", "انكماش", "تباطؤ",
                "عجز", "تسريح", "خفض الإنفاق", "تقشف", "توطين"],
        "why": "Millions of Egyptians work in the Gulf; their remittances are Egypt's largest dollar source. A strong Gulf "
               "economy means more jobs and more money sent home. Localisation of jobs (Saudisation etc.) works the other way.",
        "if_good": "Supportive: a growing Gulf economy should keep remittances strong.",
        "if_bad": "Pressure: slower Gulf growth, spending cuts or job localisation could reduce remittances.",
    },
]
