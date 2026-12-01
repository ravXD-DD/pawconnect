import os, sqlite3, uuid
from flask import Flask, request, redirect, render_template_string, session, g
from markupsafe import Markup
from werkzeug.security import generate_password_hash, check_password_hash

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "pawconnect.db")
UPLOADS = os.path.join(BASE, "static", "uploads")
IMAGES = os.path.join(BASE, "static", "images")
os.makedirs(UPLOADS, exist_ok=True)
os.makedirs(IMAGES, exist_ok=True)

app = Flask(__name__)
app.secret_key = "pawconnect-animals-31"
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

SHELTER_USER = "shelter"
SHELTER_HASH = generate_password_hash("paw12345678910")
ALLOWED = {"png", "jpg", "jpeg", "gif", "webp"}

_S = {
 "Andaman and Nicobar Islands": "Port Blair",
 "Andhra Pradesh": "Visakhapatnam,Vijayawada,Guntur,Tirupati,Nellore,Kurnool,Rajahmundry",
 "Arunachal Pradesh": "Itanagar,Naharlagun,Pasighat,Tawang,Ziro",
 "Assam": "Guwahati,Dibrugarh,Silchar,Jorhat,Tezpur,Nagaon",
 "Bihar": "Patna,Gaya,Bhagalpur,Muzaffarpur,Darbhanga,Purnia",
 "Chandigarh": "Chandigarh",
 "Chhattisgarh": "Raipur,Bhilai,Bilaspur,Korba,Durg,Jagdalpur",
 "Dadra and Nagar Haveli and Daman and Diu": "Daman,Silvassa,Diu",
 "Delhi": "New Delhi,Dwarka,Rohini,Saket,Karol Bagh",
 "Goa": "Panaji,Margao,Vasco da Gama,Mapusa,Ponda",
 "Gujarat": "Ahmedabad,Surat,Vadodara,Rajkot,Gandhinagar,Bhavnagar,Jamnagar",
 "Haryana": "Gurugram,Faridabad,Panipat,Ambala,Karnal,Hisar,Rohtak",
 "Himachal Pradesh": "Shimla,Manali,Dharamshala,Solan,Mandi,Kullu",
 "Jammu and Kashmir": "Srinagar,Jammu,Anantnag,Baramulla",
 "Jharkhand": "Ranchi,Jamshedpur,Dhanbad,Bokaro,Hazaribagh",
 "Karnataka": "Bengaluru,Mysuru,Mangaluru,Hubballi,Belagavi,Kalaburagi,Shivamogga,Udupi,Davangere,Ballari,Hassan",
 "Kerala": "Thiruvananthapuram,Kochi,Kozhikode,Thrissur,Kollam,Kannur,Alappuzha",
 "Ladakh": "Leh,Kargil",
 "Lakshadweep": "Kavaratti",
 "Madhya Pradesh": "Bhopal,Indore,Gwalior,Jabalpur,Ujjain,Sagar",
 "Maharashtra": "Mumbai,Pune,Nagpur,Nashik,Thane,Aurangabad,Kolhapur",
 "Manipur": "Imphal,Thoubal,Churachandpur,Bishnupur",
 "Meghalaya": "Shillong,Tura,Jowai,Nongpoh",
 "Mizoram": "Aizawl,Lunglei,Champhai,Serchhip",
 "Nagaland": "Kohima,Dimapur,Mokokchung,Wokha",
 "Odisha": "Bhubaneswar,Cuttack,Rourkela,Puri,Sambalpur,Berhampur",
 "Puducherry": "Puducherry,Karaikal,Mahe,Yanam",
 "Punjab": "Ludhiana,Amritsar,Jalandhar,Patiala,Bathinda,Mohali",
 "Rajasthan": "Jaipur,Jodhpur,Udaipur,Kota,Ajmer,Bikaner,Jaisalmer",
 "Sikkim": "Gangtok,Namchi,Gyalshing,Mangan",
 "Tamil Nadu": "Chennai,Coimbatore,Madurai,Tiruchirappalli,Salem,Tirunelveli,Erode,Vellore",
 "Telangana": "Hyderabad,Warangal,Nizamabad,Karimnagar,Khammam",
 "Tripura": "Agartala,Udaipur,Dharmanagar,Kailasahar",
 "Uttar Pradesh": "Lucknow,Kanpur,Varanasi,Agra,Noida,Prayagraj,Ghaziabad,Meerut",
 "Uttarakhand": "Dehradun,Haridwar,Rishikesh,Nainital,Haldwani",
 "West Bengal": "Kolkata,Howrah,Siliguri,Durgapur,Asansol,Darjeeling",
}
STATES = {k: v.split(",") for k, v in _S.items()}
SUG = ["Dog", "Cat"] + sorted({c for v in STATES.values() for c in v})

