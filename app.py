import os
import sqlite3
import logging
import secrets
from datetime import datetime
from datetime import timedelta
from functools import wraps
from logging.handlers import RotatingFileHandler
from uuid import uuid4
import re
from flask import (
    abort,
    Flask,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    send_from_directory,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
if load_dotenv:
    load_dotenv(os.path.join(BASE_DIR, ".env"))

DATABASE = os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "database.db"))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}
LOG_FOLDER = os.path.join(BASE_DIR, "logs")


app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or "dev-only-change-before-production"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 60 * 60 * 24 * 7
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("FLASK_ENV") == "production"
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=7)


def configure_logging():
    os.makedirs(LOG_FOLDER, exist_ok=True)
    log_file = os.path.join(LOG_FOLDER, "app.log")
    file_handler = RotatingFileHandler(log_file, maxBytes=1_000_000, backupCount=3)
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]")
    )
    if not any(isinstance(handler, RotatingFileHandler) for handler in app.logger.handlers):
        app.logger.addHandler(file_handler)
    app.logger.setLevel(logging.INFO)


configure_logging()
if not os.environ.get("SECRET_KEY"):
    app.logger.warning("SECRET_KEY is not set. Set it in the environment before production deployment.")


def get_db():
    """Open one SQLite connection per request."""
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE, timeout=30)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA busy_timeout = 5000")
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query_db(query, args=(), one=False):
    cur = get_db().execute(query, args)
    rows = cur.fetchall()
    cur.close()
    return (rows[0] if rows else None) if one else rows


def execute_db(query, args=()):
    db = get_db()
    try:
        cur = db.execute(query, args)
        db.commit()
        return cur.lastrowid
    except sqlite3.Error:
        db.rollback()
        app.logger.exception("SQLite write failed")
        raise


def generate_csrf_token():
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login to view full property details.", "warning")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)

    return wrapped_view


