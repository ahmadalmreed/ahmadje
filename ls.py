import requests
import random
import time
import uuid
import string
import hashlib
import base64
import json
import ms4
import re
import fake_useragent
import os
from concurrent.futures import ThreadPoolExecutor
import threading
import telebot
import webbrowser
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from io import BytesIO

webbrowser.open("")
lock = threading.Lock()
BOT_TOKEN = "7769419469:AAG5p5ymSItUG71XZkNaFgqxmZfiyOM3AHA"
bot = telebot.TeleBot(BOT_TOKEN)
user_agent_generator = fake_useragent.FakeUserAgent()
thread_local = threading.local()

# متغيرات التحكم في السحب
scraping_control = {}
scraping_results = {}
user_sessions = {}

def random_num(length=10):
    return ''.join(random.choice(string.digits) for _ in range(length))

def random_hex(length=32):
    return ''.join(random.choice('0123456789abcdef') for _ in range(length))

def random_uuid():
    return str(uuid.uuid4())

def random_user_agent():
    brands = ["Infinix", "Samsung", "Xiaomi", "Huawei", "Realme", "Oppo", "Vivo", "Tecno"]
    models = ["X692", "A52", "M21", "Note9", "Y20", "C25", "F17", "P30"]
    android_versions = ["10", "11", "12", "13"]
    build_versions = ["QP1A.190711.020", "RP1A.200720.011", "TP1A.220905.001", "SP1A.210812.016"]
    brand = random.choice(brands)
    model = random.choice(models)
    android_ver = random.choice(android_versions)
    build_ver = random.choice(build_versions)
    return f"com.zhiliaoapp.musically.go/370402 (Linux; U; Android {android_ver}; ar; {brand} {model}; Build/{build_ver}; tt-ok/3.12.13.27-ul)"

def generate_x_gorgon(ts):
    base = hashlib.md5(str(ts).encode()).hexdigest()
    return "8404" + base[:30]

def generate_x_argus(ts, device_id, iid):
    raw = f"{device_id}:{iid}:{ts}"
    hashed = hashlib.sha256(raw.encode()).digest()
    return base64.b64encode(hashed).decode()

def generate_xtt_params(params_dict):
    encoded = json.dumps(params_dict, separators=(',', ':')).encode()
    return base64.b64encode(encoded).decode()

def get_session():
    if not hasattr(thread_local, "session"):
        thread_local.session = requests.Session()
    return thread_local.session

