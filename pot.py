import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from flask import Flask, render_template_string, request, redirect, url_for
import threading

# 🔑 توكن البوت
TOKEN = "7575472338:AAHx5knJpsqDJlfQxKWSa__L2EWXqJlJf70"
bot = telebot.TeleBot(TOKEN)

# 🌐 رابط الاستضافة (غيره برابط Replit مالك)
BASE_URL = "https://yourappname.username.repl.co"

# قاعدة بيانات المستخدمين
users = {}  # user_id: {"activated": False, "store_name": None, "products": [], "orders": []}
used_codes = set()

# -------------------- قوائم الأزرار --------------------
def main_menu():
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🆕 إنشاء متجر جديد", callback_data="new_store"))
    markup.add(InlineKeyboardButton("⚙️ إدارة متجري", callback_data="manage_store"))
    markup.add(InlineKeyboardButton("❓ المساعدة", callback_data="help"))
    markup.add(InlineKeyboardButton("💳 الاشتراك", callback_data="subscribe"))
    return markup

def store_management_menu(user_id):
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("➕ إضافة منتج", callback_data="add_product"))
    markup.add(InlineKeyboardButton("🗑 حذف منتج", callback_data="delete_product"))
    markup.add(InlineKeyboardButton("🛍 عرض المنتجات", callback_data="list_products"))
    markup.add(InlineKeyboardButton("📦 عرض الطلبات", callback_data="list_orders"))
    markup.add(InlineKeyboardButton("🌐 نشر المتجر", callback_data=f"publish_store_{user_id}"))
    markup.add(InlineKeyboardButton("🔙 رجوع للقائمة الرئيسية", callback_data="back_main"))
    return markup

# -------------------- /start --------------------
@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id
    if user_id not in users:
        users[user_id] = {"activated": False, "store_name": None, "products": [], "orders": []}
    bot.send_message(
        message.chat.id,
        "👋 أهلاً بك في صانع المتاجر!\nاختر من الأزرار بالأسفل 🚀",
        reply_markup=main_menu()
    )

# -------------------- التعامل مع الأزرار --------------------
@bot.callback_query_handler(func=lambda call: True)
def callback(call):
    user_id = call.from_user.id
    data = call.data

    if data == "new_store":
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton("✅ نعم، لدي رمز", callback_data="have_code"))
        markup.add(InlineKeyboardButton("💳 لا، أريد شراء رمز", callback_data="buy_code"))
        bot.send_message(call.message.chat.id,
                         "🎉 لإنشاء متجرك يجب أن يكون لديك عضوية مدفوعة.\nهل لديك رمز تفعيل؟",
                         reply_markup=markup)

    elif data == "buy_code":
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton("📥 تم الدفع، لدي رمز", callback_data="have_code"))
        markup.add(InlineKeyboardButton("🔙 رجوع", callback_data="back_main"))
        bot.send_message(call.message.chat.id,
                         "يمكنك شراء رمز التفعيل عبر التواصل مع المشرف:\n📩 @hamad2009hamad",
                         reply_markup=markup)

    elif data == "have_code":
        msg = bot.send_message(call.message.chat.id, "✍️ رجاءً أدخل رمز التفعيل الخاص بك:")
        bot.register_next_step_handler(msg, check_code)

    elif data == "back_main":
        bot.send_message(call.message.chat.id, "🔙 رجعت للقائمة الرئيسية", reply_markup=main_menu())

    elif data == "manage_store":
        if not users[user_id]["activated"]:
            bot.send_message(call.message.chat.id, "❌ يجب تفعيل اشتراكك أولاً.")
            return
        store_name = users[user_id]["store_name"] or "غير مسمى"
        bot.send_message(call.message.chat.id, f"⚙️ إدارة متجرك: {store_name}", reply_markup=store_management_menu(user_id))

    elif data == "add_product":
        msg = bot.send_message(call.message.chat.id, "📸 أرسل صورة المنتج")
        bot.register_next_step_handler(msg, process_photo_step)

    elif data == "delete_product":
        msg = bot.send_message(call.message.chat.id, "📌 ارسل اسم المنتج لحذفه")
        bot.register_next_step_handler(msg, process_delete)

    elif data == "list_products":
        list_products_func(call)

    elif data == "list_orders":
        list_orders_func(call)

    elif data.startswith("publish_store_"):
        link = f"{BASE_URL}/store/{user_id}"
        bot.send_message(call.message.chat.id, f"🌐 رابط متجرك:\n{link}")

    elif data == "help":
        bot.send_message(call.message.chat.id, "ℹ️ المساعدة:\n1- تحتاج رمز تفعيل لإنشاء متجر.\n2- بعد التفعيل يمكنك إدارة المتجر.\n3- استخدم الأزرار للتنقل.")

    elif data == "subscribe":
        bot.send_message(call.message.chat.id, "💳 للاشتراك والحصول على رمز التواصل مع:\n@hamad2009hamad")