def emoji(t):
    return {"Dog": "🐶", "Cat": "🐱"}.get(t, "🐾")

def photo(name):
    for ext in ("jpg", "jpeg", "png", "webp"):
        if os.path.exists(os.path.join(IMAGES, name + "." + ext)):
            return "/static/images/" + name + "." + ext
    return None

def pic(name, fallback):
    p = photo(name)
    if p:
        return Markup('<img src="%s" alt="">' % p)
    return fallback

app.jinja_env.globals.update(emoji=emoji, photo=photo, pic=pic, STATES=STATES, SUG=SUG)

PAGE = """
<!DOCTYPE html>
<html><head><title>PawConnect</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<link href="https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600&family=Poppins:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{--ink:#1b1b2f;--cream:#fff8ee;--lilac:#cdb8ff;--mint:#b6f2d6;--sun:#ffe27a;--pink:#ff9ecb;--coral:#ff7a59;--sky:#a8dcff}
*{box-sizing:border-box}
body{margin:0;font-family:'Poppins',Arial,sans-serif;background:var(--cream);color:var(--ink)}
h1,h2,h3,.logo{font-family:'Fredoka','Poppins',Arial,sans-serif;margin:0 0 10px}
nav{position:sticky;top:0;z-index:10;background:var(--cream);border-bottom:3px solid var(--ink);padding:12px 18px;display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.logo{font-size:26px;color:var(--ink);text-decoration:none;margin-right:auto}
a.nl{padding:7px 14px;border:2.5px solid var(--ink);border-radius:999px;color:var(--ink);text-decoration:none;font-weight:600;font-size:14px;background:white}
a.nl:hover{background:var(--sun)}
a.nl.pk{background:var(--pink)}
.box{max-width:1000px;margin:0 auto;padding:10px 18px 60px}
.back{display:inline-block;margin:12px 0 4px;padding:6px 16px;border:2.5px solid var(--ink);border-radius:999px;background:white;color:var(--ink);text-decoration:none;font-weight:600;font-size:14px}
.back:hover{background:var(--sun)}
.btn,button{font-family:inherit;font-weight:600;font-size:15px;color:var(--ink);background:var(--mint);border:3px solid var(--ink);padding:10px 20px;border-radius:999px;text-decoration:none;display:inline-block;cursor:pointer;box-shadow:4px 4px 0 var(--ink);margin:4px 6px 4px 0}
.btn:hover,button:hover{transform:translate(2px,2px);box-shadow:2px 2px 0 var(--ink)}
.pink{background:var(--pink)}.sun{background:var(--sun)}.lilac{background:var(--lilac)}.red{background:var(--coral);color:white}.ghost{background:white}
.card{background:white;border:3px solid var(--ink);border-radius:22px;box-shadow:5px 5px 0 var(--ink);padding:18px;margin:12px 0}
.card.mint{background:var(--mint)}.card.lilac{background:var(--lilac)}.card.sun{background:var(--sun)}.card.pink{background:var(--pink)}.card.sky{background:var(--sky)}
input,select,textarea{width:100%;font-family:inherit;font-size:15px;padding:12px;margin:6px 0 12px;border:2.5px solid var(--ink);border-radius:14px;background:white}
.row{display:flex;gap:14px;align-items:center}
.chip{display:inline-block;background:white;border:2.5px solid var(--ink);border-radius:999px;padding:5px 14px;font-weight:600;font-size:13px;margin-bottom:14px}
.hero{display:grid;grid-template-columns:1.1fr .9fr;gap:30px;align-items:center;padding:20px 0}
.hero h1,.big{font-size:clamp(34px,7vw,60px);line-height:1.05}
.hl{background:var(--lilac);padding:0 12px;border-radius:16px;border:3px solid var(--ink);display:inline-block;transform:rotate(-2deg)}
.hero-art{position:relative;height:320px}
.blob{position:absolute;inset:20px 30px;background:var(--mint);border:3px solid var(--ink);border-radius:60% 40% 55% 45%/50% 60% 40% 50%;display:flex;align-items:center;justify-content:center;font-size:130px;box-shadow:7px 7px 0 var(--ink);overflow:hidden}
.blob img{width:100%;height:100%;object-fit:cover}
.bubble{position:absolute;width:84px;height:84px;border-radius:50%;border:3px solid var(--ink);display:flex;align-items:center;justify-content:center;font-size:40px}
.b1{background:var(--sun);top:0;right:0}.b2{background:var(--pink);bottom:0;left:0}
.sticker{position:absolute;bottom:14px;right:0;background:var(--coral);color:white;border:3px solid var(--ink);border-radius:14px;padding:6px 12px;font-weight:600;transform:rotate(6deg)}
.quote{background:var(--sun);border:3px solid var(--ink);border-radius:18px;padding:12px 18px;margin:14px 0;font-family:'Fredoka',Arial;font-size:18px;text-align:center;box-shadow:4px 4px 0 var(--ink)}
.stats{display:flex;gap:12px;flex-wrap:wrap}
.stat{flex:1;min-width:130px;text-align:center}
.stat b{font-family:'Fredoka',Arial;font-size:40px;display:block}
.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.vibe{text-align:center}
.circ{width:110px;height:110px;border-radius:50%;border:3px solid var(--ink);margin:0 auto 10px;overflow:hidden;background:white;display:flex;align-items:center;justify-content:center;font-size:56px;flex:none}
.circ img{width:100%;height:100%;object-fit:cover}
.pets{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:18px}
.pet{padding:0;overflow:hidden;margin:6px 0}
.pic{height:170px;border-bottom:3px solid var(--ink);display:flex;align-items:center;justify-content:center;font-size:72px;overflow:hidden}
.pic img{width:100%;height:100%;object-fit:cover}
.c0 .pic{background:var(--mint)}.c1 .pic{background:var(--sun)}.c2 .pic{background:var(--lilac)}.c3 .pic{background:var(--pink)}
.pb{padding:14px 16px}
.tag{display:inline-block;padding:3px 12px;border:2px solid var(--ink);border-radius:999px;background:var(--mint);font-size:12px;font-weight:600}
.PendingReview{background:var(--sun)}.Adopted{background:var(--lilac)}.Closed{background:#ddd}
.pill{display:inline-block;padding:7px 16px;border:2.5px solid var(--ink);border-radius:999px;background:white;text-decoration:none;color:var(--ink);font-weight:600;font-size:14px;margin:0 6px 8px 0}
.pill:hover,.pill.on{background:var(--sun)}
.filters{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.filters select,.filters input{margin:0}
.wide{grid-column:1/-1}
.muted{opacity:.7;font-size:14px}
.err{color:#c0002a;font-weight:600}
.num{display:inline-block;width:34px;height:34px;line-height:28px;text-align:center;border:3px solid var(--ink);border-radius:50%;background:var(--pink);font-family:'Fredoka',Arial;margin-right:8px}
.pick{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-bottom:12px}
.pick input{display:none}
.pick label{border:3px solid var(--ink);border-radius:18px;padding:14px 6px;text-align:center;font-size:34px;line-height:1.2;background:white;cursor:pointer;font-weight:600}
.pick label span{font-size:14px}
.pick input:checked + label{background:var(--sun);box-shadow:4px 4px 0 var(--ink)}
.drop{display:block;border:3px dashed var(--ink);border-radius:18px;padding:18px;text-align:center;background:var(--cream);font-weight:600}
.drop input{margin:10px 0 0;background:white}
img.big-pic{width:100%;max-height:340px;object-fit:cover;border:3px solid var(--ink);border-radius:18px;margin-bottom:10px}
@media(max-width:760px){.hero{grid-template-columns:1fr}.hero-art{height:240px}.blob{font-size:90px}.grid3{grid-template-columns:1fr}}
</style></head><body>
<nav>
<a class="logo" href="/">🐾 pawconnect</a>
<a class="nl" href="/report">Report</a><a class="nl" href="/adopt">Adopt</a>
{% if staff %}<a class="nl pk" href="/manage">🏠 Dashboard</a><a class="nl" href="/logout">Logout</a>
{% else %}<a class="nl pk" href="/login">🔑 Staff Login</a>{% endif %}
</nav>
<div class="box">
{% if not home %}<a class="back" href="javascript:history.back()">⬅ Back</a>{% endif %}
{{ body|safe }}
</div>
<script>
const S={{ STATES|tojson }};
function fillCity(){
  const st=document.getElementById('state'), ci=document.getElementById('city');
  if(!st||!ci) return;
  const want=ci.dataset.sel||'';
  ci.innerHTML='<option value="">'+(ci.dataset.ph||'Select city')+'</option>';
  (S[st.value]||[]).forEach(function(c){
    const o=document.createElement('option');
    o.value=c; o.textContent=c;
    if(c===want) o.selected=true;
    ci.appendChild(o);
  });
  ci.dataset.sel='';
}
const stEl=document.getElementById('state');
if(stEl){stEl.addEventListener('change',fillCity);fillCity();}
const Q=["Every paw deserves a home. 🐾","Adopt, don't shop. 💖","Kindness has four legs too. 🐶","Their lives matter, just like ours. 🌍","Be the reason a stray smiles today. 😊"];
const qb=document.getElementById('quote');
if(qb){let i=0;function showQ(){qb.textContent=Q[i%Q.length];i++;}showQ();setInterval(showQ,4000);}
</script>
</body></html>
"""

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(e=None):
    d = g.pop("db", None)
    if d:
        d.close()

