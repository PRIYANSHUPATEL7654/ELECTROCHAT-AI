"""Fictional demo electronics. Prices in INR. Specs describe the demo models."""

# Category, search terms, spec labels, and rows (model, price, stock, specs, benefit).
COLLECTION = [
    ("Tablets", ("tablet", "tablets", "tabs"), ("Display", "Storage", "Connectivity"), [
        ("Luma Tab Mini", 13999, 24, "8.4-inch LCD", "64 GB", "Wi-Fi 5", "Compact reading tablet with dual speakers"),
        ("Slate Air 11", 23999, 18, "11-inch IPS", "128 GB", "Wi-Fi 6", "Thin tablet with a pressure-sensitive pen"),
        ("Canvas Pro 13", 58999, 9, "13-inch OLED", "512 GB", "Wi-Fi 6E", "Artist tablet with a 120 Hz panel and pen"),
        ("Luma Go LTE", 18999, 28, "10-inch IPS", "128 GB", "4G LTE", "Travel tablet with GPS and a SIM slot"),
    ]),
    ("Monitors", ("monitor", "monitors"), ("Panel", "Resolution", "Refresh rate"), [
        ("Prism Desk 24", 9999, 24, "24-inch IPS", "1080p", "100 Hz", "Office monitor with a low blue light mode"),
        ("Prism Sprint 27", 19999, 16, "27-inch IPS", "1440p", "180 Hz", "Gaming monitor with adaptive sync"),
        ("Vista Ultra 32", 36999, 11, "32-inch IPS", "4K", "60 Hz", "Editing monitor with USB-C power delivery"),
        ("Vista Wide 34", 42999, 7, "34-inch VA", "3440 × 1440", "144 Hz", "Ultrawide monitor for multitasking"),
    ]),
    ("Televisions", ("tv", "tvs", "television", "televisions", "smart tv", "smart tvs"), ("Screen", "Resolution", "Audio"), [
        ("CineGlow 32", 12499, 23, "32-inch LED", "HD", "16 W", "Compact smart TV with screen casting"),
        ("CineGlow 43", 23499, 17, "43-inch LED", "4K", "24 W", "Smart TV with HDR10 and voice search"),
        ("Aura Vision 55", 46999, 12, "55-inch QLED", "4K", "40 W", "Living room TV with local dimming"),
        ("Aura Cinema 65", 97999, 6, "65-inch OLED", "4K", "60 W", "Cinema TV with a 120 Hz panel and HDMI 2.1"),
    ]),
    ("Speakers", ("speaker", "speakers"), ("Output", "Battery life", "Protection"), [
        ("Tempo Dot", 1499, 48, "5 W", "8 hours", "IPX4", "Pocket Bluetooth speaker with a wrist loop"),
        ("Tempo Wave", 3499, 32, "16 W", "14 hours", "IP67", "Waterproof Bluetooth speaker with stereo pairing"),
        ("Tempo Field", 5999, 19, "30 W", "20 hours", "IP67", "Outdoor speaker with dual passive radiators"),
        ("EchoBox Live", 10499, 11, "60 W", "16 hours", "IPX5", "Party speaker with a microphone input"),
    ]),
    ("Projectors", ("projector", "projectors"), ("Resolution", "Brightness", "Light source"), [
        ("Ray Pico", 9499, 19, "720p", "180 ANSI lumens", "LED", "Portable projector with a built-in stand"),
        ("Ray Home", 18999, 13, "1080p", "600 ANSI lumens", "LED", "Home projector with automatic keystone correction"),
        ("Orbit Beam", 32999, 10, "1080p", "1400 ANSI lumens", "DLP LED", "Short throw projector with autofocus"),
        ("Orbit Cinema", 79999, 7, "4K", "2300 ANSI lumens", "Laser", "HDR projector with optical zoom"),
    ]),
    ("Routers", ("router", "routers", "wifi router", "wi-fi router"), ("Standard", "Speed class", "LAN ports"), [
        ("Relay Lite", 1599, 36, "Wi-Fi 5", "AC1200", "2 gigabit", "Dual-band router with a guest network"),
        ("Relay Plus", 2999, 29, "Wi-Fi 6", "AX1800", "3 gigabit", "Home router with WPA3 and parental controls"),
        ("Relay Mesh", 5499, 16, "Wi-Fi 6", "AX3000", "4 gigabit", "Mesh-ready router with app control"),
        ("Relay Speed", 12999, 8, "Wi-Fi 7", "BE6500", "2 multi-gigabit", "Gaming router with traffic prioritization"),
    ]),
    ("Controllers", ("controller", "controllers", "gamepad", "gamepads"), ("Connection", "Platforms", "Weight"), [
        ("Vector Core", 1299, 31, "USB-A", "PC", "210 g", "Wired game controller with dual vibration"),
        ("Vector Air", 2499, 25, "Bluetooth", "Android and PC", "230 g", "Wireless gamepad with remappable buttons"),
        ("Vector Flux", 3999, 17, "2.4 GHz", "PC and Switch", "248 g", "Wireless gamepad with Hall effect sticks"),
        ("Vector Elite", 6999, 9, "Bluetooth and USB-C", "PC and Android", "269 g", "Game controller with trigger stops and rear paddles"),
    ]),
    ("Storage", ("storage", "ssd", "ssds", "external drive", "external drives"), ("Capacity", "Read speed", "Interface"), [
        ("SwiftDisk Go", 3299, 32, "500 GB", "550 MB/s", "USB-C 3.2", "Portable SSD with a slim aluminium shell"),
        ("SwiftDisk One", 6499, 24, "1 TB", "1050 MB/s", "USB-C 3.2", "Portable SSD for photo backups"),
        ("SwiftDisk Duo", 11999, 18, "2 TB", "2000 MB/s", "USB 3.2 Gen 2x2", "External SSD for video editing"),
        ("SwiftDisk Studio", 25999, 8, "4 TB", "2800 MB/s", "USB4", "High-speed external SSD for large projects"),
    ]),
]

CATEGORY_ALIASES = {alias: category for category, aliases, _, _ in COLLECTION for alias in aliases}


def new_products():
    for category, _, labels, rows in COLLECTION:
        for name, price, stock, first, second, third, benefit in rows:
            specs = (first, second, third)
            yield dict(
                name=name, category=category, price=price, stock=stock,
                brand=name.split()[0], model=name.split(" ", 1)[1],
                image_url=f"/models/{name.lower().replace(' ', '-')}.webp",
                description=f"{benefit}. {', '.join(specs)}.",
                specifications=dict(zip(labels, specs)), features=[benefit],
                availability="in_stock", low_stock_threshold=5,
                metadata_json={"source": "demo_collection_2", "specifications_verified": False},
            )
