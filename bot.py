# Md-Mahim-Hossen

COMMAND FOR INSTALL TERMINAL  STEP BY STEP 

1 "pkg update && pkg upgrade -y"
2 "pkg install libexpat python-pip -y"
3 'pkg install python "
4 "pip install pyTelegramBotAPI"

FULL CODE 
import telebot
import time
import sqlite3
import threading
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

BOT_TOKEN = "TOKEN" # BotFather থেকে নতুন টোকেন নাও
OTP_GROUP_LINK = "TARGET"
ADMIN_ID = YOUR ID

bot = telebot.TeleBot(BOT_TOKEN)
user_state = {}
local_data = threading.local()

def get_db():
    if not hasattr(local_data, "conn"):
        local_data.conn = sqlite3.connect('bot.db', check_same_thread=False)
        local_data.c = local_data.conn.cursor()
    return local_data.conn, local_data.c

conn, c = get_db()
c.execute('''CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, expiry_time INTEGER)''')
c.execute('''CREATE TABLE IF NOT EXISTS services (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE)''')
c.execute('''CREATE TABLE IF NOT EXISTS countries (id INTEGER PRIMARY KEY AUTOINCREMENT, service_id INTEGER, name TEXT, UNIQUE(service_id, name))''')
c.execute('''CREATE TABLE IF NOT EXISTS numbers (id INTEGER PRIMARY KEY AUTOINCREMENT, country_id INTEGER, number TEXT, FOREIGN KEY(country_id) REFERENCES countries(id))''')
conn.commit()

def is_user_active(user_id):
    conn, c = get_db()
    if user_id == ADMIN_ID:
        return True
    c.execute("SELECT expiry_time FROM users WHERE user_id=?", (user_id,))
    data = c.fetchone()
    if not data:
        return False
    if data[0] < time.time():
        c.execute("DELETE FROM users WHERE user_id=?", (user_id,))
        conn.commit()
        return False
    return True

def get_numbers(country_id, limit=2):
    conn, c = get_db()
    c.execute("SELECT id, number FROM numbers WHERE country_id=? LIMIT?", (country_id, limit)) # LIMIT এর পরে স্পেস অ্যাড করছি
    numbers = c.fetchall()

    if not numbers:
        return None, 0

    send_numbers = [n[1] for n in numbers]
    number_ids = [n[0] for n in numbers]

    for nid in number_ids:
        c.execute("DELETE FROM numbers WHERE id=?", (nid,))
    conn.commit()

    c.execute("SELECT COUNT(*) FROM numbers WHERE country_id=?", (country_id,))
    remaining = c.fetchone()[0]

    return send_numbers, remaining

@bot.message_handler(commands=['start'])
def start(message):
    conn, c = get_db()
    if is_user_active(message.from_user.id):
        c.execute("SELECT name FROM services")
        services = [s[0] for s in c.fetchall()]
        if not services:
            bot.reply_to(message, "এখনো কোনো সার্ভিস অ্যাড করা হয়নি।")
            return
        markup = InlineKeyboardMarkup()
        for service in services:
            markup.add(InlineKeyboardButton(service, callback_data=f"service_{service}"))
        markup.add(InlineKeyboardButton("📞 Support", callback_data="support"))
        bot.reply_to(message, "সার্ভিস সিলেক্ট করো:", reply_markup=markup)
    else:
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton("📩 Request Access", callback_data="request_access"))
        markup.add(InlineKeyboardButton("📞 Support", callback_data="support"))
        bot.reply_to(message, "তোমার এক্সেস নাই। রিকোয়েস্ট পাঠাও:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == "support")
def support_start(call):
    bot.edit_message_text("তোমার সমস্যা লিখে পাঠাও। এডমিন দেখে রিপ্লাই দেবে।", call.message.chat.id, call.message.id)
    user_state[call.from_user.id] = {"state": "waiting_support"}

@bot.message_handler(func=lambda m: isinstance(user_state.get(m.from_user.id), dict) and user_state.get(m.from_user.id, {}).get("state") == "waiting_support")
def get_support_message(message):
    user_state.pop(message.from_user.id, None)
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("💬 Reply", callback_data=f"reply_{message.from_user.id}"))
    text = f"📞 নতুন সাপোর্ট মেসেজ\nUser: {message.from_user.first_name}\nID: {message.from_user.id}\n\nMessage:\n{message.text}"
    bot.send_message(ADMIN_ID, text, reply_markup=markup)
    bot.reply_to(message, "✅ তোমার মেসেজ এডমিনের কাছে পাঠানো হয়েছে। শীঘ্রই রিপ্লাই পাবে।")

