
import random
from faker import Faker
from app import app, db
from models import User, JournalEntry

fake = Faker()

MOODS = ['happy', 'sad', 'excited', 'anxious', 'peaceful', 'energetic', 'tired', 'grateful']
TAGS = ['personal', 'work', 'health', 'relationships', 'travel', 'learning', 'goals', 'reflection']

def create_users(num_users=5):
    print(" Creating users...")
    users = []
    
    test_user = User(username='testuser', email='test@example.com')
    test_user.set_password('password123')
    db.session.add(test_user)
    users.append(test_user)
    print(f"    Created test user: testuser / password123")
    
    for i in range(num_users - 1):
        username = fake.user_name()
        email = fake.email()
        user = User(username=username, email=email)
        user.set_password(fake.password(length=10))
        db.session.add(user)
        users.append(user)
        print(f"    Created user: {username}")
    
    db.session.commit()
    print(f"\n Total users created: {len(users)}")
    return users

def create_journal_entries(users, entries_per_user=5):
    print("\n Creating journal entries...")
    total_entries = 0
    
    for user in users:
        print(f"   Creating entries for user: {user.username}")
        for j in range(entries_per_user):
            title = fake.sentence(nb_words=6)[:-1]
            content = fake.paragraph(nb_sentences=5)
            mood = random.choice(MOODS)
            tags = ','.join(random.sample(TAGS, random.randint(1, 3)))
            
            entry = JournalEntry(
                title=title,
                content=content,
                mood=mood,
                tags=tags,
                user_id=user.id
            )
            db.session.add(entry)
            total_entries += 1
            print(f"       Created entry {j+1}: {title[:30]}...")
    
    db.session.commit()
    print(f"\n Total journal entries created: {total_entries}")
    return total_entries

def seed_database():
    print("\n" + "="*60)
    print(" STARTING DATABASE SEEDING ")
    print("="*60 + "\n")
    
    with app.app_context():
        print("  Clearing existing data...")
        db.drop_all()
        print("    Old data removed")
        
        print("  Creating database tables...")
        db.create_all()
        print("    Tables created successfully\n")
        
        users = create_users(num_users=5)
        total_entries = create_journal_entries(users, entries_per_user=5)
        
        print("\n" + "="*60)
        print(" DATABASE SEEDING COMPLETE! ")
        print("="*60)
        print(f"\n FINAL STATISTICS:")
        print(f"   👥 Users: {len(users)}")
        print(f"   📓 Journal Entries: {total_entries}")
        print(f"   📝 Average entries per user: {total_entries // len(users)}")
        
        print("\n TEST LOGIN CREDENTIALS:")
        print("   ┌─────────────────────────────┐")
        print("   │ Username: testuser          │")
        print("   │ Password: password123       │")
        print("   └─────────────────────────────┘")
        
        print("\n You can now run: python app.py")
        print("="*60 + "\n")

if __name__ == '__main__':
    seed_database()