def init_db():
    c = sqlite3.connect(DB)
    c.executescript("""
    CREATE TABLE IF NOT EXISTS animals(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        type TEXT, description TEXT, area TEXT, photo TEXT,
        status TEXT DEFAULT 'Pending Review');
    CREATE TABLE IF NOT EXISTS enquiries(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        animal_id INTEGER, name TEXT, phone TEXT, message TEXT);
    """)
    cols = [r[1] for r in c.execute("PRAGMA table_info(animals)")]
    for col in ("state", "city"):
        if col not in cols:
            c.execute("ALTER TABLE animals ADD COLUMN " + col + " TEXT")
    c.commit()
    c.close()

def staff():
    return session.get("staff") is True

def page(body, home=False, **kw):
    inner = render_template_string(body, **kw)
    return render_template_string(PAGE, body=inner, staff=staff(), home=home)

def save_photo(f):
    if not f or not f.filename or "." not in f.filename:
        return None
    ext = f.filename.rsplit(".", 1)[1].lower()
    if ext not in ALLOWED:
        return None
    name = uuid.uuid4().hex + "." + ext
    f.save(os.path.join(UPLOADS, name))
    return name

@app.route("/")
def home():
    n_av = db().execute("SELECT COUNT(*) FROM animals WHERE status='Available'").fetchone()[0]
    n_ad = db().execute("SELECT COUNT(*) FROM animals WHERE status='Adopted'").fetchone()[0]
    return page("""
    <section class="hero">
      <div>
        <span class="chip">🐾 stray animals ➜ safe homes</span>
        <h1>Find your <span class="hl">pawfect</span> bestie</h1>
        <p>See a stray? Report it. Want a fur baby? Adopt one. Shelters check everything so it's safe and real. ✨</p>
        <a class="btn pink" href="/adopt">Browse pets 💖</a>
        <a class="btn ghost" href="/report">Report a stray 📸</a>
      </div>
      <div class="hero-art">
        <div class="blob">{{ pic('hero', '🐶') }}</div>
        <div class="bubble b1">🐱</div>
        <div class="bubble b2">🐾</div>
        <div class="sticker">adopt, don't shop 💖</div>
      </div>
    </section>
    <div class="quote" id="quote"></div>
    <div class="stats">
      <div class="card stat sun"><b>{{ n_av }}</b>looking for a home 🏠</div>
      <div class="card stat mint"><b>{{ n_ad }}</b>happily adopted 🎉</div>
      <div class="card stat lilac"><b>100%</b>shelter verified ✅</div>
    </div>
    <h2 style="margin-top:34px">Pick your vibe 😎</h2>
    <div class="grid3">
      <div class="card pink vibe"><div class="circ">{{ pic('dog', '🐶') }}</div><h3>Dogs</h3><p>Loyal, loud and lovable.</p><a class="btn" href="/adopt?type=Dog">See dogs</a></div>
      <div class="card sky vibe"><div class="circ">{{ pic('cat', '🐱') }}</div><h3>Cats</h3><p>Chill, cuddly and judgy.</p><a class="btn" href="/adopt?type=Cat">See cats</a></div>
      <div class="card mint vibe"><div class="circ">{{ pic('other', '🐾') }}</div><h3>Other pets</h3><p>Bunnies, birds and more.</p><a class="btn" href="/adopt?type=Other">See other pets</a></div>
    </div>
    <h2 style="margin-top:34px">How it works ✨</h2>
    <div class="grid3">
      <div class="card"><h3>1️⃣ Spot</h3><p>Saw a stray? Send a report with a photo and the area.</p></div>
      <div class="card"><h3>2️⃣ Verify</h3><p>Shelter staff check it and publish the profile.</p></div>
      <div class="card"><h3>3️⃣ Adopt</h3><p>Send an interest form and the shelter contacts you.</p></div>
    </div>
    """, home=True, n_av=n_av, n_ad=n_ad)