@bot.callback_query_handler(func=lambda call: call.data.startswith('reply_'))
def reply_to_user(call):
    if call.from_user.id!= ADMIN_ID:
        return
    user_id = int(call.data.replace('reply_', ''))
    user_state[ADMIN_ID] = {"state": "replying", "target_user": user_id}
    bot.send_message(ADMIN_ID, f"User {user_id} কে রিপ্লাই লিখো:")
    bot.answer_callback_query(call.id)

@bot.message_handler(func=lambda m: m.from_user.id == ADMIN_ID and isinstance(user_state.get(m.from_user.id), dict) and user_state.get(m.from_user.id, {}).get("state") == "replying")
def send_reply_to_user(message):
    data = user_state.get(ADMIN_ID, {})
    target_user = data.get("target_user")
    try:
        bot.send_message(target_user, f"📞 Admin Reply:\n\n{message.text}")
        bot.reply_to(message, "✅ রিপ্লাই পাঠানো হয়েছে")
    except Exception as e:
        bot.reply_to(message, f"❌ পাঠানো যায়নি: {e}")
    user_state.pop(ADMIN_ID, None)

@bot.callback_query_handler(func=lambda call: call.data == "request_access")
def request_access(call):
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("✅ Approve", callback_data=f"approve_{call.from_user.id}"))
    markup.add(InlineKeyboardButton("❌ Reject", callback_data=f"reject_{call.from_user.id}"))
    bot.send_message(ADMIN_ID, f"নতুন রিকোয়েস্ট!\nUser: {call.from_user.first_name}\nID: {call.from_user.id}", reply_markup=markup)
    bot.answer_callback_query(call.id, "রিকোয়েস্ট পাঠানো হয়েছে")
    bot.edit_message_text("রিকোয়েস্ট পাঠানো হয়েছে। এডমিন Approve করলে নোটিফিকেশন পাবে।", call.message.chat.id, call.message.id)

@bot.callback_query_handler(func=lambda call: call.data.startswith('approve_'))
def approve_user(call):
    if call.from_user.id!= ADMIN_ID:
        return
    user_id = int(call.data.replace('approve_', ''))
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("30 Min", callback_data=f"time_{user_id}_1800"))
    markup.add(InlineKeyboardButton("1 Hour", callback_data=f"time_{user_id}_3600"))
    markup.add(InlineKeyboardButton("6 Hour", callback_data=f"time_{user_id}_21600"))
    markup.add(InlineKeyboardButton("24 Hour", callback_data=f"time_{user_id}_86400"))
    bot.edit_message_text(f"User {user_id} এর জন্য টাইম সিলেক্ট করো:", call.message.chat.id, call.message.id, reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('time_'))
def set_time(call):
    conn, c = get_db()
    if call.from_user.id!= ADMIN_ID:
        return
    _, user_id, seconds = call.data.split('_')
    user_id = int(user_id)
    seconds = int(seconds)
    expiry_time = int(time.time()) + seconds
    c.execute("REPLACE INTO users VALUES (?,?)", (user_id, expiry_time))
    conn.commit()
    hours = seconds // 3600 if seconds >= 3600 else seconds // 60
    unit = "Hour" if seconds >= 3600 else "Min"
    bot.edit_message_text(f"✅ User {user_id} কে {hours} {unit} এর জন্য Approve করা হলো", call.message.chat.id, call.message.id)
    bot.send_message(user_id, f"✅ তোমার এক্সেস Approve হয়েছে!\nসময়: {hours} {unit}\nএখন /start দিয়ে ইউজ করো")

@bot.callback_query_handler(func=lambda call: call.data.startswith('reject_'))
def reject_user(call):
    if call.from_user.id!= ADMIN_ID:
        return
    user_id = int(call.data.replace('reject_', ''))
    bot.edit_message_text(f"❌ User {user_id} এর রিকোয়েস্ট Reject করা হলো", call.message.chat.id, call.message.id)
    bot.send_message(user_id, "❌ তোমার রিকোয়েস্ট Reject করা হয়েছে")

