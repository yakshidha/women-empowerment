import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("SKILL_TO_INCOME_SECRET", "skill-to-income-tn-women-empowerment-2026-secret")
    DATABASE_PATH = os.path.join(BASE_DIR, "skill_to_income.db")
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
    PROFILE_UPLOAD_FOLDER = os.path.join(UPLOAD_FOLDER, "profiles")
    PRODUCT_UPLOAD_FOLDER = os.path.join(UPLOAD_FOLDER, "products")
    VERIFICATION_UPLOAD_FOLDER = os.path.join(UPLOAD_FOLDER, "verification")
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 8 MB max upload
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp", "svg"}
    ALLOWED_DOC_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp", "pdf"}


TAMIL_NADU_DISTRICTS = [
    "Ariyalur", "Chengalpattu", "Chennai", "Coimbatore", "Cuddalore",
    "Dharmapuri", "Dindigul", "Erode", "Kallakurichi", "Kanchipuram",
    "Kanyakumari", "Karur", "Krishnagiri", "Madurai", "Mayiladuthurai",
    "Nagapattinam", "Namakkal", "Nilgiris", "Perambalur", "Pudukkottai",
    "Ramanathapuram", "Ranipet", "Salem", "Sivaganga", "Tenkasi",
    "Thanjavur", "Theni", "Thoothukudi", "Tiruchirappalli", "Tirunelveli",
    "Tirupathur", "Tiruppur", "Tiruvallur", "Tiruvannamalai", "Tiruvarur",
    "Vellore", "Viluppuram", "Virudhunagar"
]

# Coordinates (percentage x, y on our custom Tamil Nadu SVG map) for major districts
DISTRICT_COORDS = {
    "Chennai": (78, 12),
    "Tiruvallur": (73, 10),
    "Chengalpattu": (75, 18),
    "Kanchipuram": (68, 17),
    "Vellore": (57, 15),
    "Ranipet": (63, 15),
    "Tirupathur": (50, 19),
    "Krishnagiri": (39, 21),
    "Dharmapuri": (38, 28),
    "Tiruvannamalai": (60, 25),
    "Viluppuram": (66, 31),
    "Kallakurichi": (57, 33),
    "Cuddalore": (68, 38),
    "Salem": (42, 36),
    "Namakkal": (43, 44),
    "Erode": (31, 41),
    "Nilgiris": (16, 40),
    "Coimbatore": (21, 49),
    "Tiruppur": (28, 50),
    "Karur": (41, 51),
    "Tiruchirappalli": (51, 50),
    "Perambalur": (55, 43),
    "Ariyalur": (61, 45),
    "Mayiladuthurai": (70, 46),
    "Nagapattinam": (71, 53),
    "Tiruvarur": (66, 54),
    "Thanjavur": (60, 54),
    "Pudukkottai": (54, 59),
    "Dindigul": (34, 58),
    "Theni": (27, 66),
    "Madurai": (40, 65),
    "Sivaganga": (50, 67),
    "Virudhunagar": (38, 73),
    "Ramanathapuram": (54, 75),
    "Thoothukudi": (43, 83),
    "Tenkasi": (28, 80),
    "Tirunelveli": (34, 85),
    "Kanyakumari": (30, 94),
}

PRODUCT_CATEGORIES = [
    "Tailoring & Embroidery",
    "Homemade Food & Pickles",
    "Handicrafts & Pottery",
    "Palm Leaf & Basket Weaving",
    "Organic Soaps & Cosmetics",
    "Jewellery & Accessories",
    "Beauty & Mehndi Services",
    "Millet & Traditional Snacks",
]

SKILL_OPTIONS = [
    "Tailoring & Blouse Stitching",
    "Aari & Hand Embroidery",
    "Traditional Cooking & Pickles",
    "Millet Bakery & Snacks",
    "Palm Leaf & Bamboo Craft",
    "Terracotta & Pottery",
    "Herbal Soap & Candle Making",
    "Mehndi & Bridal Makeup",
    "Handmade Jewellery",
    "Digital Marketing & Packaging",
]