@app.route("/report", methods=["GET", "POST"])
def report():
    error = ""
    f = {}
    if request.method == "POST":
        f = request.form
        t = f.get("type", "").strip()
        d = f.get("desc", "").strip()
        s = f.get("state", "").strip()
        c = f.get("city", "").strip()
        a = f.get("area", "").strip()
        if t and d and s and c and a:
            photo_name = save_photo(request.files.get("photo"))
            db().execute(
                "INSERT INTO animals(type, description, area, photo, state, city) VALUES(?,?,?,?,?,?)",
                (t, d, a, photo_name, s, c))
            db().commit()
            return page("""<div class="card mint"><h2>Thank you! 🐾💖</h2>
            <p>Your report was sent to the shelter for review.</p>
            <a class="btn" href="/">Back home</a></div>""")
        error = "Please fill in everything (photo is optional) 🥺"
    return page("""
    <h1 class="big">Report a <span class="hl">stray</span> 📸</h1>
    <div class="card lilac row">
      <div class="circ">{{ pic('report', '🌼') }}</div>
      <div><h3>Be their hero 🦸</h3><p>It takes 1 minute. A shelter will check your report.</p></div>
    </div>
    <div class="quote" id="quote"></div>
    <p class="err">{{ error }}</p>
    <form method="post" enctype="multipart/form-data">
      <div class="card"><h3><span class="num">1</span>What did you see?</h3>
        <div class="pick">
          <input type="radio" name="type" id="t1" value="Dog" {{ 'checked' if f.get('type','Dog')=='Dog' }}><label for="t1">🐶<br><span>Dog</span></label>
          <input type="radio" name="type" id="t2" value="Cat" {{ 'checked' if f.get('type')=='Cat' }}><label for="t2">🐱<br><span>Cat</span></label>
          <input type="radio" name="type" id="t3" value="Other" {{ 'checked' if f.get('type')=='Other' }}><label for="t3">🐾<br><span>Other</span></label>
        </div>
        <textarea name="desc" rows="3" placeholder="Colour, size, injured? friendly?">{{ f.get('desc','') }}</textarea>
      </div>
      <div class="card"><h3><span class="num">2</span>Where was it?</h3>
        <select name="state" id="state"><option value="">Select state</option>
          {% for s in STATES %}<option {{ 'selected' if s==f.get('state') }}>{{ s }}</option>{% endfor %}
        </select>
        <select name="city" id="city" data-sel="{{ f.get('city','') }}"><option value="">Select city</option></select>
        <input name="area" placeholder="Area, e.g. Indiranagar" value="{{ f.get('area','') }}">
        <p class="muted">💡 Don't type an exact address. It keeps the animal safe.</p>
      </div>
      <div class="card"><h3><span class="num">3</span>Add a photo 📸</h3>
        <label class="drop">Tap to add a photo (optional)<input type="file" name="photo" accept="image/*"></label>
      </div>
      <button class="pink">Send report 🐾</button>
    </form>""", error=error, f=f)