@bot.callback_query_handler(func=lambda call: call.data.startswith('service_'))
def select_service(call):
    conn, c = get_db()
    if not is_user_active(call.from_user.id):
        bot.answer_callback_query(call.id, "তোমার এক্সেস এক্সপায়ার হয়েছে")
        return
    service_name = call.data.replace('service_', '')
    c.execute("SELECT id FROM services WHERE name=?", (service_name,))
    data = c.fetchone()
    if not data:
        bot.edit_message_text("সার্ভিস পাওয়া যায়নি", call.message.chat.id, call.message.id)
        return
    service_id = data[0]
    c.execute("SELECT name FROM countries WHERE service_id=?", (service_id,))
    countries = [s[0] for s in c.fetchall()]
    if not countries:
        bot.edit_message_text(f"{service_name} এ কোনো কান্ট্রি নাই", call.message.chat.id, call.message.id)
        return
    markup = InlineKeyboardMarkup()
    for country in countries:
        markup.add(InlineKeyboardButton(country, callback_data=f"country_{service_id}_{country}"))
    bot.edit_message_text(f"{service_name} - কান্ট্রি সিলেক্ট করো:", call.message.chat.id, call.message.id, reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('country_'))
def select_country(call):
    conn, c = get_db()
    if not is_user_active(call.from_user.id):
        bot.answer_callback_query(call.id, "তোমার এক্সেস এক্সপায়ার হয়েছে")
        return
    _, service_id, country_name = call.data.split('_', 2)
    service_id = int(service_id)
    c.execute("SELECT id FROM countries WHERE service_id=? AND name=?", (service_id, country_name))
    data = c.fetchone()
    if not data:
        bot.edit_message_text("কান্ট্রি পাওয়া যায়নি", call.message.chat.id, call.message.id)
        return
    country_id = data[0]
    numbers, remaining = get_numbers(country_id, 2)
    if not numbers:
        bot.edit_message_text(f"{country_name} এর লিস্ট খালি", call.message.chat.id, call.message.id)
        return
    text = f"**{country_name}** এর জন্য 2 টা নাম্বার:\n\n"
    text += "\n".join([f"`{n}`" for n in numbers])
    text += f"\n\nবাকি আছে: {remaining} টা"
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🔄 Change Number", callback_data=f"change_{country_id}"))
    markup.add(InlineKeyboardButton("📩 OTP Group", url=OTP_GROUP_LINK))
    bot.edit_message_text(text, call.message.chat.id, call.message.id, parse_mode="Markdown", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('change_'))
def change_number(call):
    conn, c = get_db()
    if not is_user_active(call.from_user.id):
        bot.answer_callback_query(call.id, "তোমার এক্সেস এক্সপায়ার হয়েছে")
        return
    country_id = int(call.data.replace('change_', ''))
    c.execute("SELECT name FROM countries WHERE id=?", (country_id,))
    data = c.fetchone()
    if not data:
        bot.answer_callback_query(call.id, "কান্ট্রি পাওয়া যায়নি")
        return
    country_name = data[0]
    numbers, remaining = get_numbers(country_id, 2)
    if not numbers:
        bot.edit_message_text(f"{country_name} এর লিস্ট খালি", call.message.chat.id, call.message.id)
        return
    text = f"**{country_name}** এর জন্য 2 টা নতুন নাম্বার:\n\n"
    text += "\n".join([f"`{n}`" for n in numbers])
    text += f"\n\nবাকি আছে: {remaining} টা"
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("🔄 Change Number", callback_data=f"change_{country_id}"))
    markup.add(InlineKeyboardButton("📩 OTP Group", url=OTP_GROUP_LINK))
    bot.edit_message_text(text, call.message.chat.id, call.message.id, parse_mode="Markdown", reply_markup=markup)
    bot.answer_callback_query(call.id, "নতুন নাম্বার দেওয়া হলো")

@bot.message_handler(commands=['add'])
def add_start(message):
    if message.from_user.id!= ADMIN_ID:
        bot.reply_to(message, "তুমি এডমিন না ❌")
        return
    bot.reply_to(message, "নাম্বারের.txt ফাইল সেন্ড করো")
    user_state[message.from_user.id] = {"state": "waiting_file"}

@bot.message_handler(content_types=['document'])
def handle_file(message):
    conn, c = get_db()
    if message.from_user.id!= ADMIN_ID:
        return
    state = user_state.get(message.from_user.id, {})
    if state.get("state")!= "waiting_file":
        return
    try:
        file_info = bot.get_file(message.document.file_id)
        downloaded_file = bot.download_file(file_info.file_path)
        file_content = downloaded_file.decode('utf-8').strip()
        numbers = [n.strip() for n in file_content.splitlines() if n.strip()]
    except Exception as e:
        bot.reply_to(message, f"ফাইল রিড করতে পারলাম না: {e}")
        user_state.pop(message.from_user.id, None)
        return
    if not numbers:
        bot.reply_to(message, "ফাইল খালি")
        user_state.pop(message.from_user.id, None)
        return
    user_state[message.from_user.id] = {"numbers": numbers, "state": "waiting_service"}
    bot.reply_to(message, f"✅ {len(numbers)} টা নাম্বার পাইছি\nএখন সার্ভিসের নাম লিখো, যেমন: WhatsApp")

