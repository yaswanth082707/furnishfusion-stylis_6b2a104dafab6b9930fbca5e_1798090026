"""Task 1: Flask web application codebase for FurnishFusion."""
import os, uuid
from flask import Flask, render_template_string, request, redirect, url_for, session, flash
import boto3
from botocore.exceptions import ClientError

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-only-change-this")
REGION = os.getenv("AWS_REGION", "ap-south-1")
PRODUCTS_TABLE = os.getenv("PRODUCTS_TABLE", "FurnishFusionProducts")
ORDERS_TABLE = os.getenv("ORDERS_TABLE", "FurnishFusionOrders")
dynamodb = boto3.resource("dynamodb", region_name=REGION)
lambda_client = boto3.client("lambda", region_name=REGION)
NOTIFICATION_LAMBDA = os.getenv("NOTIFICATION_LAMBDA", "FurnishFusionOrderNotification")

PRODUCTS = [
    {"product_id":"P101","name":"Modern Sofa","category":"Living Room","price":24999,"description":"Comfortable modern sofa."},
    {"product_id":"P102","name":"Queen Bed","category":"Bedroom","price":31999,"description":"Elegant queen-size bed."},
    {"product_id":"P103","name":"Dining Table","category":"Dining","price":18999,"description":"Four-seater dining table."}
]

PAGE = """
<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1">
<title>FurnishFusion</title><style>
body{font:16px Arial;margin:30px;background:#f7f5f0;color:#242424}header{display:flex;justify-content:space-between}
.card{display:inline-block;vertical-align:top;background:white;padding:18px;margin:10px;border-radius:10px;width:220px}
button{padding:10px 15px;background:#222;color:white;border:0;border-radius:5px;cursor:pointer}
input,textarea{display:block;padding:10px;margin:9px 0;width:280px;max-width:90%}
a{color:#8b4a32} .muted{color:#777}
</style></head><body><header><h2>FurnishFusion</h2><nav><a href="/">Home</a> · <a href="/cart">Cart ({{count}})</a></nav></header>
{% with messages=get_flashed_messages() %}{% for m in messages %}<p>{{m}}</p>{% endfor %}{% endwith %}
{{ body|safe }}</body></html>
"""

def get_products():
    try:
        response = dynamodb.Table(PRODUCTS_TABLE).scan()
        return response.get("Items", [])
    except Exception:
        return PRODUCTS

def find_product(pid):
    return next((p for p in get_products() if p["product_id"] == pid), None)

@app.context_processor
def common():
    return {"count": sum(session.get("cart", {}).values())}

@app.route("/")
def home():
    q = request.args.get("q", "").lower()
    products = get_products()
    if q:
        products = [p for p in products if q in p.get("name","").lower() or q in p.get("category","").lower()]
    body = '<form><input name="q" placeholder="Search furniture"><button>Search</button></form>'
    for p in products:
        body += f'<div class="card"><h3>{p["name"]}</h3><p class="muted">{p.get("category","")}</p><p>₹{p["price"]}</p><p>{p.get("description","")}</p><form method="post" action="/cart/add/{p["product_id"]}"><button>Add to cart</button></form></div>'
    return render_template_string(PAGE, body=body)

@app.post("/cart/add/<pid>")
def add(pid):
    if not find_product(pid):
        flash("Product not found")
        return redirect("/")
    cart = session.get("cart", {})
    cart[pid] = cart.get(pid, 0) + 1
    session["cart"] = cart
    flash("Added to cart")
    return redirect("/")

@app.route("/cart")
def cart():
    rows, total = [], 0
    for pid, qty in session.get("cart", {}).items():
        p = find_product(pid)
        if p:
            subtotal = int(p["price"]) * qty
            total += subtotal
            rows.append(f'<p>{p["name"]} × {qty} — ₹{subtotal}</p>')
    body = "<h2>Your cart</h2>" + ("".join(rows) if rows else "<p>Cart is empty.</p>")
    if rows:
        body += f'<h3>Total: ₹{total}</h3><form method="post" action="/checkout"><input name="name" placeholder="Name" required><input name="email" type="email" placeholder="Email" required><textarea name="address" placeholder="Delivery address" required></textarea><button>Place COD order</button></form>'
    return render_template_string(PAGE, body=body)

@app.post("/checkout")
def checkout():
    order = {"order_id": str(uuid.uuid4()), "customer_name": request.form["name"],
             "email": request.form["email"], "address": request.form["address"],
             "cart": session.get("cart", {}), "status": "PLACED"}
    try:
        dynamodb.Table(ORDERS_TABLE).put_item(Item=order)
        # Async invocation: checkout succeeds even if the email service is temporarily unavailable.
        lambda_client.invoke(
            FunctionName=NOTIFICATION_LAMBDA,
            InvocationType="Event",
            Payload=__import__("json").dumps(order).encode("utf-8")
        )
        session["cart"] = {}
        flash("Order placed. Order ID: " + order["order_id"])
    except ClientError:
        app.logger.exception("DynamoDB order save failed")
        flash("Could not save order. Check DynamoDB configuration.")
    return redirect("/")

@app.get("/health")
def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
