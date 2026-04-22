from flask import Flask, request, jsonify, session
from flask_migrate import Migrate
from flask_restful import Api, Resource
from functools import wraps
from datetime import datetime
from config import Config
from models import db, bcrypt, User, JournalEntry

print(" Starting Flask Application...")

app = Flask(__name__)
app.config.from_object(Config)
print(" Configuration loaded")

db.init_app(app)
bcrypt.init_app(app)
migrate = Migrate(app, db)
api = Api(app)
print(" Extensions initialized")

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return {'error': 'Authentication required'}, 401
        return f(*args, **kwargs)
    return decorated_function

def get_current_user():
    user_id = session.get('user_id')
    if user_id:
        return User.query.get(user_id)
    return None

class Signup(Resource):
    def post(self):
        print(" Signup request received")
        data = request.get_json()
        
        if not data.get('username') or not data.get('email') or not data.get('password'):
            return {'error': 'Username, email, and password are required'}, 400
        
        if User.query.filter_by(username=data['username']).first():
            return {'error': 'Username already exists'}, 409
        
        if User.query.filter_by(email=data['email']).first():
            return {'error': 'Email already exists'}, 409
        
        user = User(username=data['username'], email=data['email'])
        user.set_password(data['password'])
        
        db.session.add(user)
        db.session.commit()
        
        session['user_id'] = user.id
        print(f" User created: {user.username}")
        
        return user.to_dict(), 201

class Login(Resource):
    def post(self):
        print("🔐 Login request received")
        data = request.get_json()
        
        if not data.get('username') or not data.get('password'):
            return {'error': 'Username and password are required'}, 400
        
        user = User.query.filter_by(username=data['username']).first()
        
        if not user or not user.check_password(data['password']):
            return {'error': 'Invalid username or password'}, 401
        
        session['user_id'] = user.id
        session.permanent = True
        print(f" User logged in: {user.username}")
        
        return user.to_dict(), 200

class Logout(Resource):
    @login_required
    def post(self):
        print(" Logout request received")
        session.clear()
        print(" User logged out")
        return {'message': 'Logged out successfully'}, 200

class CheckSession(Resource):
    def get(self):
        user = get_current_user()
        if user:
            print(f" Session active for: {user.username}")
            return user.to_dict(), 200
        print(" No active session")
        return {'error': 'No active session'}, 401

class JournalEntryList(Resource):
    @login_required
    def get(self):
        user = get_current_user()
        print(f" Getting entries for user: {user.username}")
        
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        per_page = min(per_page, 100)
        
        paginated_entries = user.entries.order_by(JournalEntry.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        entries_data = [entry.to_dict() for entry in paginated_entries.items]
        print(f"    Retrieved {len(entries_data)} entries (Page {page}/{paginated_entries.pages})")
        
        return {
            'entries': entries_data,
            'pagination': {
                'page': paginated_entries.page,
                'per_page': paginated_entries.per_page,
                'total_pages': paginated_entries.pages,
                'total_entries': paginated_entries.total,
                'has_next': paginated_entries.has_next,
                'has_prev': paginated_entries.has_prev
            }
        }, 200
    
    @login_required
    def post(self):
        user = get_current_user()
        print(f" Creating new entry for user: {user.username}")
        data = request.get_json()
        
        if not data.get('title'):
            return {'error': 'Title is required'}, 400
        if not data.get('content'):
            return {'error': 'Content is required'}, 400
        
        entry = JournalEntry(
            title=data['title'],
            content=data['content'],
            mood=data.get('mood'),
            tags=','.join(data['tags']) if isinstance(data.get('tags'), list) else data.get('tags'),
            user_id=user.id
        )
        
        db.session.add(entry)
        db.session.commit()
        print(f" Entry created: {entry.title}")
        
        return entry.to_dict(), 201

class JournalEntryDetail(Resource):
    def _get_entry_or_404(self, entry_id, user):
        entry = JournalEntry.query.get(entry_id)
        if not entry:
            return None, {'error': 'Entry not found'}, 404
        if entry.user_id != user.id:
            return None, {'error': 'Unauthorized access'}, 403
        return entry, None, None
    
    @login_required
    def get(self, entry_id):
        user = get_current_user()
        print(f" Getting entry {entry_id} for user: {user.username}")
        entry, error_response, status_code = self._get_entry_or_404(entry_id, user)
        
        if error_response:
            return error_response, status_code
        
        return entry.to_dict(), 200
    
    @login_required
    def patch(self, entry_id):
        user = get_current_user()
        print(f" Updating entry {entry_id} for user: {user.username}")
        entry, error_response, status_code = self._get_entry_or_404(entry_id, user)
        
        if error_response:
            return error_response, status_code
        
        data = request.get_json()
        
        if 'title' in data:
            entry.title = data['title']
        if 'content' in data:
            entry.content = data['content']
        if 'mood' in data:
            entry.mood = data['mood']
        if 'tags' in data:
            entry.tags = ','.join(data['tags']) if isinstance(data['tags'], list) else data['tags']
        
        entry.updated_at = datetime.utcnow()
        db.session.commit()
        print(f" Entry {entry_id} updated")
        
        return entry.to_dict(), 200
    
    @login_required
    def delete(self, entry_id):
        user = get_current_user()
        print(f" Deleting entry {entry_id} for user: {user.username}")
        entry, error_response, status_code = self._get_entry_or_404(entry_id, user)
        
        if error_response:
            return error_response, status_code
        
        db.session.delete(entry)
        db.session.commit()
        print(f" Entry {entry_id} deleted")
        
        return {'message': 'Entry deleted successfully'}, 200

print(" Registering API endpoints...")
api.add_resource(Signup, '/api/signup')
api.add_resource(Login, '/api/login')
api.add_resource(Logout, '/api/logout')
api.add_resource(CheckSession, '/api/check_session')
api.add_resource(JournalEntryList, '/api/entries')
api.add_resource(JournalEntryDetail, '/api/entries/<int:entry_id>')
print(" API endpoints registered")

@app.route('/api/health', methods=['GET'])
def health_check():
    print(" Health check requested")
    return {'status': 'healthy', 'message': 'API is running'}, 200

print("\n" + "="*50)
print(" FLASK API IS READY!")
print("="*50)
print(" Available endpoints:")
print("   POST   /api/signup")
print("   POST   /api/login")
print("   POST   /api/logout")
print("   GET    /api/check_session")
print("   GET    /api/entries")
print("   POST   /api/entries")
print("   GET    /api/entries/<id>")
print("   PATCH  /api/entries/<id>")
print("   DELETE /api/entries/<id>")
print("   GET    /api/health")
print("="*50 + "\n")

if __name__ == '__main__':
    
    app.run(debug=True, port=5000)