def process_user(drk, user_id, msg_chat_id, msg_id_to_edit, control_key):
    try:
        # التحقق إذا تم إيقاف السحب
        if control_key in scraping_control and not scraping_control[control_key]['continue']:
            return
            
        ms = ms4.InfoTik.TikTok_Info(drk)
        user_id_ = ms["id"]
        url_profile = f'https://www.tiktok.com/@{drk}'
        headers_profile = {'User-Agent': user_agent_generator.random}
        session = get_session()
        rsp = session.get(url_profile, headers=headers_profile).text
        sec_user_ = re.search(r'"secUid":"([^"]+)"', rsp).group(1)

        iid = random_num(19)
        device_id = random_num(19)
        cdid = random_uuid()
        openudid = random_hex(16)
        page_token = ""
        max_time = ""
        total_count = 0

        while True:
            # التحقق إذا تم إيقاف السحب في كل تكرار
            if control_key in scraping_control and not scraping_control[control_key]['continue']:
                break
                
            ts = int(time.time())
            headers = {
                'User-Agent': random_user_agent(),
                'x-tt-token': random_hex(96),
                'x-tt-store-region': "iq",
                'x-khronos': str(ts),
                'x-argus': generate_x_argus(ts, device_id, iid),
                'x-gorgon': generate_x_gorgon(ts),
                'X-Tt-Params': generate_xtt_params({
                    "iid": iid,
                    "device_id": device_id,
                    "cdid": cdid,
                    "ts": ts,
                    "version": "37.4.2",
                    "region": "IQ"
                }),
                'Cookie': f"install_id={iid}; device_id={device_id}; odin_tt={random_hex(64)}; sessionid={random_hex(32)}"
            }

            url = f"https://api16-normal-c-alisg.tiktokv.com/lite/v2/relation/follower/list/?" \
                  f"sss-network-channel={random_num(13)}&user_id={user_id_}&count=200&page_token={page_token}&max_time={max_time}&source_type=4" \
                  f"&request_tag_from=h5&sec_user_id={sec_user_}" \
                  f"&manifest_version_code=370402&_rticket={random_num(13)}&app_language=ar&app_type=normal" \
                  f"&iid={iid}&app_package=com.zhiliaoapp.musically.go&channel=googleplay&device_type=Infinix+X692" \
                  f"&language=ar&host_abi=arm64-v8a&locale=ar&resolution=720*1464&openudid={openudid}&update_version_code=370402" \
                  f"&ac2=wifi&cdid={cdid}&sys_region=EG&os_api=29&timezone_name=Asia%2FBaghdad&dpi=320" \
                  f"&carrier_region=IQ&ac=wifi&device_id={device_id}&os_version=10&timezone_offset=10800&version_code=370402" \
                  f"&app_name=musically_go&ab_version=37.4.2&version_name=37.4.2&device_brand=Infinix&op_region=IQ&ssmix=a" \
                  f"&device_platform=android&build_number=37.4.2&region=EG&aid=1340&ts={ts}"

            try:
                response = session.get(url, headers=headers).json()
                users = [item['unique_id'] for item in response.get('followers', [])]

                with lock:
                    for u in users:
                        # إضافة اليوزر إلى الذاكرة بدلاً من الملف
                        if control_key not in scraping_results:
                            scraping_results[control_key] = {'usernames': set(), 'count': 0}
                        
                        if u not in scraping_results[control_key]['usernames']:
                            scraping_results[control_key]['usernames'].add(u)
                            scraping_results[control_key]['count'] += 1
                            total_count += 1
                            
                            # إرسال تحديث كل 500 يوزر إذا كان السحب مستمر
                            if control_key in scraping_control and scraping_control[control_key]['continue']:
                                if total_count % 500 == 0:
                                    try:
                                        bot.edit_message_text(chat_id=msg_chat_id, message_id=msg_id_to_edit,
                                                              text=f"جاري السحب @{drk}\n: {total_count}")
                                    except:
                                        pass

                if not response.get("has_more"):
                    break

                page_token = response.get("next_page_token", "")
                max_time = response.get("min_time", "")
            except:
                break
    except Exception as e:
        print(f"Error processing user {drk}: {e}")

@bot.message_handler(commands=['start'])
def start(message):
    user_sessions[message.chat.id] = {
        'stage': 'get_usernames', 
        'scraping_done': False,
        'all_usernames': set(),
        'total_count': 0
    }
    bot.send_message(message.chat.id, "👋 ها خوي، إرسللي اليوزرات وحده بكل سطر، وأنا أبلّش السحب ✌️")

@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call):
    chat_id = call.message.chat.id
    message_id = call.message.message_id
    control_key = f"{chat_id}_{message_id}"
    
    if call.data == 'continue_scraping':
        # استمرار السحب
        if control_key in scraping_control:
            scraping_control[control_key]['continue'] = True
            bot.answer_callback_query(call.id, "✅ تم الاستمرار في السحب")
            
    elif call.data == 'stop_scraping':
        # إيقاف السحب
        if control_key in scraping_control:
            scraping_control[control_key]['continue'] = False
            
            # إرسال الملف من الذاكرة
            if control_key in scraping_results and scraping_results[control_key]['usernames']:
                usernames = scraping_results[control_key]['usernames']
                count = scraping_results[control_key]['count']
                
                # دمج النتائج مع النتائج السابقة
                if chat_id in user_sessions:
                    user_sessions[chat_id]['all_usernames'].update(usernames)
                    user_sessions[chat_id]['total_count'] = len(user_sessions[chat_id]['all_usernames'])
                    user_sessions[chat_id]['scraping_done'] = True
                    
                    bot.send_message(chat_id, f"✅ تم إيقاف السحب\nتم سحب {count} يوزر جديد\nالمجموع الكلي: {user_sessions[chat_id]['total_count']}\nيمكنك إضافة يوزرات أخرى أو كتابة 'توقف' لإرسال الملف النهائي")
                else:
                    # إنشاء الملف في الذاكرة
                    file_content = "\n".join(usernames)
                    file_bytes = BytesIO(file_content.encode('utf-8'))
                    file_bytes.name = f"usernames_{count}.txt"
                    
                    bot.send_document(chat_id, file_bytes, caption=f"✅ تم إيقاف السحب\nعدد اليوزرات المسحوبة: {count}")
            else:
                bot.send_message(chat_id, "✅ تم إيقاف السحب\nلم يتم سحب أي يوزرات")
                
            bot.answer_callback_query(call.id, "✅ تم إيقاف السحب")

