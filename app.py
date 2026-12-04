from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import sqlite3
import os

from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from functools import wraps

from pathlib import Path
load_dotenv(dotenv_path=Path(__file__).parent / ".env")

app = Flask(__name__)




app.secret_key = os.getenv("SAVORA_SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("Please set SAVORA_SECRET_KEY in your .env file.")

ADMIN_USERNAME = os.getenv("SAVORA_ADMIN_USERNAME")
ADMIN_PASSWORD = os.getenv("SAVORA_ADMIN_PASSWORD")

# Connect to the database
def get_db_connection():
    conn = sqlite3.connect("savora.db")
    conn.row_factory = sqlite3.Row
    return conn

# Create the orders table
# Create the orders and users tables
def create_table():
    conn = get_db_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            address TEXT NOT NULL,
            items TEXT NOT NULL,
            total REAL NOT NULL,
            payment_method TEXT NOT NULL,
            order_date TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL
        )
    """)

# Add payment status column if it doesn't exist
    columns = conn.execute("PRAGMA table_info(orders)").fetchall()

    if not any(column["name"] == "payment_status" for column in columns):
        conn.execute("""
            ALTER TABLE orders
            ADD COLUMN payment_status TEXT NOT NULL DEFAULT 'Pending'
        """)
        conn.commit()
    conn.commit()
    conn.close()


@app.route("/")
def home():
    return render_template("index.html")
def admin_required(view_function):
    @wraps(view_function)
    def wrapped_view(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect(url_for("admin_login"))
        return view_function(*args, **kwargs)

    return wrapped_view


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if not ADMIN_USERNAME or not ADMIN_PASSWORD:
        return "Admin credentials are not configured.", 500

    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session.clear()
            session["is_admin"] = True
            return redirect(url_for("admin_dashboard"))

        return render_template(
            "admin_login.html",
            error="Invalid administrator username or password."
        )

    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    return redirect(url_for("admin_login"))


# All 12 SAVORA restaurants

RESTAURANTS = {
    1: {
        "name": "Pizza Palace",
        "rating": "4.5",
        "delivery_time": "25–35 minutes",
        "menu_category": "Pizza"
    },
    2: {
        "name": "Burger House",
        "rating": "4.3",
        "delivery_time": "20–30 minutes",
        "menu_category": "Burgers"
    },
    3: {
        "name": "Biryani House",
        "rating": "4.6",
        "delivery_time": "30–40 minutes",
        "menu_category": "Biryani"
    },
    4: {
        "name": "Sweet Cravings",
        "rating": "4.7",
        "delivery_time": "20–30 minutes",
        "menu_category": "Desserts"
    },
    5: {
        "name": "Dragon Wok",
        "rating": "4.4",
        "delivery_time": "25–35 minutes",
        "menu_category": "Chinese"
    },
    6: {
        "name": "Curry Corner",
        "rating": "4.5",
        "delivery_time": "25–40 minutes",
        "menu_category": "Indian"
    },
    7: {
        "name": "Taco Fiesta",
        "rating": "4.3",
        "delivery_time": "20–30 minutes",
        "menu_category": "Mexican"
    },
    8: {
        "name": "Green Bowl",
        "rating": "4.4",
        "delivery_time": "20–30 minutes",
        "menu_category": "Healthy"
    },
    9: {
        "name": "Pasta Street",
        "rating": "4.6",
        "delivery_time": "25–35 minutes",
        "menu_category": "Pasta"
    },
    10: {
        "name": "Dosa Delight",
        "rating": "4.5",
        "delivery_time": "20–30 minutes",
        "menu_category": "South Indian"
    },
    11: {
        "name": "Café Mocha",
        "rating": "4.2",
        "delivery_time": "15–25 minutes",
        "menu_category": "Drinks"
    },
    12: {
        "name": "Grill & Spice",
        "rating": "4.6",
        "delivery_time": "30–40 minutes",
        "menu_category": "Chicken"
    }
}


@app.route("/restaurant/<int:restaurant_id>")
def restaurant_menu(restaurant_id):
    restaurant = RESTAURANTS.get(restaurant_id)

    if restaurant is None:
        return "Restaurant not found", 404

    return render_template(
        "restaurant.html",
        restaurant_name=restaurant["name"],
        restaurant_rating=restaurant["rating"],
        delivery_time=restaurant["delivery_time"],
        menu_category=restaurant["menu_category"]
    )

@app.route("/checkout")
def checkout_page():
    return render_template("checkout.html")


# Save customer orders
@app.route("/place-order", methods=["POST"])
def place_order():
    customer_name = request.form.get("name", "").strip()
    phone = request.form.get("phone", "").strip()
    address = request.form.get("address", "").strip()
    items = request.form.get("items", "").strip()
    total = request.form.get("total", "0")
    payment_method = request.form.get("payment_method", "Cash on Delivery")
    if payment_method not in ["Cash on Delivery", "Online Payment"]:
      return "Invalid payment method.", 400

    if not customer_name or not phone or not address or not items:
        return "Please fill in all required order details.", 400

    try:
        total = float(total)
        if total < 0:
            raise ValueError
    except ValueError:
        return "Invalid order total.", 400

    conn = get_db_connection()

    cursor = conn.execute("""
        INSERT INTO orders
        (customer_name, phone, address, items, total, payment_method, order_date)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        customer_name,
        phone,
        address,
        items,
        total,
        payment_method,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    conn.commit()
    order_id = cursor.lastrowid
    conn.close()

       

    html = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <title>SAVORA | Order Confirmed</title>

    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>

    <link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&display=swap"
          rel="stylesheet">

    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Poppins', Arial, sans-serif;
            background: linear-gradient(135deg, #fff8f1, #fff0e7);
            color: #292929;
            min-height: 100vh;
        }

        /* NAVIGATION BAR */

        .navbar {
            background: white;
            padding: 20px 8%;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-shadow: 0 3px 20px rgba(0, 0, 0, 0.05);
        }

        .logo {
            font-size: 30px;
            font-weight: 800;
            letter-spacing: 2px;
            color: #f04422;
        }

        .logo span {
            color: #ff9d00;
        }

        .nav-text {
            color: #777;
            font-size: 13px;
        }

        /* MAIN CONTENT */

        .page {
            min-height: 80vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 55px 20px;
        }

        .success-card {
            width: 100%;
            max-width: 620px;
            background: white;
            border-radius: 25px;
            padding: 50px 45px;
            text-align: center;
            box-shadow: 0 20px 60px rgba(113, 62, 25, 0.10);
            border: 1px solid #fff0e5;
            animation: appear 0.7s ease-out;
        }

        /* ANIMATED CHECKMARK */

        .success-icon {
            width: 105px;
            height: 105px;
            border-radius: 50%;
            background: #e8f8ed;
            color: #219653;
            font-size: 58px;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 0 auto 25px;
            border: 7px solid #f4fcf6;
            animation: pop 0.6s ease-out;
        }

        .eyebrow {
            color: #f04422;
            font-weight: 700;
            font-size: 12px;
            letter-spacing: 2px;
            text-transform: uppercase;
            margin-bottom: 12px;
        }

        h1 {
            font-size: 32px;
            font-weight: 800;
            line-height: 1.3;
            margin-bottom: 15px;
            color: #242424;
        }

        .description {
            color: #777;
            font-size: 15px;
            line-height: 1.8;
        }

        /* ORDER STATUS */

        .status-box {
            background: #fff8f2;
            border: 1px solid #ffe4d3;
            border-radius: 16px;
            padding: 22px;
            margin: 30px 0;
        }

        .status-title {
            color: #e94724;
            font-size: 16px;
            font-weight: 700;
            margin-bottom: 8px;
        }

        .status-description {
            color: #777;
            font-size: 13px;
            line-height: 1.7;
        }

        .status-line {
            height: 4px;
            width: 100%;
            background: #ffe0ce;
            border-radius: 10px;
            margin-top: 18px;
            overflow: hidden;
        }

        .status-line span {
            display: block;
            width: 100%;
            height: 100%;
            background: linear-gradient(90deg, #ff9d00, #f04422);
            border-radius: 10px;
        }

        /* BUTTONS */

        .buttons {
            display: flex;
            flex-direction: column;
            gap: 13px;
            margin-top: 25px;
        }

        .btn {
            display: block;
            width: 100%;
            text-decoration: none;
            padding: 16px 20px;
            border-radius: 12px;
            font-size: 14px;
            font-weight: 700;
            transition: 0.25s ease;
        }

        .primary-btn {
            color: white;
            background: linear-gradient(135deg, #ff6a00, #ee3023);
            box-shadow: 0 7px 18px rgba(238, 65, 35, 0.22);
        }

        .primary-btn:hover {
            transform: translateY(-3px);
            box-shadow: 0 11px 25px rgba(238, 65, 35, 0.30);
        }

        .secondary-btn {
            color: #e94724;
            background: white;
            border: 1px solid #ffd6c3;
        }

        .secondary-btn:hover {
            background: #fff6f0;
        }

        .note {
            margin-top: 25px;
            color: #aaa;
            font-size: 11px;
            line-height: 1.7;
        }

        /* FOOTER */

        footer {
            text-align: center;
            padding: 22px 15px;
            color: #999;
            font-size: 12px;
        }

        footer strong {
            color: #f04422;
        }

        /* ANIMATIONS */

        @keyframes appear {
            from {
                opacity: 0;
                transform: translateY(20px);
            }

            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        @keyframes pop {
            0% {
                transform: scale(0.5);
                opacity: 0;
            }

            70% {
                transform: scale(1.12);
            }

            100% {
                transform: scale(1);
                opacity: 1;
            }
        }

        /* MOBILE RESPONSIVE DESIGN */

        @media (max-width: 600px) {
            .navbar {
                padding: 17px 20px;
            }

            .logo {
                font-size: 25px;
            }

            .nav-text {
                font-size: 11px;
            }

            .page {
                padding: 35px 15px;
            }

            .success-card {
                padding: 35px 22px;
                border-radius: 20px;
            }

            .success-icon {
                width: 85px;
                height: 85px;
                font-size: 45px;
            }

            h1 {
                font-size: 25px;
            }

            .description {
                font-size: 13px;
            }
        }
    </style>
</head>

<body>

    <header class="navbar">
        <div class="logo">SAVORA<span>.</span></div>
        <div class="nav-text">Good food. Great moments.</div>
    </header>

    <main class="page">

        <section class="success-card">

            <div class="success-icon">&#10003;</div>

            <div class="eyebrow">Order Confirmation</div>

            <h1>Your order is confirmed!</h1>

<div style="margin: 20px 0; font-size: 18px; font-weight: bold; color: #e87555;">
    Order ID: {order_id}
</div>
<a href="/track-order" style="
    display: inline-block;
    background: #e87555;
    color: white;
    padding: 14px 28px;
    border-radius: 10px;
    text-decoration: none;
    font-weight: bold;
    margin: 10px 0;
">
    Track My Order
</a>

            <p class="description">
                Thank you for choosing SAVORA.
                We're happy to bring something delicious to you.
            </p>

            <div class="status-box">
                <div class="status-title">
                    &#127828; Your order has been saved!
                </div>

                <p class="status-description">
                    Your order details have been recorded successfully.
                    Thank you for ordering with us.
                </p>

                <div class="status-line">
                    <span></span>
                </div>
            </div>

            <div class="buttons">
                <a href="/restaurant/1" class="btn primary-btn">
                    &#127860; Continue Ordering
                </a>

                <a href="/" class="btn secondary-btn">
                    Back to Home
                </a>
            </div>

            <p class="note">
                SAVORA — Made with love for food lovers.
            </p>

        </section>

    </main>

    <footer>
        &copy; 2026 <strong>SAVORA</strong>. All rights reserved.
    </footer>

</body>
</html>
"""
    return html.replace("{order_id}", str(order_id))
@app.route("/demo-payment/<int:order_id>", methods=["GET", "POST"])
def demo_payment(order_id):
    conn = get_db_connection()
    order = conn.execute(
        "SELECT * FROM orders WHERE id = ?",
        (order_id,)
    ).fetchone()

    if order is None:
        conn.close()
        return "Order not found.", 404

    if order["payment_method"] != "Online Payment":
        conn.close()
        return "This order does not use online payment.", 400

    if request.method == "POST":
        action = request.form.get("action", "")

        if action == "success":
            conn.execute(
                "UPDATE orders SET payment_status = ? WHERE id = ?",
                ("Paid (Demo)", order_id)
            )
            conn.commit()
            conn.close()
            return f"""
            <h1>✅ Demo Payment Successful!</h1>
            <p>Order ID: {order_id}</p>
            <p>This is a simulation. No real money was charged.</p>
            <a href="/track-order">Track Your Order</a>
            """

        elif action == "failure":
            conn.execute(
                "UPDATE orders SET payment_status = ? WHERE id = ?",
                ("Failed (Demo)", order_id)
            )
            conn.commit()
            conn.close()
            return f"""
            <h1>❌ Demo Payment Failed</h1>
            <p>Order ID: {order_id}</p>
            <p>No real money was charged.</p>
            <a href="/demo-payment/{order_id}">Try Again</a>
            """

        conn.close()
        return "Invalid demo payment action.", 400

    conn.close()

    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>SAVORA | Secure Checkout</title>

        <style>
            * {{
                box-sizing: border-box;
                margin: 0;
                padding: 0;
            }}

            body {{
                font-family: Arial, Helvetica, sans-serif;
                background: #fff8f0;
                color: #29251f;
                min-height: 100vh;
            }}

            .navbar {{
                background: #ffffff;
                border-bottom: 1px solid #f1e6dc;
                padding: 18px 7%;
                display: flex;
                justify-content: space-between;
                align-items: center;
                gap: 12px;
            }}

            .logo {{
                color: #ed5a24;
                font-size: 27px;
                font-weight: 900;
                letter-spacing: 2px;
            }}

            .secure {{
                color: #43845b;
                font-size: 13px;
                font-weight: 700;
            }}

            .page {{
                max-width: 1050px;
                margin: 42px auto;
                padding: 0 20px;
            }}

            .heading {{
                text-align: center;
                margin-bottom: 30px;
            }}

            .heading .eyebrow {{
                color: #ed5a24;
                text-transform: uppercase;
                font-weight: 800;
                font-size: 12px;
                letter-spacing: 2px;
                margin-bottom: 10px;
            }}

            .heading h1 {{
                font-size: clamp(27px, 5vw, 38px);
                margin-bottom: 10px;
            }}

            .heading p {{
                color: #77716b;
                line-height: 1.6;
            }}

            .layout {{
                display: grid;
                grid-template-columns: 1.15fr 0.85fr;
                gap: 24px;
                align-items: start;
            }}

            .card {{
                background: #ffffff;
                border: 1px solid #f0e5db;
                border-radius: 20px;
                padding: 28px;
                box-shadow: 0 12px 35px rgba(93, 57, 28, 0.06);
            }}

            .card h2 {{
                font-size: 19px;
                margin-bottom: 8px;
            }}

            .muted {{
                color: #817971;
                font-size: 13px;
                line-height: 1.6;
            }}

            .amount-box {{
                background: #fff2e7;
                border: 1px solid #ffdfc7;
                border-radius: 16px;
                padding: 22px;
                margin: 22px 0;
            }}

            .amount-label {{
                color: #8c6853;
                font-size: 13px;
                margin-bottom: 8px;
            }}

            .amount {{
                font-size: 36px;
                font-weight: 900;
                color: #e95320;
                overflow-wrap: anywhere;
            }}

            .order-id {{
                margin-top: 10px;
                color: #6e6258;
                font-size: 13px;
            }}

            .demo-badge {{
                display: inline-block;
                margin-top: 13px;
                background: #fff0c9;
                color: #79571a;
                padding: 7px 11px;
                border-radius: 30px;
                font-size: 11px;
                font-weight: 800;
                letter-spacing: 0.6px;
            }}

            .method {{
                display: flex;
                align-items: center;
                gap: 14px;
                padding: 16px;
                border: 1px solid #f0e5db;
                border-radius: 13px;
                margin-top: 18px;
            }}

            .method-icon {{
                background: #fff0e5;
                border-radius: 12px;
                padding: 12px;
                font-size: 23px;
            }}

            .method strong {{
                display: block;
                margin-bottom: 5px;
            }}

            .method small {{
                color: #817971;
                line-height: 1.5;
            }}

            .buttons {{
                display: grid;
                gap: 12px;
                margin-top: 24px;
            }}

            button {{
                width: 100%;
                padding: 16px;
                border: none;
                border-radius: 12px;
                font-size: 15px;
                font-weight: 800;
                cursor: pointer;
                transition: transform 0.15s, opacity 0.15s;
            }}

            button:hover {{
                opacity: 0.92;
                transform: translateY(-1px);
            }}

            button:focus-visible {{
                outline: 3px solid #f5ad82;
                outline-offset: 3px;
            }}

            .pay-button {{
                background: #ed5a24;
                color: white;
            }}

            .fail-button {{
                background: #ffffff;
                color: #a53b35;
                border: 1px solid #eadbd6;
            }}

            .notice {{
                margin-top: 18px;
                background: #f5f8f2;
                border-radius: 12px;
                padding: 14px;
                color: #52684e;
                font-size: 12px;
                line-height: 1.7;
            }}

            .steps {{
                list-style: none;
                margin-top: 22px;
            }}

            .steps li {{
                display: flex;
                gap: 12px;
                margin: 20px 0;
                align-items: flex-start;
            }}

            .number {{
                display: flex;
                align-items: center;
                justify-content: center;
                flex-shrink: 0;
                width: 32px;
                height: 32px;
                border-radius: 50%;
                background: #fff0e5;
                color: #e95320;
                font-weight: 800;
                font-size: 13px;
            }}

            .steps strong {{
                display: block;
                margin: 3px 0 5px;
                font-size: 14px;
            }}

            .steps p {{
                color: #817971;
                font-size: 12px;
                line-height: 1.6;
            }}

            footer {{
                text-align: center;
                padding: 25px 15px;
                color: #817971;
                font-size: 12px;
                line-height: 1.8;
            }}

            @media (max-width: 700px) {{
                .navbar {{
                    padding: 17px 20px;
                }}

                .logo {{
                    font-size: 23px;
                }}

                .page {{
                    margin: 28px auto;
                    padding: 0 14px;
                }}

                .layout {{
                    grid-template-columns: 1fr;
                }}

                .card {{
                    padding: 22px;
                }}

                .amount {{
                    font-size: 32px;
                }}
            }}
        </style>
    </head>

    <body>
        <header class="navbar">
            <div class="logo">SAVORA<span> ✦</span></div>
            <div class="secure">🔒 DEMO CHECKOUT</div>
        </header>

        <main class="page">
            <section class="heading">
                <div class="eyebrow">Almost there!</div>
                <h1>Good food. Great choice.</h1>
                <p>Review your order and complete the payment demonstration.</p>
            </section>

            <div class="layout">
                <section class="card">
                    <h2>Order summary</h2>
                    <p class="muted">Your SAVORA checkout details</p>

                    <div class="amount-box">
                        <div class="amount-label">Total amount</div>
                        <div class="amount">₹{float(order["total"]):,.2f}</div>
                        <div class="order-id">Order reference: <strong>#{order_id}</strong></div>
                        <span class="demo-badge">OFFLINE PAYMENT SIMULATION</span>
                    </div>

                    <h2>Payment method</h2>

                    <div class="method">
                        <div class="method-icon">💳</div>
                        <div>
                            <strong>Online Payment Demo</strong>
                            <small>Choose a simulated result below.</small>
                        </div>
                    </div>

                    <div class="notice">
                        <strong>For your college project:</strong>
                        This page simulates a payment. It does not connect to a
                        bank or payment gateway, and no real money is transferred.
                    </div>
                </section>

                <section class="card">
                    <h2>Complete your demo</h2>
                    <p class="muted">Select an outcome to test your checkout workflow.</p>

                    <ul class="steps">
                        <li>
                            <span class="number">1</span>
                            <div>
                                <strong>Review your amount</strong>
                                <p>Confirm the total shown on your order.</p>
                            </div>
                        </li>
                        <li>
                            <span class="number">2</span>
                            <div>
                                <strong>Choose a result</strong>
                                <p>Test both successful and failed payments.</p>
                            </div>
                        </li>
                        <li>
                            <span class="number">3</span>
                            <div>
                                <strong>Continue to tracking</strong>
                                <p>Check your order's delivery status afterward.</p>
                            </div>
                        </li>
                    </ul>

                    <form method="POST" class="buttons">
                        <button
                            class="pay-button"
                            type="submit"
                            name="action"
                            value="success"
                        >✓ &nbsp; Simulate Successful Payment</button>

                        <button
                            class="fail-button"
                            type="submit"
                            name="action"
                            value="failure"
                        >↻ &nbsp; Simulate Payment Failure</button>
                    </form>
                </section>
            </div>
        </main>

        <footer>
            <strong>SAVORA</strong> — Made with love for food lovers. ❤️<br>
            Educational demo only · No real payment is processed.
        </footer>
    </body>
    </html>
    """
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not full_name or not email or not username or not password:
            return render_template(
                "register.html",
                error="Please fill in all fields."
            )

        if len(password) < 8:
            return render_template(
                "register.html",
                error="Password must contain at least 8 characters."
            )

        password_hash = generate_password_hash(password)

        conn = get_db_connection()

        try:
            conn.execute("""
                INSERT INTO users
                (full_name, email, username, password_hash)
                VALUES (?, ?, ?, ?)
            """, (full_name, email, username, password_hash))

            conn.commit()

        except sqlite3.IntegrityError:
            return render_template(
                "register.html",
                error="That email or username is already registered."
            )

        finally:
            conn.close()

        return redirect(url_for("login"))

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        conn = get_db_connection()

        user = conn.execute("""
            SELECT * FROM users
            WHERE username = ?
        """, (username,)).fetchone()

        conn.close()

        if user and check_password_hash(user["password_hash"], password):
            session["username"] = user["username"]
            session["full_name"] = user["full_name"]
            return redirect(url_for("home"))

        return render_template(
            "login.html",
            error="Invalid username or password."
        )

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop("username", None)
    session.pop("full_name", None)
    return redirect(url_for("home"))

@app.route("/restaurants")
def restaurants():
    query = request.args.get("q", "").strip().lower()

    filtered_restaurants = {}

    for restaurant_id, restaurant in RESTAURANTS.items():
        restaurant_name = restaurant.get("name", "").lower()
        menu_category = restaurant.get("menu_category", "")

        if isinstance(menu_category, list):
            menu_text = " ".join(menu_category).lower()
        else:
            menu_text = str(menu_category).lower()

        if (
            not query
            or query in restaurant_name
            or query in menu_text
        ):
            filtered_restaurants[restaurant_id] = restaurant

    return render_template(
        "restaurants.html",
        restaurants=filtered_restaurants,
        search_query=query
    )

@app.route("/admin")
@admin_required
def admin_dashboard():
    conn = get_db_connection()

    # Dashboard statistics
    total_orders = conn.execute(
        "SELECT COUNT(*) FROM orders"
    ).fetchone()[0]

    total_sales = conn.execute(
        "SELECT COALESCE(SUM(total), 0) FROM orders"
    ).fetchone()[0]

    total_customers = conn.execute(
        "SELECT COUNT(*) FROM users"
    ).fetchone()[0]

    # Recent orders
    orders = conn.execute(
        "SELECT * FROM orders ORDER BY id DESC"
    ).fetchall()

    # Check whether the status column exists
    columns = conn.execute(
        "PRAGMA table_info(orders)"
    ).fetchall()

    column_names = [column["name"] for column in columns]

    if "status" not in column_names:
        conn.execute("""
            ALTER TABLE orders
            ADD COLUMN status TEXT NOT NULL DEFAULT 'Pending'
        """)
        conn.commit()

        orders = conn.execute(
            "SELECT * FROM orders ORDER BY id DESC"
        ).fetchall()

    conn.close()

    return render_template(
        "admin_dashboard.html",
        total_orders=total_orders,
        total_sales=total_sales,
        total_customers=total_customers,
        orders=orders
    )

@app.route("/admin/update-status/<int:order_id>", methods=["POST"])
@admin_required
def update_order_status(order_id):
    status = request.form.get("status", "")

    allowed_statuses = [
        "Pending",
        "Preparing",
        "Out for Delivery",
        "Delivered"
    ]

    if status not in allowed_statuses:
        return "Invalid order status.", 400

    conn = get_db_connection()

    order = conn.execute(
        "SELECT id FROM orders WHERE id = ?",
        (order_id,)
    ).fetchone()

    if order is None:
        conn.close()
        return "Order not found.", 404

    conn.execute(
        "UPDATE orders SET status = ? WHERE id = ?",
        (status, order_id)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("admin_dashboard"))

@app.route("/track-order", methods=["GET", "POST"])
def track_order():
    print("Track Order route opened.")
    order = None
    error = None
    order_id = ""

    if request.method == "POST":
        order_id = request.form.get("order_id", "").strip()

        if not order_id.isdigit() or int(order_id) < 1:
            error = "Please enter a valid order ID."
        else:
            conn = get_db_connection()

            # Check whether the status column exists
            columns = conn.execute(
                "PRAGMA table_info(orders)"
            ).fetchall()

            if not any(column["name"] == "status" for column in columns):
                conn.execute(
                    "ALTER TABLE orders ADD COLUMN status "
                    "TEXT NOT NULL DEFAULT 'Pending'"
                )
                conn.commit()

            order = conn.execute(
                "SELECT * FROM orders WHERE id = ?",
                (int(order_id),)
            ).fetchone()

            conn.close()

            if order is None:
                error = "We couldn't find an order with that ID."

    return render_template(
        "track_order.html",
        order=order,
        error=error,
        order_id=order_id
    )


if __name__ == "__main__":
    create_table()
    app.run(debug=True)