import telebot
from telebot import types
from docx import Document
import os
import time
import shutil
from datetime import datetime, timedelta

# --- НАСТРОЙКИ ---
# Вставьте сюда ваши реальные данные
API_TOKEN = '8063467062:AAHoTaKHUf8PFO_6fRhBTL5irAUm_TF7eWE'
ADMIN_ID = 735409792

bot = telebot.TeleBot(API_TOKEN)
user_data = {}

# Создаем временную папку для загрузок
if not os.path.exists('temp_downloads'):
    os.makedirs('temp_downloads')

# --- ГЕНЕРАЦИЯ КАЛЕНДАРЯ (.ics) ---
def create_calendar_file(data, filename):
    tomorrow = datetime.now() + timedelta(days=1)
    date_str = tomorrow.strftime("%Y%m%d")
    
    ics_content = (
        "BEGIN:VCALENDAR\n"
        "VERSION:2.0\n"
        "PRODID:-//My Order Bot//RU\n"
        "BEGIN:VEVENT\n"
        f"SUMMARY:СДАТЬ: {data.get('type', 'Заказ')} ({data.get('subject', 'Предмет')})\n"
        f"DTSTART;VALUE=DATE:{date_str}\n"
        f"DESCRIPTION:Тема: {data.get('topic', '')}\\nВУЗ: {data.get('university', '')}\\nКлиент: {data.get('name', '')} {data.get('phone', '')}\n"
        "END:VEVENT\n"
        "END:VCALENDAR"
    )
    
    with open(filename, "w", encoding="utf-8") as f:
        f.write(ics_content)

# --- КЛАВИАТУРЫ ---
def main_menu_keyboard():
    keyboard = types.InlineKeyboardMarkup()
    btn = types.InlineKeyboardButton("📝 Оформить заказ", callback_data="start_order")
    keyboard.add(btn)
    return keyboard

def work_type_keyboard():
    keyboard = types.InlineKeyboardMarkup(row_width=2)
    buttons = [
        types.InlineKeyboardButton("Курсовая", callback_data="type_Курсовая"),
        types.InlineKeyboardButton("Диплом", callback_data="type_Диплом"),
        types.InlineKeyboardButton("Контрольная", callback_data="type_Контрольная"),
        types.InlineKeyboardButton("Эссе", callback_data="type_Эссе"),
        types.InlineKeyboardButton("Магистерская", callback_data="type_Магистерская"),
        types.InlineKeyboardButton("🛠 Другое", callback_data="type_Другое")
    ]
    keyboard.add(*buttons)
    return keyboard

def antiplagiat_keyboard():
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(types.InlineKeyboardButton("🤷‍♂️ Не знаю / Не важно", callback_data="anti_skip"))
    return keyboard

def deadline_keyboard():
    keyboard = types.InlineKeyboardMarkup(row_width=2)
    buttons = [
        types.InlineKeyboardButton("🔥 Срочно", callback_data="time_Срочно"),
        types.InlineKeyboardButton("3-4 дня", callback_data="time_3-4дня"),
        types.InlineKeyboardButton("Неделя", callback_data="time_Неделя"),
        types.InlineKeyboardButton("📅 Своя дата", callback_data="time_Своя")
    ]
    keyboard.add(*buttons)
    return keyboard

def skip_file_keyboard():
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(types.InlineKeyboardButton("⛔️ Нет файлов / Пропустить", callback_data="file_skip"))
    return keyboard

# --- СТАРТ ---
@bot.message_handler(commands=['start'])
def send_welcome(message):
    bot.send_message(message.chat.id, 
                     "👋 Привет! Я помощник Сергея.\n"
                     "Я помогу оформить заявку на работу.\n\n"
                     "Нажмите кнопку:", reply_markup=main_menu_keyboard())