@bot.message_handler(func=lambda m: m.chat.id in user_sessions)
def handle_stage(message):
    session = user_sessions[message.chat.id]
    chat_id = message.chat.id

    if message.text.strip().lower() == 'توقف':
        if session.get('scraping_done', False) and session['all_usernames']:
            usernames = session['all_usernames']
            count = session['total_count']
            
            # إنشاء الملف في الذاكرة
            file_content = "\n".join(usernames)
            file_bytes = BytesIO(file_content.encode('utf-8'))
            file_bytes.name = f"usernames_{count}.txt"
            
            bot.send_document(chat_id, file_bytes, caption=f"✅ الملف النهائي\nعدد اليوزرات المسحوبة: {count}")
            
            # تنظيف الجلسة
            del user_sessions[chat_id]
        else:
            bot.send_message(chat_id, "❌ ما في سحب جاري أو ما تم سحب أي يوزرات")
        return

    if session['stage'] == 'get_usernames':
        input_usernames = [u.strip() for u in message.text.strip().split("\n") if u.strip()]
        if not input_usernames:
            bot.send_message(chat_id, "❌ ماكو يوزرات، إرسللي يوزر بكل سطر.")
            return

        session['stage'] = 'scraping'
        status_msg = bot.send_message(chat_id, f"⏳ تمام، دا نسحب من {len(input_usernames)} حساب...")
        user_id = message.chat.id
        msg_id = status_msg.message_id
        
        # إنشاء أزرار التحكم
        keyboard = InlineKeyboardMarkup()
        keyboard.add(
            InlineKeyboardButton("▶️ استمرار", callback_data='continue_scraping'),
            InlineKeyboardButton("⏹️ إيقاف", callback_data='stop_scraping')
        )
        
        bot.edit_message_reply_markup(chat_id=chat_id, message_id=msg_id, reply_markup=keyboard)
        
        # تهيئة التحكم في السحب
        control_key = f"{chat_id}_{msg_id}"
        scraping_control[control_key] = {'continue': True}
        scraping_results[control_key] = {'usernames': set(), 'count': 0}

        def run_scrape():
            # التعديل هنا: تقليل عدد العمال من 10 إلى 3
            with ThreadPoolExecutor(max_workers=3) as executor:
                for u in input_usernames:
                    # التحقق إذا تم إيقاف السحب قبل معالجة كل يوزر
                    if control_key in scraping_control and not scraping_control[control_key]['continue']:
                        break
                    executor.submit(process_user, u, user_id, chat_id, msg_id, control_key)
            
            # إذا انتهى السحب بشكل طبيعي (لم يتم إيقافه)
            if control_key in scraping_control and scraping_control[control_key]['continue']:
                try:
                    bot.edit_message_text(chat_id=chat_id, message_id=msg_id, text="✅ خلصنا السحب!")
                except:
                    pass
                
                # حفظ النتائج في الجلسة ودمجها مع النتائج السابقة
                if control_key in scraping_results and scraping_results[control_key]['usernames']:
                    usernames = scraping_results[control_key]['usernames']
                    count = scraping_results[control_key]['count']
                    
                    session['all_usernames'].update(usernames)
                    session['total_count'] = len(session['all_usernames'])
                    session['scraping_done'] = True
                    session['stage'] = 'get_usernames'  # السماح بإضافة يوزرات جديدة
                    
                    bot.send_message(chat_id, f"✅ تم سحب {count} يوزر جديد\nالمجموع الكلي: {session['total_count']}\nيمكنك إضافة يوزرات أخرى للسحب أو كتابة 'توقف' لإرسال الملف النهائي")
                
                print(f"✅ تم الانتهاء من السحب. عدد اليوزرات المسحوبة: {count}")
                print('\n\n\n\n\n')
            
            # تنظيف البيانات المؤقتة
            if control_key in scraping_control:
                del scraping_control[control_key]
            if control_key in scraping_results:
                del scraping_results[control_key]

        threading.Thread(target=run_scrape).start()

print("✅ البوت شغّال...")
# التعديل هنا: استخدام polling بدلاً من infinity_polling
while True:
    try:
        bot.polling(non_stop=True, timeout=30, skip_pending=True)
    except Exception as e:
        print(f"Error: {e}")
        time.sleep(5)