"""
Generate a synthetic search query dataset with ~150k+ unique queries.
Counts follow a Zipf/power-law distribution (realistic for search traffic).
"""

import csv
import os
import math
import itertools
import random

random.seed(42)

# ── Vocabulary ─────────────────────────────────────────────────────────────

TECH_PRODUCTS = [
    "iphone", "iphone 15", "iphone 14", "iphone 13", "iphone 12",
    "iphone pro", "iphone pro max", "iphone mini", "iphone charger",
    "iphone case", "iphone screen protector", "iphone battery",
    "samsung galaxy", "samsung s24", "samsung s23", "samsung s22",
    "samsung a54", "samsung a34", "samsung fold", "samsung flip",
    "samsung tv", "samsung watch", "samsung buds", "samsung tablet",
    "macbook", "macbook pro", "macbook air", "macbook m1", "macbook m2", "macbook m3",
    "macbook charger", "macbook case", "macbook stand",
    "ipad", "ipad pro", "ipad mini", "ipad air", "ipad case", "ipad keyboard",
    "airpods", "airpods pro", "airpods max", "airpods case",
    "apple watch", "apple watch ultra", "apple watch series 9", "apple tv", "apple pencil",
    "pixel 8", "pixel 7", "pixel 8 pro", "google pixel", "pixel watch",
    "windows 11", "windows 10", "windows update", "windows defender",
    "microsoft surface", "surface pro", "surface laptop",
    "xbox series x", "xbox series s", "xbox game pass",
    "ps5", "playstation 5", "ps5 games", "ps5 controller", "ps5 slim",
    "nintendo switch", "nintendo switch lite", "nintendo switch oled",
    "sony headphones", "sony wh1000xm5", "sony camera", "sony tv", "sony xperia",
    "dell laptop", "dell xps", "dell inspiron", "dell monitor",
    "hp laptop", "hp spectre", "hp envy", "hp pavilion",
    "lenovo laptop", "lenovo thinkpad", "lenovo ideapad", "lenovo legion",
    "asus laptop", "asus rog", "asus zenbook", "asus vivobook",
    "acer laptop", "acer aspire", "acer nitro", "acer predator",
    "nvidia rtx 4090", "nvidia rtx 4080", "nvidia rtx 4070", "nvidia rtx 3080",
    "amd rx 7900", "amd rx 7800", "amd rx 6800",
    "intel core i9", "intel core i7", "intel core i5",
    "amd ryzen 9", "amd ryzen 7", "amd ryzen 5",
    "mechanical keyboard", "gaming mouse", "gaming headset", "gaming chair",
    "4k monitor", "ultrawide monitor", "curved monitor", "144hz monitor",
    "smart tv", "4k tv", "oled tv", "qled tv", "8k tv",
    "garmin watch", "fitbit", "smartwatch", "fitness tracker",
    "gopro hero", "action camera", "mirrorless camera", "dslr camera",
    "nikon camera", "canon camera", "sony mirrorless",
    "usb hub", "usb c hub", "wireless charger", "power bank",
    "external ssd", "portable hard drive", "nvme ssd", "docking station",
    "bluetooth speaker", "portable speaker", "soundbar", "subwoofer",
    "webcam", "ring light", "microphone", "streaming mic",
    "vr headset", "meta quest", "oculus quest",
    "drone", "dji drone", "mini drone",
    "smart home", "alexa", "google home", "smart bulb", "smart plug",
    "robot vacuum", "roomba", "air purifier", "humidifier",
]

PROGRAMMING = [
    "python", "javascript", "java", "typescript", "golang", "rust", "kotlin",
    "swift", "c++", "c#", "php", "ruby", "scala", "dart", "r programming",
    "react", "vue js", "angular", "svelte", "next js", "nuxt js",
    "nodejs", "express js", "fastapi", "django", "flask", "spring boot",
    "laravel", "rails", "asp net",
    "postgresql", "mysql", "mongodb", "redis", "sqlite", "cassandra", "elasticsearch",
    "docker", "kubernetes", "terraform", "ansible", "jenkins", "github actions",
    "aws", "azure", "google cloud", "firebase", "netlify", "vercel",
    "git", "github", "gitlab", "bitbucket",
    "machine learning", "deep learning", "neural network", "natural language processing",
    "tensorflow", "pytorch", "scikit learn", "pandas", "numpy", "matplotlib",
    "data science", "data analysis", "data visualization", "tableau", "power bi",
    "system design", "microservices", "rest api", "graphql", "websocket", "grpc",
    "html", "css", "tailwind css", "bootstrap", "sass",
    "algorithms", "data structures", "dynamic programming", "binary search tree",
    "design patterns", "solid principles", "clean code",
    "react native", "flutter", "ionic", "expo",
    "linux", "bash", "vim", "emacs",
    "web scraping", "selenium", "beautifulsoup", "playwright",
    "unit testing", "jest", "pytest", "mocha",
    "regex", "json", "yaml", "xml",
]

HEALTH = [
    "headache", "migraine", "back pain", "neck pain", "joint pain",
    "chest pain", "stomach pain", "abdominal pain", "knee pain", "shoulder pain",
    "weight loss", "lose belly fat", "lose weight fast",
    "keto diet", "intermittent fasting", "mediterranean diet", "vegan diet",
    "paleo diet", "low carb diet", "calorie deficit",
    "anxiety", "depression", "stress", "insomnia", "sleep disorder",
    "high blood pressure", "low blood pressure", "hypertension",
    "diabetes", "type 2 diabetes", "blood sugar", "insulin resistance",
    "high cholesterol", "heart disease", "stroke symptoms",
    "vitamin d", "vitamin b12", "vitamin c", "iron deficiency", "magnesium",
    "covid symptoms", "flu symptoms", "cold remedies", "sore throat",
    "workout", "gym routine", "home workout", "cardio workout", "hiit workout",
    "yoga", "meditation", "pilates", "stretching",
    "protein intake", "protein powder", "creatine", "pre workout",
    "running", "marathon training", "cycling", "swimming",
    "muscle building", "lean muscle", "muscle recovery",
    "acne", "skincare", "moisturizer", "sunscreen", "retinol",
    "hair loss", "hair growth", "hair care",
    "eye strain", "dry eyes", "vision problems",
    "mental health", "therapy", "counseling", "mindfulness",
    "calories", "macros", "nutrition", "meal planning",
    "fasting", "detox", "cleanse",
    "supplements", "fish oil", "probiotics", "collagen",
]

ENTERTAINMENT = [
    "netflix", "disney plus", "hbo max", "amazon prime video", "apple tv plus",
    "peacock", "paramount plus", "crunchyroll", "funimation",
    "movies 2024", "movies 2023", "best movies", "action movies", "comedy movies",
    "horror movies", "thriller movies", "romance movies", "sci fi movies",
    "marvel movies", "dc movies", "star wars", "lord of the rings", "harry potter",
    "avengers", "batman", "spider man", "superman", "wonder woman",
    "stranger things", "the witcher", "house of the dragon",
    "the last of us", "wednesday", "squid game", "money heist",
    "breaking bad", "game of thrones", "the office", "friends", "seinfeld",
    "youtube", "tiktok", "instagram reels", "twitch streaming",
    "spotify", "apple music", "amazon music", "soundcloud",
    "taylor swift", "drake", "beyonce", "eminem", "kendrick lamar",
    "bad bunny", "the weeknd", "billie eilish", "olivia rodrigo",
    "pop music", "rap music", "rock music", "hip hop", "edm",
    "minecraft", "fortnite", "call of duty", "valorant", "apex legends",
    "elden ring", "zelda", "pokemon", "grand theft auto", "roblox",
    "gta 6", "cyberpunk 2077", "baldurs gate", "diablo 4",
    "anime", "manga", "one piece", "naruto", "demon slayer",
    "attack on titan", "jujutsu kaisen", "my hero academia",
    "book recommendations", "fiction books", "mystery books", "fantasy books",
    "podcast", "true crime podcast", "comedy podcast",
]

SHOPPING = [
    "amazon deals", "amazon prime", "amazon best sellers",
    "ebay", "etsy", "walmart", "target", "costco", "best buy",
    "nike", "adidas", "jordan", "new balance", "puma", "under armour",
    "louis vuitton", "gucci", "prada", "chanel", "hermes",
    "zara", "h&m", "uniqlo", "gap", "old navy", "levi jeans",
    "nordstrom", "macy's", "bloomingdale",
    "skincare products", "best moisturizer", "face serum", "eye cream",
    "perfume", "cologne", "fragrance",
    "coffee maker", "keurig", "nespresso", "espresso machine",
    "air fryer", "instant pot", "vitamix", "kitchenaid",
    "mattress", "memory foam mattress", "pillow", "comforter",
    "standing desk", "office chair", "ergonomic chair", "desk lamp",
    "luggage", "travel backpack", "carry on bag", "duffel bag",
    "baby products", "baby monitor", "baby formula", "diaper",
    "dog food", "cat food", "pet supplies", "dog toys",
    "protein bars", "energy drinks", "pre workout supplement",
    "christmas gift ideas", "birthday gift", "anniversary gift",
    "wedding gift", "graduation gift",
    "black friday", "cyber monday", "prime day deals",
    "engagement ring", "wedding ring", "diamond ring",
    "sunglasses", "designer sunglasses", "ray ban", "oakley",
    "watch", "luxury watch", "rolex", "omega watch", "fossil watch",
    "headphones", "wireless headphones", "noise cancelling headphones",
    "earbuds", "wireless earbuds",
]