# --- ЛОГИКА ОПРОСА (ИСПРАВЛЕННЫЕ ОТСТУПЫ) ---
@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    chat_id = call.message.chat.id
    
    if call.data == "start_order":
        # Инициализация данных пользователя
        user_data[chat_id] = {'username': f"@{call.from_user.username}" if call.from_user.username else "Нет ника", 'files': []}
        bot.edit_message_text("1️⃣ Что нужно написать?", chat_id, call.message.message_id, reply_markup=work_type_keyboard())
    
    elif call.data.startswith("type_"):
        w_type = call.data.split("_")[1]
        if w_type == "Другое":
            msg = bot.send_message(chat_id, "Опишите кратко, что именно нужно сделать:")
            bot.register_next_step_handler(msg, lambda m: save_text_step(m, 'type', ask_discipline))
        else:
            user_data[chat_id]['type'] = w_type
            ask_discipline(chat_id)

    elif call.data == "anti_skip":
        user_data[chat_id]['antiplagiat'] = "Не важно"
        ask_deadline(chat_id)

    elif call.data.startswith("time_"):
        d_time = call.data.split("_")[1]
        if d_time == "Своя":
            msg = bot.send_message(chat_id, "Напишите дату (например: 25.12):")
            bot.register_next_step_handler(msg, lambda m: save_text_step(m, 'deadline', ask_name))
        else:
            user_data[chat_id]['deadline'] = d_time
            ask_name(chat_id)

    elif call.data == "file_skip":
        ask_wishes(chat_id)

# --- ФУНКЦИИ ШАГОВ ---
def save_text_step(message, key, next_func):
    # Проверка на случай перезагрузки бота во время диалога
    if message.chat.id not in user_data:
        bot.send_message(message.chat.id, "Произошла ошибка. Пожалуйста, нажмите /start")
        return
        
    user_data[message.chat.id][key] = message.text
    next_func(message.chat.id)

def ask_discipline(chat_id):
    msg = bot.send_message(chat_id, "2️⃣ По какому предмету?")
    bot.register_next_step_handler(msg, lambda m: save_text_step(m, 'subject', ask_topic))

def ask_topic(chat_id):
    msg = bot.send_message(chat_id, "3️⃣ Какая ТЕМА?")
    bot.register_next_step_handler(msg, lambda m: save_text_step(m, 'topic', ask_university))

def ask_university(chat_id):
    msg = bot.send_message(chat_id, "4️⃣ Ваш ВУЗ?")
    bot.register_next_step_handler(msg, lambda m: save_text_step(m, 'university', ask_antiplagiat))

def ask_antiplagiat(chat_id):
    bot.send_message(chat_id, "5️⃣ Антиплагиат (% и система)?", reply_markup=antiplagiat_keyboard())
    # Если пишут текст вместо кнопки:
    bot.register_next_step_handler(chat_id, lambda m: save_text_step(m, 'antiplagiat', ask_deadline))

def ask_deadline(chat_id):
    if isinstance(chat_id, types.Message): chat_id = chat_id.chat.id 
    bot.send_message(chat_id, "6️⃣ Срок сдачи?", reply_markup=deadline_keyboard())

def ask_name(chat_id):
    msg = bot.send_message(chat_id, "7️⃣ Ваше имя?")
    bot.register_next_step_handler(msg, lambda m: save_text_step(m, 'name', ask_phone))

def ask_phone(chat_id):
    msg = bot.send_message(chat_id, "8️⃣ Ваш ТЕЛЕФОН для связи:")
    bot.register_next_step_handler(msg, lambda m: save_text_step(m, 'phone', ask_files))

def ask_files(chat_id):
    msg = bot.send_message(chat_id, "9️⃣ Прикрепите файлы (методичку). Если нет — жмите кнопку.", reply_markup=skip_file_keyboard())
    bot.register_next_step_handler(msg, get_files)

def get_files(message):
    chat_id = message.chat.id
    if chat_id not in user_data:
        bot.send_message(chat_id, "Нажмите /start")
        return

    if message.content_type in ['document', 'photo']:
        file_name = f"file_{int(time.time())}"
        file_info = None
        
        if message.content_type == 'document':
            file_info = bot.get_file(message.document.file_id)
            file_name = message.document.file_name
        elif message.content_type == 'photo':
            file_info = bot.get_file(message.photo[-1].file_id)
            file_name = f"photo_{int(time.time())}.jpg"

        downloaded_file = bot.download_file(file_info.file_path)
        save_path = os.path.join('temp_downloads', file_name)
        with open(save_path, 'wb') as new_file:
            new_file.write(downloaded_file)
        
        user_data[chat_id]['files'].append(save_path)
        bot.reply_to(message, "✅ Файл получен! Еще или 'Пропустить'?", reply_markup=skip_file_keyboard())
        bot.register_next_step_handler(message, get_files)
    else:
        # Игнорируем текст, ждем файл или кнопку
        pass

def ask_wishes(chat_id):
    msg = bot.send_message(chat_id, "🔟 Пожелания к заказу?")
    bot.register_next_step_handler(msg, finish_order)