def admin_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if not session.get("is_admin"):
            flash("Admin access required.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped_view


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def save_property_image(file):
    """Validate and save uploaded property images with collision-safe names."""
    if not file or not file.filename:
        return None
    if not allowed_file(file.filename):
        flash("Only PNG, JPG, JPEG, WEBP or GIF images are allowed.", "warning")
        return None
    extension = secure_filename(file.filename).rsplit(".", 1)[1].lower()
    filename = f"property-{uuid4().hex}.{extension}"
    file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
    return url_for("static", filename=f"uploads/{filename}")


def detect_device(user_agent):
    ua = user_agent.lower()
    if "mobile" in ua or "android" in ua or "iphone" in ua:
        return "Mobile"
    if "ipad" in ua or "tablet" in ua:
        return "Tablet"
    return "Desktop"


def detect_browser(user_agent):
    ua = user_agent.lower()
    if "edg" in ua:
        return "Microsoft Edge"
    if "chrome" in ua:
        return "Chrome"
    if "firefox" in ua:
        return "Firefox"
    if "safari" in ua:
        return "Safari"
    return "Unknown"


def track_analytics(property_clicked=None, source=None):
    user_agent = request.headers.get("User-Agent", "")
    execute_db(
        """
        INSERT INTO analytics (ip, device, browser, source, property_clicked, datetime)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            request.headers.get("X-Forwarded-For", request.remote_addr),
            detect_device(user_agent),
            detect_browser(user_agent),
            source or request.referrer or "Direct",
            property_clicked,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        ),
    )


@app.before_request
def load_logged_in_user():
    user_id = session.get("user_id")
    g.user = None
    if user_id:
        g.user = query_db("SELECT * FROM users WHERE id = ?", (user_id,), one=True)


@app.before_request
def csrf_protect():
    if request.method != "POST":
        return
    expected = session.get("_csrf_token")
    supplied = request.form.get("csrf_token") or request.headers.get("X-CSRFToken")
    if not expected or not supplied or not secrets.compare_digest(expected, supplied):
        app.logger.warning("Blocked POST request with invalid CSRF token on %s", request.path)
        abort(400)


@app.context_processor
def inject_globals():
    return {
        "site_name": "Shree Radha Kripa Properties",
        "phone": "9461668292",
        "email": "srkproperties69@gmail.com",
        "whatsapp_text": "Hello, I am interested in your property listings",
        "current_year": datetime.now().year,
        "csrf_token": generate_csrf_token,
    }


def init_db():
    db = get_db()
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            is_admin INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS properties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            type TEXT NOT NULL,
            price TEXT NOT NULL,
            location TEXT NOT NULL,
            bhk TEXT,
            area TEXT,
            facing TEXT,
            image TEXT,
            description TEXT,
            furnishing TEXT DEFAULT 'Semi Furnished',
            ready_to_move INTEGER DEFAULT 1,
            amenities TEXT,
            nearby_places TEXT,
            maps_url TEXT,
            featured INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS queries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            requirement TEXT NOT NULL,
            message TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS analytics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ip TEXT,
            device TEXT,
            browser TEXT,
            source TEXT,
            property_clicked TEXT,
            datetime TEXT
        );

        CREATE TABLE IF NOT EXISTS favorites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            property_id INTEGER NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, property_id)
        );

        CREATE TABLE IF NOT EXISTS recently_viewed (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            property_id INTEGER NOT NULL,
            viewed_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS site_visits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            property_id INTEGER,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            preferred_date TEXT,
            message TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS property_images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            property_id INTEGER NOT NULL,
            image TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    db.commit()
    seed_data()


def seed_data():
    existing = query_db("SELECT id FROM properties LIMIT 1", one=True)
    if existing:
        return

    admin_email = os.environ.get("ADMIN_EMAIL")
    admin_password = os.environ.get("ADMIN_PASSWORD")
    if admin_email and admin_password:
        execute_db(
            "INSERT OR IGNORE INTO users (name, phone, email, password, is_admin) VALUES (?, ?, ?, ?, 1)",
            (
                os.environ.get("ADMIN_NAME", "Admin"),
                os.environ.get("ADMIN_PHONE", "9461668292"),
                admin_email.strip().lower(),
                generate_password_hash(admin_password),
            ),
        )

    properties = [
        (
            "Royal Greens Villa",
            "Villas",
            "1.85 Cr",
            "Kunda, Amer, Jaipur",
            "4 BHK",
            "2850 sq.ft",
            "East",
            "https://images.unsplash.com/photo-1600607687939-ce8a6c25118c?auto=format&fit=crop&w=1200&q=80",
            "Premium villa near Amer with landscaped garden, modular kitchen, private parking, and peaceful surroundings.",
            "Fully Furnished",
            1,
            "Garden, Modular Kitchen, Parking, Security, Terrace",
            "Amer Fort, Delhi Road, Schools, Local Market",
            "https://www.google.com/maps/search/Kunda,+Amer,+Jaipur",
            1,
        ),
        (
            "Golden Heights Apartment",
            "Flats",
            "72 Lac",
            "Vaishali Nagar, Jaipur",
            "3 BHK",
            "1650 sq.ft",
            "North",
            "https://images.unsplash.com/photo-1600566753190-17f0baa2a6c3?auto=format&fit=crop&w=1200&q=80",
            "Elegant apartment in a prime residential area with lift, clubhouse access, and ready-to-move possession.",
            "Semi Furnished",
            1,
            "Lift, Clubhouse, Power Backup, CCTV, Covered Parking",
            "Mall, Hospital, Schools, Ring Road",
            "https://www.google.com/maps/search/Vaishali+Nagar,+Jaipur",
            1,
        ),
        (
            "Amer Road Commercial Plaza",
            "Commercial Buildings",
            "2.40 Cr",
            "Amer Road, Jaipur",
            "Office",
            "3200 sq.ft",
            "West",
            "https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?auto=format&fit=crop&w=1200&q=80",
            "High visibility commercial building suitable for showroom, office, clinic, or retail investment.",
            "Unfurnished",
            1,
            "Main Road, Parking, Lift, Fire Safety, Wide Frontage",
            "Amer Road, Bus Stop, Banks, Market",
            "https://www.google.com/maps/search/Amer+Road,+Jaipur",
            0,
        ),
        (
            "Shyam Enclave Plot",
            "Plots / Land",
            "48 Lac",
            "Jagatpura, Jaipur",
            "Plot",
            "1800 sq.ft",
            "South-East",
            "https://images.unsplash.com/photo-1500382017468-9049fed747ef?auto=format&fit=crop&w=1200&q=80",
            "JDA approved residential plot in a developing location with clear title and wide road approach.",
            "NA",
            0,
            "JDA Approved, Boundary Wall, Wide Road, Water Line",
            "Airport, Coaching Hubs, Schools, Market",
            "https://www.google.com/maps/search/Jagatpura,+Jaipur",
            1,
        ),
        (
            "Student Comfort Hostel",
            "Hostels",
            "1.10 Cr",
            "Tonk Road, Jaipur",
            "24 Rooms",
            "4200 sq.ft",
            "East",
            "https://images.unsplash.com/photo-1595526114035-0d45ed16cfbf?auto=format&fit=crop&w=1200&q=80",
            "Running hostel property near coaching and college zones with strong rental income potential.",
            "Fully Furnished",
            1,
            "Beds, Kitchen, CCTV, Wi-Fi, Water Supply",
            "Colleges, Bus Stop, Cafes, Hospitals",
            "https://www.google.com/maps/search/Tonk+Road,+Jaipur",
            0,
        ),
        (
            "Mansarovar Premium Flat",
            "Flats",
            "55 Lac",
            "Mansarovar, Jaipur",
            "2 BHK",
            "1180 sq.ft",
            "North-East",
            "https://images.unsplash.com/photo-1600047509807-ba8f99d2cdde?auto=format&fit=crop&w=1200&q=80",
            "Well-planned flat close to metro, market, schools, and daily essentials.",
            "Semi Furnished",
            1,
            "Lift, Parking, Balcony, Security, Water Supply",
            "Metro Station, Market, School, Park",
            "https://www.google.com/maps/search/Mansarovar,+Jaipur",
            0,
        ),
    ]
    execute_many = get_db().executemany
    execute_many(
        """
        INSERT INTO properties
        (title, type, price, location, bhk, area, facing, image, description, furnishing,
        ready_to_move, amenities, nearby_places, maps_url, featured)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        properties,
    )
    get_db().commit()


@app.route("/")
def index():
    track_analytics(source="Homepage")
    featured = query_db("SELECT * FROM properties WHERE featured = 1 ORDER BY id DESC")
    properties = query_db("SELECT * FROM properties ORDER BY id DESC LIMIT 6")
    return render_template("pages/home.html", featured=featured, properties=properties)


@app.route("/favicon.ico")
def favicon():
    return send_from_directory(
        os.path.join(app.root_path, "static", "images"),
        "logo.png",
        mimetype="image/png",
    )


@app.route("/properties")
def properties():
    track_analytics(source="Properties")
    filters = {
        "q": request.args.get("q", "").strip(),
        "location": request.args.get("location", "").strip(),
        "type": request.args.get("type", "").strip(),
        "bhk": request.args.get("bhk", "").strip(),
        "facing": request.args.get("facing", "").strip(),
        "furnishing": request.args.get("furnishing", "").strip(),
        "ready": request.args.get("ready", "").strip(),
    }
    query = "SELECT * FROM properties WHERE 1=1"
    args = []

    if filters["q"]:
        query += " AND (title LIKE ? OR location LIKE ? OR type LIKE ?)"
        term = f"%{filters['q']}%"
        args.extend([term, term, term])
    for key in ["location", "type", "bhk", "facing", "furnishing"]:
        if filters[key]:
            query += f" AND {key if key != 'type' else 'type'} LIKE ?"
            args.append(f"%{filters[key]}%")
    if filters["ready"] == "1":
        query += " AND ready_to_move = 1"
    query += " ORDER BY featured DESC, id DESC"
    all_properties = query_db(query, args)
    return render_template("pages/properties.html", properties=all_properties, filters=filters)


@app.route("/property/<int:property_id>")
@login_required
def property_details(property_id):
    prop = query_db("SELECT * FROM properties WHERE id = ?", (property_id,), one=True)
    if not prop:
        flash("Property not found.", "danger")
        return redirect(url_for("properties"))
    track_analytics(property_clicked=prop["title"], source="Property Details")
    execute_db(
        "INSERT INTO recently_viewed (user_id, property_id, viewed_at) VALUES (?, ?, ?)",
        (session.get("user_id"), property_id, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    )
    extra_images = query_db("SELECT image FROM property_images WHERE property_id = ? ORDER BY id DESC", (property_id,))
    images = [row["image"] for row in extra_images]
    if not images:
        images = [prop["image"], prop["image"], prop["image"]]
    similar_properties = query_db(
        "SELECT * FROM properties WHERE type = ? AND id != ? ORDER BY featured DESC, id DESC LIMIT 3",
        (prop["type"], property_id),
    )
    return render_template("pages/property_details.html", prop=prop, images=images, similar_properties=similar_properties)


@app.route("/about")
def about():
    track_analytics(source="About")
    return render_template("pages/about.html")


@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":

        phone = request.form["phone"]

        # Only 10 digit numbers allowed
        if not re.fullmatch(r"[0-9]{10}", phone):
            flash("Please enter a valid 10-digit phone number.", "danger")
            return redirect(url_for("contact"))

        execute_db(
            "INSERT INTO queries (name, phone, requirement, message) VALUES (?, ?, ?, ?)",
            (
                request.form["name"],
                request.form["phone"],
                request.form["requirement"],
                request.form.get("message", ""),
            ),
        )

        flash("Thank you. We will contact you shortly.", "success")
        return redirect(url_for("contact"))

    track_analytics(source="Contact")
    return render_template("pages/contact.html")

@app.route("/schedule-visit", methods=["POST"])
def schedule_visit():
    execute_db(
        """
        INSERT INTO site_visits (property_id, name, phone, preferred_date, message)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            request.form.get("property_id") or None,
            request.form["name"].strip(),
            request.form["phone"].strip(),
            request.form.get("preferred_date", ""),
            request.form.get("message", ""),
        ),
    )
    flash("Site visit request received. We will confirm shortly.", "success")
    return redirect(request.referrer or url_for("properties"))


@app.route("/favorite/<int:property_id>", methods=["POST"])
@login_required
def toggle_favorite(property_id):
    existing = query_db(
        "SELECT id FROM favorites WHERE user_id = ? AND property_id = ?",
        (session["user_id"], property_id),
        one=True,
    )
    if existing:
        execute_db("DELETE FROM favorites WHERE id = ?", (existing["id"],))
        flash("Property removed from saved favorites.", "success")
    else:
        execute_db(
            "INSERT OR IGNORE INTO favorites (user_id, property_id) VALUES (?, ?)",
            (session["user_id"], property_id),
        )
        flash("Property saved to favorites.", "success")
    return redirect(request.referrer or url_for("properties"))


@app.route("/compare")
def compare():
    ids = [item for item in request.args.getlist("property") if item.isdigit()]
    selected = []
    if ids:
        placeholders = ",".join("?" for _ in ids[:3])
        selected = query_db(f"SELECT * FROM properties WHERE id IN ({placeholders})", ids[:3])
    fallback = query_db("SELECT * FROM properties ORDER BY featured DESC, id DESC LIMIT 3")
    return render_template("pages/compare.html", selected=selected, fallback=fallback)


@app.route("/emi-calculator")
def emi_calculator():
    return render_template("pages/emi_calculator.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form["name"].strip()
        phone_number = request.form["phone"].strip()
        email_address = request.form["email"].strip().lower()
        password = generate_password_hash(request.form["password"])
        try:
            user_id = execute_db(
                "INSERT INTO users (name, phone, email, password) VALUES (?, ?, ?, ?)",
                (name, phone_number, email_address, password),
            )
            session["user_id"] = user_id
            session["user_name"] = name
            session["is_admin"] = False
            flash("Account created successfully.", "success")
            return redirect(url_for("dashboard"))
        except sqlite3.IntegrityError:
            flash("Email already registered.", "danger")
    return render_template("pages/signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = query_db("SELECT * FROM users WHERE email = ?", (request.form["email"].strip().lower(),), one=True)
        if user and check_password_hash(user["password"], request.form["password"]):
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            session["is_admin"] = bool(user["is_admin"])
            flash("Logged in successfully.", "success")
            return redirect(request.args.get("next") or url_for("dashboard"))
        flash("Invalid email or password.", "danger")
    return render_template("pages/login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect(url_for("index"))


@app.route("/dashboard")
@login_required
def dashboard():
    favorites = query_db("SELECT * FROM properties WHERE featured = 1 LIMIT 4")
    saved = query_db(
        """
        SELECT properties.* FROM favorites
        JOIN properties ON properties.id = favorites.property_id
        WHERE favorites.user_id = ?
        ORDER BY favorites.created_at DESC
        """,
        (session["user_id"],),
    )
    recent = query_db(
        """
        SELECT properties.* FROM recently_viewed
        JOIN properties ON properties.id = recently_viewed.property_id
        WHERE recently_viewed.user_id = ?
        GROUP BY properties.id
        ORDER BY MAX(recently_viewed.viewed_at) DESC
        LIMIT 4
        """,
        (session["user_id"],),
    )
    return render_template("pages/dashboard.html", favorites=favorites, saved=saved, recent=recent)


@app.route("/admin", methods=["GET", "POST"])
@admin_required
def admin():
    if request.method == "POST":
        action = request.form.get("action")
        property_id = request.form.get("property_id")
        if action == "delete" and property_id:
            execute_db("DELETE FROM properties WHERE id = ?", (property_id,))
            flash("Property deleted.", "success")
            return redirect(url_for("admin"))

        image = request.form.get("image_url", "").strip()
        uploaded_image = save_property_image(request.files.get("image_file"))
        if uploaded_image:
            image = uploaded_image

        values = (
            request.form["title"],
            request.form["type"],
            request.form["price"],
            request.form["location"],
            request.form.get("bhk", ""),
            request.form.get("area", ""),
            request.form.get("facing", ""),
            image,
            request.form.get("description", ""),
            request.form.get("furnishing", ""),
            1 if request.form.get("ready_to_move") else 0,
            request.form.get("amenities", ""),
            request.form.get("nearby_places", ""),
            request.form.get("maps_url", ""),
            1 if request.form.get("featured") else 0,
        )

        if action == "edit" and property_id:
            execute_db(
                """
                UPDATE properties SET title=?, type=?, price=?, location=?, bhk=?, area=?, facing=?,
                image=?, description=?, furnishing=?, ready_to_move=?, amenities=?, nearby_places=?,
                maps_url=?, featured=? WHERE id=?
                """,
                values + (property_id,),
            )
            for gallery_file in request.files.getlist("image_files"):
                gallery_image = save_property_image(gallery_file)
                if gallery_image:
                    execute_db(
                        "INSERT INTO property_images (property_id, image) VALUES (?, ?)",
                        (property_id, gallery_image),
                    )
            flash("Property updated.", "success")
        else:
            new_property_id = execute_db(
                """
                INSERT INTO properties
                (title, type, price, location, bhk, area, facing, image, description, furnishing,
                ready_to_move, amenities, nearby_places, maps_url, featured)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                values,
            )
            for gallery_file in request.files.getlist("image_files"):
                gallery_image = save_property_image(gallery_file)
                if gallery_image:
                    execute_db(
                        "INSERT INTO property_images (property_id, image) VALUES (?, ?)",
                        (new_property_id, gallery_image),
                    )
            flash("Property added.", "success")
        return redirect(url_for("admin"))

    lead_graph = query_db(
        """
        SELECT substr(created_at, 1, 10) AS day, COUNT(*) AS total
        FROM queries
        GROUP BY day
        ORDER BY day DESC
        LIMIT 7
        """
    )
    data = {
        "properties": query_db("SELECT * FROM properties ORDER BY id DESC"),
        "leads": query_db("SELECT * FROM queries ORDER BY id DESC"),
        "users": query_db("SELECT id, name, phone, email, is_admin, created_at FROM users ORDER BY id DESC"),
        "analytics": query_db("SELECT * FROM analytics ORDER BY id DESC LIMIT 100"),
        "visits": query_db("SELECT * FROM site_visits ORDER BY id DESC"),
        "lead_graph": lead_graph,
        "lead_graph_max": max([row["total"] for row in lead_graph], default=1),
        "recent_activities": query_db(
            """
            SELECT 'Lead' AS type, name AS title, created_at AS created_at FROM queries
            UNION ALL
            SELECT 'Property' AS type, title AS title, created_at AS created_at FROM properties
            ORDER BY created_at DESC
            LIMIT 8
            """
        ),
    }
    edit_property = None
    if request.args.get("edit"):
        edit_property = query_db("SELECT * FROM properties WHERE id = ?", (request.args["edit"],), one=True)
    return render_template("pages/admin.html", **data, edit_property=edit_property)


@app.errorhandler(404)
def not_found(error):
    return render_template("pages/404.html"), 404


@app.errorhandler(500)
def internal_error(error):
    app.logger.exception("Unhandled server error: %s", error)
    return render_template("pages/500.html"), 500


@app.errorhandler(400)
def bad_request(error):
    return render_template("pages/400.html"), 400


if __name__ == "__main__":
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    with app.app_context():
        init_db()
    app.run(debug=False)