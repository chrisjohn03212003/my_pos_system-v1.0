from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
import firebase_admin
from firebase_admin import credentials, firestore, auth
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import os
from functools import wraps
import json

app = Flask(__name__)
CORS(app)

# Firebase configuration
def initialize_firebase():
    if os.environ.get('FIREBASE_CREDENTIALS'):
        # For production (Render) - use env variable with full JSON key
        service_account_info = json.loads(os.environ['FIREBASE_CREDENTIALS'])
        cred = credentials.Certificate(service_account_info)
    else:
        # For local development - use the local JSON file
        cred = credentials.Certificate('serviceAccountKey.json')

    if not firebase_admin._apps:
        firebase_admin.initialize_app(cred)
    
    return firestore.client()

db = initialize_firebase()


# Email configuration
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USER = 'studymatesystem@gmail.com'
EMAIL_PASSWORD = 'dxmc aueb drbm qvnh'
ADMIN_EMAIL = 'studymatesystem@gmail.com'


def send_email(to_email, subject, body):
    """Send email notification"""
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL_USER
        msg['To'] = to_email
        msg['Subject'] = subject

        msg.attach(MIMEText(body, 'html'))

        server = smtplib.SMTP(EMAIL_HOST, EMAIL_PORT)
        server.starttls()
        server.login(EMAIL_USER, EMAIL_PASSWORD)
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        print(f"Email sending failed: {e}")
        return False


def generate_order_id():
    """Generate unique order ID"""
    from datetime import datetime
    return f"ORD{datetime.now().strftime('%Y%m%d%H%M%S')}"


def admin_required(f):
    """Decorator to require admin authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Simple admin check - in production, use proper JWT authentication
        admin_key = request.headers.get('Admin-Key')
        if admin_key != '123456789':  # Change this to a secure key
            return jsonify({'error': 'Admin authentication required'}), 401
        return f(*args, **kwargs)
    return decorated_function

# Initialize default menu items


def initialize_menu():
    """Initialize menu items in Firebase if they don't exist"""
    menu_ref = db.collection('menu_items')

    # Check if menu items exist
    existing_items = menu_ref.get()
    if len(existing_items) == 0:
        default_items = [
            {'name': 'Burger', 'price': 100.00, 'emoji': '🍔', 'available': True},
            {'name': 'Pizza', 'price': 99.00, 'emoji': '🍕', 'available': True},
            {'name': 'Pasta', 'price': 110.00, 'emoji': '🍝', 'available': True},
            {'name': 'Salad', 'price': 50.00, 'emoji': '🥗', 'available': True},
            {'name': 'Coffee', 'price': 75.00, 'emoji': '☕', 'available': True},
            {'name': 'Sandwich', 'price': 50.00, 'emoji': '🥪', 'available': True}
        ]

        for item in default_items:
            menu_ref.add(item)
        print("Default menu items initialized")

# Routes