# -------------------- التحقق من رمز التفعيل --------------------
def check_code(message):
    user_id = message.from_user.id
    code = message.text.strip()
    if code == "1986" and user_id not in used_codes:
        users[user_id]["activated"] = True
        used_codes.add(user_id)
        msg = bot.send_message(message.chat.id, "✅ تم التفعيل! 🎉\nأرسل اسم متجرك:")
        bot.register_next_step_handler(msg, set_store_name)
    else:
        bot.send_message(message.chat.id, "❌ الرمز غير صالح أو مستخدم مسبقًا.", reply_markup=main_menu())

def set_store_name(message):
    user_id = message.from_user.id
    users[user_id]["store_name"] = message.text.strip()
    bot.send_message(message.chat.id,
                     f"🎉 تم إنشاء متجرك: {users[user_id]['store_name']}",
                     reply_markup=main_menu())

# -------------------- إضافة منتج خطوة بخطوة --------------------
def process_photo_step(message):
    if not message.photo:
        bot.reply_to(message, "❌ لازم ترسل صورة!")
        return
    file_id = message.photo[-1].file_id
    msg = bot.reply_to(message, "📝 ارسل اسم المنتج")
    bot.register_next_step_handler(msg, lambda m: process_name_step(m, file_id))

def process_name_step(message, file_id):
    name = message.text
    msg = bot.reply_to(message, "💲 ارسل سعر المنتج (رقم فقط)")
    bot.register_next_step_handler(msg, lambda m: process_price_step(m, file_id, name))

def process_price_step(message, file_id, name):
    try:
        price = float(message.text)
    except:
        bot.reply_to(message, "❌ لازم رقم صحيح.")
        return
    msg = bot.reply_to(message, "📦 ارسل الكمية المتوفرة")
    bot.register_next_step_handler(msg, lambda m: process_qty_step(m, file_id, name, price))

def process_qty_step(message, file_id, name, price):
    user_id = message.from_user.id
    try:
        qty = int(message.text)
    except:
        bot.reply_to(message, "❌ لازم رقم صحيح.")
        return
    user = users.setdefault(user_id, {"products": [], "orders": []})
    product_id = len(user["products"]) + 1
    user["products"].append({"id": product_id, "name": name, "price": price, "qty": qty, "photo_id": file_id})
    bot.reply_to(message, f"✅ تمت إضافة المنتج: {name}", reply_markup=store_management_menu(user_id))

# -------------------- حذف منتج --------------------
def process_delete(message):
    user_id = message.from_user.id
    name = message.text.strip()
    user = users.get(user_id)
    if not user:
        bot.reply_to(message, "❌ خطأ")
        return
    found = False
    for p in user["products"]:
        if p['name'].lower() == name.lower():
            user["products"].remove(p)
            found = True
            bot.reply_to(message, f"✅ تم حذف المنتج: {name}", reply_markup=store_management_menu(user_id))
            break
    if not found:
        bot.reply_to(message, "❌ المنتج غير موجود", reply_markup=store_management_menu(user_id))

# -------------------- عرض المنتجات --------------------
def list_products_func(call):
    user_id = call.from_user.id
    user = users.get(user_id)
    if not user or len(user.get("products", [])) == 0:
        bot.send_message(user_id, "⚠️ لا يوجد منتجات مضافة", reply_markup=store_management_menu(user_id))
        return
    text = "🛍 منتجاتك:\n"
    for p in user["products"]:
        text += f"{p['name']} - {p['price']}$ ({p['qty']} قطعة)\n"
    bot.send_message(user_id, text, reply_markup=store_management_menu(user_id))