TRAVEL = [
    "flights", "cheap flights", "flight deals", "airline tickets",
    "hotels", "best hotels", "cheap hotels", "luxury hotels",
    "airbnb", "vacation rental", "resort",
    "paris", "london", "new york", "tokyo", "dubai", "rome", "barcelona",
    "bali", "maldives", "hawaii", "cancun", "phuket", "santorini",
    "europe travel", "asia travel", "southeast asia", "south america",
    "usa road trip", "national parks", "grand canyon", "yellowstone",
    "things to do in paris", "things to do in tokyo", "things to do in london",
    "best restaurants in new york", "best restaurants in rome",
    "visa requirements", "travel insurance", "passport renewal",
    "packing tips", "travel hacks", "budget travel",
    "backpacking", "solo travel", "family vacation",
    "cruise", "disney world", "universal studios", "disneyland",
    "las vegas", "miami beach", "new orleans", "san francisco",
    "travel photography", "travel vlog",
    "hostel", "boutique hotel", "bed and breakfast",
    "flight booking", "hotel booking", "travel app",
]

FINANCE = [
    "stock market", "invest money", "stock market for beginners",
    "index funds", "etf investing", "mutual funds", "bonds",
    "dividend stocks", "growth stocks", "value investing",
    "s&p 500", "nasdaq", "dow jones",
    "cryptocurrency", "bitcoin", "ethereum", "dogecoin", "solana",
    "nft", "defi", "web3", "crypto wallet",
    "401k", "roth ira", "ira", "retirement planning",
    "personal finance", "budgeting", "save money", "emergency fund",
    "credit score", "improve credit score", "credit card",
    "mortgage", "refinance", "home buying", "real estate",
    "passive income", "side hustle", "make money online",
    "financial independence", "retire early", "fire movement",
    "tax deductions", "tax filing", "tax return", "turbotax", "h&r block",
    "life insurance", "health insurance", "car insurance",
    "loan", "student loan", "car loan", "personal loan",
    "bank account", "savings account", "high yield savings",
    "paypal", "venmo", "cashapp", "zelle",
    "dropshipping", "ecommerce", "amazon fba", "print on demand",
    "freelancing", "upwork", "fiverr",
]

FOOD = [
    "pasta recipe", "chicken recipe", "beef recipe", "salmon recipe",
    "vegetarian recipe", "vegan recipe", "gluten free recipe",
    "breakfast recipe", "lunch recipe", "dinner recipe",
    "cake recipe", "cookie recipe", "bread recipe", "pizza recipe",
    "smoothie recipe", "cocktail recipe", "coffee recipe",
    "air fryer recipe", "instant pot recipe", "slow cooker recipe",
    "grill recipe", "bbq recipe",
    "italian food", "mexican food", "japanese food", "indian food",
    "chinese food", "thai food", "korean food", "mediterranean food",
    "sushi recipe", "ramen recipe", "tacos recipe", "curry recipe",
    "keto recipe", "low carb recipe", "high protein recipe",
    "meal prep", "weekly meal prep", "batch cooking",
    "healthy snacks", "healthy lunch", "healthy dinner",
    "chocolate cake", "cheesecake", "brownies", "banana bread",
    "sourdough bread", "homemade pizza", "mac and cheese",
    "chicken wings", "buffalo chicken", "grilled salmon",
    "guacamole", "hummus", "salsa", "tzatziki",
    "food near me", "restaurant near me", "delivery food",
]

EDUCATION = [
    "online courses", "free courses", "udemy", "coursera", "edx",
    "khan academy", "skillshare", "linkedin learning",
    "learn programming", "coding bootcamp", "learn python", "learn javascript",
    "study tips", "how to study", "study schedule", "study techniques",
    "gre prep", "sat prep", "act prep", "gmat prep", "lsat prep",
    "mba", "law school", "medical school", "nursing school",
    "online degree", "community college", "university ranking",
    "scholarship", "financial aid", "student loan forgiveness",
    "resume tips", "cover letter", "job interview", "behavioral interview",
    "linkedin tips", "networking", "salary negotiation",
    "english grammar", "ielts", "toefl", "english writing",
    "learn spanish", "learn french", "learn mandarin", "learn japanese",
    "learn korean", "learn german", "learn italian",
    "public speaking", "presentation skills", "communication skills",
    "leadership skills", "time management", "productivity",
    "critical thinking", "problem solving",
    "mathematics", "calculus", "linear algebra", "statistics",
    "physics tutorial", "chemistry tutorial", "biology tutorial",
    "history", "philosophy", "economics",
]

HOW_TO = [
    "how to lose weight", "how to gain muscle", "how to run faster",
    "how to meditate", "how to sleep better", "how to reduce stress",
    "how to start a business", "how to make money", "how to invest",
    "how to build a website", "how to code", "how to program",
    "how to use python", "how to learn javascript", "how to use git",
    "how to fix wifi", "how to speed up computer", "how to fix laptop",
    "how to reset iphone", "how to backup phone", "how to transfer data",
    "how to unclog drain", "how to fix leaky faucet", "how to paint walls",
    "how to change tire", "how to jumpstart car", "how to change oil",
    "how to sew", "how to knit", "how to crochet",
    "how to draw", "how to paint", "how to sketch",
    "how to play guitar", "how to play piano", "how to read music",
    "how to sing", "how to dance", "how to breakdance",
    "how to take photos", "how to edit photos", "how to use lightroom",
    "how to edit videos", "how to use premiere pro", "how to use davinci resolve",
    "how to write a book", "how to write a resume", "how to write emails",
    "how to be more productive", "how to manage time", "how to focus",
    "how to make friends", "how to improve social skills",
    "how to cook", "how to bake", "how to make coffee",
    "how to save money", "how to budget", "how to invest in stocks",
    "how to buy a house", "how to get mortgage",
    "how to get promoted", "how to ask for raise",
]

# ── Modifiers ──────────────────────────────────────────────────────────────

YEAR_TAGS = ["2024", "2023", "2022"]
HOW_SUFFIXES = ["tutorial", "for beginners", "guide", "explained", "tips", "tricks",
                "how to", "step by step", "review", "vs", "alternative", "examples",
                "online", "free", "best", "top 10", "reddit", "2024", "2023",
                "download", "app", "course", "cheat sheet", "interview questions",
                "crash course", "full course", "complete guide", "roadmap",
                "projects", "exercises", "practice", "certification"]

ACTION_PREFIXES = ["best ", "top ", "cheap ", "free ", "easy ", "learn ", "how to ",
                   "what is ", "why use ", "getting started with "]


def zipf_count(rank: int, max_count: int = 900_000, s: float = 1.07) -> int:
    return max(1, int(max_count / (rank ** s)))