@app.route('/')
def index():
    """Serve the main POS interface"""
    # Return the HTML from your frontend artifact
    return render_template_string("""
    <!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>POS System</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Arial', sans-serif;
            background: linear-gradient(135deg, #ff6b9d, #c44bd4, #8b5cf6);
            min-height: 100vh;
            color: #333;
            position: relative;
            overflow-x: hidden;
        }

        /* Animated background particles */
        .particles {
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            pointer-events: none;
            z-index: 1;
        }

        .particle {
            position: absolute;
            width: 4px;
            height: 4px;
            background: rgba(255, 255, 255, 0.5);
            border-radius: 50%;
            animation: float 6s ease-in-out infinite;
        }

        @keyframes float {
            0%, 100% { transform: translateY(0) rotate(0deg); opacity: 0.5; }
            50% { transform: translateY(-20px) rotate(180deg); opacity: 1; }
        }

        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            position: relative;
            z-index: 2;
        }

        header {
            text-align: center;
            margin-bottom: 30px;
            padding: 20px;
            background: rgba(255, 255, 255, 0.1);
            border-radius: 20px;
            backdrop-filter: blur(10px);
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
            animation: slideDown 0.8s ease-out;
        }

        h1 {
            font-size: 2.5em;
            color: white;
            text-shadow: 0 2px 4px rgba(0, 0, 0, 0.3);
            margin-bottom: 10px;
        }
        


        .subtitle {
            color: rgba(255, 255, 255, 0.9);
            font-size: 1.1em;
        }

        .main-content {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 30px;
            margin-bottom: 30px;
        }

        .menu-section, .order-section {
            background: rgba(255, 255, 255, 0.95);
            border-radius: 20px;
            padding: 25px;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.1);
            animation: slideUp 0.8s ease-out;
        }

        .section-title {
            font-size: 1.8em;
            color: #8b5cf6;
            margin-bottom: 20px;
            text-align: center;
            position: relative;
        }

        .section-title::after {
            content: '';
            position: absolute;
            bottom: -5px;
            left: 50%;
            transform: translateX(-50%);
            width: 50px;
            height: 3px;
            background: linear-gradient(90deg, #ff6b9d, #c44bd4);
            border-radius: 2px;
        }

        .menu-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
        }

        .menu-item {
            background: linear-gradient(145deg, #ff6b9d, #c44bd4);
            color: white;
            padding: 20px;
            border-radius: 15px;
            text-align: center;
            cursor: pointer;
            transition: all 0.3s ease;
            box-shadow: 0 5px 15px rgba(0, 0, 0, 0.2);
            transform: translateY(0);
        }

        .menu-item:hover {
            transform: translateY(-5px);
            box-shadow: 0 15px 30px rgba(0, 0, 0, 0.3);
        }

        .menu-item h3 {
            font-size: 1.2em;
            margin-bottom: 10px;
        }

        .menu-item .price {
            font-size: 1.4em;
            font-weight: bold;
            color: #fff;
        }
        
        .food-theme {
            background: linear-gradient(45deg, #ff6b9d, #c44bd4);
        }

        .drinks-theme {
            background: linear-gradient(45deg, #00c6ff, #0072ff);
        }

        .active-category {
            box-shadow: 0 0 15px rgba(255,255,255,0.8);
            transform: scale(1.05);
        }


        .cart {
            background: #f8f9fa;
            border-radius: 15px;
            padding: 20px;
            margin-bottom: 20px;
            min-height: 200px;
            border: 2px dashed #c44bd4;
        }

        .cart-title {
            color: #8b5cf6;
            font-size: 1.3em;
            margin-bottom: 15px;
            text-align: center;
        }

        .cart-item {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 10px;
            margin-bottom: 10px;
            background: white;
            border-radius: 10px;
            border-left: 4px solid #ff6b9d;
            animation: slideInRight 0.3s ease-out;
        }

        .cart-item button {
            background: #ff6b9d;
            color: white;
            border: none;
            padding: 5px 10px;
            border-radius: 5px;
            cursor: pointer;
            transition: background 0.3s;
        }

        .cart-item button:hover {
            background: #e55a87;
        }

        .total {
            font-size: 1.4em;
            font-weight: bold;
            color: #8b5cf6;
            text-align: center;
            margin-top: 15px;
            padding: 15px;
            background: linear-gradient(45deg, rgba(255, 107, 157, 0.1), rgba(139, 92, 246, 0.1));
            border-radius: 10px;
        }

        .customer-form {
            background: rgba(255, 255, 255, 0.95);
            border-radius: 20px;
            padding: 25px;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.1);
            animation: slideUp 0.8s ease-out 0.2s both;
        }

        .form-group {
            margin-bottom: 20px;
        }

        .form-group label {
            display: block;
            margin-bottom: 8px;
            color: #8b5cf6;
            font-weight: bold;
        }

        .form-group input, .form-group textarea {
            width: 100%;
            padding: 12px;
            border: 2px solid #e0e0e0;
            border-radius: 10px;
            font-size: 16px;
            transition: all 0.3s ease;
            background: rgba(255, 255, 255, 0.9);
        }

        .form-group input:focus, .form-group textarea:focus {
            outline: none;
            border-color: #ff6b9d;
            box-shadow: 0 0 0 3px rgba(255, 107, 157, 0.2);
            transform: scale(1.02);
        }

        .btn-primary {
            background: linear-gradient(45deg, #ff6b9d, #c44bd4);
            color: white;
            border: none;
            padding: 15px 30px;
            border-radius: 25px;
            font-size: 1.1em;
            cursor: pointer;
            transition: all 0.3s ease;
            box-shadow: 0 5px 15px rgba(0, 0, 0, 0.2);
            position: relative;
            overflow: hidden;
        }

        .btn-primary:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 25px rgba(0, 0, 0, 0.3);
        }

        .btn-primary:active {
            transform: translateY(0);
        }

        .btn-primary::before {
            content: '';
            position: absolute;
            top: 50%;
            left: 50%;
            width: 0;
            height: 0;
            background: rgba(255, 255, 255, 0.3);
            border-radius: 50%;
            transform: translate(-50%, -50%);
            transition: width 0.3s, height 0.3s;
        }

        .btn-primary:hover::before {
            width: 200px;
            height: 200px;
        }

        .notification {
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 15px 25px;
            border-radius: 10px;
            color: white;
            font-weight: bold;
            z-index: 1000;
            transform: translateX(400px);
            transition: transform 0.3s ease;
            box-shadow: 0 5px 15px rgba(0, 0, 0, 0.2);
        }

        .notification.show {
            transform: translateX(0);
        }

        .notification.success {
            background: linear-gradient(45deg, #10b981, #059669);
        }

        .notification.error {
            background: linear-gradient(45deg, #ef4444, #dc2626);
        }

        .empty-cart {
            text-align: center;
            color: #999;
            font-style: italic;
            padding: 20px;
        }

        @keyframes slideDown {
            from { transform: translateY(-50px); opacity: 0; }
            to { transform: translateY(0); opacity: 1; }
        }

        @keyframes slideUp {
            from { transform: translateY(50px); opacity: 0; }
            to { transform: translateY(0); opacity: 1; }
        }

        @keyframes slideInRight {
            from { transform: translateX(50px); opacity: 0; }
            to { transform: translateX(0); opacity: 1; }
        }

        /* Responsive design */
        @media (max-width: 768px) {
            .main-content {
                grid-template-columns: 1fr;
            }
            
            .menu-grid {
                grid-template-columns: 1fr;
            }
            
            h1 {
                font-size: 2em;
            }
        }
    </style>
</head>
<body>
    <div class="particles"></div>
    
    <div class="container">
        <header>
            <h1>✨ POS System ✨</h1>
            <p class="subtitle">Elegant Point of Sale Experience</p>
            <div style="margin-top: 15px;">
                <button id="foodBtn" class="btn-primary" onclick="setCategory('food')">🍽 Food</button>
                <button id="drinksBtn" class="btn-primary" onclick="setCategory('drinks')">🥤 Drinks</button>
            </div>
        </header>
        <div class="main-content">
            <div class="menu-section">
                <h2 class="section-title">Menu Items</h2>
                <div class="menu-grid" id="menu-grid">
                    <!-- Menu items will be loaded dynamically from Firebase -->
                </div>
            </div>

            <div class="order-section">
                <h2 class="section-title">Current Order</h2>
                <div class="cart">
                    <div class="cart-title">🛒 Cart Items</div>
                    <div id="cart-items">
                        <div class="empty-cart">Your cart is empty. Click on menu items to add them!</div>
                    </div>
                </div>
                <div class="total" id="total">Total: ₱0.00</div>
            </div>
        </div>

        <div class="customer-form">
            <h2 class="section-title">Customer Information</h2>
            <form id="orderForm">
                <div class="form-group">
                    <label for="customerName">Full Name *</label>
                    <input type="text" id="customerName" name="customerName" required>
                </div>
                <div class="form-group">
                    <label for="customerPhone">Phone Number *</label>
                    <input type="tel" id="customerPhone" name="customerPhone" required>
                </div>
                <div class="form-group">
                    <label for="customerEmail">Email Address *</label>
                    <input type="email" id="customerEmail" name="customerEmail" required>
                </div>
                <div class="form-group">
                    <label for="customerAddress">Delivery Address *</label>
                    <textarea id="customerAddress" name="customerAddress" rows="3" required></textarea>
                </div>
                <button type="submit" class="btn-primary">🚀 Place Order</button>
            </form>
        </div>
    </div>

    <div id="notification" class="notification"></div>

    <script>
    let cart = [];
    let total = 0;
    let menuItems = [];
    let currentCategory = 'food'; // default

    async function loadMenuItems() {
        try {
            const response = await fetch('/api/menu-items');
            menuItems = await response.json();
            displayMenuItems();
        } catch (error) {
            console.error('Failed to load menu items:', error);
            showNotification('Failed to load menu items', 'error');
        }
    }

    function setCategory(category) {
        currentCategory = category;
        displayMenuItems();
        changeBackground(category);
    }

    function displayMenuItems() {
        const menuGrid = document.getElementById('menu-grid');
        menuGrid.innerHTML = '';

        menuItems.forEach(item => {
            const isDrink = item.name.toLowerCase().includes('coffee') || 
                           item.name.toLowerCase().includes('juice') || 
                           item.name.toLowerCase().includes('tea');
            
            if (item.available && ((currentCategory === 'food' && !isDrink) || 
                                 (currentCategory === 'drinks' && isDrink))) {
                const menuItem = document.createElement('div');
                menuItem.className = 'menu-item';
                menuItem.onclick = () => addToCart(item.name, item.price);
                menuItem.innerHTML = `
                    <h3>${item.emoji} ${item.name}</h3>
                    <p class="price">₱${item.price.toFixed(2)}</p>
                `;
                menuGrid.appendChild(menuItem);
            }
        });
    }

    function changeBackground(category) {
        const foodBtn = document.getElementById('foodBtn');
        const drinksBtn = document.getElementById('drinksBtn');
        
        if (category === 'food') {
            document.body.style.background = "linear-gradient(135deg, #ff6b9d, #c44bd4, #8b5cf6)";
            foodBtn.classList.add('food-theme');
            drinksBtn.classList.remove('drinks-theme');
        } else {
            document.body.style.background = "linear-gradient(135deg, #00c6ff, #0072ff, #4facfe)";
            drinksBtn.classList.add('drinks-theme');
            foodBtn.classList.remove('food-theme');
        }
    }

    // Create animated particles
    function createParticles() {
        const particles = document.querySelector('.particles');
        const particleCount = 20;
        
        for (let i = 0; i < particleCount; i++) {
            const particle = document.createElement('div');
            particle.className = 'particle';
            particle.style.left = Math.random() * 100 + '%';
            particle.style.top = Math.random() * 100 + '%';
            particle.style.animationDelay = Math.random() * 6 + 's';
            particle.style.animationDuration = (Math.random() * 3 + 3) + 's';
            particles.appendChild(particle);
        }
    }

    function addToCart(itemName, price) {
        const existingItem = cart.find(item => item.name === itemName);
        
        if (existingItem) {
            existingItem.quantity++;
        } else {
            cart.push({
                name: itemName,
                price: price,
                quantity: 1
            });
        }
        
        updateCartDisplay();
        showNotification(`${itemName} added to cart!`, 'success');
    }

    function removeFromCart(itemName) {
        const itemIndex = cart.findIndex(item => item.name === itemName);
        if (itemIndex > -1) {
            cart.splice(itemIndex, 1);
            updateCartDisplay();
            showNotification(`${itemName} removed from cart!`, 'success');
        }
    }

    function updateCartDisplay() {
        const cartItems = document.getElementById('cart-items');
        const totalElement = document.getElementById('total');
        
        if (cart.length === 0) {
            cartItems.innerHTML = '<div class="empty-cart">Your cart is empty. Click on menu items to add them!</div>';
            total = 0;
        } else {
            cartItems.innerHTML = '';
            total = 0;
            
            cart.forEach(item => {
                const itemTotal = item.price * item.quantity;
                total += itemTotal;
                
                const cartItem = document.createElement('div');
                cartItem.className = 'cart-item';
                cartItem.innerHTML = `
                    <div>
                        <strong>${item.name}</strong> x${item.quantity}
                        <br><small>₱${item.price.toFixed(2)} each</small>
                    </div>
                    <div>
                        <strong>₱${itemTotal.toFixed(2)}</strong>
                        <button onclick="removeFromCart('${item.name}')">Remove</button>
                    </div>
                `;
                cartItems.appendChild(cartItem);
            });
        }
        
        totalElement.textContent = `Total: ₱${total.toFixed(2)}`;
    }

    function showNotification(message, type) {
        const notification = document.getElementById('notification');
        notification.textContent = message;
        notification.className = `notification ${type}`;
        notification.classList.add('show');
        
        setTimeout(() => {
            notification.classList.remove('show');
        }, 3000);
    }

    // Handle form submission
    document.getElementById('orderForm').addEventListener('submit', async function(e) {
        e.preventDefault();
        
        if (cart.length === 0) {
            showNotification('Please add items to your cart before placing an order!', 'error');
            return;
        }
        
        const formData = new FormData(this);
        const orderData = {
            customerName: formData.get('customerName'),
            customerPhone: formData.get('customerPhone'),
            customerEmail: formData.get('customerEmail'),
            customerAddress: formData.get('customerAddress'),
            items: cart,
            total: total
        };
        
        try {
            const response = await fetch('/api/place-order', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(orderData)
            });
            
            const result = await response.json();
            
            if (response.ok) {
                showNotification('Order placed successfully! Check your email for confirmation.', 'success');
                cart = [];
                updateCartDisplay();
                this.reset();
            } else {
                showNotification(result.error || 'Failed to place order. Please try again.', 'error');
            }
        } catch (error) {
            showNotification('Network error. Please check your connection and try again.', 'error');
        }
    });

    // Initialize particles when page loads
    document.addEventListener('DOMContentLoaded', function() {
        createParticles();
        loadMenuItems();
        setCategory('food'); // Ensures background & buttons match default category
    });
</script>
</body>
</html>
    """)


