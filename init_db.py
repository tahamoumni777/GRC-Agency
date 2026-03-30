from app import app, db
from models import User  # Assuming your User model is in models.py

with app.app_context():
    # 1. Create all tables
    db.create_all()
    
    # 2. Check if admin exists, if not, create him
    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin', role='Manager')
        admin.set_password('admin123') # Ensure your User model has set_password
        db.session.add(admin)
        db.session.commit()
        print("✅ Database initialized and Admin created!")