@app.route("/adopt")
def adopt():
    q = request.args.get("q", "").strip()
    t = request.args.get("type", "").strip()
    state = request.args.get("state", "").strip()
    city = request.args.get("city", "").strip()
    sql = "SELECT * FROM animals WHERE status='Available'"
    args = []
    if t == "Other":
        sql += " AND type NOT IN ('Dog','Cat')"
    elif t in ("Dog", "Cat"):
        sql += " AND type=?"
        args.append(t)
    if state:
        sql += " AND state=?"
        args.append(state)
    if city:
        sql += " AND city=?"
        args.append(city)
    if q:
        sql += " AND (type LIKE ? OR area LIKE ? OR city LIKE ? OR state LIKE ? OR description LIKE ?)"
        args += ["%" + q + "%"] * 5
    sql += " ORDER BY id DESC"
    rows = db().execute(sql, args).fetchall()
    searched = bool(q or t or state or city)
    return page("""
    <h1 class="big">Find your <span class="hl">bestie</span> 💖</h1>
    <div class="quote" id="quote"></div>
    <div>
      <a class="pill {{ 'on' if not t }}" href="/adopt">✨ All</a>
      <a class="pill {{ 'on' if t=='Dog' }}" href="/adopt?type=Dog">🐶 Dogs</a>
      <a class="pill {{ 'on' if t=='Cat' }}" href="/adopt?type=Cat">🐱 Cats</a>
      <a class="pill {{ 'on' if t=='Other' }}" href="/adopt?type=Other">🐾 Other pets</a>
    </div>
    <form class="card filters">
      {% if t %}<input type="hidden" name="type" value="{{ t }}">{% endif %}
      <select name="state" id="state"><option value="">All states</option>
        {% for s in STATES %}<option {{ 'selected' if s==state }}>{{ s }}</option>{% endfor %}
      </select>
      <select name="city" id="city" data-sel="{{ city }}" data-ph="All cities"><option value="">All cities</option></select>
<input class="wide" name="q" list="sug" placeholder="🔍 Type a city, area, Dog, Cat..." value="{{ q }}">
      <button class="sun wide">Search 🔍</button>
    </form>
    <datalist id="sug">{% for s in SUG %}<option value="{{ s }}">{% endfor %}</datalist>
    {% if searched %}<p class="muted">{{ rows|length }} pets found</p>{% endif %}
    <div class="pets">
    {% for a in rows %}
      <div class="card pet c{{ loop.index0 % 4 }}">
        <div class="pic">{% if a.photo %}<img src="/static/uploads/{{ a.photo }}">{% else %}{{ emoji(a.type) }}{% endif %}</div>
        <div class="pb">
          <h3>{{ a.type }} in {{ a.city or a.area }}</h3>
          <span class="tag">{{ a.status }}</span>
          <p>{{ a.description }}</p>
          <a class="btn pink" href="/adopt/{{ a.id }}">Adopt me 💌</a>
        </div>
      </div>
    {% endfor %}
    </div>
    {% if searched and not rows %}<div class="card sun"><p>No pets here yet 🥺 Check back soon!</p></div>{% endif %}
    """, rows=rows, q=q, t=t, state=state, city=city, searched=searched)