@app.route('/admin')
def admin_panel():
    """Admin panel for managing menu items"""
    admin_html = """
    
    <!DOCTYPE html>
    <html>
    <head>
        <title>Admin Panel - POS System</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                background: linear-gradient(135deg, #ff6b9d, #c44bd4, #8b5cf6);
                min-height: 100vh;
                margin: 0;
                padding: 20px;
            }
            .container {
                max-width: 1000px;
                margin: 0 auto;
                background: rgba(255, 255, 255, 0.95);
                border-radius: 20px;
                padding: 30px;
                box-shadow: 0 10px 40px rgba(0, 0, 0, 0.1);
            }
            h1 { 
                color: #8b5cf6; 
                text-align: center; 
            }
            .form-group {
                margin-bottom: 15px;
            }
            label {
                display: block;
                margin-bottom: 5px;
                color: #8b5cf6;
                font-weight: bold;
            }
            input, select {
                width: 100%;
                padding: 10px;
                border: 2px solid #e0e0e0;
                border-radius: 8px;
                font-size: 16px;
            }
            input:focus, select:focus {
                outline: none;
                border-color: #ff6b9d;
            }
            button {
                background: linear-gradient(45deg, #ff6b9d, #c44bd4);
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 8px;
                cursor: pointer;
                font-size: 16px;
                margin-right: 10px;
            }
            button:hover {
                opacity: 0.9;
            }
            .menu-item {
                background: #f8f9fa;
                padding: 15px;
                margin-bottom: 10px;
                border-radius: 10px;
                border-left: 4px solid #ff6b9d;
                display: flex;
                justify-content: space-between;
                align-items: center;
            }
            .unavailable {
                opacity: 0.5;
                border-left-color: #ccc;
            }
            #notification {
                position: fixed;
                top: 20px;
                right: 20px;
                padding: 15px;
                border-radius: 8px;
                color: white;
                display: none;
                z-index: 1000;
            }
            .success { 
                background: #10b981; 
            }
            .error { 
                background: #ef4444; 
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🛠️ Admin Panel</h1>
            
            <div style="margin-bottom: 30px;">
                <h2>Add New Menu Item</h2>
                <form id="addItemForm">
                    <div class="form-group">
                        <label>Item Name:</label>
                        <input type="text" id="itemName" required>
                    </div>
                    <div class="form-group">
                        <label>Price:</label>
                        <input type="number" id="itemPrice" step="0.01" required>
                    </div>
                    <div class="form-group">
                        <label>Emoji:</label>
                        <input type="text" id="itemEmoji" maxlength="2" required>
                    </div>
                    <button type="submit">Add Item</button>
                </form>
            </div>
            
            <div>
                <h2>Current Menu Items</h2>
                <div id="menuItems"></div>
            </div>
            
            <div style="margin-top: 30px;">
                <h2>Recent Orders</h2>
                <div id="recentOrders"></div>
            </div>
        </div>
        
        <div id="notification"></div>
        
        <script>
            const adminKey = '123456789'; // Change this to match your backend
            
            function showNotification(message, type) {
                const notification = document.getElementById('notification');
                notification.textContent = message;
                notification.className = type;
                notification.style.display = 'block';
                setTimeout(() => {
                    notification.style.display = 'none';
                }, 3000);
            }
            
            async function loadMenuItems() {
                try {
                    const response = await fetch('/api/menu-items');
                    const items = await response.json();
                    
                    const container = document.getElementById('menuItems');
                    container.innerHTML = '';
                    
                    items.forEach(item => {
                        const itemDiv = document.createElement('div');
                        itemDiv.className = `menu-item ${!item.available ? 'unavailable' : ''}`;
                        itemDiv.innerHTML = `
                            <div>
                                <strong>${item.emoji} ${item.name}</strong> - ₱${item.price.toFixed(2)}
                                <span style="color: ${item.available ? '#10b981' : '#ef4444'}">
                                    (${item.available ? 'Available' : 'Unavailable'})
                                </span>
                            </div>
                            <div>
                                <button onclick="toggleAvailability('${item.id}', ${!item.available})">
                                    ${item.available ? 'Disable' : 'Enable'}
                                </button>
                                <button onclick="deleteItem('${item.id}')" style="background: #ef4444;">Delete</button>
                            </div>
                        `;
                        container.appendChild(itemDiv);
                    });
                } catch (error) {
                    showNotification('Failed to load menu items', 'error');
                }
            }
            
            async function loadRecentOrders() {
                try {
                    const response = await fetch('/api/recent-orders', {
                        headers: { 'Admin-Key': adminKey }
                    });
                    const orders = await response.json();
                    
                    const container = document.getElementById('recentOrders');
                    container.innerHTML = '';
                    
                    orders.forEach(order => {
                        const orderDiv = document.createElement('div');
                        orderDiv.className = 'menu-item';
                        const isFinished = order.status === 'finished';

                        orderDiv.innerHTML = `
                            <div>
                                <strong>Order #${order.orderId}</strong><br>
                                ${order.customerName} - ${order.customerEmail}<br>
                                Total: ₱${order.total.toFixed(2)}<br>
                                Status: <strong style="color: ${isFinished ? '#10b981' : '#f59e0b'}">${isFinished ? 'Finished' : 'Pending'}</strong><br>
                                ${!isFinished ? `
                                    <button onclick="finishOrder('${order.id}')">✅ Finish</button>
                                ` : ''}
                                <button onclick="deleteOrder('${order.id}')" style="background: #ef4444;">🗑️ Delete</button>
                            </div>
                        `;
                        container.appendChild(orderDiv);
                    });
                } catch (error) {
                    showNotification('Failed to load recent orders', 'error');
                }
            }
            
            document.getElementById('addItemForm').addEventListener('submit', async function(e) {
                e.preventDefault();
                
                const itemData = {
                    name: document.getElementById('itemName').value,
                    price: parseFloat(document.getElementById('itemPrice').value),
                    emoji: document.getElementById('itemEmoji').value,
                    available: true
                };
                
                try {
                    const response = await fetch('/api/menu-items', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'Admin-Key': adminKey
                        },
                        body: JSON.stringify(itemData)
                    });
                    
                    if (response.ok) {
                        showNotification('Item added successfully!', 'success');
                        this.reset();
                        loadMenuItems();
                    } else {
                        showNotification('Failed to add item', 'error');
                    }
                } catch (error) {
                    showNotification('Network error', 'error');
                }
            });
            
            async function toggleAvailability(itemId, available) {
                try {
                    const response = await fetch(`/api/menu-items/${itemId}`, {
                        method: 'PATCH',
                        headers: {
                            'Content-Type': 'application/json',
                            'Admin-Key': adminKey
                        },
                        body: JSON.stringify({ available })
                    });
                    
                    if (response.ok) {
                        showNotification('Item updated successfully!', 'success');
                        loadMenuItems();
                    } else {
                        showNotification('Failed to update item', 'error');
                    }
                } catch (error) {
                    showNotification('Network error', 'error');
                }
            }
            
            async function deleteItem(itemId) {
                if (confirm('Are you sure you want to delete this item?')) {
                    try {
                        const response = await fetch(`/api/menu-items/${itemId}`, {
                            method: 'DELETE',
                            headers: { 'Admin-Key': adminKey }
                        });
                        
                        if (response.ok) {
                            showNotification('Item deleted successfully!', 'success');
                            loadMenuItems();
                        } else {
                            showNotification('Failed to delete item', 'error');
                        }
                    } catch (error) {
                        showNotification('Network error', 'error');
                    }
                }
            }
            
            async function finishOrder(orderId) {
                if (confirm("Mark this order as finished and notify the customer?")) {
                    try {
                        const response = await fetch(`/api/orders/${orderId}/finish`, {
                            method: 'POST',
                            headers: {
                                'Admin-Key': adminKey
                            }
                        });
                        const result = await response.json();
                        if (response.ok) {
                            showNotification(result.message, 'success');
                            loadRecentOrders();
                        } else {
                            showNotification(result.error || 'Failed to finish order', 'error');
                        }
                    } catch (error) {
                        showNotification("Network error", "error");
                    }
                }
            }

            async function deleteOrder(orderId) {
                if (confirm("Are you sure you want to delete this order?")) {
                    try {
                        const response = await fetch(`/api/orders/${orderId}`, {
                            method: 'DELETE',
                            headers: {
                                'Admin-Key': adminKey
                            }
                        });
                        const result = await response.json();
                        if (response.ok) {
                            showNotification(result.message, 'success');
                            loadRecentOrders();
                        } else {
                            showNotification(result.error || 'Failed to delete order', 'error');
                        }
                    } catch (error) {
                        showNotification("Network error", "error");
                    }
                }
            }
            
            // Load data when page loads
            document.addEventListener('DOMContentLoaded', function() {
                loadMenuItems();
                loadRecentOrders();
            });
        </script>
    </body>
    """
    return admin_html


