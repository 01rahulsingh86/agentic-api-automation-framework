"""
Mock API Server for Testing
This is a simple Flask server that mimics the API defined in api_spec.json
"""

import json
import time
import random
from datetime import datetime
from flask import Flask, request, jsonify

app = Flask(__name__)

# Mock data storage
users = {}
next_user_id = 1
auth_tokens = {}

# Helper functions
def generate_token():
    """Generate a simple auth token"""
    return f"token_{random.randint(1000, 9999)}"

def get_user_from_token(token):
    """Get user from auth token"""
    return auth_tokens.get(token)

def validate_user_data(data, required_fields=None):
    """Validate user input data"""
    if required_fields is None:
        required_fields = ["name", "email"]
    
    errors = []
    
    for field in required_fields:
        if field not in data or not data[field]:
            errors.append(f"Missing required field: {field}")
    
    if "email" in data:
        email = data["email"]
        if "@" not in email or "." not in email:
            errors.append("Invalid email format")
    
    if "password" in data:
        password = data["password"]
        if len(password) < 8:
            errors.append("Password must be at least 8 characters long")
    
    return errors

# API Routes
@app.route("/users", methods=["GET"])
def get_users():
    """Get all users"""
    # Simulate some processing time
    time.sleep(random.uniform(0.1, 0.5))
    
    # Check for authentication (optional for this endpoint)
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header[7:]
        user = get_user_from_token(token)
        if not user:
            return jsonify({"error": "Invalid token"}), 401
    
    return jsonify(list(users.values()))

@app.route("/users", methods=["POST"])
def create_user():
    """Create a new user"""
    global next_user_id
    
    # Simulate processing time
    time.sleep(random.uniform(0.2, 0.8))
    
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400
    
    # Validate input
    errors = validate_user_data(data, ["name", "email", "password"])
    if errors:
        return jsonify({"error": "Validation failed", "details": errors}), 400
    
    # Check if email already exists
    for user in users.values():
        if user["email"] == data["email"]:
            return jsonify({"error": "Email already exists"}), 400
    
    # Create new user
    user = {
        "id": next_user_id,
        "name": data["name"],
        "email": data["email"],
        "created_at": datetime.now().isoformat()
    }
    
    users[next_user_id] = user
    next_user_id += 1
    
    return jsonify(user), 201

@app.route("/users/<int:user_id>", methods=["GET"])
def get_user(user_id):
    """Get user by ID"""
    # Simulate processing time
    time.sleep(random.uniform(0.1, 0.3))
    
    if user_id not in users:
        return jsonify({"error": "User not found"}), 404
    
    return jsonify(users[user_id])

@app.route("/users/<int:user_id>", methods=["PUT"])
def update_user(user_id):
    """Update user"""
    # Simulate processing time
    time.sleep(random.uniform(0.2, 0.6))
    
    if user_id not in users:
        return jsonify({"error": "User not found"}), 404
    
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400
    
    # Validate input
    errors = validate_user_data(data, ["name", "email"])
    if errors:
        return jsonify({"error": "Validation failed", "details": errors}), 400
    
    # Update user
    user = users[user_id]
    if "name" in data:
        user["name"] = data["name"]
    if "email" in data:
        # Check if email already exists for another user
        for uid, u in users.items():
            if uid != user_id and u["email"] == data["email"]:
                return jsonify({"error": "Email already exists"}), 400
        user["email"] = data["email"]
    
    return jsonify(user)

@app.route("/users/<int:user_id>", methods=["DELETE"])
def delete_user(user_id):
    """Delete user"""
    # Simulate processing time
    time.sleep(random.uniform(0.1, 0.4))
    
    if user_id not in users:
        return jsonify({"error": "User not found"}), 404
    
    del users[user_id]
    return "", 204

@app.route("/auth/login", methods=["POST"])
def login():
    """User login"""
    # Simulate processing time
    time.sleep(random.uniform(0.3, 0.8))
    
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400
    
    email = data.get("email")
    password = data.get("password")
    
    if not email or not password:
        return jsonify({"error": "Email and password required"}), 400
    
    # Find user by email (in real app, would verify password)
    user = None
    for u in users.values():
        if u["email"] == email:
            user = u
            break
    
    if not user:
        return jsonify({"error": "Invalid credentials"}), 401
    
    # Generate token
    token = generate_token()
    auth_tokens[token] = user
    
    return jsonify({
        "token": token,
        "user": user
    })

@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "user_count": len(users)
    })

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found"}), 404

@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify({"error": "Method not allowed"}), 405

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500

# Initialize with some sample data
def init_sample_data():
    """Initialize the API with some sample users"""
    global next_user_id
    
    sample_users = [
        {"name": "John Doe", "email": "john.doe@example.com", "password": "password123"},
        {"name": "Jane Smith", "email": "jane.smith@example.com", "password": "password456"},
        {"name": "Bob Johnson", "email": "bob.johnson@example.com", "password": "password789"}
    ]
    
    for user_data in sample_users:
        user = {
            "id": next_user_id,
            "name": user_data["name"],
            "email": user_data["email"],
            "created_at": datetime.now().isoformat()
        }
        users[next_user_id] = user
        next_user_id += 1
    
    print(f"Initialized {len(sample_users)} sample users")

if __name__ == "__main__":
    init_sample_data()
    print("Mock API Server starting on http://localhost:8000")
    print("Available endpoints:")
    print("  GET    /users")
    print("  POST   /users")
    print("  GET    /users/<id>")
    print("  PUT    /users/<id>")
    print("  DELETE /users/<id>")
    print("  POST   /auth/login")
    print("  GET    /health")
    print("\nSample login credentials:")
    print("  Email: john.doe@example.com")
    print("  Password: password123")
    
    app.run(host="0.0.0.0", port=8000, debug=True)