# -------------------- عرض الطلبات --------------------
def list_orders_func(call):
    user_id = call.from_user.id
    user = users.get(user_id)
    if not user or len(user.get("orders", [])) == 0:
        bot.send_message(user_id, "📭 لا توجد طلبات", reply_markup=store_management_menu(user_id))
        return
    text = "📦 الطلبات:\n"
    for i, o in enumerate(user["orders"], 1):
        text += f"{i}. {o['user_contact']} اشترى {o['product']}\n"
    bot.send_message(user_id, text, reply_markup=store_management_menu(user_id))

# -------------------- Flask متجر ويب مع صور --------------------
app = Flask(__name__)

@app.route('/store/<int:user_id>')
def user_store(user_id):
    user = users.get(user_id)
    if not user:
        return "❌ هذا المتجر غير موجود"
    products = user["products"]
    query = request.args.get('q', '')
    for p in products:
        file_info = bot.get_file(p['photo_id'])
        p['photo_path'] = file_info.file_path
    html = """
    <html>
    <head>
      <title>{{store_name}}</title>
      <style>
        body { font-family: Tahoma, sans-serif; background:#f7f7f7; text-align:center; }
        h1 { color:#333; }
        .grid { display: flex; flex-wrap: wrap; justify-content: center; }
        .product { 
            background:white; border-radius:15px; 
            box-shadow:0 4px 10px rgba(0,0,0,0.1);
            margin:10px; padding:20px; width:250px; 
        }
        .btn { background:#28a745; color:white; border:none; padding:10px 20px; border-radius:8px; cursor:pointer; }
        .btn:hover { background:#218838; }
        input[type=text] { padding:5px; width:150px; }
        img { width:200px; height:200px; object-fit:cover; border-radius:10px; }
      </style>
    </head>
    <body>
      <h1>🛒 {{store_name}}</h1>
      <form method="get">
        🔍 <input type="text" name="q" placeholder="بحث">
        <button type="submit">بحث</button>
      </form>
      <div class="grid">
      {% for p in products %}
        {% if not query or query.lower() in p.name.lower() %}
        <div class="product">
          <img src="https://api.telegram.org/file/bot{{token}}/{{p.photo_path}}" alt="{{p.name}}">
          <h3>{{p.name}}</h3>
          <p>💲 السعر: {{p.price}}$</p>
          <p>📦 المتوفر: {{p.qty}}</p>
          {% if p.qty > 0 %}
          <form action="/buy/{{user_id}}/{{p.id}}" method="get">
            <button class="btn">اشتري</button>
          </form>
          {% else %}
            <p style="color:red;">❌ غير متوفر</p>
          {% endif %}
        </div>
        {% endif %}
      {% endfor %}
      </div>
    </body>
    </html>
    """
    return render_template_string(html, products=products, user_id=user_id,
                                  query=query, store_name=user["store_name"], token=TOKEN)

# -------------------- شراء المنتج --------------------
@app.route('/buy/<int:user_id>/<int:pid>', methods=['GET', 'POST'])
def buy_product(user_id, pid):
    if request.method == 'GET':
        return """
        <html>
        <head><title>شراء منتج</title></head>
        <body style="font-family:Tahoma; text-align:center;">
          <h2>📩 أدخل وسيلة تواصل (تليجرام / رقم / إيميل)</h2>
          <form method="post">
            <input name="contact" style="padding:10px; width:250px;" required>
            <br><br>
            <button type="submit" style="padding:10px 20px;">إرسال الطلب</button>
          </form>
        </body>
        </html>
        """
    else:
        contact = request.form['contact']
        user = users.get(user_id)
        if not user:
            return "❌ خطأ"
        for p in user["products"]:
            if p['id'] == pid and p['qty'] > 0:
                p['qty'] -= 1
                user["orders"].append({"product": p['name'], "user_contact": contact})
                break
        return redirect(url_for('user_store', user_id=user_id))

# -------------------- تشغيل --------------------
def run_flask():
    app.run(debug=False, host="0.0.0.0", port=5000)

threading.Thread(target=run_flask).start()
print("✅ Bot is running...")
bot.infinity_polling()