@app.route('/api/menu-items', methods=['GET'])
def get_menu_items():
    """Get all menu items"""
    try:
        items = []
        menu_ref = db.collection('menu_items')
        docs = menu_ref.stream()

        for doc in docs:
            item = doc.to_dict()
            item['id'] = doc.id
            items.append(item)

        return jsonify(items)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/menu-items', methods=['POST'])
@admin_required
def add_menu_item():
    """Add new menu item (Admin only)"""
    try:
        data = request.get_json()

        # Validate required fields
        required_fields = ['name', 'price', 'emoji']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400

        # Add item to Firebase
        menu_ref = db.collection('menu_items')
        doc_ref = menu_ref.add({
            'name': data['name'],
            'price': float(data['price']),
            'emoji': data['emoji'],
            'available': data.get('available', True),
            'created_at': datetime.now()
        })

        return jsonify({'message': 'Item added successfully', 'id': doc_ref[1].id}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/menu-items/<item_id>', methods=['PATCH'])
@admin_required
def update_menu_item(item_id):
    """Update menu item (Admin only)"""
    try:
        data = request.get_json()

        # Update item in Firebase
        menu_ref = db.collection('menu_items').document(item_id)
        menu_ref.update(data)

        return jsonify({'message': 'Item updated successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/menu-items/<item_id>', methods=['DELETE'])
@admin_required
def delete_menu_item(item_id):
    """Delete menu item (Admin only)"""
    try:
        # Delete item from Firebase
        menu_ref = db.collection('menu_items').document(item_id)
        menu_ref.delete()

        return jsonify({'message': 'Item deleted successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/place-order', methods=['POST'])
def place_order():
    """Place a new order"""
    try:
        data = request.get_json()

        # Validate required fields
        required_fields = ['customerName', 'customerEmail',
                           'customerPhone', 'customerAddress', 'items', 'total']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400

        # Generate order ID
        order_id = generate_order_id()

        # Prepare order data
        order_data = {
            'orderId': order_id,
            'customerName': data['customerName'],
            'customerEmail': data['customerEmail'],
            'customerPhone': data['customerPhone'],
            'customerAddress': data['customerAddress'],
            'items': data['items'],
            'total': float(data['total']),
            'timestamp': datetime.now(),
            'status': 'pending'
        }

        # Save order to Firebase
        orders_ref = db.collection('orders')
        orders_ref.add(order_data)

        # Send confirmation email to customer
        customer_email_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; background: linear-gradient(135deg, #ff6b9d, #c44bd4); padding: 20px;">
            <div style="max-width: 600px; margin: 0 auto; background: white; border-radius: 20px; padding: 30px;">
                <h1 style="color: #8b5cf6; text-align: center;">Order Confirmation</h1>
                <p>Dear {data['customerName']},</p>
                <p>Thank you for your order! Here are the details:</p>
                
                <div style="background: #f8f9fa; padding: 20px; border-radius: 10px; margin: 20px 0;">
                    <h3 style="color: #8b5cf6;">Order #{order_id}</h3>
                    <p><strong>Items:</strong></p>
                    <ul>
        """

        for item in data['items']:
            customer_email_body += f"<li>{item['name']} x{item['quantity']} - ₱{item['price'] * item['quantity']:.2f}</li>"

        customer_email_body += f"""
                    </ul>
                    <p><strong>Total: ₱{data['total']:.2f}</strong></p>
                    <p><strong>Delivery Address:</strong> {data['customerAddress']}</p>
                </div>
                
                <p>We'll prepare your order and deliver it to your address soon!</p>
                <p>If you have any questions, please contact us.</p>
                
                <div style="text-align: center; margin-top: 30px;">
                    <p style="color: #8b5cf6;">Thank you for choosing our POS System!</p>
                </div>
            </div>
        </body>
        </html>
        """

        # Send admin notification email
        admin_email_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; background: linear-gradient(135deg, #ff6b9d, #c44bd4); padding: 20px;">
            <div style="max-width: 600px; margin: 0 auto; background: white; border-radius: 20px; padding: 30px;">
                <h1 style="color: #8b5cf6; text-align: center;">New Order Received</h1>
                
                <div style="background: #f8f9fa; padding: 20px; border-radius: 10px; margin: 20px 0;">
                    <h3 style="color: #8b5cf6;">Order #{order_id}</h3>
                    <p><strong>Customer:</strong> {data['customerName']}</p>
                    <p><strong>Email:</strong> {data['customerEmail']}</p>
                    <p><strong>Phone:</strong> {data['customerPhone']}</p>
                    <p><strong>Address:</strong> {data['customerAddress']}</p>
                    
                    <p><strong>Items:</strong></p>
                    <ul>
        """

        for item in data['items']:
            admin_email_body += f"<li>{item['name']} x{item['quantity']} - ₱{item['price'] * item['quantity']:.2f}</li>"

        admin_email_body += f"""
                    </ul>
                    <p><strong>Total: ₱{data['total']:.2f}</strong></p>
                </div>
                
                <p>Please prepare and process this order.</p>
            </div>
        </body>
        </html>
        """

        # Send emails
        send_email(data['customerEmail'],
                   f"Order Confirmation - #{order_id}", customer_email_body)
        send_email(ADMIN_EMAIL, f"New Order - #{order_id}", admin_email_body)

        return jsonify({
            'message': 'Order placed successfully',
            'orderId': order_id
        }), 201

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/recent-orders', methods=['GET'])
@admin_required
def get_recent_orders():
    """Get recent orders (Admin only)"""
    try:
        orders = []
        orders_ref = db.collection('orders').order_by(
            'timestamp', direction=firestore.Query.DESCENDING).limit(10)
        docs = orders_ref.stream()

        for doc in docs:
            order = doc.to_dict()
            order['id'] = doc.id
            # Convert timestamp to string for JSON serialization
            if 'timestamp' in order:
                order['timestamp'] = order['timestamp'].isoformat()
            orders.append(order)

        return jsonify(orders)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/orders/<order_id>/finish', methods=['POST'])
@admin_required
def finish_order(order_id):
    """Mark order as finished and notify customer via email"""
    try:
        order_ref = db.collection('orders').document(order_id)
        doc = order_ref.get()
        if not doc.exists:
            return jsonify({'error': 'Order not found'}), 404

        order_data = doc.to_dict()

        # Update status in Firestore
        order_ref.update({'status': 'finished'})

        # Send email to customer
        email_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; background: linear-gradient(135deg, #ff6b9d, #c44bd4); padding: 20px;">
            <div style="max-width: 600px; margin: 0 auto; background: white; border-radius: 20px; padding: 30px;">
                <h2 style="color: #8b5cf6;">📦 Your Order #{order_data['orderId']} is on the way!</h2>
                <p>Hi {order_data['customerName']},</p>
                <p>We're happy to let you know your order is now on its way!</p>
                <p><strong>Delivery Address:</strong> {order_data['customerAddress']}</p>
                <p>Thank you for choosing us! 💜</p>
            </div>
        </body>
        </html>
        """

        send_email(order_data['customerEmail'],
                   f"Your Order #{order_data['orderId']} is on the way!", email_body)

        return jsonify({'message': 'Order marked as finished and customer notified'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/orders/<order_id>', methods=['DELETE'])
@admin_required
def delete_order(order_id):
    """Delete an order (Admin only)"""
    try:
        db.collection('orders').document(order_id).delete()
        return jsonify({'message': 'Order deleted successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == "__main__":
    # Set port for Render compatibility
    port = int(os.environ.get("PORT", 5000))
    
    # Run the Flask app
    app.run(host="0.0.0.0", port=port)