def generate_queries() -> list[tuple[str, int]]:
    seen: set[str] = set()
    candidates: list[str] = []

    def add(q: str):
        q = q.strip().lower()
        if 1 < len(q) <= 100 and q not in seen:
            seen.add(q)
            candidates.append(q)

    all_bases = (
        TECH_PRODUCTS + PROGRAMMING + HEALTH + ENTERTAINMENT +
        SHOPPING + TRAVEL + FINANCE + FOOD + EDUCATION + HOW_TO
    )

    # 1. Base terms as-is
    for b in all_bases:
        add(b)

    # 2. Base + suffix
    for b in all_bases:
        for s in HOW_SUFFIXES:
            add(f"{b} {s}")

    # 3. Prefix + base
    for p in ACTION_PREFIXES:
        for b in all_bases:
            add(f"{p}{b}")

    # 4. Base + year
    for b in all_bases:
        for y in YEAR_TAGS:
            add(f"{b} {y}")

    # 5. How-to queries
    for item in all_bases[:300]:
        add(f"how to {item}")
        add(f"what is {item}")
        add(f"best {item} 2024")
        add(f"learn {item} online")
        add(f"{item} for beginners 2024")

    # 6. vs. comparisons within same domain
    domains = [TECH_PRODUCTS[:60], PROGRAMMING[:60], SHOPPING[:60]]
    for domain in domains:
        for i, a in enumerate(domain):
            for b in domain[i+1:i+5]:
                add(f"{a} vs {b}")

    # 7. "near me" local intent
    local_terms = [
        "restaurant", "coffee shop", "gym", "grocery store", "pharmacy",
        "doctor", "dentist", "hospital", "hair salon", "barber",
        "gas station", "car wash", "mechanic", "lawyer", "accountant",
        "pizza", "sushi", "chinese food", "mexican food", "indian food",
        "hotel", "atm", "bank", "post office", "library",
    ]
    for t in local_terms:
        add(f"{t} near me")
        add(f"best {t} near me")
        add(f"cheap {t} near me")
        add(f"open {t} near me")
        for y in YEAR_TAGS[:1]:
            add(f"best {t} near me {y}")

    # 8. Single popular keywords
    singles = [
        "weather", "news", "translate", "calculator", "maps", "gmail",
        "youtube", "amazon", "google", "facebook", "instagram", "twitter",
        "netflix", "spotify", "reddit", "wikipedia", "pinterest", "tiktok",
        "walmart", "ebay", "target", "bestbuy", "airbnb", "uber",
        "doordash", "grubhub", "yelp", "zillow", "realtor", "linkedin",
        "indeed", "glassdoor", "paypal", "venmo", "cashapp",
        "espn", "nfl", "nba", "mlb", "fifa", "formula 1",
        "wordle", "nyt games", "sudoku", "chess", "crossword",
    ]
    for s in singles:
        add(s)

    # 9. Number + topic
    for n in ["5", "10", "15", "20", "50", "100"]:
        for b in random.sample(all_bases, 400):
            add(f"top {n} {b}")
            add(f"best {n} {b}")

    # 10. "buy" intent
    buy_targets = TECH_PRODUCTS[:100] + SHOPPING[:80]
    for t in buy_targets:
        add(f"buy {t}")
        add(f"buy {t} online")
        add(f"{t} price")
        add(f"{t} deals")
        add(f"cheap {t}")
        add(f"{t} discount")
        add(f"{t} coupon")

    # 11. Programming: error / fix queries
    for lang in ["python", "javascript", "java", "typescript", "react", "nodejs", "css", "sql"]:
        for err in ["error", "not working", "fix", "debug", "issue", "problem", "undefined",
                    "null pointer", "syntax error", "import error", "module not found"]:
            add(f"{lang} {err}")
        for op in ["interview questions", "coding interview", "practice problems",
                   "cheat sheet", "roadmap 2024", "projects for beginners"]:
            add(f"{lang} {op}")

    # 12. Health: symptom + body part
    symptoms = ["pain", "swelling", "rash", "numbness", "weakness", "fatigue", "dizziness"]
    body_parts = ["back", "knee", "shoulder", "neck", "hip", "wrist", "ankle", "stomach"]
    for sym in symptoms:
        for part in body_parts:
            add(f"{part} {sym}")
            add(f"{part} {sym} causes")
            add(f"{part} {sym} treatment")
            add(f"{part} {sym} relief")

    # 13. Recipe + style
    recipe_styles = ["easy", "quick", "healthy", "keto", "vegan", "low calorie",
                     "high protein", "gluten free", "air fryer", "instant pot",
                     "5 ingredient", "30 minute", "one pot"]
    food_items = ["chicken", "pasta", "salmon", "shrimp", "beef", "tofu",
                  "broccoli", "rice", "eggs", "avocado", "sweet potato",
                  "banana", "oats", "lentils", "quinoa"]
    for style in recipe_styles:
        for food in food_items:
            add(f"{style} {food} recipe")
            add(f"{food} {style} recipe")

    # 14. Travel: best time, how long
    destinations = [
        "japan", "thailand", "indonesia", "vietnam", "india",
        "italy", "greece", "spain", "france", "portugal",
        "mexico", "brazil", "peru", "colombia", "argentina",
        "australia", "new zealand", "south africa", "egypt", "morocco",
    ]
    for dest in destinations:
        add(f"best time to visit {dest}")
        add(f"how long to spend in {dest}")
        add(f"things to do in {dest}")
        add(f"{dest} travel guide")
        add(f"{dest} travel tips")
        add(f"{dest} itinerary")
        add(f"cheap flights to {dest}")
        add(f"hotels in {dest}")
        add(f"visa for {dest}")
        add(f"currency in {dest}")
        add(f"weather in {dest}")
        add(f"safety in {dest}")

    # 15. Finance: stock ticker-like queries
    tickers = [
        "apple stock", "google stock", "microsoft stock", "amazon stock",
        "tesla stock", "nvidia stock", "meta stock", "netflix stock",
        "disney stock", "berkshire stock", "jp morgan stock",
    ]
    for t in tickers:
        add(t)
        add(f"{t} price")
        add(f"{t} forecast")
        add(f"{t} analysis")
        add(f"{t} 2024")
        add(f"buy {t}")
        add(f"should i buy {t}")

    # 16. City + activity
    cities_us = [
        "new york", "los angeles", "chicago", "houston", "phoenix",
        "philadelphia", "san antonio", "san diego", "dallas", "san jose",
        "austin", "jacksonville", "fort worth", "columbus", "charlotte",
        "indianapolis", "san francisco", "seattle", "denver", "boston",
        "nashville", "portland", "las vegas", "memphis", "louisville",
        "atlanta", "miami", "minneapolis", "new orleans", "cleveland",
    ]
    cities_world = [
        "london", "paris", "tokyo", "dubai", "singapore", "hong kong",
        "sydney", "toronto", "amsterdam", "berlin", "madrid", "rome",
        "barcelona", "vienna", "prague", "budapest", "lisbon", "dublin",
        "stockholm", "oslo", "copenhagen", "zurich", "geneva",
        "bangkok", "kuala lumpur", "jakarta", "seoul", "taipei",
        "mumbai", "delhi", "bangalore", "cairo", "nairobi",
    ]
    all_cities = cities_us + cities_world
    city_activities = [
        "restaurants", "things to do", "hotels", "attractions",
        "nightlife", "coffee shops", "museums", "parks",
        "shopping", "day trips from",
    ]
    for city in all_cities:
        for act in city_activities:
            add(f"{act} in {city}")
            add(f"best {act} in {city}")
        add(f"moving to {city}")
        add(f"living in {city}")
        add(f"cost of living in {city}")
        add(f"weather in {city}")
        add(f"flights to {city}")
        add(f"hotels in {city}")

    # 17. Profession + topic
    professions = [
        "software engineer", "data scientist", "product manager",
        "ux designer", "devops engineer", "machine learning engineer",
        "frontend developer", "backend developer", "full stack developer",
        "cybersecurity analyst", "cloud architect", "database administrator",
        "doctor", "nurse", "pharmacist", "physical therapist",
        "lawyer", "accountant", "financial advisor",
        "teacher", "professor", "researcher",
        "marketing manager", "sales manager", "hr manager",
    ]
    prof_topics = [
        "salary", "salary 2024", "interview questions", "skills needed",
        "roadmap", "how to become", "resume", "job description",
        "average salary", "career path",
    ]
    for prof in professions:
        for topic in prof_topics:
            add(f"{prof} {topic}")

    # 18. Comparison queries
    tech_compare_pairs = [
        ("iphone 15", "samsung s24"), ("macbook air", "macbook pro"),
        ("ps5", "xbox series x"), ("react", "vue"), ("python", "javascript"),
        ("docker", "kubernetes"), ("mysql", "postgresql"),
        ("aws", "azure"), ("aws", "google cloud"),
        ("tensorflow", "pytorch"), ("django", "fastapi"),
        ("nginx", "apache"), ("redis", "memcached"),
        ("mongodb", "postgresql"), ("graphql", "rest api"),
        ("airpods pro", "sony wh1000xm5"), ("ipad", "samsung tablet"),
        ("keto diet", "intermittent fasting"),
        ("spotify", "apple music"), ("netflix", "disney plus"),
    ]
    for a, b in tech_compare_pairs:
        add(f"{a} vs {b}")
        add(f"{b} vs {a}")
        add(f"{a} vs {b} 2024")
        add(f"which is better {a} or {b}")

    # 19. Price / budget queries
    price_ranges = ["under $50", "under $100", "under $200", "under $500", "under $1000"]
    budget_products = TECH_PRODUCTS[:80] + SHOPPING[:50]
    for prod in budget_products:
        for price in price_ranges[:3]:
            add(f"{prod} {price}")
        add(f"cheap {prod} alternatives")
        add(f"best budget {prod}")

    # 20. "Is X worth it" and "should I" intent queries
    worth_it_products = TECH_PRODUCTS[:60] + SHOPPING[:40]
    for prod in worth_it_products:
        add(f"is {prod} worth it")
        add(f"should i buy {prod}")
        add(f"{prod} pros and cons")
        add(f"{prod} problems")
        add(f"{prod} common issues")

    # 21. Language learning
    languages = [
        "spanish", "french", "german", "italian", "portuguese",
        "mandarin", "japanese", "korean", "arabic", "hindi",
        "russian", "dutch", "swedish", "polish", "turkish",
    ]
    learn_resources = [
        "duolingo", "babbel", "rosetta stone", "pimsleur",
        "youtube", "app", "podcast", "books", "course",
        "for beginners", "fast", "in 30 days", "grammar",
    ]
    for lang in languages:
        add(f"learn {lang}")
        add(f"learn {lang} online")
        add(f"how to learn {lang}")
        add(f"{lang} for beginners")
        add(f"{lang} grammar")
        add(f"{lang} words")
        add(f"{lang} phrases")
        for res in learn_resources:
            add(f"learn {lang} with {res}")
            add(f"best {lang} {res}")

    # 22. School subjects + grade
    subjects = [
        "algebra", "geometry", "calculus", "trigonometry", "statistics",
        "physics", "chemistry", "biology", "earth science",
        "us history", "world history", "government", "economics",
        "english literature", "essay writing", "grammar",
    ]
    grade_levels = ["grade 6", "grade 7", "grade 8", "grade 9", "grade 10",
                    "grade 11", "grade 12", "middle school", "high school", "college"]
    for subj in subjects:
        for grade in grade_levels:
            add(f"{subj} {grade}")
            add(f"{subj} help {grade}")
        add(f"{subj} tutorial")
        add(f"{subj} for beginners")
        add(f"{subj} practice problems")

    # 23. Home improvement
    home_tasks = [
        "paint walls", "install flooring", "replace toilet", "fix leaky faucet",
        "unclog drain", "install ceiling fan", "tile bathroom",
        "build deck", "install fence", "landscape yard",
        "kitchen remodel", "bathroom remodel", "basement finishing",
        "install windows", "roof repair", "drywall repair",
        "electrical wiring", "plumbing", "hvac",
        "hang shelves", "install cabinet", "fix door",
    ]
    for task in home_tasks:
        add(f"how to {task}")
        add(f"{task} diy")
        add(f"{task} cost")
        add(f"{task} tips")
        add(f"{task} for beginners")
        add(f"{task} mistakes to avoid")

    # 24. Career + industry
    industries = [
        "tech", "finance", "healthcare", "education", "marketing",
        "sales", "real estate", "law", "consulting", "government",
        "nonprofit", "startup", "remote work",
    ]
    career_topics = [
        "career change", "entry level jobs", "salary", "job market",
        "skills needed", "internship", "how to get into",
        "best companies", "future of",
    ]
    for ind in industries:
        for topic in career_topics:
            add(f"{ind} {topic}")
            add(f"{topic} in {ind}")

    # 25. Pet care
    pets = ["dog", "cat", "puppy", "kitten", "rabbit", "hamster", "fish", "bird", "turtle"]
    pet_topics = [
        "food", "diet", "training", "behavior", "health", "grooming",
        "toys", "care", "breed", "adoption", "vet", "vaccination",
        "insurance", "names", "lifespan",
    ]
    for pet in pets:
        for topic in pet_topics:
            add(f"{pet} {topic}")
            add(f"best {pet} {topic}")
            add(f"{pet} {topic} tips")

    # 26. DIY / crafts
    crafts = [
        "knitting", "crocheting", "sewing", "quilting", "embroidery",
        "painting", "drawing", "watercolor", "acrylic painting",
        "woodworking", "leatherworking", "candle making", "soap making",
        "jewelry making", "pottery", "origami", "paper crafts",
        "scrapbooking", "calligraphy", "resin art",
    ]
    for craft in crafts:
        add(craft)
        add(f"{craft} for beginners")
        add(f"{craft} tutorial")
        add(f"{craft} supplies")
        add(f"{craft} ideas")
        add(f"learn {craft}")
        add(f"how to start {craft}")

    # 28. Sports
    sports = [
        "soccer", "football", "basketball", "baseball", "tennis",
        "golf", "cricket", "rugby", "hockey", "volleyball",
        "swimming", "cycling", "running", "boxing", "mma",
        "wrestling", "gymnastics", "track and field", "triathlon",
        "pickleball", "padel", "badminton", "table tennis", "squash",
        "skiing", "snowboarding", "surfing", "skateboarding",
        "rock climbing", "hiking",
    ]
    sport_topics = [
        "rules", "tips for beginners", "equipment", "training",
        "best players", "world cup", "championship", "schedule",
        "highlights", "history", "positions", "scoring",
        "drills", "strategy", "conditioning",
    ]
    for sport in sports:
        for topic in sport_topics:
            add(f"{sport} {topic}")
        add(f"how to play {sport}")
        add(f"learn {sport}")
        add(f"best {sport} players 2024")
        add(f"{sport} for kids")

    # 29. Common software errors
    error_langs = ["python", "javascript", "java", "react", "typescript", "css", "html", "sql"]
    error_types = [
        "undefined is not a function", "null pointer exception",
        "module not found", "import error", "syntax error",
        "typeerror", "valueerror", "keyerror", "indexerror",
        "cors error", "404 error", "500 internal server error",
        "cannot read property", "is not defined",
        "uncaught exception", "stack overflow",
        "segmentation fault", "out of memory",
        "connection refused", "timeout error",
        "permission denied", "access denied",
    ]
    for lang in error_langs:
        for err in error_types:
            add(f"{lang} {err}")
            add(f"fix {lang} {err}")
            add(f"{lang} {err} solution")

    # 30. Cloud + service combinations
    cloud_providers = ["aws", "azure", "google cloud", "firebase", "heroku", "digitalocean", "vercel", "netlify"]
    cloud_services = [
        "tutorial", "pricing", "vs", "certification", "setup",
        "deploy", "database", "serverless", "storage", "cdn",
        "authentication", "monitoring", "logging", "security",
        "cost optimization", "best practices",
    ]
    for cloud in cloud_providers:
        for service in cloud_services:
            add(f"{cloud} {service}")
        add(f"how to use {cloud}")
        add(f"{cloud} for beginners")
        add(f"{cloud} free tier")
        add(f"{cloud} interview questions")

    # 31. Cooking methods × ingredients
    methods = [
        "grilled", "baked", "fried", "air fried", "roasted",
        "steamed", "slow cooked", "smoked", "poached", "sauteed",
    ]
    ingredients2 = [
        "chicken breast", "pork chops", "salmon fillet", "shrimp",
        "beef steak", "lamb chops", "tofu", "tempeh",
        "broccoli", "asparagus", "brussel sprouts", "zucchini",
        "potatoes", "sweet potatoes", "cauliflower", "carrots",
    ]
    for method in methods:
        for ing in ingredients2:
            add(f"{method} {ing}")
            add(f"{method} {ing} recipe")
            add(f"how to make {method} {ing}")

    # 32. Mobile app categories
    app_categories = [
        "productivity apps", "meditation apps", "fitness apps",
        "language learning apps", "budgeting apps", "investment apps",
        "recipe apps", "meal planning apps", "habit tracking apps",
        "note taking apps", "password manager apps", "vpn apps",
        "photo editing apps", "video editing apps", "music apps",
        "podcast apps", "news apps", "weather apps",
        "navigation apps", "travel apps", "shopping apps",
        "dating apps", "social media apps", "gaming apps",
    ]
    platforms = ["iphone", "android", "ipad", "mac", "windows"]
    for cat in app_categories:
        add(cat)
        add(f"best {cat}")
        add(f"free {cat}")
        add(f"top {cat} 2024")
        for plat in platforms[:3]:
            add(f"best {cat} for {plat}")

    # 33. Medical conditions + management
    conditions = [
        "arthritis", "fibromyalgia", "lupus", "multiple sclerosis",
        "parkinson's disease", "alzheimer's", "dementia",
        "adhd", "autism", "dyslexia",
        "celiac disease", "ibs", "crohn's disease", "ulcerative colitis",
        "hypothyroidism", "hyperthyroidism", "hashimoto's",
        "psoriasis", "eczema", "rosacea",
        "sleep apnea", "restless leg syndrome",
        "gerd", "acid reflux", "gastritis",
        "kidney stones", "gallstones", "appendicitis",
    ]
    condition_aspects = [
        "symptoms", "treatment", "diet", "medication", "natural remedies",
        "causes", "diagnosis", "living with", "management", "exercise",
    ]
    for cond in conditions:
        for aspect in condition_aspects:
            add(f"{cond} {aspect}")
        add(f"what is {cond}")
        add(f"how to manage {cond}")

    # 34. Side hustle / income ideas
    side_hustles = [
        "freelance writing", "graphic design", "web development",
        "social media management", "virtual assistant",
        "online tutoring", "selling on etsy", "amazon fba",
        "dropshipping", "affiliate marketing", "blogging",
        "youtube channel", "podcasting", "online courses",
        "photography", "videography", "voice acting",
        "transcription", "translation", "data entry",
        "pet sitting", "dog walking", "house cleaning",
        "lawn care", "handyman", "personal training",
        "rideshare driving", "food delivery", "grocery delivery",
    ]
    hustle_topics = [
        "how to start", "how to make money", "income potential",
        "for beginners", "tips", "mistakes to avoid",
        "tools needed", "getting first client", "scaling",
    ]
    for hustle in side_hustles:
        for topic in hustle_topics:
            add(f"{hustle} {topic}")
        add(hustle)

    # 35. Productivity tools
    tools = [
        "notion", "obsidian", "roam research", "logseq", "evernote",
        "todoist", "things 3", "ticktick", "asana", "trello",
        "jira", "linear", "clickup", "monday.com", "basecamp",
        "slack", "discord", "teams", "zoom", "loom",
        "figma", "sketch", "adobe xd", "canva", "framer",
        "vscode", "vim", "neovim", "emacs", "sublime text",
        "postman", "insomnia", "datagrip", "dbeaver",
        "obsidian plugins", "notion templates",
    ]
    tool_aspects = [
        "tutorial", "review", "tips", "alternatives", "vs",
        "setup", "pricing", "features", "keyboard shortcuts",
        "workflow", "templates", "plugins",
    ]
    for tool in tools:
        for aspect in tool_aspects:
            add(f"{tool} {aspect}")
        add(tool)

    # 27. Fitness programs
    fitness_programs = [
        "p90x", "insanity workout", "crossfit", "orangetheory",
        "beachbody", "barre", "peloton", "soul cycle",
        "couch to 5k", "marathon training plan", "triathlon training",
        "powerlifting program", "strength training program",
        "calisthenics", "bodyweight workout",
    ]
    for prog in fitness_programs:
        add(prog)
        add(f"{prog} review")
        add(f"{prog} results")
        add(f"{prog} schedule")
        add(f"{prog} for beginners")

    # 36. Big cross-product: ALL bases × extended intent phrases
    extended_intents = [
        "not working", "how to fix", "error fix", "keeps crashing",
        "slow", "not responding", "freezing", "restarting",
        "update", "latest version", "new features", "changelog",
        "install", "uninstall", "reinstall", "setup guide",
        "best settings", "optimize", "speed up", "improve",
        "comparison", "pros cons", "worth buying", "should i get",
        "beginner mistakes", "common mistakes", "tips and tricks",
        "hidden features", "advanced tips", "expert tips",
        "vs alternatives", "free alternatives", "open source alternative",
        "discount code", "promo code", "best price", "where to buy",
        "warranty", "return policy", "customer service",
        "battery life", "performance test", "benchmark",
        "waterproof", "drop test", "durability test",
        "unboxing", "first impressions", "long term review",
        "repair guide", "replacement parts", "accessories",
        "compatible with", "works with", "integration",
    ]
    for base in all_bases[:500]:
        for intent in extended_intents:
            add(f"{base} {intent}")

    # 37. Question-style queries
    question_words = [
        "what is", "what are", "what does", "what should",
        "how does", "how many", "how much", "how long",
        "why is", "why does", "why should",
        "when is", "when does", "when should",
        "where is", "where to", "where can",
        "which is better", "who invented", "can i",
    ]
    question_topics = (
        TECH_PRODUCTS[:80] + PROGRAMMING[:50] + HEALTH[:50] +
        ENTERTAINMENT[:40] + FINANCE[:40] + FOOD[:40]
    )
    for qw in question_words:
        for topic in question_topics[:60]:
            add(f"{qw} {topic}")

    # 38. "Best X for Y" pattern
    best_products = (
        TECH_PRODUCTS[:60] + SHOPPING[:40] +
        ["laptop", "phone", "headphones", "camera", "tablet"]
    )
    use_cases = [
        "students", "working from home", "gaming", "video editing",
        "music production", "programming", "travel", "business",
        "seniors", "kids", "photographers", "athletes",
        "small business", "content creators", "streamers",
        "college students", "remote workers", "beginners",
    ]
    for prod in best_products:
        for uc in use_cases:
            add(f"best {prod} for {uc}")

    # 39. "{Year} X" and "X in {Year}"
    years = ["2021", "2022", "2023", "2024", "2025"]
    year_topics = (
        TECH_PRODUCTS[:100] + PROGRAMMING[:60] + ENTERTAINMENT[:60] +
        SHOPPING[:40] + FINANCE[:30]
    )
    for yr in years:
        for topic in year_topics[:120]:
            add(f"{yr} {topic}")
            add(f"{topic} in {yr}")

    # 40. Programming: language × concept
    lang_list = [
        "python", "javascript", "typescript", "java", "golang",
        "rust", "kotlin", "swift", "php", "ruby", "scala", "dart",
    ]
    concepts = [
        "async await", "closures", "generics", "interfaces", "inheritance",
        "polymorphism", "encapsulation", "recursion", "memoization",
        "list comprehension", "lambda functions", "decorators",
        "error handling", "exception handling", "try catch",
        "file reading", "file writing", "json parsing", "http requests",
        "unit tests", "integration tests", "mocking",
        "environment variables", "config management",
        "logging", "debugging", "profiling",
        "multithreading", "concurrency", "async programming",
        "design patterns", "factory pattern", "singleton", "observer pattern",
        "orm", "database connection", "query optimization",
        "api integration", "oauth", "jwt", "authentication",
        "caching", "rate limiting", "pagination",
        "docker containerize", "ci cd pipeline", "deployment",
    ]
    for lang in lang_list:
        for concept in concepts:
            add(f"{lang} {concept}")
            add(f"how to {concept} in {lang}")

    # 41. Health: food + nutrition impact
    nutrition_foods = [
        "coffee", "green tea", "turmeric", "ginger", "garlic",
        "blueberries", "spinach", "broccoli", "avocado", "olive oil",
        "salmon", "eggs", "greek yogurt", "almonds", "walnuts",
        "dark chocolate", "red wine", "bone broth", "fermented foods",
        "apple cider vinegar", "coconut oil", "chia seeds", "flaxseeds",
    ]
    nutrition_aspects = [
        "benefits", "side effects", "daily intake", "overdose",
        "for weight loss", "for inflammation", "for brain health",
        "for heart health", "for gut health", "for energy",
        "before workout", "after workout", "on empty stomach",
        "interactions", "with medication",
    ]
    for food in nutrition_foods:
        for aspect in nutrition_aspects:
            add(f"{food} {aspect}")

    # 42. Real estate terms
    re_topics = [
        "first time home buyer", "how to buy a house", "home buying process",
        "mortgage pre approval", "down payment", "closing costs",
        "home inspection", "real estate agent", "fsbo", "listing agent",
        "buyers agent", "escrow", "title insurance", "homeowners insurance",
        "property tax", "hoa fees", "home warranty",
        "investment property", "rental property", "airbnb rental",
        "house flipping", "fix and flip", "real estate investing",
        "reits", "real estate syndication",
        "home renovation roi", "kitchen remodel value", "bathroom remodel value",
        "curb appeal ideas", "staging tips",
        "zillow estimate", "home appraisal", "market value",
        "buyers market", "sellers market", "housing market 2024",
        "mortgage rates 2024", "interest rates forecast",
    ]
    for topic in re_topics:
        add(topic)
        add(f"{topic} beginners")
        add(f"{topic} tips")
        add(f"{topic} 2024")

    # 43. Mental health & self-improvement
    mental_topics = [
        "self confidence", "self esteem", "self discipline",
        "morning routine", "evening routine", "daily habits",
        "gratitude journal", "journaling prompts", "vision board",
        "goal setting", "smart goals", "accountability",
        "procrastination", "overcoming procrastination",
        "motivation tips", "staying motivated", "mindset shift",
        "growth mindset", "fixed mindset",
        "emotional intelligence", "empathy", "active listening",
        "conflict resolution", "setting boundaries",
        "saying no", "people pleasing", "codependency",
        "imposter syndrome", "overthinking", "negative thoughts",
        "positive affirmations", "law of attraction",
        "stoicism", "mindfulness practice", "breathwork",
        "gratitude practice", "cold shower benefits",
        "dopamine detox", "social media detox", "digital minimalism",
        "minimalism lifestyle", "slow living", "intentional living",
    ]
    for topic in mental_topics:
        add(topic)
        add(f"how to overcome {topic}")
        add(f"{topic} tips")
        add(f"{topic} for beginners")
        add(f"how to practice {topic}")
        add(f"books on {topic}")

    # 44. Remote work + productivity
    remote_topics = [
        "work from home setup", "home office setup", "desk setup",
        "remote work tips", "working from home productivity",
        "best home office chair", "monitor arm", "desk mat",
        "standing desk benefits", "ergonomic setup",
        "time zone management", "async communication",
        "virtual team management", "remote team culture",
        "focus techniques", "deep work", "flow state",
        "pomodoro technique", "time blocking", "calendar management",
        "inbox zero", "email management tips",
        "notion for productivity", "obsidian workflow",
        "pkm system", "second brain",
    ]
    for topic in remote_topics:
        add(topic)
        add(f"{topic} 2024")
        add(f"best {topic}")

    # 45. Celebrities / public figures × topics
    celebrities = [
        "elon musk", "jeff bezos", "bill gates", "mark zuckerberg",
        "warren buffett", "sam altman", "jensen huang", "sundar pichai",
        "satya nadella", "tim cook", "reid hoffman", "marc andreessen",
        "taylor swift", "beyonce", "drake", "kanye west", "rihanna",
        "lebron james", "stephen curry", "cristiano ronaldo", "lionel messi",
        "serena williams", "tiger woods", "michael jordan",
        "joe biden", "donald trump", "barack obama", "kamala harris",
        "emma watson", "ryan reynolds", "dwayne johnson", "tom hanks",
        "oprah winfrey", "ellen degeneres",
    ]
    celeb_topics = [
        "net worth", "age", "height", "wife", "husband", "kids",
        "house", "cars", "early life", "career", "education",
        "best quotes", "books", "podcast", "instagram", "twitter",
        "latest news", "interview", "biography",
    ]
    for celeb in celebrities:
        for topic in celeb_topics:
            add(f"{celeb} {topic}")

    # 46. University / college topics
    universities = [
        "harvard", "mit", "stanford", "yale", "princeton",
        "caltech", "columbia", "uc berkeley", "ucla", "university of michigan",
        "carnegie mellon", "georgia tech", "purdue", "ohio state",
        "oxford", "cambridge", "imperial college", "eth zurich",
    ]
    uni_topics = [
        "acceptance rate", "tuition", "ranking", "application",
        "gpa requirements", "sat scores", "scholarships",
        "computer science program", "mba program", "online courses",
        "alumni", "campus", "housing",
    ]
    for uni in universities:
        for topic in uni_topics:
            add(f"{uni} {topic}")
        add(f"how to get into {uni}")
        add(f"{uni} vs")

    # 47. Specific programming topics (deep)
    ds_algo = [
        "binary search", "bubble sort", "merge sort", "quick sort",
        "heap sort", "insertion sort", "selection sort", "radix sort",
        "linked list", "doubly linked list", "circular linked list",
        "binary tree", "binary search tree", "avl tree", "red black tree",
        "hash table", "hash map", "hash set",
        "stack", "queue", "deque", "priority queue",
        "graph", "directed graph", "weighted graph",
        "breadth first search", "depth first search",
        "dijkstra algorithm", "bellman ford", "floyd warshall",
        "dynamic programming", "memoization", "tabulation",
        "greedy algorithm", "divide and conquer", "backtracking",
        "sliding window", "two pointers", "fast slow pointers",
        "trie", "segment tree", "fenwick tree", "union find",
        "topological sort", "minimum spanning tree", "kruskal algorithm",
    ]
    for algo in ds_algo:
        add(algo)
        add(f"{algo} implementation")
        add(f"{algo} python")
        add(f"{algo} javascript")
        add(f"{algo} java")
        add(f"{algo} tutorial")
        add(f"{algo} complexity")
        add(f"{algo} example")
        add(f"how to implement {algo}")

    # 48. Startup / entrepreneurship
    startup_topics = [
        "startup ideas", "startup funding", "venture capital", "angel investor",
        "seed funding", "series a funding", "startup valuation",
        "product market fit", "minimum viable product", "mvp",
        "customer discovery", "user research", "a b testing",
        "growth hacking", "viral marketing", "content marketing",
        "seo strategy", "email marketing", "social media marketing",
        "b2b sales", "b2c marketing", "saas business model",
        "churn rate", "customer lifetime value", "customer acquisition cost",
        "net promoter score", "retention rate",
        "pitch deck", "investor pitch", "business plan",
        "co founder", "startup team", "hiring first employees",
        "equity compensation", "stock options", "vesting schedule",
        "trademark", "patent", "incorporate startup", "llc vs corporation",
        "lean startup", "agile methodology", "scrum",
    ]
    for topic in startup_topics:
        add(topic)
        add(f"{topic} 2024")
        add(f"how to {topic}")
        add(f"{topic} for beginners")
        add(f"{topic} guide")

    # 49. Gardening
    garden_plants = [
        "tomatoes", "peppers", "cucumbers", "zucchini", "lettuce",
        "basil", "rosemary", "mint", "lavender", "succulents",
        "roses", "sunflowers", "hydrangeas", "hostas", "ferns",
        "pothos", "snake plant", "monstera", "peace lily", "orchids",
        "apple tree", "lemon tree", "fig tree", "blueberry bushes",
    ]
    garden_topics = [
        "care", "watering", "fertilizer", "pruning", "propagation",
        "diseases", "pests", "indoor", "outdoor", "growing guide",
        "beginners", "container", "companion plants",
    ]
    for plant in garden_plants:
        for topic in garden_topics:
            add(f"{plant} {topic}")
        add(f"how to grow {plant}")
        add(f"growing {plant} from seed")

    # 50. Country + topic combinations
    countries = [
        "usa", "uk", "canada", "australia", "germany", "france",
        "india", "china", "japan", "south korea", "brazil", "mexico",
        "netherlands", "sweden", "switzerland", "singapore", "uae",
    ]
    country_topics = [
        "visa", "work visa", "tourist visa", "cost of living",
        "best cities", "weather", "currency", "healthcare",
        "tax system", "job market", "average salary",
        "immigration", "permanent residency", "citizenship",
        "culture", "food", "language",
    ]
    for country in countries:
        for topic in country_topics:
            add(f"{country} {topic}")
        add(f"moving to {country}")
        add(f"living in {country} pros cons")
        add(f"work in {country} as foreigner")

    # 51. Interview prep (very popular search category)
    interview_types = [
        "software engineer interview", "data scientist interview",
        "product manager interview", "ux designer interview",
        "frontend developer interview", "backend developer interview",
        "devops interview", "cloud engineer interview",
        "machine learning engineer interview", "data engineer interview",
        "ios developer interview", "android developer interview",
        "sql interview", "python interview", "javascript interview",
        "java interview", "react interview", "nodejs interview",
        "system design interview", "behavioral interview", "coding interview",
    ]
    interview_aspects = [
        "questions", "questions and answers", "preparation guide",
        "tips", "common questions", "hard questions",
        "cheat sheet", "study guide", "how to prepare",
        "mock interview", "practice problems", "resources",
        "top 50 questions", "for freshers", "for experienced",
    ]
    for itype in interview_types:
        for aspect in interview_aspects:
            add(f"{itype} {aspect}")

    # 52. Diet plans in detail
    diet_plans = [
        "keto diet", "paleo diet", "vegan diet", "vegetarian diet",
        "intermittent fasting", "16 8 fasting", "omad diet",
        "mediterranean diet", "dash diet", "whole30 diet",
        "carnivore diet", "flexitarian diet", "plant based diet",
        "anti inflammatory diet", "low fodmap diet", "aip diet",
        "calorie counting", "macro tracking", "intuitive eating",
        "blood type diet", "ayurvedic diet",
    ]
    diet_aspects = [
        "meal plan", "food list", "what to eat", "what to avoid",
        "results", "before and after", "success stories",
        "week 1", "beginner guide", "for weight loss",
        "for muscle gain", "for women", "for men",
        "grocery list", "snacks", "breakfast ideas",
        "lunch ideas", "dinner ideas", "dessert recipes",
        "side effects", "benefits", "risks",
    ]
    for diet in diet_plans:
        for aspect in diet_aspects:
            add(f"{diet} {aspect}")

    # 53. Marketing channels
    marketing_channels = [
        "seo", "content marketing", "email marketing", "social media marketing",
        "ppc advertising", "google ads", "facebook ads", "instagram ads",
        "tiktok ads", "youtube ads", "linkedin ads", "twitter ads",
        "influencer marketing", "affiliate marketing", "referral marketing",
        "event marketing", "podcast marketing", "video marketing",
        "mobile marketing", "push notifications", "sms marketing",
    ]
    marketing_aspects = [
        "strategy", "tips", "for beginners", "for small business",
        "tools", "metrics", "roi", "case study",
        "mistakes to avoid", "best practices", "2024 trends",
        "budget", "how to start", "course", "certification",
        "software", "analytics", "reporting",
    ]
    for channel in marketing_channels:
        for aspect in marketing_aspects:
            add(f"{channel} {aspect}")

    # 54. Home decor styles
    decor_styles = [
        "minimalist", "scandinavian", "bohemian", "industrial",
        "modern farmhouse", "mid century modern", "japandi",
        "coastal", "traditional", "contemporary", "rustic",
        "art deco", "eclectic", "maximalist", "cottagecore",
    ]
    decor_rooms = [
        "living room", "bedroom", "kitchen", "bathroom",
        "home office", "dining room", "outdoor patio",
        "entryway", "nursery", "kids room",
    ]
    for style in decor_styles:
        for room in decor_rooms:
            add(f"{style} {room}")
            add(f"{style} {room} ideas")
            add(f"{style} {room} decor")
        add(f"{style} interior design")
        add(f"{style} home ideas")
        add(f"{style} design tips")

    # 55. Musical instruments + learning
    instruments = [
        "guitar", "piano", "drums", "violin", "cello",
        "bass guitar", "ukulele", "saxophone", "trumpet",
        "flute", "clarinet", "harp", "banjo", "mandolin",
        "synthesizer", "keyboard", "djing", "music production",
    ]
    music_aspects = [
        "for beginners", "tutorial", "chords", "scales", "theory",
        "online lessons", "best apps", "practice routine",
        "how long to learn", "self taught", "books",
        "fingerpicking", "strumming patterns", "sight reading",
    ]
    for instrument in instruments:
        for aspect in music_aspects:
            add(f"{instrument} {aspect}")
            add(f"how to play {instrument}")
            add(f"learn {instrument} online")

    # 56. Tech specs & configurations
    storage_sizes = ["64gb", "128gb", "256gb", "512gb", "1tb", "2tb"]
    ram_sizes = ["8gb", "16gb", "32gb", "64gb"]
    screen_sizes = ["13 inch", "14 inch", "15 inch", "16 inch", "27 inch", "32 inch"]
    laptops = ["macbook pro", "macbook air", "dell xps", "lenovo thinkpad", "hp spectre", "asus zenbook"]
    phones = ["iphone 15", "samsung s24", "pixel 8", "oneplus 12"]

    for laptop in laptops:
        for storage in storage_sizes:
            add(f"{laptop} {storage}")
            add(f"{laptop} {storage} review")
        for ram in ram_sizes:
            add(f"{laptop} {ram} ram")
        for screen in screen_sizes[:4]:
            add(f"{laptop} {screen}")

    for phone in phones:
        for storage in storage_sizes[:4]:
            add(f"{phone} {storage}")
            add(f"{phone} {storage} price")

    # 57. Software version queries
    versions = [
        ("python", ["3.8", "3.9", "3.10", "3.11", "3.12"]),
        ("node", ["16", "18", "20", "21"]),
        ("react", ["17", "18", "19"]),
        ("angular", ["15", "16", "17", "18"]),
        ("docker", ["20", "23", "24", "25"]),
        ("ubuntu", ["20.04", "22.04", "24.04"]),
        ("windows", ["10", "11"]),
        ("macos", ["ventura", "sonoma", "sequoia"]),
        ("ios", ["16", "17", "18"]),
        ("android", ["13", "14", "15"]),
    ]
    for tech, vers in versions:
        for v in vers:
            add(f"{tech} {v}")
            add(f"{tech} {v} new features")
            add(f"{tech} {v} release date")
            add(f"{tech} {v} tutorial")
            add(f"{tech} {v} upgrade guide")
            add(f"{tech} {v} vs {tech} {vers[max(0, vers.index(v)-1)]}" if vers.index(v) > 0 else f"{tech} {v} vs previous")

    # 58. Popular online platform specific queries
    platforms_detail = {
        "youtube": ["how to grow channel", "youtube seo", "youtube algorithm", "monetization", "thumbnails",
                    "shorts strategy", "youtube studio", "analytics", "community tab", "membership"],
        "instagram": ["reels algorithm", "grow followers", "hashtags strategy", "stories tips",
                      "instagram shopping", "creator fund", "collab posts", "carousel posts"],
        "tiktok": ["go viral", "tiktok algorithm", "tiktok seo", "tiktok shop", "creator marketplace",
                   "tiktok ads", "duet strategy", "trending sounds"],
        "reddit": ["how to use reddit", "karma farming", "reddit ads", "subreddit", "reddit ama",
                   "reddit gold", "reddit tips", "best subreddits"],
        "linkedin": ["linkedin seo", "linkedin algorithm", "grow linkedin", "linkedin premium worth it",
                     "linkedin cold message", "linkedin job search", "linkedin creator mode"],
        "twitter": ["twitter algorithm 2024", "grow twitter", "twitter spaces", "twitter blue",
                    "twitter threads", "twitter ads", "twitter analytics"],
    }
    for platform, queries in platforms_detail.items():
        for q in queries:
            add(f"{platform} {q}")
            add(f"{q} on {platform}")
            add(f"how to {q} on {platform}")

    # 59. Specific coding project ideas
    project_types = ["beginner", "intermediate", "advanced", "portfolio", "resume"]
    coding_langs_proj = ["python", "javascript", "react", "nodejs", "java", "kotlin", "swift"]
    for lang in coding_langs_proj:
        for ptype in project_types:
            add(f"{lang} {ptype} projects")
            add(f"{lang} project ideas for {ptype}")
        add(f"build {lang} projects")
        add(f"{lang} open source projects")
        add(f"{lang} github projects")
        add(f"real world {lang} projects")

    # 60. Seasonal queries
    seasons = ["spring", "summer", "fall", "winter"]
    seasonal_topics = [
        "outfits", "fashion trends", "recipes", "activities", "home decor",
        "garden", "skincare routine", "workout", "travel destinations",
        "allergies", "vegetables", "flowers",
    ]
    for season in seasons:
        for topic in seasonal_topics:
            add(f"{season} {topic}")
            add(f"best {season} {topic}")
            add(f"{topic} for {season}")
            add(f"{season} {topic} ideas")

    # 61. Car models + topics
    car_brands = [
        "toyota", "honda", "ford", "chevrolet", "bmw", "mercedes",
        "audi", "volkswagen", "hyundai", "kia", "tesla", "rivian",
        "nissan", "subaru", "mazda", "jeep", "ram", "gmc",
        "lexus", "acura", "infiniti", "cadillac", "lincoln",
    ]
    car_models = {
        "toyota": ["camry", "corolla", "rav4", "highlander", "prius", "tacoma", "4runner"],
        "honda": ["civic", "accord", "crv", "pilot", "odyssey", "hrv", "passport"],
        "ford": ["f150", "mustang", "explorer", "escape", "bronco", "expedition", "edge"],
        "bmw": ["3 series", "5 series", "x3", "x5", "m3", "m5", "7 series"],
        "mercedes": ["c class", "e class", "gle", "glc", "s class", "a class"],
        "tesla": ["model 3", "model y", "model s", "model x", "cybertruck"],
        "hyundai": ["tucson", "santa fe", "sonata", "elantra", "ioniq 5", "ioniq 6"],
    }
    car_topics = [
        "review", "reliability", "mpg", "problems", "price",
        "maintenance cost", "pros cons", "vs", "safety rating",
        "best year", "depreciation", "resale value", "oil change",
    ]
    for brand in car_brands:
        for topic in car_topics:
            add(f"{brand} {topic}")
        add(f"best {brand} models")
        add(f"cheapest {brand}")

    for brand, models in car_models.items():
        for model in models:
            for topic in car_topics:
                add(f"{brand} {model} {topic}")
            add(f"{brand} {model}")
            add(f"buy {brand} {model}")

    # 62. AI / ChatGPT queries
    ai_tools = [
        "chatgpt", "claude", "gemini", "copilot", "midjourney",
        "dall e", "stable diffusion", "runway ml", "elevenlabs",
        "perplexity ai", "character ai", "jasper ai", "copy ai",
        "github copilot", "cursor ai", "tabnine", "codeium",
    ]
    ai_topics = [
        "tutorial", "tips", "prompts", "vs chatgpt", "free vs paid",
        "alternatives", "how to use", "api", "pricing",
        "for students", "for business", "for coding", "for writing",
        "best prompts", "prompt engineering", "jailbreak",
        "accuracy", "hallucinations", "limitations",
    ]
    for tool in ai_tools:
        for topic in ai_topics:
            add(f"{tool} {topic}")
        add(tool)
        add(f"how to use {tool}")
        add(f"{tool} review 2024")

    # 63. Security + privacy
    security_topics = [
        "vpn", "best vpn", "vpn for streaming", "vpn for torrenting",
        "nordvpn review", "expressvpn review", "surfshark review",
        "password manager", "bitwarden", "1password", "lastpass",
        "two factor authentication", "2fa setup", "authenticator app",
        "dark web scan", "identity theft protection",
        "antivirus software", "malware removal", "ransomware",
        "phishing attack", "social engineering",
        "privacy browser", "tor browser", "brave browser",
        "private search engine", "duckduckgo", "startpage",
        "end to end encryption", "secure messaging",
        "cyber security career", "ethical hacking", "penetration testing",
        "bug bounty", "ceh certification", "cissp certification",
        "oscp certification", "comptia security plus",
    ]
    for topic in security_topics:
        add(topic)
        add(f"best {topic}")
        add(f"{topic} 2024")
        add(f"{topic} for beginners")
        add(f"{topic} tutorial")

    # 64. Photography
    photo_topics = [
        "portrait photography", "landscape photography", "street photography",
        "wildlife photography", "macro photography", "astrophotography",
        "product photography", "food photography", "wedding photography",
        "newborn photography", "real estate photography",
        "lightroom tutorial", "photoshop tutorial", "capture one",
        "raw vs jpeg", "aperture explained", "shutter speed guide",
        "iso settings", "depth of field", "bokeh effect",
        "composition rules", "rule of thirds", "golden ratio",
        "photography lighting", "natural light photography", "studio lighting",
        "camera settings for beginners", "manual mode photography",
        "best camera lenses", "prime lens vs zoom lens",
        "camera bag", "tripod", "nd filter", "polarizer filter",
    ]
    for topic in photo_topics:
        add(topic)
        add(f"{topic} tips")
        add(f"{topic} tutorial")
        add(f"{topic} for beginners")
        add(f"best {topic}")
        add(f"how to improve {topic}")

    # 65. Math / academic topics at specific levels
    math_topics = [
        "linear equations", "quadratic equations", "systems of equations",
        "polynomial functions", "rational functions", "exponential functions",
        "logarithm rules", "natural log", "common log",
        "matrix multiplication", "matrix determinant", "eigenvalues",
        "derivatives", "chain rule", "product rule", "quotient rule",
        "integration by parts", "u substitution", "partial fractions",
        "limits", "l hopital rule", "epsilon delta",
        "probability distributions", "normal distribution", "binomial distribution",
        "hypothesis testing", "p value", "confidence interval",
        "regression analysis", "correlation coefficient",
        "set theory", "boolean algebra", "logic gates",
        "complex numbers", "polar coordinates", "vectors",
    ]
    for topic in math_topics:
        add(topic)
        add(f"{topic} tutorial")
        add(f"{topic} examples")
        add(f"{topic} practice problems")
        add(f"how to solve {topic}")
        add(f"{topic} explained simply")
        add(f"khan academy {topic}")

    # 66. Specific game guides
    games = [
        "minecraft", "fortnite", "roblox", "gta 5", "among us",
        "valorant", "league of legends", "dota 2", "overwatch 2",
        "apex legends", "pubg", "call of duty warzone",
        "elden ring", "dark souls", "zelda totk", "zelda botw",
        "pokemon scarlet violet", "pokemon go",
        "cyberpunk 2077", "baldurs gate 3", "diablo 4",
        "hogwarts legacy", "star wars jedi", "god of war",
        "spider man 2", "horizon forbidden west", "final fantasy 16",
        "street fighter 6", "mortal kombat 1", "tekken 8",
        "stardew valley", "animal crossing", "sims 4",
    ]
    game_aspects = [
        "tips", "beginner guide", "walkthrough", "best builds",
        "cheats", "mods", "how to play", "controls",
        "best weapons", "best class", "achievements",
        "dlc worth it", "multiplayer guide", "story explained",
        "patch notes", "update 2024", "system requirements",
    ]
    for game in games:
        for aspect in game_aspects:
            add(f"{game} {aspect}")

    # 67. Specific programming frameworks deep dive
    frameworks = [
        "nextjs", "nuxtjs", "sveltekit", "astro", "remix",
        "nestjs", "hono", "elysia", "fastify", "express",
        "spring boot", "quarkus", "micronaut",
        "django rest framework", "fastapi", "flask restx",
        "rails api", "sinatra",
        "flutter", "react native", "expo", "ionic",
        "electron", "tauri",
    ]
    fw_topics = [
        "tutorial", "getting started", "best practices", "performance",
        "authentication", "authorization", "database integration",
        "testing", "deployment", "docker", "vs",
        "2024", "roadmap", "interview questions",
        "real world project", "full stack tutorial",
        "typescript integration", "api development",
    ]
    for fw in frameworks:
        for topic in fw_topics:
            add(f"{fw} {topic}")

    # 68. Cooking tools/appliances
    appliances = [
        "instant pot duo", "ninja foodi", "cosori air fryer",
        "kitchenaid stand mixer", "vitamix blender", "ninja blender",
        "breville espresso machine", "nespresso vertuo",
        "traeger grill", "weber grill", "kamado joe",
        "lodge cast iron", "le creuset dutch oven",
        "cuisinart food processor", "mandoline slicer",
        "sous vide machine", "dehydrator", "bread maker",
        "rice cooker", "pressure cooker", "slow cooker",
        "waffle maker", "panini press", "toaster oven",
        "electric griddle", "indoor grill",
    ]
    appliance_topics = [
        "review", "recipes", "how to use", "clean", "problems",
        "accessories", "vs", "worth it", "amazon",
        "black friday deal",
    ]
    for appliance in appliances:
        for topic in appliance_topics:
            add(f"{appliance} {topic}")

    # 69. Movies/shows by genre + year
    genres = ["action", "comedy", "horror", "romance", "thriller", "sci fi",
              "documentary", "animation", "fantasy", "drama", "crime", "mystery"]
    movie_years = ["2020", "2021", "2022", "2023", "2024"]
    for genre in genres:
        for year in movie_years:
            add(f"best {genre} movies {year}")
            add(f"top {genre} movies {year}")
            add(f"{genre} movies {year} list")
            add(f"new {genre} movies {year}")
            add(f"{genre} series {year}")
            add(f"best {genre} shows {year}")

    # 70. Personal finance calculations
    calc_topics = [
        "mortgage calculator", "car loan calculator", "compound interest calculator",
        "retirement calculator", "savings calculator", "investment returns calculator",
        "net worth calculator", "debt payoff calculator", "budget calculator",
        "tax calculator", "paycheck calculator", "hourly to salary",
        "inflation calculator", "roi calculator", "break even calculator",
        "home affordability calculator", "rent vs buy calculator",
        "student loan repayment calculator", "401k contribution calculator",
    ]
    for topic in calc_topics:
        add(topic)
        add(f"free {topic}")
        add(f"online {topic}")
        add(f"best {topic}")

    # 71. Famous quotes / sayings
    quote_sources = [
        "motivational quotes", "inspirational quotes", "life quotes",
        "success quotes", "leadership quotes", "business quotes",
        "friendship quotes", "love quotes", "funny quotes",
        "stoic quotes", "marcus aurelius quotes", "seneca quotes",
        "einstein quotes", "darwin quotes", "feynman quotes",
        "steve jobs quotes", "elon musk quotes", "warren buffett quotes",
        "short quotes", "powerful quotes", "daily quotes",
        "monday motivation", "morning quotes", "good morning quotes",
    ]
    for source in quote_sources:
        add(source)
        add(f"best {source}")
        add(f"{source} 2024")
        add(f"top 50 {source}")
        add(f"famous {source}")

    # 72. Self learning resources
    for lang in PROGRAMMING[:30]:
        add(f"free {lang} resources")
        add(f"best {lang} books 2024")
        add(f"best {lang} youtube channels")
        add(f"best {lang} podcasts")
        add(f"best {lang} blogs")
        add(f"{lang} open source projects to contribute")
        add(f"{lang} documentation")
        add(f"{lang} style guide")
        add(f"{lang} best practices 2024")

    # 73. Misc trending specific searches
    misc = [
        "ozempic side effects", "ozempic for weight loss", "ozempic cost",
        "chatgpt plus worth it", "chatgpt 4 vs 3.5",
        "apple intelligence features", "apple intelligence iphone",
        "vision pro review", "vision pro apps", "vision pro worth it",
        "threads vs twitter", "threads tips",
        "google io 2024", "apple wwdc 2024",
        "whatsapp channels", "instagram threads",
        "bard vs chatgpt", "gemini ultra vs chatgpt 4",
        "openai sora", "sora video generator",
        "anthropic claude", "claude 3 opus",
        "llama 3 tutorial", "mistral ai",
        "meta ai vs chatgpt", "microsoft copilot tips",
        "rabbit r1 review", "humane ai pin review",
        "nothing phone 2 review",
        "google pixel fold review", "motorola razr review",
        "snapdragon 8 gen 3", "apple a18 chip",
    ]
    for q in misc:
        add(q)
        add(f"{q} 2024")

    # 74. API & developer tools
    dev_tools = [
        "postman tutorial", "postman collections", "postman tests",
        "swagger documentation", "openapi spec", "api documentation",
        "graphql playground", "graphql schema", "graphql mutations",
        "github copilot tips", "github actions workflow", "github pages deploy",
        "gitlab ci cd", "jenkins pipeline", "circleci tutorial",
        "terraform modules", "terraform state", "terraform apply",
        "ansible playbook", "ansible roles", "ansible tutorial",
        "prometheus monitoring", "grafana dashboard", "grafana alerts",
        "elk stack tutorial", "elasticsearch query", "kibana tutorial",
        "kafka tutorial", "rabbitmq tutorial", "redis pub sub",
        "grpc tutorial", "protocol buffers", "thrift rpc",
        "nginx configuration", "nginx load balancer", "nginx reverse proxy",
        "apache configuration", "apache virtual host",
        "ssl certificate", "lets encrypt", "cloudflare setup",
        "cdn setup", "cloudfront tutorial", "fastly cdn",
    ]
    for tool in dev_tools:
        add(tool)
        add(f"{tool} 2024")
        add(f"{tool} beginners")

    # 75. Specific number + unit patterns (guaranteed unique)
    calorie_queries = [f"{n} calorie meal" for n in [300, 400, 500, 600, 700, 800, 1000, 1200, 1500, 2000]]
    protein_queries = [f"{n}g protein meal" for n in [20, 30, 40, 50, 100, 150]]
    workout_queries = [f"{n} minute workout" for n in [5, 10, 15, 20, 30, 45, 60]]
    distance_queries = [f"run {n} miles" for n in [1, 2, 3, 5, 6, 10, 13, 26]]
    calorie_foods = [f"{n} calories in chicken", f"{n} calories in rice", f"{n} calories in banana"]

    for q in calorie_queries + protein_queries + workout_queries + distance_queries:
        add(q)
        add(f"how to {q}")
        add(f"best {q}")
        add(f"{q} plan")
        add(f"easy {q}")

    # More number patterns
    storage_queries = [f"{n}gb external drive" for n in [250, 500, 1000, 2000, 4000]]
    monitor_queries = [f"{n}hz gaming monitor" for n in [60, 75, 120, 144, 165, 240, 360]]
    for q in storage_queries + monitor_queries:
        add(q)
        add(f"best {q}")
        add(f"cheap {q}")

    # Budget-based queries
    for budget in [100, 200, 300, 500, 1000, 1500, 2000]:
        for category in ["laptop", "gaming pc", "camera", "headphones", "phone", "smartwatch"]:
            add(f"best {category} under {budget}")
            add(f"best {category} for {budget} dollars")
            add(f"{category} budget {budget}")

    # Screen resolution queries
    for res in ["1080p", "1440p", "4k", "8k"]:
        for display in ["monitor", "tv", "gaming monitor", "laptop"]:
            add(f"best {res} {display}")
            add(f"{res} {display} review")
            add(f"cheap {res} {display}")

    print(f"Generated {len(candidates):,} unique queries")
    return candidates


def assign_counts(queries: list[str]) -> list[tuple[str, int]]:
    # Shuffle to assign ranks randomly (not alphabetically)
    shuffled = list(queries)
    random.shuffle(shuffled)
    result = []
    for rank, q in enumerate(shuffled, start=1):
        result.append((q, zipf_count(rank)))
    # Sort by count descending
    result.sort(key=lambda x: -x[1])
    return result


def main():
    out_dir = os.path.join(os.path.dirname(__file__), "..", "data")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "queries.csv")

    print("Generating search query dataset…")
    queries = generate_queries()
    data = assign_counts(queries)

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["query", "count"])
        writer.writerows(data)

    print(f"Saved to {out_path}")
    counts = [c for _, c in data]
    print(f"\nTop 10 queries:")
    for q, c in data[:10]:
        print(f"  {q:<55} {c:>10,}")
    print(f"\nDataset stats:")
    print(f"  Total queries  : {len(data):,}")
    print(f"  Max count      : {max(counts):,}")
    print(f"  Min count      : {min(counts):,}")
    print(f"  Median count   : {sorted(counts)[len(counts)//2]:,}")


if __name__ == "__main__":
    main()