@app.route("/adopt/<int:id>", methods=["GET", "POST"])
def detail(id):
    a = db().execute("SELECT * FROM animals WHERE id=? AND status='Available'", (id,)).fetchone()
    if not a:
        return page("<div class='card'><p>Animal not found 🥺</p><a class='btn' href='/adopt'>See all pets</a></div>")
    error = ""
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        msg = request.form.get("msg", "").strip()
        if name and phone:
            db().execute(
                "INSERT INTO enquiries(animal_id, name, phone, message) VALUES(?,?,?,?)",
                (id, name, phone, msg))
            db().commit()
            return page("""<div class="card pink"><h2>Thank you! 💕</h2>
            <p>The shelter will contact you soon.</p><a class="btn" href="/">Back home</a></div>""")
        error = "Please fill in your name and phone 🥺"
    return page("""
    <h1 class="big">{{ emoji(a.type) }} {{ a.type }} in {{ a.city or a.area }}</h1>
    {% if a.photo %}<img class="big-pic" src="/static/uploads/{{ a.photo }}">{% endif %}
    <div class="card sun"><p>{{ a.description }}</p>
    <p class="muted">📍 {{ a.area }}{% if a.city %}, {{ a.city }}{% endif %}{% if a.state %}, {{ a.state }}{% endif %}</p></div>
    <div class="card">
    <h2>Adoption interest form 💌</h2>
    <p class="err">{{ error }}</p>
    <form method="post">
      Your name <input name="name">
      Phone <input name="phone">
      Message <textarea name="msg" rows="3"></textarea>
      <button class="pink">Send 🐾</button>
    </form></div>""", a=a, error=error)