@bot.message_handler(func=lambda m: m.from_user.id == ADMIN_ID and isinstance(user_state.get(m.from_user.id), dict) and user_state.get(m.from_user.id, {}).get("state") == "waiting_service")
def get_service_name(message):
    conn, c = get_db()
    service_name = message.text.strip()
    c.execute("INSERT OR IGNORE INTO services (name) VALUES (?)", (service_name,))
    c.execute("SELECT id FROM services WHERE name=?", (service_name,))
    service_id = c.fetchone()[0]
    user_state[message.from_user.id] = {
        "numbers": user_state[message.from_user.id]["numbers"],
        "service_id": service_id,
        "state": "waiting_country"
    }
    bot.reply_to(message, f"✅ সার্ভিস: {service_name}\nএখন কান্ট্রির নাম লিখো, যেমন: Bangladesh")

@bot.message_handler(func=lambda m: m.from_user.id == ADMIN_ID and isinstance(user_state.get(m.from_user.id), dict) and user_state.get(m.from_user.id, {}).get("state") == "waiting_country")
def get_country_name(message):
    conn, c = get_db()
    country_name = message.text.strip()
    data = user_state.get(message.from_user.id, {})
    service_id = data.get("service_id")
    numbers = data.get("numbers", [])
    c.execute("INSERT OR IGNORE INTO countries (service_id, name) VALUES (?,?)", (service_id, country_name))
    c.execute("SELECT id FROM countries WHERE service_id=? AND name=?", (service_id, country_name))
    country_id = c.fetchone()[0]
    for num in numbers:
        c.execute("INSERT INTO numbers (country_id, number) VALUES (?,?)", (country_id, num))
    conn.commit()
    user_state.pop(message.from_user.id, None)
    bot.reply_to(message, f"✅ {len(numbers)} টা নাম্বার {country_name} এ অ্যাড হলো")

@bot.message_handler(commands=['clear'])
def clear_all(message):
    conn, c = get_db()
    if message.from_user.id!= ADMIN_ID:
        bot.reply_to(message, "তুমি এডমিন না ❌")
        return
    c.execute("DELETE FROM numbers")
    c.execute("DELETE FROM countries")
    c.execute("DELETE FROM services")
    c.execute("DELETE FROM users")
    conn.commit()
    bot.reply_to(message, "✅ সব নাম্বার, সার্ভিস, কান্ট্রি ডিলিট হয়েছে\n✅ সব ইউজারের এক্সেস রিমুভ হয়েছে")

@bot.message_handler(commands=['delservice'])
def del_service(message):
    conn, c = get_db()
    if message.from_user.id!= ADMIN_ID:
        return
    c.execute("SELECT name FROM services")
    services = [s[0] for s in c.fetchall()]
    if not services:
        bot.reply_to(message, "কোনো সার্ভিস নাই")
        return
    markup = InlineKeyboardMarkup()
    for service in services:
        markup.add(InlineKeyboardButton(f"🗑 {service}", callback_data=f"del_{service}"))
    bot.reply_to(message, "কোন সার্ভিস ডিলিট করবে?", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('del_'))
def confirm_del(call):
    conn, c = get_db()
    if call.from_user.id!= ADMIN_ID:
        return
    service_name = call.data.replace('del_', '')
    c.execute("SELECT id FROM services WHERE name=?", (service_name,))
    data = c.fetchone()
    if not data:
        bot.edit_message_text("সার্ভিস পাওয়া যায়নি", call.message.chat.id, call.message.id)
        return
    service_id = data[0]
    c.execute("DELETE FROM numbers WHERE country_id IN (SELECT id FROM countries WHERE service_id=?)", (service_id,))
    c.execute("DELETE FROM countries WHERE service_id=?", (service_id,))
    c.execute("DELETE FROM services WHERE id=?", (service_id,))
    conn.commit()
    bot.edit_message_text(f"✅ {service_name} ডিলিট হয়েছে", call.message.chat.id, call.message.id)

if __name__ == "__main__":
    while True:
        try:
            print("Bot is running...")
            bot.polling(none_stop=True, interval=2, timeout=60, skip_pending=True)
        except Exception as e:
            print(f"Connection lost: {e}")
            print("Reconnecting in 5 seconds...")
            time.sleep(5)
from flask import Flask
from threading import Thread
import os

app = Flask('')

@app.route('/')
def home():
    return "Bot is alive!"

def run():
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = Thread(target=run)
    t.start()

keep_alive()

print("Bot is running...")
bot.polling(none_stop=True)
