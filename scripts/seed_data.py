import boto3
import random
import time
from datetime import datetime, timedelta, timezone

dynamodb = boto3.resource('dynamodb')

# Referencje do tabel
t_accounts = dynamodb.Table('Accounts')
t_profiles = dynamodb.Table('Profiles')
t_sessions = dynamodb.Table('Sessions')
t_playback = dynamodb.Table('PlaybackEvents')
t_mylist = dynamodb.Table('MyList')

first_names = ["Maria", "Dave", "Anna", "Piotr", "John", "Elena", "Lucas", "Sofia", "Marek", "Kasia"]
last_names = ["Lopez", "Kim", "Nowak", "Kowalski", "Smith", "Garcia", "Muller", "Rossi", "Wisniewski", "Lee"]
countries = ["PL", "US", "DE", "GB", "FR", "ES"]
statuses = ["ACTIVE", "ACTIVE", "ACTIVE", "PAST_DUE", "CANCELED"]
avatars = ["mickey_02", "stitch_01", "grogu_03", "elsa_01", "ironman_04", "bluey_02"]
devices = ["AppleTV-ABCD", "iPhone-XS-2345", "SamsungTV-9981", "Web-Chrome-01", "PS5-LivingRoom", "iPad-Air-44"]
regions = ["eu-central-1", "us-east-1", "eu-west-1"]
contents = [
    ("MOV#frozen2", "MOVIE", 6180),
    ("MOV#insideout2", "MOVIE", 5760),
    ("MOV#avengers_endgame", "MOVIE", 10860),
    ("EP#ahsoka_s01e03", "EPISODE", 2520),
    ("EP#mandalorian_s02e01", "EPISODE", 3120),
    ("SER#bluey", "EPISODE", 480),
    ("MOV#encanto", "MOVIE", 6120),
    ("EP#loki_s02e06", "EPISODE", 3360),
    ("MOV#elemental", "MOVIE", 6060),
    ("SER#andor_s01e01", "EPISODE", 2580),
]

now = datetime.now(timezone.utc)

def iso_time(days_ago_max=90):
    dt = now - timedelta(days=random.randint(0, days_ago_max), seconds=random.randint(0, 86400))
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")

accounts = []
profiles = []

print("1/5 Generowanie Accounts (150)...")
with t_accounts.batch_writer() as batch:
    for i in range(1, 151):
        acc_id = f"ACC#{1000 + i}"
        fname = random.choice(first_names)
        lname = random.choice(last_names)
        item = {
            "AccountID": acc_id,
            "Email": f"{fname.lower()}.{lname.lower()}{i}@example.com",
            "FullName": f"{fname} {lname}",
            "Country": random.choice(countries),
            "CreatedAt": iso_time(365),
            "Status": random.choice(statuses)
        }
        batch.put_item(Item=item)
        accounts.append(acc_id)

print("2/5 Generowanie Profiles (300)...")
prof_counter = 1
with t_profiles.batch_writer() as batch:
    for acc_id in accounts:
        for role in [("Main", "16+", False), ("Kids", "7+", True)]:
            prof_id = f"PROF#p{prof_counter}"
            prof_counter += 1
            item = {
                "ProfileID": prof_id,
                "AccountID": acc_id,
                "DisplayName": role[0],
                "MaturityRating": role[1],
                "Language": random.choice(["en", "pl", "de", "es"]),
                "Avatar": random.choice(avatars)
            }
            if role[2]:
                item["KidsMode"] = True
            batch.put_item(Item=item)
            profiles.append((prof_id, acc_id))

print("3/5 Generowanie Sessions (300)...")
future_ttl_base = int(time.time()) + 86400 * 30  # +30 dni, aby TTL nie usunął od razu
with t_sessions.batch_writer() as batch:
    for i in range(1, 301):
        prof_id, acc_id = random.choice(profiles)
        item = {
            "SessionID": f"SESS#s{i:04d}",
            "AccountID": acc_id,
            "ProfileID": prof_id,
            "DeviceID": random.choice(devices),
            "IssuedAt": iso_time(7),
            "ExpiresAt": future_ttl_base + random.randint(1000, 500000),
            "IP": f"203.0.113.{random.randint(1, 254)}",
            "Region": random.choice(regions)
        }
        batch.put_item(Item=item)

print("4/5 Generowanie PlaybackEvents (600)...")
used_playback_keys = set()
with t_playback.batch_writer() as batch:
    count = 0
    while count < 600:
        prof_id, acc_id = random.choice(profiles)
        watched_at = iso_time(60)
        if (prof_id, watched_at) in used_playback_keys:
            continue
        used_playback_keys.add((prof_id, watched_at))
        content_id, content_type, duration = random.choice(contents)
        completed = random.choice([True, False])
        pos = duration if completed else random.randint(60, duration - 60)
        item = {
            "ProfileID": prof_id,
            "WatchedAt": watched_at,
            "AccountID": acc_id,
            "ContentID": content_id,
            "ContentType": content_type,
            "PositionSeconds": pos,
            "DurationSeconds": duration,
            "Completed": completed,
            "DeviceID": random.choice(devices)
        }
        batch.put_item(Item=item)
        count += 1

print("5/5 Generowanie MyList (400)...")
used_mylist_keys = set()
with t_mylist.batch_writer() as batch:
    count = 0
    while count < 400:
        prof_id, _ = random.choice(profiles)
        content_id, _, _ = random.choice(contents)
        if (prof_id, content_id) in used_mylist_keys:
            continue
        used_mylist_keys.add((prof_id, content_id))
        added_at = iso_time(90)
        item = {
            "ProfileID": prof_id,
            "ContentID": content_id,
            "AddedAt": added_at,
            "UpdatedAt": added_at
        }
        if random.random() < 0.3:
            item["Notes"] = random.choice(["Favorite", "Watch weekend", "For kids"])
        batch.put_item(Item=item)
        count += 1

print("Gotowe! Załadowano 1750 rekordów.")