@app.route("/login", methods=["GET", "POST"])
def login():
    if staff():
        return redirect("/manage")
    error = ""
    if request.method == "POST":
        if (request.form.get("user") == SHELTER_USER and
                check_password_hash(SHELTER_HASH, request.form.get("password", ""))):
            session["staff"] = True
            return redirect("/manage")
        error = "Wrong username or password 🥺"
    return page("""
    <h1 class="big">Staff <span class="hl">login</span> 🔑</h1>
    <div class="card">
    <p class="err">{{ error }}</p>
    <form method="post">
      Username <input name="user">
      Password <input type="password" name="password">
      <button class="lilac">Login</button>
    </form></div>""", error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

@app.route("/manage")
def manage():
    if not staff():
        return redirect("/login")
    animals = db().execute("SELECT * FROM animals ORDER BY id DESC").fetchall()
    enq = db().execute(
        "SELECT e.*, a.type, a.area, a.city FROM enquiries e "
        "LEFT JOIN animals a ON a.id = e.animal_id ORDER BY e.id DESC").fetchall()
    return page("""
    <h1 class="big">Staff <span class="hl">dashboard</span> 🏠</h1>
    <div class="pets">
    {% for a in animals %}
      <div class="card pet c{{ loop.index0 % 4 }}">
        <div class="pic">{% if a.photo %}<img src="/static/uploads/{{ a.photo }}">{% else %}{{ emoji(a.type) }}{% endif %}</div>
        <div class="pb">
          <h3>{{ a.type }} in {{ a.city or a.area }}</h3>
          <span class="tag {{ a.status|replace(' ','') }}">{{ a.status }}</span>
          <p>{{ a.description }}</p>
          <p class="muted">📍 {{ a.area }}{% if a.state %}, {{ a.state }}{% endif %}</p>
          {% if a.status == "Pending Review" %}
            <form method="post" action="/status/{{ a.id }}/Available" style="display:inline"><button>Publish ✅</button></form>
            <form method="post" action="/status/{{ a.id }}/Closed" style="display:inline"><button class="red">Close ✖</button></form>
          {% endif %}
          {% if a.status == "Available" %}
            <form method="post" action="/status/{{ a.id }}/Adopted"><button class="lilac">Mark adopted 🎉</button></form>
          {% endif %}
        </div>
      </div>
    {% endfor %}
    </div>
    {% if not animals %}<p>No animals yet.</p>{% endif %}
    <h2 style="margin-top:30px">Adoption enquiries 💌</h2>
    {% for e in enq %}
      <div class="card">{{ e.name }} ({{ e.phone }}) is interested in the {{ e.type }} in {{ e.city or e.area }}<br>{{ e.message }}</div>
    {% else %}<p>None yet.</p>{% endfor %}
    """, animals=animals, enq=enq)

@app.route("/status/<int:id>/<new>", methods=["POST"])
def status(id, new):
    if not staff():
        return redirect("/login")
    if new in ("Available", "Adopted", "Closed"):
        db().execute("UPDATE animals SET status=? WHERE id=?", (new, id))
        db().commit()
    return redirect("/manage")
init_db()
if __name__ == "__main__":
    app.run(debug=True)