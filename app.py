# -*- coding: utf-8 -*-
import telebot
import os
import random
import json
import hashlib
import datetime
import time
import threading
from flask import Flask
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

# ===== НАСТРОЙКИ (из переменных окружения) =====
TOKEN = os.environ.get('TELEGRAM_TOKEN' )
ADMIN_ID = int(os.environ.get('ADMIN_ID' ))

# Папки для хранения
PHOTO_FOLDER = 'photos'
os.makedirs(PHOTO_FOLDER, exist_ok=True)

# Файлы для баз данных
PHOTO_DB_FILE = 'photo_db.json'
CAPTION_DB_FILE = 'caption_db.json'
USER_STATE_FILE = 'user_state.json'
USERS_DB_FILE = 'users_db.json'  # Новая база пользователей

# ===== Flask =====
app = Flask(__name__)

# ==========================================
# ===== РАБОТА С БАЗОЙ ФОТО =====
# ==========================================
def load_photo_db():
    if os.path.exists(PHOTO_DB_FILE):
        try:
            with open(PHOTO_DB_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return []
    return []

def save_photo_db(photo_list):
    with open(PHOTO_DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(photo_list, f, ensure_ascii=False, indent=2)

def add_photo_to_db(filename):
    db = load_photo_db()
    db.append({
        'filename': filename,
        'date_added': str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    })
    save_photo_db(db)

# ==========================================
# ===== РАБОТА С БАЗОЙ ПОДПИСЕЙ =====
# ==========================================
def load_caption_db():
    if os.path.exists(CAPTION_DB_FILE):
        try:
            with open(CAPTION_DB_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return []
    return []

def save_caption_db(caption_list):
    with open(CAPTION_DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(caption_list, f, ensure_ascii=False, indent=2)

def add_caption_to_db(caption):
    db = load_caption_db()
    db.append({
        'caption': caption,
        'date_added': str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    })
    save_caption_db(db)

def get_all_captions():
    db = load_caption_db()
    return [item['caption'] for item in db]

# ==========================================
# ===== РАБОТА С БАЗОЙ ПОЛЬЗОВАТЕЛЕЙ (НОВАЯ) =====
# ==========================================
def load_users_db():
    if os.path.exists(USERS_DB_FILE):
        try:
            with open(USERS_DB_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_users_db(users_dict):
    with open(USERS_DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(users_dict, f, ensure_ascii=False, indent=2)

def register_user(user_id, first_name, username=None):
    """Регистрирует нового пользователя или обновляет информацию о существующем"""
    users = load_users_db()
    user_key = str(user_id)
    
    if user_key not in users:
        # Новый пользователь
        users[user_key] = {
            'first_name': first_name,
            'username': username,
            'first_seen': str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            'last_active': str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        }
        save_users_db(users)
        return True  # Новый пользователь
    else:
        # Обновляем данные существующего
        users[user_key]['last_active'] = str(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        if username and username != users[user_key].get('username'):
            users[user_key]['username'] = username
        save_users_db(users)
        return False  # Существующий пользователь

def get_all_users():
    """Возвращает список всех пользователей"""
    users = load_users_db()
    return users

def get_users_count():
    """Возвращает количество пользователей"""
    users = load_users_db()
    return len(users)

# ==========================================
# ===== РАБОТА СО СОСТОЯНИЕМ ПОЛЬЗОВАТЕЛЕЙ =====
# ==========================================
def load_user_state():
    if os.path.exists(USER_STATE_FILE):
        try:
            with open(USER_STATE_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_user_state(state):
    with open(USER_STATE_FILE, 'w', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

def get_next_photo_for_user(user_id):
    all_photos = load_photo_db()
    
    if not all_photos:
        return None
    
    state = load_user_state()
    user_key = str(user_id)
    
    if user_key not in state:
        shuffled = all_photos.copy()
        random.shuffle(shuffled)
        state[user_key] = {
            'photo_queue': shuffled,
            'photo_index': 0
        }
        save_user_state(state)
        return shuffled[0] if shuffled else None
    
    photo_queue = state[user_key].get('photo_queue', [])
    photo_index = state[user_key].get('photo_index', 0)
    
    if not photo_queue or photo_index >= len(photo_queue):
        shuffled = all_photos.copy()
        random.shuffle(shuffled)
        state[user_key]['photo_queue'] = shuffled
        state[user_key]['photo_index'] = 0
        save_user_state(state)
        return shuffled[0] if shuffled else None
    
    photo_data = photo_queue[photo_index]
    state[user_key]['photo_index'] = photo_index + 1
    save_user_state(state)
    
    return photo_data

def get_next_caption_for_user(user_id):
    all_captions = get_all_captions()
    
    if not all_captions:
        return None
    
    state = load_user_state()
    user_key = str(user_id)
    
    if user_key not in state:
        shuffled = all_captions.copy()
        random.shuffle(shuffled)
        state[user_key] = {
            'caption_queue': shuffled,
            'caption_index': 0
        }
        save_user_state(state)
        return shuffled[0] if shuffled else None
    
    caption_queue = state[user_key].get('caption_queue', [])
    caption_index = state[user_key].get('caption_index', 0)
    
    if not caption_queue or caption_index >= len(caption_queue):
        shuffled = all_captions.copy()
        random.shuffle(shuffled)
        state[user_key]['caption_queue'] = shuffled
        state[user_key]['caption_index'] = 0
        save_user_state(state)
        return shuffled[0] if shuffled else None
    
    caption = caption_queue[caption_index]
    state[user_key]['caption_index'] = caption_index + 1
    save_user_state(state)
    
    return caption

def reset_user_state(user_id):
    state = load_user_state()
    user_key = str(user_id)
    if user_key in state:
        del state[user_key]
        save_user_state(state)

# ==========================================
# ===== ФУНКЦИИ ДЛЯ КНОПОК =====
# ==========================================
def get_next_button():
    keyboard = InlineKeyboardMarkup()
    btn = InlineKeyboardButton("я не знаю чего мне от тебя надо", callback_data="next_photo")
    keyboard.add(btn)
    return keyboard

def get_start_button():
    keyboard = InlineKeyboardMarkup()
    btn = InlineKeyboardButton("🚀 Получить фото", callback_data="start_photo")
    keyboard.add(btn)
    return keyboard

# ==========================================
# ===== ДЕКОРАТОР ДЛЯ РЕГИСТРАЦИИ ПОЛЬЗОВАТЕЛЕЙ =====
# ==========================================
def track_user(func):
    """Декоратор для отслеживания пользователей"""
    def wrapper(message):
        user_id = message.from_user.id
        first_name = message.from_user.first_name
        username = message.from_user.username
        
        is_new = register_user(user_id, first_name, username)
        
        # Если это новый пользователь и не админ — уведомляем админа
        if is_new and user_id != ADMIN_ID:
            try:
                bot = telebot.TeleBot(TOKEN)  # временно создаём бота для уведомления
                bot.send_message(
                    ADMIN_ID,
                    f"🆕 **Новый пользователь!**\n\n"
                    f"👤 {first_name}\n"
                    f"🆔 `{user_id}`\n"
                    f"🔖 @{username if username else 'нет юзернейма'}\n"
                    f"📅 {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
                    f"📊 Всего пользователей: {get_users_count()}",
                    parse_mode='Markdown'
                )
            except:
                pass
        
        return func(message)
    return wrapper

# ==========================================
# ===== ЛОГИРОВАНИЕ ДЛЯ АДМИНА =====
# ==========================================
def send_log_to_admin(bot_instance, message):
    try:
        user_id = message.from_user.id
        user_name = message.from_user.first_name
        username = message.from_user.username or "нет юзернейма"
        
        if message.text:
            msg_type = "Текст"
            content = message.text[:200]
        elif message.photo:
            msg_type = "Фото"
            content = "[ФОТО]"
        elif message.sticker:
            msg_type = "Стикер"
            content = f"[СТИКЕР] {message.sticker.emoji}"
        elif message.video:
            msg_type = "Видео"
            content = "[ВИДЕО]"
        elif message.document:
            msg_type = "Документ"
            content = f"[ДОКУМЕНТ] {message.document.file_name}"
        else:
            msg_type = "Другое"
            content = "[НЕИЗВЕСТНЫЙ ТИП]"
        
        log_text = (
            f"📨 **Новое сообщение**\n"
            f"👤 {user_name}\n"
            f"🆔 `{user_id}`\n"
            f"🔖 @{username}\n"
            f"📝 {msg_type}: {content}"
        )
        
        bot_instance.send_message(ADMIN_ID, log_text, parse_mode='Markdown')
        print(f"[LOG] {user_name} (@{username}) [{msg_type}]: {content[:100]}")
    except Exception as e:
        print(f"Ошибка отправки лога: {e}")

# ==========================================
# ===== ФУНКЦИЯ ЗАПУСКА БОТА =====
# ==========================================
def run_bot():
    bot = telebot.TeleBot(TOKEN)

    # ===== КОМАНДА /nullares (с отслеживанием) =====
    @bot.message_handler(commands=['nullares'])
    @track_user
    def send_random_photo(message):
        user_id = message.from_user.id
        
        photo_data = get_next_photo_for_user(user_id)
        
        if not photo_data:
            bot.reply_to(message, "📵")
            return
        
        filepath = os.path.join(PHOTO_FOLDER, photo_data['filename'])
        
        if not os.path.exists(filepath):
            bot.reply_to(message, "📵")
            db = load_photo_db()
            db = [p for p in db if p['filename'] != photo_data['filename']]
            save_photo_db(db)
            return
        
        random_caption = get_next_caption_for_user(user_id)
        if not random_caption:
            random_caption = "📵"
        
        try:
            with open(filepath, 'rb') as photo:
                bot.send_photo(
                    message.chat.id, 
                    photo, 
                    caption=random_caption,
                    reply_markup=get_next_button()
                )
        except Exception as e:
            bot.reply_to(message, "гнию как нимб на иконах")

    # ===== КОМАНДА /start (с отслеживанием) =====
    @bot.message_handler(commands=['start', 'help'])
    @track_user
    def send_welcome(message):
        bot.send_message(
            message.chat.id,
            "📡",
            reply_markup=get_start_button()
        )

    # ===== КОМАНДА /reset =====
    @bot.message_handler(commands=['reset'])
    @track_user
    def reset_user_queue(message):
        user_id = message.from_user.id
        reset_user_state(user_id)
        bot.reply_to(message, "🔄 Очередь фото и подписей сброшена!")

    # ===== КОМАНДА /users (ТОЛЬКО ДЛЯ АДМИНА) =====
    @bot.message_handler(commands=['users'])
    def show_users(message):
        if message.from_user.id != ADMIN_ID:
            bot.reply_to(message, "шесть четыре шесть")
            return
        
        users = get_all_users()
        
        if not users:
            bot.reply_to(message, "📭 Пока нет пользователей.")
            return
        
        # Сортируем по дате первого обращения (новые сверху)
        sorted_users = sorted(users.items(), key=lambda x: x[1]['first_seen'], reverse=True)
        
        total = len(sorted_users)
        
        # Показываем первых 20 пользователей
        users_list = []
        for i, (user_id, data) in enumerate(sorted_users[:20], 1):
            name = data.get('first_name', 'Неизвестно')
            username = data.get('username', 'нет')
            first_seen = data.get('first_seen', 'неизвестно')
            
            users_list.append(
                f"{i}. **{name}**\n"
                f"   🆔 `{user_id}`\n"
                f"   🔖 @{username}\n"
                f"   📅 {first_seen}"
            )
        
        users_text = "\n\n".join(users_list)
        
        # Отправляем список
        bot.send_message(
            message.chat.id,
            f"👥 **СПИСОК ПОЛЬЗОВАТЕЛЕЙ** ({total} шт.)\n\n"
            f"{users_text}\n\n"
            f"*Показаны первые 20 пользователей*",
            parse_mode='Markdown'
        )
        
        # Если пользователей > 20, предлагаем скачать полный список
        if total > 20:
            # Создаём файл со всеми пользователями
            all_users_text = "ID | Имя | Юзернейм | Первое обращение\n"
            all_users_text += "-" * 60 + "\n"
            for user_id, data in sorted(users.items(), key=lambda x: x[1]['first_seen'], reverse=True):
                name = data.get('first_name', 'Неизвестно').replace('|', ' ')
                username = data.get('username', 'нет')
                first_seen = data.get('first_seen', 'неизвестно')
                all_users_text += f"{user_id} | {name} | @{username} | {first_seen}\n"
            
            # Сохраняем во временный файл и отправляем
            with open('users_list.txt', 'w', encoding='utf-8') as f:
                f.write(all_users_text)
            
            with open('users_list.txt', 'rb') as f:
                bot.send_document(
                    message.chat.id,
                    f,
                    caption=f"📊 Полный список пользователей ({total} шт.)"
                )
            
            os.remove('users_list.txt')

    # ===== КОМАНДА /menu =====
    @bot.message_handler(commands=['menu'])
    def show_menu(message):
        if message.from_user.id != ADMIN_ID:
            bot.reply_to(message, "шесть четыре шесть")
            return
        
        keyboard = InlineKeyboardMarkup(row_width=2)
        
        btn_add_photo = InlineKeyboardButton("📸 Добавить фото", callback_data="add_photo")
        btn_del_photo = InlineKeyboardButton("🗑️ Удалить фото", callback_data="del_photo")
        btn_list_photos = InlineKeyboardButton("📋 Список фото", callback_data="list_photos")
        btn_add_caption = InlineKeyboardButton("📝 Добавить подпись", callback_data="add_caption")
        btn_del_caption = InlineKeyboardButton("🗑️ Удалить подпись", callback_data="del_caption")
        btn_list_captions = InlineKeyboardButton("📋 Список подписей", callback_data="list_captions")
        btn_stats = InlineKeyboardButton("📊 Статистика", callback_data="stats")
        btn_users = InlineKeyboardButton("👥 Пользователи", callback_data="users")  # Новая кнопка
        
        keyboard.add(btn_add_photo, btn_del_photo)
        keyboard.add(btn_list_photos)
        keyboard.add(btn_add_caption, btn_del_caption)
        keyboard.add(btn_list_captions)
        keyboard.add(btn_stats)
        keyboard.add(btn_users)  # Добавляем кнопку
        
        bot.reply_to(
            message,
            "🛠️ **МЕНЮ УПРАВЛЕНИЯ БОТОМ**\n\n"
            "Выбери действие ниже:",
            reply_markup=keyboard,
            parse_mode='Markdown'
        )

    # ===== КОМАНДА /addcaption =====
    @bot.message_handler(commands=['addcaption'])
    def add_caption_command(message):
        if message.from_user.id != ADMIN_ID:
            bot.reply_to(message, "☣️краткой мздою вздавай /nullares")
            return
        
        parts = message.text.split(maxsplit=1)
        if len(parts) < 2:
            bot.reply_to(message, "❌ Напиши подпись после команды:\n/addcaption Твой текст")
            return
        
        caption_text = parts[1]
        add_caption_to_db(caption_text)
        
        db = load_caption_db()
        bot.reply_to(
            message,
            f"✅ ПОДПИСЬ СОХРАНЕНА!\n\n"
            f"📝 Текст: {caption_text}\n"
            f"📊 Всего подписей: {len(db)}"
        )

    # ===== ОБРАБОТЧИК ФОТО (с отслеживанием) =====
    @bot.message_handler(content_types=['photo'])
    @track_user
    def handle_photo(message):
        if message.from_user.id == ADMIN_ID:
            try:
                bot.send_chat_action(message.chat.id, 'typing')
                
                file_info = bot.get_file(message.photo[-1].file_id)
                downloaded_file = bot.download_file(file_info.file_path)
                
                timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                file_hash = hashlib.md5(downloaded_file).hexdigest()[:8]
                filename = f"{timestamp}_{file_hash}.jpg"
                
                filepath = os.path.join(PHOTO_FOLDER, filename)
                with open(filepath, 'wb') as f:
                    f.write(downloaded_file)
                
                add_photo_to_db(filename)
                
                db = load_photo_db()
                bot.reply_to(
                    message,
                    f"✅ ФОТО СОХРАНЕНО!\n\n"
                    f"📁 Имя: {filename}\n"
                    f"📊 Всего фото: {len(db)}"
                )
                return
            except Exception as e:
                bot.reply_to(message, f"гнию как нимб на иконах: {e}")
                return
        
        send_log_to_admin(bot, message)
        bot.reply_to(message, "☣️краткой мздою вздавай")

    # ===== ОБРАБОТЧИК ТЕКСТА =====
    @bot.message_handler(func=lambda message: True, content_types=['text'])
    @track_user
    def handle_text(message):
        if message.text and message.text.startswith('/'):
            return
        if message.from_user.id == ADMIN_ID:
            return
        
        send_log_to_admin(bot, message)
        bot.reply_to(message, "☣️краткой мздою вздавай")

    # ===== ОБРАБОТЧИКИ КНОПОК =====
    @bot.callback_query_handler(func=lambda call: call.data == "start_photo")
    def handle_start_photo(call):
        bot.answer_callback_query(call.id)
        # Регистрируем пользователя при нажатии кнопки
        user_id = call.from_user.id
        first_name = call.from_user.first_name
        username = call.from_user.username
        register_user(user_id, first_name, username)
        
        class FakeMessage:
            def __init__(self, chat_id, user_id):
                self.chat = type('obj', (object,), {'id': chat_id})
                self.from_user = type('obj', (object,), {'id': user_id})
        fake_msg = FakeMessage(call.message.chat.id, call.from_user.id)
        send_random_photo(fake_msg)

    @bot.callback_query_handler(func=lambda call: call.data == "next_photo")
    def handle_next_photo(call):
        user_id = call.from_user.id
        bot.answer_callback_query(call.id)
        
        # Регистрируем пользователя при нажатии кнопки
        first_name = call.from_user.first_name
        username = call.from_user.username
        register_user(user_id, first_name, username)
        
        photo_data = get_next_photo_for_user(user_id)
        
        if not photo_data:
            bot.send_message(call.message.chat.id, "📵")
            return
        
        filepath = os.path.join(PHOTO_FOLDER, photo_data['filename'])
        
        if not os.path.exists(filepath):
            bot.send_message(call.message.chat.id, "📵")
            db = load_photo_db()
            db = [p for p in db if p['filename'] != photo_data['filename']]
            save_photo_db(db)
            return
        
        random_caption = get_next_caption_for_user(user_id)
        if not random_caption:
            random_caption = "📵"
        
        try:
            with open(filepath, 'rb') as photo:
                bot.send_photo(
                    call.message.chat.id, 
                    photo, 
                    caption=random_caption,
                    reply_markup=get_next_button()
                )
        except Exception as e:
            bot.send_message(call.message.chat.id, "гнию как нимб на иконах")

    # ===== ОБРАБОТЧИК КНОПОК МЕНЮ =====
    @bot.callback_query_handler(func=lambda call: call.data not in ["next_photo", "start_photo"])
    def handle_menu_buttons(call):
        if call.from_user.id != ADMIN_ID:
            bot.answer_callback_query(call.id, "шесть четыре шесть", show_alert=True)
            return
        
        action = call.data
        
        # ===== НОВАЯ КНОПКА ПОЛЬЗОВАТЕЛИ =====
        if action == "users":
            bot.answer_callback_query(call.id)
            # Вызываем команду /users
            class FakeMessage:
                def __init__(self, chat_id, user_id):
                    self.chat = type('obj', (object,), {'id': chat_id})
                    self.from_user = type('obj', (object,), {'id': user_id})
                    self.text = '/users'
            fake_msg = FakeMessage(call.message.chat.id, ADMIN_ID)
            show_users(fake_msg)
            return
        
        if action == "add_photo":
            bot.answer_callback_query(call.id)
            bot.send_message(
                call.message.chat.id,
                "📸 **Добавление фото**\n\n"
                "Просто отправь мне любое фото в этот чат.\n"
                "Я автоматически сохраню его в галерею.",
                parse_mode='Markdown'
            )
        
        elif action == "del_photo":
            bot.answer_callback_query(call.id)
            db = load_photo_db()
            if not db:
                bot.send_message(call.message.chat.id, "📭 В галерее нет фото.")
                return
            
            keyboard = InlineKeyboardMarkup(row_width=1)
            for i, photo in enumerate(db[:10], 1):
                btn = InlineKeyboardButton(
                    f"{i}. {photo['filename'][:30]}...", 
                    callback_data=f"del_photo_{i-1}"
                )
                keyboard.add(btn)
            
            keyboard.add(InlineKeyboardButton("◀️ Назад", callback_data="back_to_menu"))
            
            bot.send_message(
                call.message.chat.id,
                f"🗑️ **Удаление фото** (показаны первые 10)\n\n"
                f"Всего фото: {len(db)}\n"
                f"Выбери фото для удаления:",
                reply_markup=keyboard,
                parse_mode='Markdown'
            )
        
        elif action.startswith("del_photo_"):
            try:
                index = int(action.split("_")[2])
                db = load_photo_db()
                
                if index < 0 or index >= len(db):
                    bot.answer_callback_query(call.id, "Фото уже удалено", show_alert=True)
                    return
                
                filename = db[index]['filename']
                filepath = os.path.join(PHOTO_FOLDER, filename)
                
                db.pop(index)
                save_photo_db(db)
                
                if os.path.exists(filepath):
                    os.remove(filepath)
                
                bot.answer_callback_query(call.id, f"✅ Фото удалено!", show_alert=True)
                
                new_db = load_photo_db()
                if new_db:
                    keyboard = InlineKeyboardMarkup(row_width=1)
                    for i, photo in enumerate(new_db[:10], 1):
                        btn = InlineKeyboardButton(
                            f"{i}. {photo['filename'][:30]}...", 
                            callback_data=f"del_photo_{i-1}"
                        )
                        keyboard.add(btn)
                    keyboard.add(InlineKeyboardButton("◀️ Назад", callback_data="back_to_menu"))
                    
                    bot.edit_message_text(
                        f"🗑️ **Удаление фото** (показаны первые 10)\n\n"
                        f"Всего фото: {len(new_db)}\n"
                        f"Выбери фото для удаления:",
                        chat_id=call.message.chat.id,
                        message_id=call.message.message_id,
                        reply_markup=keyboard,
                        parse_mode='Markdown'
                    )
                else:
                    bot.edit_message_text(
                        "📭 В галерее больше нет фото.",
                        chat_id=call.message.chat.id,
                        message_id=call.message.message_id
                    )
            except:
                bot.answer_callback_query(call.id, "Ошибка при удалении", show_alert=True)
        
        elif action == "list_photos":
            bot.answer_callback_query(call.id)
            db = load_photo_db()
            if not db:
                bot.send_message(call.message.chat.id, "📭 В галерее нет фото.")
                return
            
            photos_list = []
            for i, photo in enumerate(db[:20], 1):
                photos_list.append(f"{i}. {photo['filename']}")
            
            photos_text = "\n".join(photos_list)
            total = len(db)
            
            bot.send_message(
                call.message.chat.id,
                f"📋 **СПИСОК ФОТО** ({total} шт.)\n\n"
                f"```\n{photos_text}\n```\n\n"
                f"*Показаны первые 20 фото*",
                parse_mode='Markdown'
            )
        
        elif action == "add_caption":
            bot.answer_callback_query(call.id)
            bot.send_message(
                call.message.chat.id,
                "📝 **Добавление подписи**\n\n"
                "Отправь команду:\n"
                "`/addcaption Текст подписи`\n\n"
                "Например: `/addcaption Привет, это мем!`",
                parse_mode='Markdown'
            )
        
        elif action == "del_caption":
            bot.answer_callback_query(call.id)
            db = load_caption_db()
            if not db:
                bot.send_message(call.message.chat.id, "📭 Подписей пока нет.")
                return
            
            keyboard = InlineKeyboardMarkup(row_width=1)
            for i, cap in enumerate(db[:10], 1):
                text = cap['caption'][:40] + "..." if len(cap['caption']) > 40 else cap['caption']
                btn = InlineKeyboardButton(
                    f"{i}. {text}", 
                    callback_data=f"del_caption_{i-1}"
                )
                keyboard.add(btn)
            
            keyboard.add(InlineKeyboardButton("◀️ Назад", callback_data="back_to_menu"))
            
            bot.send_message(
                call.message.chat.id,
                f"🗑️ **Удаление подписей** (показаны первые 10)\n\n"
                f"Всего подписей: {len(db)}\n"
                f"Выбери подпись для удаления:",
                reply_markup=keyboard,
                parse_mode='Markdown'
            )
        
        elif action.startswith("del_caption_"):
            try:
                index = int(action.split("_")[2])
                db = load_caption_db()
                
                if index < 0 or index >= len(db):
                    bot.answer_callback_query(call.id, "Подпись уже удалена", show_alert=True)
                    return
                
                deleted = db.pop(index)
                save_caption_db(db)
                
                bot.answer_callback_query(call.id, f"✅ Подпись удалена!", show_alert=True)
                
                new_db = load_caption_db()
                if new_db:
                    keyboard = InlineKeyboardMarkup(row_width=1)
                    for i, cap in enumerate(new_db[:10], 1):
                        text = cap['caption'][:40] + "..." if len(cap['caption']) > 40 else cap['caption']
                        btn = InlineKeyboardButton(
                            f"{i}. {text}", 
                            callback_data=f"del_caption_{i-1}"
                        )
                        keyboard.add(btn)
                    keyboard.add(InlineKeyboardButton("◀️ Назад", callback_data="back_to_menu"))
                    
                    bot.edit_message_text(
                        f"🗑️ **Удаление подписей** (показаны первые 10)\n\n"
                        f"Всего подписей: {len(new_db)}\n"
                        f"Выбери подпись для удаления:",
                        chat_id=call.message.chat.id,
                        message_id=call.message.message_id,
                        reply_markup=keyboard,
                        parse_mode='Markdown'
                    )
                else:
                    bot.edit_message_text(
                        "📭 Подписей больше нет.",
                        chat_id=call.message.chat.id,
                        message_id=call.message.message_id
                    )
            except:
                bot.answer_callback_query(call.id, "Ошибка при удалении", show_alert=True)
        
        elif action == "list_captions":
            bot.answer_callback_query(call.id)
            db = load_caption_db()
            if not db:
                bot.send_message(call.message.chat.id, "📭 Подписей пока нет.")
                return
            
            captions_list = []
            for i, cap in enumerate(db[:20], 1):
                captions_list.append(f"{i}. {cap['caption']}")
            
            captions_text = "\n".join(captions_list)
            total = len(db)
            
            bot.send_message(
                call.message.chat.id,
                f"📝 **СПИСОК ПОДПИСЕЙ** ({total} шт.)\n\n"
                f"```\n{captions_text}\n```\n\n"
                f"*Показаны первые 20 подписей*",
                parse_mode='Markdown'
            )
        
        elif action == "stats":
            bot.answer_callback_query(call.id)
            photo_db = load_photo_db()
            caption_db = load_caption_db()
            users_db = get_all_users()
            
            total_size = 0
            for filename in os.listdir(PHOTO_FOLDER):
                filepath = os.path.join(PHOTO_FOLDER, filename)
                if os.path.isfile(filepath):
                    total_size += os.path.getsize(filepath)
            
            size_mb = total_size / (1024 * 1024)
            
            bot.send_message(
                call.message.chat.id,
                f"📊 **СТАТИСТИКА БОТА**\n\n"
                f"👥 Пользователей: {len(users_db)}\n"
                f"📸 Фото в галерее: {len(photo_db)}\n"
                f"📝 Подписей в базе: {len(caption_db)}\n"
                f"💾 Общий вес фото: {size_mb:.1f} МБ\n"
                f"📁 Папка: {PHOTO_FOLDER}/\n"
                f"✅ Бот работает",
                parse_mode='Markdown'
            )
        
        elif action == "back_to_menu":
            bot.answer_callback_query(call.id)
            keyboard = InlineKeyboardMarkup(row_width=2)
            
            btn_add_photo = InlineKeyboardButton("📸 Добавить фото", callback_data="add_photo")
            btn_del_photo = InlineKeyboardButton("🗑️ Удалить фото", callback_data="del_photo")
            btn_list_photos = InlineKeyboardButton("📋 Список фото", callback_data="list_photos")
            btn_add_caption = InlineKeyboardButton("📝 Добавить подпись", callback_data="add_caption")
            btn_del_caption = InlineKeyboardButton("🗑️ Удалить подпись", callback_data="del_caption")
            btn_list_captions = InlineKeyboardButton("📋 Список подписей", callback_data="list_captions")
            btn_stats = InlineKeyboardButton("📊 Статистика", callback_data="stats")
            btn_users = InlineKeyboardButton("👥 Пользователи", callback_data="users")
            
            keyboard.add(btn_add_photo, btn_del_photo)
            keyboard.add(btn_list_photos)
            keyboard.add(btn_add_caption, btn_del_caption)
            keyboard.add(btn_list_captions)
            keyboard.add(btn_stats)
            keyboard.add(btn_users)
            
            bot.edit_message_text(
                "🛠️ **МЕНЮ УПРАВЛЕНИЯ БОТОМ**\n\n"
                "Выбери действие ниже:",
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=keyboard,
                parse_mode='Markdown'
            )

    try:
        print("🤖 Бот запущен и слушает сообщения...")
        bot.polling(none_stop=True, interval=0)
    except Exception as e:
        print(f"❌ Ошибка в polling: {e}")

# ==========================================
# ===== FLASK РОУТЫ =====
# ==========================================
@app.route('/')
def index():
    return "Бот работает! ✅", 200

@app.route('/health')
def health():
    return "OK", 200

# ==========================================
# ===== ЗАПУСК =====
# ==========================================
if __name__ == '__main__':
    print("=" * 50)
    print("🚀 БОТ-ГАЛЕРЕЯ ЗАПУЩЕН НА RAILWAY!")
    print("=" * 50)
    print(f"👑 Админ ID: {ADMIN_ID}")
    print(f"📊 Фото: {len(load_photo_db())}")
    print(f"📝 Подписей: {len(load_caption_db())}")
    print(f"👥 Пользователей: {len(get_all_users())}")
    print("=" * 50)
    print("\n✅ Бот готов к работе!")
    print("📌 Запуск Flask на порту: " + os.environ.get('PORT', '5000'))
    print("=" * 50)
    
    thread = threading.Thread(target=run_bot)
    thread.daemon = True
    thread.start()
    
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)