# --- ФИНАЛ ЗАКАЗА ---
def finish_order(message):
    chat_id = message.chat.id
    if chat_id not in user_data: return

    data = user_data[chat_id]
    data['wishes'] = message.text
    
    # 1. Создаем папку с датой
    today_date = datetime.now().strftime("%Y-%m-%d")
    order_folder = os.path.join("Заказы", today_date)
    if not os.path.exists(order_folder):
        os.makedirs(order_folder)

    # 2. Создаем Word
    doc = Document()
    doc.add_heading(f'Заказ: {data.get("type")}', 0)
    table = doc.add_table(rows=1, cols=2)
    table.style = 'Table Grid'
    
    fields = [
        ('Вид работы', data.get('type')),
        ('Предмет', data.get('subject')),
        ('Тема', data.get('topic')),
        ('ВУЗ', data.get('university')),
        ('Антиплагиат', data.get('antiplagiat')),
        ('Срок', data.get('deadline')),
        ('Имя', data.get('name')),
        ('Телефон', data.get('phone')),
        ('Пожелания', data.get('wishes')),
        ('Ник Telegram', data.get('username'))
    ]
    
    for k, v in fields:
        row = table.add_row()
        row.cells[0].text = k
        row.cells[1].text = str(v)
    
    # Чистим имя файла от запрещенных символов
    safe_name = "".join([c for c in data.get('name', 'Client') if c.isalpha() or c.isdigit() or c==' ']).strip()
    filename_word = os.path.join(order_folder, f"{safe_name}_{data.get('type', 'Order')}.docx")
    doc.save(filename_word)
    
    # 3. Создаем Календарь
    filename_ics = os.path.join(order_folder, "Event.ics")
    create_calendar_file(data, filename_ics)

    # 4. Перемещаем файлы
    final_file_paths = []
    for temp_file in data.get('files', []):
        base_name = os.path.basename(temp_file)
        new_path = os.path.join(order_folder, base_name)
        try:
            shutil.move(temp_file, new_path)
            final_file_paths.append(new_path)
        except:
            pass

    # 5. Отправка КЛИЕНТУ
    bot.send_message(chat_id, 
                     f"✅ **ВАШ ЗАКАЗ ПРИНЯТ!**\n\n"
                     f"📄 Вид: {data.get('type')}\n"
                     f"🎓 Тема: {data.get('topic')}\n"
                     f"📞 Тел: {data.get('phone')}\n\n"
                     f"Я скоро свяжусь с вами!")

    # 6. Отправка АДМИНУ
    admin_text = (f"🔔 **НОВЫЙ ЗАКАЗ**\n"
                  f"📁 Папка: `{order_folder}`\n"
                  f"👤 {data.get('name')} | 📞 `{data.get('phone')}`\n"
                  f"📄 {data.get('type')} | {data.get('subject')}\n"
                  f"🎓 **{data.get('topic')}**\n"
                  f"🕵️ АП: {data.get('antiplagiat')} | ⏳ {data.get('deadline')}")
    
    agent_prompt = (f"🔍 **ПРОМТ ДЛЯ АГЕНТА (Копируй и ищи):**\n\n"
                    f"Найди 5 свежих источников (PDF) по теме: «{data.get('topic')}». "
                    f"Предмет: {data.get('subject')}. "
                    f"Составь список литературы по ГОСТу и дай краткое содержание.")

    try:
        bot.send_message(ADMIN_ID, admin_text)
        bot.send_message(ADMIN_ID, agent_prompt)
        
        with open(filename_word, 'rb') as f:
            bot.send_document(ADMIN_ID, f, caption="📄 Бланк заказа")
            
        with open(filename_ics, 'rb') as f:
            bot.send_document(ADMIN_ID, f, caption="📅 Добавить в Календарь")

        for f_p in final_file_paths:
            # Проверка, что файл существует
            if os.path.exists(f_p):
                with open(f_p, 'rb') as f:
                    bot.send_document(ADMIN_ID, f, caption="📎 Файл студента")

    except Exception as e:
        print(f"Ошибка отправки админу: {e}")

    # Очистка памяти
    if chat_id in user_data:
        del user_data[chat_id]

# --- ЗАПУСК ---
if __name__ == '__main__':
    print("Бот запущен и готов к работе! (Нажмите Ctrl+C чтобы остановить)")
    try:
        bot.infinity_polling(timeout=10, long_polling_timeout=5)
    except (Exception, KeyboardInterrupt) as e:
        print(f"Бот остановлен: {e}")